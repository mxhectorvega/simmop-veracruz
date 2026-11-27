#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""Watchdog de ingesta para cron o systemd timer.

Corre una pasada y **solo emite salida si algo requiere atención**: una fuente
caída, un descarte por rango físico o una racha por encima del umbral de aviso.
Salida vacía significa que todo está bien y no se envía nada.

Diseñado para usarse como paso previo a una notificación:

    */5 * * * * SIMMOP_DATA=/var/lib/simmop \\
        PYTHONPATH=/opt/simmop/src \\
        python3 /opt/simmop/scripts/watchdog.py

Umbral: `config.UMBRAL_AVISO_RACHA_KMH`. **No es un umbral de cierre de
puerto** — eso es facultad de la Capitanía. Es solo un aviso de que el viento
subió.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from simmop import almacen, config, collector  # noqa: E402


def main() -> int:
    avisos: list[str] = []

    try:
        resultado = collector.pasada(verbose=False)
    except Exception as e:  # noqa: BLE001
        print(f"SIMMOP — la pasada de ingesta falló: {e}")
        return 1

    db = almacen.conecta()

    # 1. Fuentes caídas en los últimos 15 minutos (excluye descartes de calidad)
    for fuente, detalle in db.execute(
        "SELECT fuente, detalle FROM ingest_log"
        " WHERE ok = 0 AND fuente <> 'calidad/rango'"
        " AND ts_utc > datetime('now','-15 minutes')"
    ).fetchall():
        avisos.append(f"fuente caída: {fuente} — {(detalle or '')[:160]}")

    # 2. Descartes por rango físico. Un valor malo aislado es ruido conocido
    #    (una celda vacía del proveedor); muchos indican un problema sistémico.
    descartes = db.execute(
        "SELECT COALESCE(SUM(filas), 0) FROM ingest_log"
        " WHERE fuente = 'calidad/rango' AND ts_utc > datetime('now','-15 minutes')"
    ).fetchone()[0]
    if descartes and descartes > 5:
        detalle = db.execute(
            "SELECT detalle FROM ingest_log"
            " WHERE fuente = 'calidad/rango' AND ts_utc > datetime('now','-15 minutes')"
            " ORDER BY id DESC LIMIT 1").fetchone()
        avisos.append(f"{descartes} valores descartados por rango físico"
                      f" — {(detalle[0] if detalle else '')[:160]}")

    # 3. Racha por encima del umbral de aviso
    fila = db.execute(
        "SELECT station_id, valor, ts_obs_utc FROM obs"
        " WHERE variable = 'racha_kmh'"
        " AND ts_obs_utc > datetime('now','-90 minutes')"
        " ORDER BY valor DESC LIMIT 1").fetchone()
    if fila and fila[1] is not None and float(fila[1]) >= config.UMBRAL_AVISO_RACHA_KMH:
        avisos.append(
            f"racha de {float(fila[1]):.0f} km/h en {fila[0]} ({fila[2]} UTC)")

    # 4. Estaciones sin dato fresco. El viento de la UNAM se guarda en m/s.
    variable_viento = {"VERA_UNAM": "viento_ms"}
    for estacion in config.FUENTES_MEDIA:
        variable = variable_viento.get(estacion, "viento_kmh")
        if almacen.ultima(db, estacion, variable) is None:
            avisos.append(f"sin lectura vigente de {estacion}")

    db.close()

    if avisos:
        print("SIMMOP Veracruz — requiere atención")
        for a in avisos:
            print(f"  · {a}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
