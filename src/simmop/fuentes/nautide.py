# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""Náutide / World Weather Online — pronóstico horario de respaldo.

El portal tablademareas.com pinta sus valores por JavaScript; el HTML no los
trae. La serie real está en la API `wcache` de Náutide, que se localiza
extrayendo los `JS_*` de la página de la estación (código `mx63` para
Veracruz) y devuelve JSON completo por hora y por día.

Dos puntos en la respuesta, que no son intercambiables:

* `data`  — zona costera / ciudad (19.18851, -96.11494): viento, rachas,
            temperatura, presión, humedad, nubosidad y descripción del cielo.
* `data2` — punto marino (19.46, -96.31): altura significativa, mar de fondo,
            periodo y temperatura del agua.

Se usa como respaldo de Windy y como única fuente de la descripción del cielo
en texto (`lang_es`), que Windy no publica.
"""

from __future__ import annotations

import json
from datetime import datetime

from .. import config
from .base import http_get

#: Parámetros de la estación de Veracruz (de la página de tablademareas.com).
CODIGO_ESTACION = "mx63"
LAT, LON = 19.18851, -96.11494
TOKEN = "Mjg4OQ=="
URL_ORIGEN = "%2Fmx%2Fveracruz%2Fveracruz"

#: bloque de la respuesta -> (station_id, [(clave JSON, variable, unidad)])
BLOQUES = [
    ("data", "NAUTIDE_COSTA", [
        ("windspeedKmph", "viento_kmh", "km/h"),
        ("WindGustKmph", "racha_kmh", "km/h"),
        ("winddirDegree", "dir_viento_deg", "deg"),
        ("cloudcover", "nubosidad_pct", "%"),
        ("tempC", "temp_c", "C"),
        ("pressure", "presion_hpa", "hPa"),
        ("humidity", "humedad_pct", "%"),
        ("precipMM", "precip_mm", "mm"),
    ]),
    ("data2", "NAUTIDE_MAR", [
        ("windspeedKmph", "viento_kmh", "km/h"),
        ("WindGustKmph", "racha_kmh", "km/h"),
        ("winddirDegree", "dir_viento_deg", "deg"),
        ("sigHeight_m", "ola_sig_m", "m"),
        ("swellHeight_m", "swell_m", "m"),
        ("swellPeriod_secs", "periodo_s", "s"),
    ]),
]


def ingesta(db, bitacora=None) -> int:
    """Baja el pronóstico de 14 días y persiste la parte horaria."""
    fuente = "nautide:wcache"
    marca = datetime.now(config.CST).strftime("%Y-%m-%d+%H:%M").replace(":", "%3A")
    url = (f"{config.EP_NAUTIDE}?c={CODIGO_ESTACION}&l={LAT}&g={LON}"
           f"&u={URL_ORIGEN}&x={TOKEN}&d=tablademareas.com&f={marca}")
    try:
        datos = json.loads(http_get(url))
    except Exception as e:  # noqa: BLE001
        _log(db, fuente, False, 0, str(e))
        return 0

    from ..almacen import ahora, iso
    n = 0
    for bloque, estacion, campos in BLOQUES:
        for dia in datos.get(bloque, {}).get("weather", []):
            for hora in dia.get("hourly", []):
                try:
                    ts = datetime.strptime(
                        f"{dia['date']} {str(hora.get('time', '0')).zfill(4)}",
                        "%Y-%m-%d %H%M").replace(tzinfo=config.CST)
                except (KeyError, ValueError):
                    continue
                for clave, variable, unidad in campos:
                    try:
                        valor = float(hora.get(clave))
                    except (TypeError, ValueError):
                        continue
                    cur = db.execute(
                        "INSERT OR IGNORE INTO forecast"
                        "(modelo,station_id,ts_valido,variable,valor,unidad,ts_ingesta)"
                        " VALUES(?,?,?,?,?,?,?)",
                        ("nautide_wwa", estacion, iso(ts), variable, valor,
                         unidad, iso(ahora())))
                    n += cur.rowcount
                cielo = _cielo(hora)
                if cielo:
                    cur = db.execute(
                        "INSERT OR IGNORE INTO forecast"
                        "(modelo,station_id,ts_valido,variable,valor,texto,unidad,ts_ingesta)"
                        " VALUES(?,?,?,?,?,?,?,?)",
                        ("nautide_wwa", estacion, iso(ts), "cielo", None, cielo,
                         "", iso(ahora())))
                    n += cur.rowcount
    _log(db, fuente, True, n)
    return n


def _cielo(hora: dict) -> str | None:
    """Descripción del cielo en español, si el proveedor la trae."""
    try:
        return hora["lang_es"][0]["value"]
    except (KeyError, IndexError, TypeError):
        return None


def _log(db, fuente: str, ok: bool, filas: int, detalle: str = "") -> None:
    from ..almacen import registra
    registra(db, fuente, ok, filas, detalle)
