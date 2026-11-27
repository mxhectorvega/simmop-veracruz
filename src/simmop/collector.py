# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""Orquestador de la ingesta.

Una pasada = recorrer todas las fuentes, persistir lo nuevo y dejar bitácora.
El diseño es tolerante a fallos a propósito: la caída de un proveedor no
detiene a los demás. Si una fuente lanza, se revierte solo su transacción y
se anota el error.

La pasada es idempotente: la clave única de `obs` y `forecast` hace que
repetirla no duplique nada, así que puede correr cada 5 minutos sin riesgo.
"""

from __future__ import annotations

from . import almacen
from .fuentes import FUENTES
from .fuentes.base import BITACORA


def pasada(db=None, verbose: bool = False) -> dict:
    """Ejecuta todas las fuentes y devuelve el conteo por fuente.

    Devuelve un dict {nombre_fuente: filas_nuevas | "ERR ..."}. Incluye la
    clave `descartados` si el control de calidad rechazó alguna lectura.
    """
    propio = db is None
    db = db or almacen.conecta()
    BITACORA.limpia()
    resultado: dict[str, object] = {}

    for nombre, funcion in FUENTES:
        try:
            filas = funcion(db, BITACORA)
            db.commit()
            resultado[nombre] = filas
        except Exception as e:  # noqa: BLE001 — aislamiento por fuente
            db.rollback()
            almacen.registra(db, nombre, False, 0, f"FATAL {e}")
            db.commit()
            resultado[nombre] = f"ERR {e}"
        if verbose:
            print(f"  {nombre:16} {resultado[nombre]}")

    if len(BITACORA):
        almacen.registra(db, "calidad/rango", False, len(BITACORA),
                         BITACORA.resumen())
        db.commit()
        resultado["descartados"] = len(BITACORA)

    almacen.purga(db)
    if propio:
        db.close()
    return resultado
