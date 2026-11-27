# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""Unidades y conversiones del SIMMOP Veracruz.

Unidades del sistema y su respaldo normativo:

* velocidad del viento — km/h y nudo. Símbolo del nudo: **kn**
  (ISO 80000-3; folleto del SI del BIPM, Tabla 8, nota f; IHO).
  1 kn = 1.852 km/h exactos.
* altura de ola — metro y pie. 1 ft = 0.3048 m exactos (ISO 80000-3).
* temperatura — grado Celsius. T(K) = T(°C) + 273.15 (BIPM, definición del kelvin).
* presión — hectopascal (1 hPa = 100 Pa = 1 mbar).
* dirección — grado sexagesimal, 0–360, dirección **de donde sopla** el viento
  relativa al norte verdadero (WMO-No. 8, Vol. I, Cap. 5).

La media de dirección se calcula sobre componentes cartesianas, nunca como
media aritmética de grados: WMO-No. 8, Vol. I, Parte III, Cap. 2, §2.6
("Averages computed over Cartesian components").
"""

from __future__ import annotations

import math

#: Puntos de la rosa de los vientos (16 sectores, 22.5° cada uno).
ROSA16 = ("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
          "S", "SSO", "SO", "OSO", "O", "ONO", "NO", "NNO")

KMH_POR_NUDO = 1.852          # exacto, por definición del nudo
PIES_POR_METRO = 1 / 0.3048   # exacto, por definición del pie internacional


def kmh_a_nudos(kmh: float) -> float:
    """km/h -> nudos (símbolo kn)."""
    return round(float(kmh) / KMH_POR_NUDO, 1)


def metros_a_pies(m: float) -> float:
    """metros -> pies."""
    return round(float(m) * PIES_POR_METRO, 1)


def kelvin_a_celsius(k: float) -> float:
    """kelvin -> grado Celsius."""
    return float(k) - 273.15


def ms_a_kmh(ms: float) -> float:
    """m/s -> km/h."""
    return float(ms) * 3.6


def pa_a_hpa(pa: float) -> float:
    """pascal -> hectopascal (hPa = mbar)."""
    return float(pa) / 100.0


def rosa16(grados) -> str:
    """Dirección en grados -> sector de 16 puntos (WMO-No. 8, resolución 1°)."""
    try:
        return ROSA16[int((float(grados) % 360) / 22.5 + 0.5) % 16]
    except (TypeError, ValueError):
        return "?"


def media_vectorial(grados) -> float | None:
    """Media circular de direcciones, por componentes cartesianas.

    Promediar grados aritméticamente es incorrecto: 350° y 10° no promedian
    180°, promedian 0°. WMO-No. 8, Vol. I, Parte III, Cap. 2, §2.6 exige
    promediar las componentes.

    Acepta cualquier iterable de números o None; ignora los None.
    Devuelve None si no queda ningún valor.
    """
    xs = ys = 0.0
    n = 0
    for g in grados:
        if g is None:
            continue
        r = math.radians(float(g))
        xs += math.cos(r)
        ys += math.sin(r)
        n += 1
    if not n:
        return None
    grados = round(math.degrees(math.atan2(ys, xs)) % 360, 1)
    # El redondeo puede dejar 360.0 por error de punto flotante (p. ej. 350° y
    # 10° dan 359.9999999999999). Se normaliza a 0.
    return 0.0 if grados >= 360.0 else grados


def interpola(serie: dict[str, float], clave: str) -> float | None:
    """Interpolación lineal de una serie {iso_ts: valor} en `clave`.

    Los modelos numéricos entregan cada 3 h; el tablero muestra cada hora.
    Interpolar la serie del propio modelo es preferible a rellenar horas
    sueltas con otra fuente, que produce discontinuidades.
    """
    if not serie:
        return None
    claves = sorted(serie)
    if clave <= claves[0]:
        return serie[claves[0]]
    if clave >= claves[-1]:
        return serie[claves[-1]]
    lo = max(k for k in claves if k <= clave)
    hi = min(k for k in claves if k >= clave)
    if lo == hi:
        return serie[lo]
    v0, v1 = serie[lo], serie[hi]
    if v0 is None or v1 is None:
        return v0 if v0 is not None else v1
    from datetime import datetime
    fmt = "%Y-%m-%d %H:%M:%S"
    t0, t1, tt = (datetime.strptime(x, fmt).timestamp() for x in (lo, hi, clave))
    return v0 + (v1 - v0) * ((tt - t0) / (t1 - t0))
