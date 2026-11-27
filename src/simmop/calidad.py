# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""Control de calidad de la ingesta.

Falla real observada: el reporte CSV del SMN entregó una celda con
`Presión Atmosférica = 0` en una sola fila. Un 0 suelto entre valores buenos
no es un dato, es una celda vacía que el proveedor serializó como cero. Sin
filtro, ese 0 entra a la media aritmética y la arrastra.

Aquí se aplica un rango físico plausible por variable (config.RANGOS). Todo
valor fuera de rango se descarta y se deja constancia en `ingest_log`, con
estación, variable, valor y origen, para que el descarte sea auditable.

Los límites de viento y ola siguen el rango operativo de WMO-No. 8, Vol. I,
Cap. 5 (velocidad del viento 0–75 m/s ≈ 0–270 km/h; altura de ola
significativa 0–50 m).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import config


@dataclass
class Descarte:
    """Una lectura rechazada, con su motivo."""
    estacion: str
    variable: str
    valor: float
    fuente: str
    ts_utc: str
    motivo: str


@dataclass
class Bitacora:
    """Acumulador de descartes de una pasada de ingesta."""
    descartes: list[Descarte] = field(default_factory=list)

    def anota(self, estacion: str, variable: str, valor, fuente: str,
              ts_utc: str, motivo: str) -> None:
        self.descartes.append(
            Descarte(estacion, variable, float(valor), fuente, ts_utc, motivo))

    def limpia(self) -> None:
        self.descartes.clear()

    def resumen(self, limite: int = 8) -> str:
        return "; ".join(
            f"{d.estacion}/{d.variable}={d.valor:g} ({d.fuente})"
            for d in self.descartes[:limite])

    def __len__(self) -> int:
        return len(self.descartes)


def validar(variable: str, valor) -> bool:
    """True si el valor cae dentro del rango físico plausible de la variable.

    Una variable sin rango declarado no se filtra (se acepta).
    """
    rango = config.RANGOS.get(variable)
    if rango is None:
        return True
    try:
        v = float(valor)
    except (TypeError, ValueError):
        return False
    lo, hi = rango
    return lo <= v <= hi


def motivo(variable: str, valor) -> str:
    """Texto del motivo del rechazo, para la bitácora."""
    rango = config.RANGOS.get(variable)
    if rango is None:
        return "sin rango declarado"
    return f"fuera de rango fisico {rango[0]:g}-{rango[1]:g}"
