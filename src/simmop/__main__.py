# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""Interfaz de línea de comandos del SIMMOP Veracruz.

    python -m simmop collect          una pasada de ingesta
    python -m simmop collect --loop   ingesta continua (cada SIMMOP_INTERVALO_S)
    python -m simmop serve            tablero web
    python -m simmop run              ingesta continua + tablero (contenedor)
    python -m simmop report [--json]  reporte institucional / consolidado JSON
    python -m simmop --version        versión
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
import time

from . import __version__, almacen, config


def _collect(loop: bool, verbose: bool) -> int:
    if not loop:
        print(json.dumps(_pasada(verbose), ensure_ascii=False, indent=1))
        return 0
    while True:
        resultado = _pasada(verbose)
        print(f"{almacen.iso(almacen.ahora())} {json.dumps(resultado, ensure_ascii=False)}",
              flush=True)
        time.sleep(config.INTERVALO_S)


def _pasada(verbose: bool) -> dict:
    from .collector import pasada
    return pasada(verbose=verbose)


def _serve() -> int:
    from .webapp import sirve
    sirve()
    return 0


def _run() -> int:
    """Modo contenedor: hilo de ingesta + servidor en primer plano."""
    from .webapp import PUERTO, sirve

    def bucle():
        while True:
            try:
                print(f"{almacen.iso(almacen.ahora())} "
                      f"{json.dumps(_pasada(False), ensure_ascii=False)}", flush=True)
            except Exception as e:  # noqa: BLE001
                print(f"ingesta FALLO: {e}", flush=True)
            time.sleep(config.INTERVALO_S)

    print(f"SIMMOP Veracruz v{__version__} — ingesta cada {config.INTERVALO_S}s, "
          f"tablero en :{PUERTO}", flush=True)
    _pasada(False)                      # primera pasada síncrona
    threading.Thread(target=bucle, daemon=True).start()
    return _serve()


def _report(as_json: bool) -> int:
    from .reporte import consolidado, reporte_texto
    db = almacen.conecta()
    if as_json:
        print(json.dumps(consolidado(db), ensure_ascii=False, indent=1))
    else:
        print(reporte_texto(db))
    db.close()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="simmop",
        description="SIMMOP Veracruz — monitoreo meteorológico y operativo portuario")
    parser.add_argument("--version", action="version", version=f"SIMMOP {__version__}")
    sub = parser.add_subparsers(dest="orden", required=True)

    p_collect = sub.add_parser("collect", help="ejecuta la ingesta")
    p_collect.add_argument("--loop", action="store_true", help="repite indefinidamente")
    p_collect.add_argument("-v", "--verbose", action="store_true")

    sub.add_parser("serve", help="arranca el tablero web")
    sub.add_parser("run", help="ingesta continua + tablero")

    p_report = sub.add_parser("report", help="genera el reporte")
    p_report.add_argument("--json", action="store_true", help="salida JSON cruda")

    args = parser.parse_args(argv)
    if args.orden == "collect":
        return _collect(args.loop, args.verbose)
    if args.orden == "serve":
        return _serve()
    if args.orden == "run":
        return _run()
    if args.orden == "report":
        return _report(args.json)
    parser.error("orden desconocida")
    return 2


if __name__ == "__main__":
    sys.exit(main())
