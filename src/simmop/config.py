# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""Configuración del SIMMOP Veracruz.

Todos los valores constantes del sistema viven aquí: rutas, catálogo de
estaciones, rangos de validación física, preferencias de fuente y umbrales.
Ningún otro módulo debe tener constantes de negocio embebidas.

Coordenadas en EPSG:4326 (WGS 84), grados decimales.
Tiempos en UTC; el huso local (America/Mexico_City, UTC-6, sin DST) se aplica
solo al renderizar, conforme a RFC 3339 §4.1.
"""

from __future__ import annotations

import os
from datetime import timedelta, timezone
from pathlib import Path

# ---------------------------------------------------------------- rutas
RAIZ = Path(__file__).resolve().parents[2]
DIR_DATOS = Path(os.environ.get("SIMMOP_DATA", RAIZ / "data"))
DIR_ASSETS = RAIZ / "assets"
DB = DIR_DATOS / "meteo.db"
ESQUEMA = RAIZ / "sql" / "schema.sql"

# ---------------------------------------------------------------- tiempo
UTC = timezone.utc
#: Hora local del puerto de Veracruz. UTC-6 fijo: México abolió el horario de
#: verano en 2022 (Ley de los Husos Horarios, DOF 28-10-2022), así que no hay
#: transición estacional que modelar.
CST = timezone(timedelta(hours=-6))
NOMBRE_TZ = "America/Mexico_City"

# ---------------------------------------------------------------- red
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
TIMEOUT_S = 45

# ---------------------------------------------------------------- ingesta
#: Cadencia del colector (s). Ver docs/06-operacion.md.
INTERVALO_S = int(os.environ.get("SIMMOP_INTERVALO_S", "300"))
#: Antigüedad máxima (s) para que una observación siga considerándose vigente.
MAX_EDAD_OBS_S = 180 * 60
#: Ventana de retención de observaciones crudas (s).
RETENCION_S = 30 * 24 * 3600
#: Ventana de retención del pronóstico ya pasado (s).
RETENCION_PRON_S = 24 * 3600

# ---------------------------------------------------------------- puerto
LAT_PUERTO, LON_PUERTO = 19.20, -96.05     # dársena / arrecife
LAT_MAR, LON_MAR = 19.20, -96.05           # punto marino (viento y oleaje)
#: Ventana del panel de previsión (h).
HORAS_PRONOSTICO = 72

# ---------------------------------------------------------------- estaciones
#: Catálogo. `id` es la clave interna; `codigo_sivea` el identificador de origen.
ESTACIONES = [
    # id,             nombre,                      red,     tipo,            lat,        lon,         alt
    ("I_SACRIFICIOS", "Isla Sacrificios",          "SEMAR", "OCEANOGRAFICA", 19.176389, -96.091667,   3),
    ("LAGUNA_VERDE",  "Laguna Verde",              "SEMAR", "OCEANOGRAFICA", 19.049194, -95.970833,   3),
    ("A_LIZARDO",     "Antón Lizardo",             "SEMAR", "OCEANOGRAFICA", 19.106274, -96.635111,   3),
    ("VERACRUZ_SMN",  "Veracruz (ESMA SMN)",       "SMN",   "METEOROLOGICA", 19.142836, -96.110933,  10),
    ("TUXPAN",        "Tuxpan",                    "SMN",   "METEOROLOGICA", 20.959833, -97.417347,  10),
    ("VERA_UNAM",     "Veracruz (mareógrafo UNAM)","UNAM",  "MAREOGRAFICA",  19.200000, -96.130000,   0),
    ("VERA_IOC",      "Veracruz (IOC/GLOSS)",      "IOC",   "MAREOGRAFICA",  19.192061, -96.123553,   0),
]

#: Estaciones de modelo (no miden, pronostican).
ESTACIONES_MODELO = [
    ("NAUTIDE_COSTA", "Pronóstico costero (Náutide)",              "MODELO", "FORECAST"),
    ("NAUTIDE_MAR",   "Pronóstico marino (Náutide)",               "MODELO", "FORECAST"),
    ("WINDY_PUERTO",  "Windy ECMWF HRES · punto puerto",           "MODELO", "FORECAST"),
    ("WINDY_MAR",     "Windy ECMWF HRES/WAM · punto marino",       "MODELO", "FORECAST"),
]

#: Código de origen SMN SIVEA -> id interno.
SIVEA_A_ID = {
    "I_SACRIFICIOS": "I_SACRIFICIOS",
    "LAGUNA_VERDE":  "LAGUNA_VERDE",
    "A_LIZARDO":     "A_LIZARDO",
    "VERACRUZ":      "VERACRUZ_SMN",
    "TUXPAN":        "TUXPAN",
    "ALVARADO":      "ALVARADO",
}

# ---------------------------------------------------------------- medias
#: Estaciones que entran a la media aritmética del panel de tiempo real.
#: Orden = prioridad para elegir la estación de referencia del reporte.
FUENTES_MEDIA = ["I_SACRIFICIOS", "VERACRUZ_SMN", "VERA_UNAM"]
NOMBRE_FUENTE = {
    "I_SACRIFICIOS": "Isla Sacrificios (SEMAR)",
    "VERACRUZ_SMN":  "Veracruz ESMA (SMN)",
    "VERA_UNAM":     "Mareógrafo UNAM",
}

#: Preferencia (modelo, estación) por variable. El primero gana; los demás
#: solo rellenan fuera de su alcance temporal.
PREF_OLA = [("windy_wave", "WINDY_MAR"), ("nautide_wwa", "NAUTIDE_MAR")]
PREF_VIENTO = [("windy", "WINDY_MAR"), ("nautide_wwa", "NAUTIDE_COSTA")]
PREF_PUERTO = [("windy", "WINDY_PUERTO"), ("nautide_wwa", "NAUTIDE_COSTA")]
PREF_CIELO = [("nautide_wwa", "NAUTIDE_COSTA")]

# ---------------------------------------------------------------- calidad
#: Rangos físicos plausibles por variable (mínimo, máximo).
#: Todo valor fuera de rango se descarta y queda registrado (ver calidad.py).
#: Los límites de viento y oleaje siguen el rango operativo de WMO-No. 8,
#: Vol. I, Cap. 5 (velocidad 0–75 m/s; ola significativa 0–50 m).
RANGOS: dict[str, tuple[float, float]] = {
    "viento_kmh":           (0, 250),
    "racha_kmh":            (0, 350),
    "viento_ms":            (0, 70),
    "racha_ms":             (0, 100),
    "dir_viento_deg":       (0, 360),
    "dir_racha_deg":        (0, 360),
    "temp_c":               (-10, 55),
    "humedad_pct":          (0, 100),
    "presion_hpa":          (900, 1100),
    "precip_mm":            (0, 500),
    "radiacion_wm2":        (0, 1400),
    "nivel_mar_m":          (-2, 6),
    "nivel_mar_flotador_m": (-2, 6),
    "ola_sig_m":            (0, 20),
    "swell_m":              (0, 20),
    "periodo_s":            (0, 30),
    "dir_ola_deg":          (0, 360),
    "nubosidad_pct":        (0, 100),
}

# ---------------------------------------------------------------- umbrales
#: Aviso por racha (km/h) para el watchdog de cron. NO es umbral de cierre:
#: el criterio de apertura/cierre de puerto es facultad de la Capitanía.
UMBRAL_AVISO_RACHA_KMH = 40.0

# ---------------------------------------------------------------- endpoints
EP_SIVEA = "https://smn.conagua.gob.mx/tools/GUI/sivea_v3/php"
EP_UNAM = "https://www.mareografico.unam.mx/estaciones/grdata"
EP_IOC = "https://www.ioc-sealevelmonitoring.org/service.php"
EP_MEDIPORT = "https://www.mediport.com.mx/tableroOperativo/Tableros/Inicio.aspx"
EP_WINDY_POINT = "https://node.windy.com/forecast/point"
EP_NAUTIDE = "https://io-s2.nautide.com/v003/wcache"

#: Credenciales opcionales (modo 600). Sin ella se usa la vía sin llave.
ARCHIVO_WINDY_KEY = Path("/opt/data/.windy_creds")
