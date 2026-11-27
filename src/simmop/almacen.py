# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""Almacén de datos: SQLite con WAL.

Una sola base local, sin servidor. Cada observación guarda de dónde vino
(`fuente`, el endpoint exacto), cuándo se midió (`ts_obs_utc`) y cuándo se
capturó (`ts_ingesta`), de modo que la latencia es siempre auditable.

Marcas de tiempo en RFC 3339 §5.6 sin fracción y en UTC, formato
`YYYY-MM-DD HH:MM:SS`. La clave única (estación, variable, instante, fuente)
hace la ingesta idempotente: repetir una pasada no duplica.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from . import config
from .calidad import validar


def ahora() -> datetime:
    """Instante actual en UTC."""
    return datetime.now(config.UTC)


def iso(dt: datetime) -> str:
    """Formatea a UTC ISO 8601 / RFC 3339 §5.6 (segundos, sin offset)."""
    return dt.astimezone(config.UTC).strftime("%Y-%m-%d %H:%M:%S")


def conecta(ruta: Path | None = None) -> sqlite3.Connection:
    """Abre la base (la crea si no existe) y garantiza el esquema."""
    ruta = Path(ruta or config.DB)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(ruta)
    db.executescript(config.ESQUEMA.read_text(encoding="utf-8"))
    _catalogo(db)
    return db


def _catalogo(db: sqlite3.Connection) -> None:
    """Siembra el catálogo de estaciones (idempotente)."""
    for fila in config.ESTACIONES:
        db.execute(
            "INSERT OR IGNORE INTO stations(id,nombre,red,tipo,lat,lon,altitud_m)"
            " VALUES(?,?,?,?,?,?,?)", fila)
    for sid, nombre, red, tipo in config.ESTACIONES_MODELO:
        db.execute(
            "INSERT OR IGNORE INTO stations(id,nombre,red,tipo,lat,lon,altitud_m)"
            " VALUES(?,?,?,?,NULL,NULL,NULL)", (sid, nombre, red, tipo))
    db.commit()


def registra(db: sqlite3.Connection, fuente: str, ok: bool, filas: int,
             detalle: str = "") -> None:
    """Anota el resultado de una fuente en la bitácora de ingesta."""
    db.execute(
        "INSERT INTO ingest_log(ts_utc,fuente,ok,filas,detalle) VALUES(?,?,?,?,?)",
        (iso(ahora()), fuente, 1 if ok else 0, filas, detalle[:400]))


def guarda_obs(db: sqlite3.Connection, estacion: str, variable: str,
               ts_obs: datetime, valor, unidad: str, fuente: str) -> int:
    """Inserta una observación si pasa retención y validación física.

    Devuelve 1 si se insertó, 0 si se ignoró (duplicado, vieja o inválida).
    """
    if valor is None:
        return 0
    edad = (ahora() - ts_obs).total_seconds()
    if edad > config.RETENCION_S:
        return 0
    if not validar(variable, valor):
        return 0
    cur = db.execute(
        "INSERT OR IGNORE INTO obs"
        "(station_id,variable,ts_obs_utc,valor,unidad,fuente,ts_ingesta,latencia_s)"
        " VALUES(?,?,?,?,?,?,?,?)",
        (estacion, variable, iso(ts_obs), float(valor), unidad, fuente,
         iso(ahora()), int(edad)))
    return cur.rowcount


def purga(db: sqlite3.Connection) -> None:
    """Acota la base: borra observaciones y bitácora viejas."""
    db.execute("DELETE FROM obs WHERE ts_obs_utc < datetime('now', ?)",
               (f"-{config.RETENCION_S // 86400} days",))
    db.execute("DELETE FROM forecast WHERE ts_valido < datetime('now', ?)",
               (f"-{config.RETENCION_PRON_S // 3600} hours",))
    db.execute("DELETE FROM ingest_log WHERE ts_utc < datetime('now','-30 days')")
    db.commit()


# ------------------------------------------------------------------ consultas
def ultima(db: sqlite3.Connection, estacion: str, variable: str,
           max_edad_s: int | None = None):
    """Última observación de (estación, variable) dentro de la ventana dada."""
    max_edad_s = max_edad_s if max_edad_s is not None else config.MAX_EDAD_OBS_S
    fila = db.execute(
        "SELECT ts_obs_utc, valor, unidad, fuente FROM obs"
        " WHERE station_id=? AND variable=? ORDER BY ts_obs_utc DESC LIMIT 1",
        (estacion, variable)).fetchone()
    if not fila or fila[1] is None:
        return None
    ts = datetime.strptime(fila[0], "%Y-%m-%d %H:%M:%S").replace(tzinfo=config.UTC)
    edad = (ahora() - ts).total_seconds()
    if edad > max_edad_s:
        return None
    return {"valor": float(fila[1]), "unidad": fila[2], "fuente": fila[3],
            "ts": fila[0], "edad_min": round(edad / 60, 1)}


def pronostico(db: sqlite3.Connection, variable: str, preferencias=None):
    """Valor pronosticado para la hora en curso, según preferencia de fuente."""
    for modelo, estacion in (preferencias or config.PREF_OLA):
        fila = db.execute(
            "SELECT ts_valido, valor, unidad, texto FROM forecast"
            " WHERE modelo=? AND station_id=? AND variable=? AND ts_valido<=?"
            " ORDER BY ts_valido DESC LIMIT 1",
            (modelo, estacion, variable, iso(ahora()))).fetchone()
        if fila:
            return fila, modelo
    return None, None
