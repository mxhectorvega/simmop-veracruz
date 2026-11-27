# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""Fuentes de datos del SIMMOP Veracruz.

Cada módulo de este paquete implementa una fuente externa y expone una
función `ingesta(db, bitacora) -> int` que devuelve cuántas observaciones
nuevas se persistieron.

Contrato de una fuente:

* no lanza excepciones hacia arriba: captura, registra en `ingest_log` y
  devuelve 0 si falla, para que la caída de un proveedor no tumbe la pasada;
* convierte todo a UTC antes de guardar;
* guarda en `fuente` el endpoint exacto, no el nombre del proveedor.
"""

from . import (ioc_sealevel, mediport, nautide, smn_sivea, unam_mareografo,
               windy)

#: Fuentes en orden de ejecución.
FUENTES = (
    ("sivea", smn_sivea.ingesta),
    ("reporte_sivea", smn_sivea.ingesta_reporte),
    ("unam", unam_mareografo.ingesta),
    ("ioc", ioc_sealevel.ingesta),
    ("mediport", mediport.ingesta),
    ("nautide", nautide.ingesta),
    ("windy", windy.ingesta),
)

__all__ = ["FUENTES", "smn_sivea", "unam_mareografo", "ioc_sealevel",
           "mediport", "windy", "nautide"]
