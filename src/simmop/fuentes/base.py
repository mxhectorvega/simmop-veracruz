# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""Utilidades comunes a las fuentes: cliente HTTP y registro de descartes."""

from __future__ import annotations

import urllib.error
import urllib.request

from .. import config
from ..calidad import Bitacora, motivo

#: Bitácora de descartes de la pasada en curso. El colector la limpia al
#: iniciar y la vuelca a `ingest_log` al terminar.
BITACORA = Bitacora()


def http_get(url: str, *, referer: str | None = None, data: bytes | None = None,
             headers: dict | None = None, timeout: int | None = None) -> str:
    """GET/POST simple con User-Agent de navegador.

    Varios portales públicos rechazan clientes sin `User-Agent` o sin
    `Referer`; se envían siempre. La respuesta se decodifica tolerante a
    errores porque algunos proveedores mezclan latin-1 y UTF-8.
    """
    cabeceras = {"User-Agent": config.UA, "Accept": "*/*"}
    if referer:
        cabeceras["Referer"] = referer
    if headers:
        cabeceras.update(headers)
    req = urllib.request.Request(url, headers=cabeceras, data=data)
    with urllib.request.urlopen(req, timeout=timeout or config.TIMEOUT_S) as r:
        return r.read().decode("utf-8", "replace")


def guarda(db, estacion: str, variable: str, ts, valor, unidad: str,
           fuente: str) -> int:
    """Persiste una observación registrando el descarte si no pasa validación."""
    from ..almacen import guarda_obs, iso
    if valor is None:
        return 0
    if not _en_rango(variable, valor):
        BITACORA.anota(estacion, variable, valor, fuente, iso(ts),
                       motivo(variable, valor))
        return 0
    return guarda_obs(db, estacion, variable, ts, valor, unidad, fuente)


def _en_rango(variable: str, valor) -> bool:
    from ..calidad import validar
    return validar(variable, valor)
