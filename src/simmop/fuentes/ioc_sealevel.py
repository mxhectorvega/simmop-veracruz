# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""IOC/UNESCO — Sea Level Station Monitoring Facility (GLOSS).

Réplica en vivo del mareógrafo de Veracruz, con dos sensores:

* `vera`  — radar. Más lento (2–3 h de retraso).
* `vera2` — flotador. Más fresco (~15 min).

Marca de tiempo en UTC. El nivel se entrega en metros sobre el datum propio
de la estación, que no es comparable con el del mareógrafo de la UNAM: son
referencias verticales distintas y no se mezclan en una misma serie.
"""

from __future__ import annotations

import json
from datetime import datetime

from .. import config
from .base import guarda, http_get

ESTACION = "VERA_IOC"

#: código IOC -> variable interna
SENSORES = {
    "vera":  "nivel_mar_m",
    "vera2": "nivel_mar_flotador_m",
}


def ingesta(db, bitacora=None) -> int:
    """Baja la serie reciente de cada sensor del mareógrafo."""
    total = 0
    for codigo, variable in SENSORES.items():
        fuente = f"ioc:{codigo}"
        url = (f"{config.EP_IOC}?query=data&code={codigo}"
               f"&format=json&period=1")
        try:
            datos = json.loads(http_get(url))
        except Exception as e:  # noqa: BLE001
            _log(db, fuente, False, 0, str(e))
            continue
        n = 0
        for fila in datos:
            try:
                ts = datetime.strptime(fila["stime"], "%Y-%m-%d %H:%M:%S").replace(
                    tzinfo=config.UTC)
                valor = float(fila["slevel"])
            except (KeyError, TypeError, ValueError):
                continue
            n += guarda(db, ESTACION, variable, ts, valor, "m", fuente)
        total += n
        _log(db, fuente, True, n)
    return total


def _log(db, fuente: str, ok: bool, filas: int, detalle: str = "") -> None:
    from ..almacen import registra
    registra(db, fuente, ok, filas, detalle)
