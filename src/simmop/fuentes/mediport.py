# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""ASIPONA Veracruz — tablero MEDIPORT. Estado oficial de navegación.

Esta es la **fuente autoritativa** para la pregunta "¿está abierto el puerto?".
No se infiere del oleaje: se lee del tablero de la Autoridad Portuaria.

La página pinta todo por JavaScript y se alimenta de webmethods ASP.NET
(POST con `Content-Type: application/json` y cuerpo `{"pNidApi":1}`):

* `estadoPuerto`        — 4 filas: Menor/Mayor × Bahía Norte/Sur, con
                          `ESTADO` (Abierto/Cerrado), `FECHA` y `HORA` del
                          último cambio.
* `metereologico`       — sensores meteorológicos del tablero.
* `meteorologicoBahia`  — boyas de oleaje del IMT (Bahía Norte y Sur).

Estado verificado: los sensores del tablero llevan caídos desde 2025 y
entregan 0 en todas sus variables, mientras `estadoPuerto` sigue vivo. Un 0
ahí significa **sensor caído, no calma**.

Detalle del formato: `FECHA` viene como `dd/mm/aaaa 12:00:00 a. m.` (la hora
es un relleno inútil); la hora real del cambio está en `HORA`, sin huso, en
hora local del puerto (CST).
"""

from __future__ import annotations

import json
from datetime import datetime

from .. import config
from .base import http_get

REFERER = ("https://www.mediport.com.mx/tableroOperativo/"
           "TablerosPublicos/meteorologico.aspx")


def ingesta(db, bitacora=None) -> int:
    """Lee el estado oficial y lo persiste en `port_status`."""
    fuente = "mediport/estadoPuerto"
    try:
        crudo = http_get(f"{config.EP_MEDIPORT}/estadoPuerto",
                         data=b'{"pNidApi":1}', referer=REFERER,
                         headers={"Content-Type": "application/json; charset=utf-8"})
        datos = json.loads(crudo)["d"]["datos"]
    except Exception as e:  # noqa: BLE001
        _log(db, fuente, False, 0, str(e))
        return 0

    from ..almacen import ahora, iso
    n = 0
    for fila in datos:
        tipo = fila.get("TIPO") or ""
        navegacion = "MENOR" if "Menor" in tipo else ("MAYOR" if "Mayor" in tipo else "?")
        bahia = "NORTE" if "Norte" in tipo else ("SUR" if "Sur" in tipo else "?")
        try:
            fecha = (fila.get("FECHA") or "").split(" ")[0]     # descarta el relleno
            ts = datetime.strptime(f"{fecha} {fila.get('HORA', '00:00')}",
                                   "%d/%m/%Y %H:%M").replace(tzinfo=config.CST)
        except ValueError:
            ts = ahora()
        cur = db.execute(
            "INSERT OR IGNORE INTO port_status"
            "(ts_utc,bahia,navegacion,estado,ts_ingesta,fuente)"
            " VALUES(?,?,?,?,?,?)",
            (iso(ts), bahia, navegacion, fila.get("ESTADO"), iso(ahora()), "mediport"))
        n += cur.rowcount
    _log(db, fuente, True, n)
    return n


def _log(db, fuente: str, ok: bool, filas: int, detalle: str = "") -> None:
    from ..almacen import registra
    registra(db, fuente, ok, filas, detalle)
