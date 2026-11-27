# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""SMN — Sistema de Información y Visualización de Estaciones Automáticas.

Dos vías, ambas públicas y sin autenticación:

1. **Observación viva** (`getViento.php`, `getTemperatura.php`, …). JSON con la
   última lectura por estación. El parámetro `per` fija la ventana:
   T30 = últimos 30 min, T1 = última hora, T2 = máximo de 24 h,
   T3 = mínimo de 24 h, T4 = promedio de 24 h.

2. **Reporte por estación** (`getReporteEstacion.php`). CSV con la serie
   histórica. `tipo`: 1 = 24 h, 2 = una semana, 3 = 90 días.

Dos trampas verificadas en producción:

* el **orden de las columnas del CSV cambia entre estaciones** (Veracruz trae
  temperatura y humedad primero; Sacrificios trae viento primero). Hay que
  mapear por nombre de encabezado, nunca por índice;
* `nombre_estacion` exige el nombre completo ("ISLA SACRIFICIOS"), no el
  código interno ("I_SACRIFICIOS").

La marca `fecha_local` de ambos formatos viene en hora local del puerto
(CST, UTC-6). Se convierte a UTC antes de guardar (RFC 3339 §4.1).
"""

from __future__ import annotations

import csv
import io
import json
from datetime import datetime

from .. import config
from .base import guarda, http_get

#: Endpoint -> [(clave JSON, variable interna, unidad)]
VARIABLES = {
    "getViento":      [("velocidad", "viento_kmh", "km/h"),
                       ("direccion", "dir_viento_deg", "deg")],
    "getVientoRacha": [("velocidad", "racha_kmh", "km/h"),
                       ("direccion", "dir_racha_deg", "deg")],
    "getTemperatura": [("temperatura", "temp_c", "C")],
    "getHumedad":     [("humedad", "humedad_pct", "%")],
    "getPresion":     [("presion", "presion_hpa", "hPa")],
    "getRadiacion":   [("radiacion", "radiacion_wm2", "W/m2")],
}

#: Fragmentos de encabezado -> (variable interna, unidad).
MAPA_REPORTE = [
    ("direcci", "viento", ("dir_viento_deg", "deg")),
    ("direcci", "faga",   ("dir_racha_deg", "deg")),
    ("rapidez", "viento", ("viento_kmh", "km/h")),
    ("rapidez", "faga",   ("racha_kmh", "km/h")),
    ("temperatura", "",   ("temp_c", "C")),
    ("humedad", "",       ("humedad_pct", "%")),
    ("presi", "",         ("presion_hpa", "hPa")),
    ("precipitaci", "",   ("precip_mm", "mm")),
    ("radiaci", "",       ("radiacion_wm2", "W/m2")),
]

#: Estación -> nombre exacto que espera `getReporteEstacion.php`.
REPORTES = {
    "ISLA SACRIFICIOS": "I_SACRIFICIOS",
    "LAGUNA VERDE":     "LAGUNA_VERDE",
    "ANTON LIZARDO":    "A_LIZARDO",
    "VERACRUZ":         "VERACRUZ_SMN",
}


def _clasifica(encabezado: str):
    """Encabezado del CSV -> (variable interna, unidad) o None."""
    h = encabezado.lower()
    for a, b, salida in MAPA_REPORTE:
        if a in h and (b == "" or b in h):
            return salida
    return None


def ingesta(db, bitacora=None) -> int:
    """Observación viva de las estaciones de Veracruz."""
    total = 0
    for endpoint, campos in VARIABLES.items():
        for per in ("T30", "T1"):
            fuente = f"sivea:{endpoint}:{per}"
            try:
                datos = json.loads(
                    http_get(f"{config.EP_SIVEA}/{endpoint}.php?per={per}",
                             referer=f"{config.EP_SIVEA}/../sivea.php"))
            except Exception as e:  # noqa: BLE001 — una fuente no tumba la pasada
                _log(db, fuente, False, 0, str(e))
                continue
            n = 0
            for fila in datos:
                estacion = config.SIVEA_A_ID.get(fila.get("estacion_m"))
                if not estacion:
                    continue
                try:
                    ts = datetime.strptime(fila["fecha_local"],
                                           "%Y-%m-%d %H:%M:%S").replace(tzinfo=config.CST)
                except (KeyError, ValueError):
                    continue
                for clave, variable, unidad in campos:
                    try:
                        valor = float(fila.get(clave))
                    except (TypeError, ValueError):
                        continue
                    n += guarda(db, estacion, variable, ts, valor, unidad, fuente)
            total += n
            _log(db, fuente, True, n)
    return total


def ingesta_reporte(db, bitacora=None) -> int:
    """Serie histórica por estación (CSV). Mapea columnas por encabezado."""
    total = 0
    for nombre, estacion in REPORTES.items():
        fuente = f"reporte:{estacion}"
        try:
            crudo = http_get(
                f"{config.EP_SIVEA}/getReporteEstacion.php"
                f"?tipo=1&nombre_estacion={nombre.replace(' ', '%20')}")
        except Exception as e:  # noqa: BLE001
            _log(db, fuente, False, 0, str(e))
            continue
        if crudo.lstrip().startswith("Error"):
            _log(db, fuente, False, 0, crudo[:120])
            continue
        filas = list(csv.reader(io.StringIO(crudo)))
        cabecera = next((i for i, r in enumerate(filas)
                         if r and r[0] == "Fecha Local"), None)
        if cabecera is None:
            _log(db, fuente, False, 0, "sin encabezado")
            continue
        columnas = [(j, _clasifica(c)) for j, c in enumerate(filas[cabecera])]
        columnas = [(j, v) for j, v in columnas if v]
        n = 0
        for fila in filas[cabecera + 1:]:
            if len(fila) < 2:
                continue
            try:
                ts = datetime.strptime(fila[0], "%Y-%m-%d %H:%M:%S").replace(
                    tzinfo=config.CST)
            except ValueError:
                continue
            for j, (variable, unidad) in columnas:
                if j >= len(fila):
                    continue
                try:
                    valor = float(fila[j])
                except (TypeError, ValueError):
                    continue
                n += guarda(db, estacion, variable, ts, valor, unidad, fuente)
        total += n
        _log(db, fuente, True, n)
    return total


def _log(db, fuente: str, ok: bool, filas: int, detalle: str = "") -> None:
    from ..almacen import registra
    registra(db, fuente, ok, filas, detalle)
