# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""Consolidación de datos y redacción del reporte oficial.

Consolidación
-------------
La lectura en tiempo real es la **media aritmética** de las estaciones vivas
para viento, racha, temperatura, humedad y presión. La **dirección** se
promedia por componentes cartesianas (media vectorial), nunca como media
aritmética de grados: WMO-No. 8, Vol. I, Parte III, Cap. 2, §2.6.

Medición y modelo no se mezclan. Las tarjetas de tiempo real son medición; el
panel de previsión es modelo. Cada bloque declara su fuente.

Redacción
---------
El reporte reproduce el formato institucional de la Capitanía. Unidades:
oleaje en metros con pies entre paréntesis; viento en km/h con nudos, escrito
como palabra en el texto del reporte (el símbolo `kn` va en tablas y
tarjetas). El nudo es `kn` conforme a ISO 80000-3 y al folleto del SI del
BIPM (Tabla 8, nota f); `kt` es la variante de aviación de la OACI y no se
usa en contexto marítimo.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from . import almacen, config
from .almacen import ahora, iso
from .unidades import (interpola, kmh_a_nudos, media_vectorial, metros_a_pies,
                       rosa16)

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre")
DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")


# ------------------------------------------------------------------ series
def serie_media(db, variable: str):
    """Valores por estación y su media aritmética."""
    items = []
    for estacion in config.FUENTES_MEDIA:
        obs = almacen.ultima(db, estacion, variable)
        if obs:
            items.append({"fuente": estacion, "nombre": config.NOMBRE_FUENTE[estacion],
                          "valor": round(obs["valor"], 2),
                          "edad_min": obs["edad_min"], "ts": obs["ts"]})
    media = round(sum(i["valor"] for i in items) / len(items), 1) if items else None
    return items, media


def serie_media_viento(db):
    """Viento en km/h, convirtiendo el de la UNAM desde m/s."""
    items, _ = serie_media(db, "viento_kmh")
    for estacion, variable in (("VERA_UNAM", "viento_ms"),):
        obs = almacen.ultima(db, estacion, variable)
        if obs:
            items.append({"fuente": estacion,
                          "nombre": config.NOMBRE_FUENTE[estacion] + " (m/s→km/h)",
                          "valor": round(obs["valor"] * 3.6, 2),
                          "edad_min": obs["edad_min"], "ts": obs["ts"]})
    media = round(sum(i["valor"] for i in items) / len(items), 1) if items else None
    return items, media


def direccion(db):
    """Direcciones por estación y su media vectorial."""
    items, grados = [], []
    for estacion in config.FUENTES_MEDIA:
        obs = almacen.ultima(db, estacion, "dir_viento_deg")
        if obs:
            items.append({"fuente": estacion, "nombre": config.NOMBRE_FUENTE[estacion],
                          "valor": round(obs["valor"], 1), "edad_min": obs["edad_min"]})
            grados.append(obs["valor"])
    return items, media_vectorial(grados)


def estado_puerto(db) -> list[dict]:
    """Último estado oficial por bahía y tipo de navegación."""
    salida = []
    for bahia in ("NORTE", "SUR"):
        for navegacion in ("MENOR", "MAYOR"):
            fila = db.execute(
                "SELECT ts_utc, estado FROM port_status"
                " WHERE bahia=? AND navegacion=? ORDER BY ts_utc DESC LIMIT 1",
                (bahia, navegacion)).fetchone()
            salida.append({
                "bahia": bahia, "navegacion": navegacion,
                "estado": fila[1] if fila else "SIN DATO",
                "ts_utc": fila[0] if fila else None,
                "ts_cst": _a_cst(fila[0]) if fila and fila[0] else None,
                "hace": antiguedad(fila[0]) if fila and fila[0] else None,
            })
    return salida


def antiguedad(ts_utc: str | None) -> str | None:
    """Antigüedad legible de una marca UTC ('hace 3 h', 'hace 2 d')."""
    if not ts_utc:
        return None
    try:
        ts = datetime.strptime(ts_utc, "%Y-%m-%d %H:%M:%S").replace(tzinfo=config.UTC)
    except ValueError:
        return None
    s = (ahora() - ts).total_seconds()
    if s < 90:
        return "hace segundos"
    if s < 5400:
        return f"hace {int(s // 60)} min"
    if s < 172800:
        return f"hace {int(s // 3600)} h"
    return f"hace {int(s // 86400)} d"


def _a_cst(ts_utc: str) -> str:
    return (datetime.strptime(ts_utc, "%Y-%m-%d %H:%M:%S")
            .replace(tzinfo=config.UTC).astimezone(config.CST).strftime("%d/%m/%Y %H:%M"))


# ------------------------------------------------------------------ consolidado
def consolidado(db) -> dict:
    """Foto completa del sistema en el instante actual."""
    v_items, v_media = serie_media_viento(db)
    r_items, r_media = serie_media(db, "racha_kmh")
    t_items, t_media = serie_media(db, "temp_c")
    h_items, h_media = serie_media(db, "humedad_pct")
    p_items, p_media = serie_media(db, "presion_hpa")
    d_items, d_media = direccion(db)

    ola, modelo_ola = almacen.pronostico(db, "ola_sig_m", config.PREF_OLA)
    periodo, _ = almacen.pronostico(db, "periodo_s", config.PREF_OLA)
    viento_mar, modelo_viento = almacen.pronostico(db, "viento_kmh", config.PREF_VIENTO)
    cielo, _ = almacen.pronostico(db, "cielo", config.PREF_CIELO)

    return {
        "generado_utc": iso(ahora()),
        "generado_cst": ahora().astimezone(config.CST).strftime("%Y-%m-%d %H:%M:%S"),
        "viento": {"items": v_items, "media": v_media},
        "racha": {"items": r_items, "media": r_media},
        "dir": {"items": d_items, "media": d_media,
                "media16": rosa16(d_media) if d_media is not None else "?"},
        "temp": {"items": t_items, "media": t_media},
        "humedad": {"items": h_items, "media": h_media},
        "presion": {"items": p_items, "media": p_media},
        "modelo": {
            "ola_sig_m": ola[1] if ola else None,
            "ola_pies": metros_a_pies(ola[1]) if ola else None,
            "ola_periodo_s": periodo[1] if periodo else None,
            "ola_fuente": _etiqueta_modelo(modelo_ola, "ola"),
            "viento_mar_kmh": viento_mar[1] if viento_mar else None,
            "viento_mar_nudos": kmh_a_nudos(viento_mar[1]) if viento_mar else None,
            "viento_mar_fuente": _etiqueta_modelo(modelo_viento, "viento"),
        },
        "cielo_txt": cielo[3] if cielo else None,
        "puerto": estado_puerto(db),
        "n_fuentes_media": len(v_items),
        "edad_viento_min": min((i["edad_min"] for i in v_items), default=None),
    }


def _etiqueta_modelo(modelo: str | None, clase: str) -> str:
    if modelo == "windy_wave":
        return "Windy · ECMWF WAM"
    if modelo == "windy":
        return "Windy · ECMWF HRES"
    if modelo == "nautide_wwa":
        return "Náutide/WWO"
    return "s/d"


# ------------------------------------------------------------------ reporte
def reporte_texto(db, c: dict | None = None) -> str:
    """Reporte institucional en texto plano, listo para copiar."""
    c = c or consolidado(db)
    t = datetime.strptime(c["generado_cst"], "%Y-%m-%d %H:%M:%S")

    def val(clave, plantilla="{}"):
        m = c[clave]["media"]
        return plantilla.format(m) if m is not None else "s/d"

    puerto = c["puerto"]
    cerrado = all(p["estado"].lower().startswith("cerr") for p in puerto) and puerto
    estado_txt = ("CERRADO a la navegación mayor bahía norte y sur,\n"
                  "CERRADO a la navegación menor bahía norte y sur.") if cerrado else \
                 ("Estado: " + ", ".join(
                     f"{p['bahia']} {p['navegacion']}={p['estado']}" for p in puerto))

    v, r = c["viento"]["media"], c["racha"]["media"]
    v_txt = f"{v} km/h ({kmh_a_nudos(v)} nudos)" if v is not None else "s/d"
    r_txt = f"{r} km/h ({kmh_a_nudos(r)} nudos)" if r is not None else "s/d"
    ola_m = c["modelo"]["ola_sig_m"]
    ola_txt = (f"{ola_m} m ({metros_a_pies(ola_m)} pies)"
               if ola_m is not None else "s/d")

    return f"""Secretaría de Marina
Subsecretaría de Asuntos Marítimos y Portuarios
Unidad de la Autoridad Marítima Nacional
Dirección General de Capitanías de Puerto
Capitanía de Puerto Regional en Veracruz
Departamento de Meteorología

SIMMOP Veracruz — Sistema de Monitoreo Meteorológico y Operativo Portuario

REPORTE DE CONDICIONES METEOROLÓGICAS LOCALES Y ESTADO OPERACIONAL DE PUERTO

Fecha: {DIAS[t.weekday()]}, {t.day} de {MESES[t.month-1]} de {t.year}        Hora: {t.strftime('%H:%M')} hrs.

HORA   {t.strftime('%H:%M')}
ESTADO {estado_txt}
PRESIÓN ATMOSFÉRICA  {val('presion')} hpa
CIELO                {c['cielo_txt'] or 's/d'}
TEMPERATURA          {val('temp')} °C
VIENTO               Dir {c['dir']['media16']}  Int {v_txt}  Rachas {r_txt}
OLEAJE               {ola_txt}  ({c['modelo']['ola_fuente']}, sin medición en sitio)
HUMEDAD RELATIVA     {val('humedad')} %

MEDIA DE {c['n_fuentes_media']} FUENTES: Sacrificios + Veracruz ESMA + UNAM (aritmética;
dirección por media vectorial).

Reportó: Dpto. de Meteorología — Capitanía de Puerto Regional en Veracruz.
Av. Marina Mercante #210 2° Piso C.P. 91700 Veracruz, Ver.
Correo: veracruz.meteorologia@semar.gob.mx
"""


def pronostico_3dias(db):
    """Serie horaria de 72 h con los parámetros de la lectura.

    Windy manda; sus 3 h se interpolan a cada hora. Náutide solo rellena
    fuera del alcance temporal de Windy.
    """
    inicio = ahora().replace(minute=0, second=0, microsecond=0)
    fin = inicio + timedelta(hours=config.HORAS_PRONOSTICO)

    def serie(variable, preferencias):
        prim, prim_modelo, respaldo, textos = {}, None, {}, {}
        for modelo, estacion in preferencias:
            filas = db.execute(
                "SELECT ts_valido, valor, texto FROM forecast"
                " WHERE modelo=? AND station_id=? AND variable=?"
                " AND ts_valido>=? AND ts_valido<? ORDER BY ts_valido",
                (modelo, estacion, variable,
                 iso(inicio - timedelta(hours=6)),
                 iso(fin))).fetchall()
            if not filas:
                continue
            if not prim:
                prim = {f[0]: f[1] for f in filas}
                prim_modelo = modelo
                textos = {f[0]: f[2] for f in filas}
            elif not respaldo:
                respaldo = {f[0]: f[1] for f in filas}
        return prim, prim_modelo, respaldo, textos

    def valor(prim, respaldo, clave):
        if prim:
            claves = sorted(prim)
            if claves[0] <= clave <= claves[-1]:
                return interpola(prim, clave)
        return respaldo.get(clave)

    v_p, m_v, v_r, _ = serie("viento_kmh", config.PREF_VIENTO)
    r_p, _, r_r, _ = serie("racha_kmh", config.PREF_VIENTO)
    d_p, _, d_r, _ = serie("dir_viento_deg", config.PREF_VIENTO)
    t_p, _, t_r, _ = serie("temp_c", config.PREF_PUERTO)
    p_p, _, p_r, _ = serie("presion_hpa", config.PREF_PUERTO)
    h_p, _, h_r, _ = serie("humedad_pct", config.PREF_PUERTO)
    o_p, m_o, o_r, _ = serie("ola_sig_m", config.PREF_OLA)
    _, _, _, c_txt = serie("cielo", config.PREF_CIELO)

    claves = set()
    for serie_ in (v_p, v_r, t_p, t_r, p_p, p_r, h_p, h_r, o_p, o_r):
        claves |= set(serie_)
    claves = sorted(c for c in claves if c >= iso(inicio))[:config.HORAS_PRONOSTICO]

    fuente = ("Windy (ECMWF HRES) · meteorología" if m_v == "windy"
              else ("Náutide/WWO · meteorología (respaldo)" if m_v else "sin datos"))
    fuente += " — oleaje: " + ("Windy (ECMWF WAM)" if m_o == "windy_wave"
                               else ("Náutide/WWO" if m_o else "s/d"))
    if m_v == "windy":
        fuente += (" · viento del punto marino, temp/presión/humedad del punto"
                   " puerto, series interpoladas a 1 h")

    filas, dia_actual = [], None
    for clave in claves:
        t = datetime.strptime(clave, "%Y-%m-%d %H:%M:%S").replace(
            tzinfo=config.UTC).astimezone(config.CST)
        marca_dia = t.strftime("%Y-%m-%d")
        if marca_dia != dia_actual:
            dia_actual = marca_dia
            filas.append(("dia", f"{DIAS[t.weekday()].capitalize()} {t.day} de "
                                 f"{MESES[t.month-1]}"))
        filas.append(("hora", t,
                      valor(v_p, v_r, clave), valor(r_p, r_r, clave),
                      valor(d_p, d_r, clave), valor(t_p, t_r, clave),
                      valor(p_p, p_r, clave), valor(h_p, h_r, clave),
                      valor(o_p, o_r, clave), c_txt.get(clave)))
    return filas, fuente
