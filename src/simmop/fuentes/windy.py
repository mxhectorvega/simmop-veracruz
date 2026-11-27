# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""Windy — pronóstico numérico, por la API interna de la web (sin llave).

La API oficial (`api.windy.com/api/point-forecast/v2`) exige llave. La web de
Windy usa una API interna pública que no la pide; se descubren sus rutas por
el *minifest* de cada modelo:

    GET node.windy.com/metadata/v1.0/forecast/{modelo}/minifest.json
      -> urls.pointForecast = https://node.windy.com/forecast/point/{modelo}/v2.9

Modelos que se usan aquí:

* `ecmwf-hres` — meteorología. `hasWaves: false`.
* `ecmwf-wam`  — oleaje (WAM del ECMWF). `hasWaves: true`.

**Elección de punto (medida, no supuesta).** En el punto de la ciudad
(19.18/-96.11, elevación de modelo 11 m) ECMWF entrega 1–7 km/h, mientras el
punto sobre el agua (19.20/-96.05, elevación 1 m) entrega 22–35 km/h — que es
lo que la web de Windy muestra. El punto de tierra subestima el viento. Por
eso:

* viento, rachas y dirección -> punto marino;
* temperatura, humedad y presión -> punto puerto (sobre el agua el modelo
  entrega temperatura de mar, ~2 °C más alta que la del puerto);
* oleaje -> punto marino.

Unidades del origen: temperatura en K, viento y racha en m/s, presión en Pa.
Paso temporal de 3 h en todos los modelos.

Si existe `/opt/data/.windy_creds` (modo 600) con `WINDY_KEY=...`, se usa
además la API oficial, que sí trae oleaje por `gfsWave`/`iconWave`.
"""

from __future__ import annotations

import json
from datetime import datetime

from .. import config
from ..unidades import kelvin_a_celsius, ms_a_kmh, pa_a_hpa
from .base import http_get

#: (etiqueta de modelo, station_id, modelo Windy, lat, lon, clase)
PUNTOS = [
    ("windy",      "WINDY_PUERTO", "ecmwf-hres", 19.18, -96.11, "puerto"),
    ("windy",      "WINDY_MAR",    "ecmwf-hres", 19.20, -96.05, "mar"),
    ("windy_wave", "WINDY_MAR",    "ecmwf-wam",  19.20, -96.05, "ola"),
]


def ingesta(db, bitacora=None) -> int:
    """Baja los tres puntos y persiste el pronóstico horario."""
    total = 0
    for etiqueta, estacion, modelo, lat, lon, clase in PUNTOS:
        fuente = f"windy:{modelo}:{lat},{lon}"
        url = f"{config.EP_WINDY_POINT}/{modelo}/v2.9/{lat}/{lon}"
        try:
            datos = json.loads(http_get(url, referer="https://www.windy.com/"))
        except Exception as e:  # noqa: BLE001
            _log(db, fuente, False, 0, str(e))
            continue
        serie = datos.get("data") or {}
        marcas = serie.get("ts") or []
        if not marcas:
            _log(db, fuente, False, 0, "sin ts")
            continue
        n = 0
        for i, ms in enumerate(marcas):
            try:
                ts = datetime.fromtimestamp(ms / 1000.0, tz=config.UTC)
            except (OverflowError, OSError, ValueError):
                continue
            for variable, valor, unidad in _variables(serie, i, clase):
                if valor is None:
                    continue
                cur = db.execute(
                    "INSERT OR IGNORE INTO forecast"
                    "(modelo,station_id,ts_valido,variable,valor,unidad,ts_ingesta)"
                    " VALUES(?,?,?,?,?,?,?)",
                    (etiqueta, estacion, _iso(ts), variable, float(valor), unidad,
                     _iso(datetime.now(config.UTC))))
                n += cur.rowcount
        total += n
        _log(db, fuente, True, n)
    return total


def _variables(serie: dict, i: int, clase: str):
    """Extrae las variables de la fila `i` según la clase de punto."""

    def g(clave, factor=1.0):
        lista = serie.get(clave)
        if not isinstance(lista, list) or i >= len(lista) or lista[i] is None:
            return None
        return float(lista[i]) * factor

    if clase == "puerto":
        temperatura = g("temp")
        return [
            ("temp_c", kelvin_a_celsius(temperatura) if temperatura is not None else None, "C"),
            ("humedad_pct", g("rh"), "%"),
            ("presion_hpa", g("pressure", 0.01), "hPa"),
        ]
    if clase == "mar":
        viento, racha = g("wind"), g("gust")
        return [
            ("viento_kmh", ms_a_kmh(viento) if viento is not None else None, "km/h"),
            ("racha_kmh", ms_a_kmh(racha) if racha is not None else None, "km/h"),
            ("dir_viento_deg", g("windDir"), "deg"),
        ]
    return [
        ("ola_sig_m", g("waves"), "m"),
        ("periodo_s", g("wavesPeriod"), "s"),
        ("dir_ola_deg", g("wavesDir"), "deg"),
        ("swell_m", g("swell"), "m"),
    ]


def _iso(dt: datetime) -> str:
    from ..almacen import iso
    return iso(dt)


def _log(db, fuente: str, ok: bool, filas: int, detalle: str = "") -> None:
    from ..almacen import registra
    registra(db, fuente, ok, filas, detalle)


def llave() -> str | None:
    """Lee la llave opcional de la API oficial, si existe."""
    try:
        for linea in config.ARCHIVO_WINDY_KEY.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if not linea or linea.startswith("#"):
                continue
            if "=" in linea:
                clave, valor = linea.split("=", 1)
                if "WINDY" in clave.upper():
                    return valor.strip().strip('"').strip("'")
                continue
            return linea
    except FileNotFoundError:
        return None
    return None
