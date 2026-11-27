# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""UNAM — Servicio Mareográfico Nacional (IGEF).

Estación 1 = Veracruz. Publica series en CSV, una por variable, con marca de
tiempo en **UTC** (a diferencia del SMN, que usa hora local).

El mareógrafo de Veracruz además reporta meteorología, así que sirve como
segunda fuente meteorológica viva junto al puerto, independiente del tablero
de ASIPONA.

Archivos verificados en producción:

* `data-1_metros.csv`           nivel del mar (radar y flotador)
* `data-1_metrosxsegundo.csv`   viento y racha (m/s)
* `data-1_grados.csv`           dirección de viento (grados)
* `data-1_hectopascales.csv`    presión (hPa)
* `data-1_porcentaje.csv`       humedad relativa (%)
* `data-1_gradoscelsius.csv`    temperatura (°C)
* `data-1_volts.csv`            voltaje de batería

No existen (404): `_milimetros.csv`, `_decibeles.csv`, `_adimensional.csv`.
"""

from __future__ import annotations

import csv
import io
from datetime import datetime

from .. import config
from .base import guarda, http_get

#: archivo -> [(columna CSV, variable interna, unidad)]
ARCHIVOS = {
    "metros.csv": [("Nivel del mar (radar promedio)", "nivel_mar_m", "m"),
                   ("Nivel del mar (flotador)", "nivel_mar_flotador_m", "m")],
    "metrosxsegundo.csv": [("Rapidez de viento", "viento_ms", "m/s"),
                           ("Velocidad de rafaga", "racha_ms", "m/s")],
    "grados.csv": [("Direccion de viento media vectorial", "dir_viento_deg", "deg")],
    "hectopascales.csv": [("Presion atmosferica", "presion_hpa", "hPa")],
    "porcentaje.csv": [("Humedad relativa", "humedad_pct", "%")],
    "gradoscelsius.csv": [("Temperatura atmosferica", "temp_c", "C")],
}

ESTACION = "VERA_UNAM"
ESTACION_ID = 1


def ingesta(db, bitacora=None) -> int:
    """Baja cada CSV de la estación y persiste la serie."""
    total = 0
    for archivo, campos in ARCHIVOS.items():
        fuente = f"unam:{archivo}"
        url = f"{config.EP_UNAM}/data-{ESTACION_ID}_{archivo}"
        try:
            crudo = http_get(url)
        except Exception as e:  # noqa: BLE001
            _log(db, fuente, False, 0, str(e))
            continue
        filas = list(csv.reader(io.StringIO(crudo)))
        if not filas:
            _log(db, fuente, False, 0, "vacio")
            continue
        encabezado = filas[0]
        n = 0
        for fila in filas[1:]:
            if len(fila) < 2:
                continue
            try:
                ts = datetime.strptime(fila[0], "%Y-%m-%d %H:%M:%S").replace(
                    tzinfo=config.UTC)
            except ValueError:
                continue
            for columna, variable, unidad in campos:
                if columna not in encabezado:
                    continue
                celda = fila[encabezado.index(columna)]
                try:
                    valor = float(celda)
                except (TypeError, ValueError):
                    continue
                n += guarda(db, ESTACION, variable, ts, valor, unidad, fuente)
        total += n
        _log(db, fuente, True, n)
    return total


def _log(db, fuente: str, ok: bool, filas: int, detalle: str = "") -> None:
    from ..almacen import registra
    registra(db, fuente, ok, filas, detalle)
