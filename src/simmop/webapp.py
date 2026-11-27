# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Héctor Vega <mxhectorvega@gmail.com>
"""Servidor web del SIMMOP Veracruz.

Solo biblioteca estándar: `http.server`. Sin dependencias externas, sin
build, sin `node_modules`. Se eligió por robustez operativa —el sistema debe
arrancar en cualquier contenedor con Python 3.11+— no por elegancia.

Rutas
-----
``/``                  tablero (autorefresco 60 s)
``/api/estado.json``   consolidado + previsión en JSON (RFC 8259)
``/reporte.txt``       reporte institucional en texto plano
``/salud``             sonda de salud
``/assets/<archivo>``  escudo y favicons

Accesibilidad: la interfaz sigue WCAG 2.2 nivel AA en lo aplicable a una
página de datos — contraste mínimo 4.5:1 en texto normal, información no
transmitida solo por color (los estados llevan texto), y respeto de
``prefers-color-scheme``. El color de estado nunca es el único portador del
significado.
"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import __version__, almacen, config
from .reporte import consolidado, pronostico_3dias, reporte_texto
from .unidades import kmh_a_nudos, metros_a_pies, rosa16

PUERTO = int(os.environ.get("SIMMOP_PORT", "8796"))

TITULO = ("Sistema de Monitoreo Meteorológico y Operativo Portuario (SIMMOP)"
          " — Veracruz")

# --------------------------------------------------------------------- HTML
HTML = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="60">
<title>__TITULO__</title>
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/assets/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/assets/favicon-180.png">
<meta name="theme-color" content="#0b2545">
<style>
:root{color-scheme:dark light;--bg:#0b0f14;--card:#141b24;--bd:#233040;--tx:#e6edf3;
--mut:#8b98a5;--dia:#1b2530;--ok:#2ea043;--no:#da3633;--ac:#2f81f7;--wn:#d29922}
@media (prefers-color-scheme: light){
:root{--bg:#f4f6f9;--card:#ffffff;--bd:#cbd5e1;--tx:#111820;--mut:#47535f;
--dia:#e8eef6;--ok:#1a7f37;--no:#cf222e;--ac:#0969da;--wn:#9a6700}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);
font:15px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;padding:14px}
h1{font-size:15.5px;margin:2px 0 1px;line-height:1.25;letter-spacing:.2px}
h2{font-size:13px;color:var(--mut);margin:18px 0 8px;text-transform:uppercase;
letter-spacing:.5px}
.sigla{color:var(--ac);font-weight:700;white-space:nowrap}
.sub{color:var(--mut);font-size:12px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.card{background:var(--card);border:1px solid var(--bd);border-radius:10px;padding:12px}
.big{font-size:26px;font-weight:600}
.lbl{font-size:11px;color:var(--mut);text-transform:uppercase;letter-spacing:.4px}
.pill{display:inline-block;padding:4px 11px;border-radius:20px;font-size:12.5px;
font-weight:700;letter-spacing:.3px}
.open{background:var(--ok);color:#fff;border:1px solid var(--ok)}
.closed{background:var(--no);color:#fff;border:1px solid var(--no)}
.unk{background:var(--wn);color:#fff;border:1px solid var(--wn)}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{text-align:left;padding:6px 4px;border-bottom:1px solid var(--bd)}
th{color:var(--mut);font-weight:500;font-size:11px;text-transform:uppercase}
tr:last-child td{border-bottom:none}
.mut{color:var(--mut);font-size:12px}
pre{background:var(--card);border:1px solid var(--bd);border-radius:10px;padding:12px;
overflow-x:auto;font-size:12px;line-height:1.5;white-space:pre-wrap}
a{color:var(--ac)}
.puerto{display:grid;grid-template-columns:1fr 1fr;gap:10px}
table.fc{font-size:11.5px}
table.fc th,table.fc td{padding:4px 3px;white-space:nowrap}
table.fc th{line-height:1.2}
table.fc tr.dia td{background:var(--dia);color:var(--ac);font-weight:600;
text-transform:uppercase;font-size:11px;letter-spacing:.4px;padding:6px 3px}
table.fc td.h{color:var(--mut);font-variant-numeric:tabular-nums}
table.fc td.num{font-variant-numeric:tabular-nums}
.cab{display:flex;align-items:center;gap:12px;margin-bottom:14px}
.escudo{width:78px;height:78px;border-radius:50%;flex:0 0 auto;
box-shadow:0 0 0 1px var(--bd)}
.cap1{font-size:12.5px;color:var(--mut);letter-spacing:.2px}
</style></head><body>
<header class="cab">
  <img src="/assets/escudo.jpg" alt="Escudo de la Capitanía de Puerto" class="escudo">
  <div>
    <div class="cap1">Capitanía de Puerto Regional en Veracruz.</div>
    <h1>Sistema de Monitoreo Meteorológico y Operativo Portuario <span class="sigla">(SIMMOP)</span></h1>
    <div class="sub" style="margin:2px 0 0">__FECHA__</div>
  </div>
</header>

<h2>Estado operacional del puerto (datos mediport / ASIPONA)</h2>
<div class="puerto">__PUERTO__</div>

<h2>Condiciones en tiempo real consolidadas — media de __NF__ fuentes</h2>
<div class="grid">
  <div class="card"><div class="lbl">Viento</div><div class="big">__VIENTO__ <span class="mut" style="font-size:13px">km/h (__VNU__ kn)</span></div><div class="mut">Dir __DIR16__ (__DIR__°) · __EDAD_V__</div></div>
  <div class="card"><div class="lbl">Rachas</div><div class="big">__RACHA__ <span class="mut" style="font-size:13px">km/h (__RNU__ kn)</span></div></div>
  <div class="card"><div class="lbl">Temperatura</div><div class="big">__TEMP__ <span class="mut" style="font-size:14px">°C</span></div></div>
  <div class="card"><div class="lbl">Presión</div><div class="big">__PRES__ <span class="mut" style="font-size:14px">hPa</span></div></div>
  <div class="card"><div class="lbl">Humedad</div><div class="big">__HUM__ <span class="mut" style="font-size:14px">%</span></div></div>
  <div class="card"><div class="lbl">Cielo</div><div style="font-size:16px;margin-top:6px">__CIELO__</div></div>
  <div class="card"><div class="lbl">Oleaje · __OLA_FUENTE__</div><div class="big">__OLA__ <span class="mut" style="font-size:13px">m (__OLAP__ pies)</span></div><div class="mut">periodo __PER__ s · pronóstico, sin medición en sitio</div></div>
  <div class="card"><div class="lbl">Viento marino · __VMAR_FUENTE__</div><div class="big">__VMAR__ <span class="mut" style="font-size:13px">km/h (__VMNU__ kn)</span></div></div>
</div>

<h2>Previsión — próximas 72 horas</h2>
<div class="mut" style="margin:-4px 0 8px">Fuente: __FUENTE_FC__</div>
<table class="fc">__FC__</table>

<h2>Reporte oficial</h2>
<pre>__REPORTE__</pre>

<div class="sub">JSON: <a href="/api/estado.json">/api/estado.json</a> · Texto: <a href="/reporte.txt">/reporte.txt</a> · v__VERSION__</div>
</body></html>"""


def _sino(valor, plantilla="{}"):
    return plantilla.format(valor) if valor is not None else "s/d"


def render(db) -> str:
    """Compone el tablero completo."""
    c = consolidado(db)
    filas_pron, fuente_pron = pronostico_3dias(db)

    puerto = ""
    for p in c["puerto"]:
        estado = p["estado"].lower()
        clase = "open" if estado.startswith("abie") else (
            "closed" if estado.startswith("cerr") else "unk")
        puerto += (f'<div class="card"><div class="lbl">Bahía {p["bahia"]} · '
                   f'Navegación {p["navegacion"]}</div>'
                   f'<div style="margin-top:8px"><span class="pill {clase}">'
                   f'{p["estado"].upper()}</span></div>'
                   f'<div class="mut" style="margin-top:6px">{p["ts_cst"] or ""} CST'
                   f'{" · " + p["hace"] if p.get("hace") else ""}</div></div>')

    cabecera = ('<tr><th>Hora</th><th>Temp<br>°C</th><th>Presión<br>hPa</th>'
                '<th>Viento<br>km/h (kn)</th><th>Rachas<br>km/h (kn)</th>'
                '<th>Oleaje<br>m (pies)</th><th>Hum<br>%</th></tr>')
    tabla = cabecera
    for fila in filas_pron:
        if fila[0] == "dia":
            tabla += f'<tr class="dia"><td colspan="7">{fila[1]}</td></tr>'
            continue
        _, t, v, r, dr, tp, pr, hu, ol, _ = fila

        def n(x, dec=1, suf=""):
            return f"{x:.{dec}f}{suf}" if isinstance(x, (int, float)) else "s/d"

        vv = f"{n(v)} km/h ({n(kmh_a_nudos(v),1)} kn)" if isinstance(v, (int, float)) else "s/d"
        rr = f"{n(r)} km/h ({n(kmh_a_nudos(r),1)} kn)" if isinstance(r, (int, float)) else "s/d"
        oo = (f'{n(ol,1)} m <span class="mut">({n(metros_a_pies(ol),1)} ft)</span>'
              if isinstance(ol, (int, float)) else "s/d")
        direccion = rosa16(dr) if isinstance(dr, (int, float)) else "?"
        tabla += (f'<tr><td class="h">{t.strftime("%H:%M")}</td>'
                  f'<td class="num">{n(tp,1,"°")}</td><td class="num">{n(pr,0)}</td>'
                  f'<td class="num">{direccion} {vv}</td><td class="num">{rr}</td>'
                  f'<td class="num">{oo}</td><td class="num">{n(hu,0,"%")}</td></tr>')

    t_gen = datetime.strptime(c["generado_cst"], "%Y-%m-%d %H:%M:%S")
    from .reporte import DIAS, MESES
    fecha = (f"{DIAS[t_gen.weekday()]}, {t_gen.day} de {MESES[t_gen.month-1]} de "
             f"{t_gen.year} · {t_gen.strftime('%H:%M:%S')}")

    m_v, m_r = c["viento"]["media"], c["racha"]["media"]
    ola_m = c["modelo"]["ola_sig_m"]
    vmar = c["modelo"]["viento_mar_kmh"]
    reemplazos = {
        "__TITULO__": TITULO, "__FECHA__": fecha, "__PUERTO__": puerto,
        "__NF__": str(c["n_fuentes_media"]),
        "__VIENTO__": _sino(m_v), "__VNU__": _sino(kmh_a_nudos(m_v) if m_v is not None else None),
        "__RACHA__": _sino(m_r), "__RNU__": _sino(kmh_a_nudos(m_r) if m_r is not None else None),
        "__DIR16__": c["dir"]["media16"], "__DIR__": _sino(c["dir"]["media"]),
        "__EDAD_V__": (f'lectura más reciente hace {c["edad_viento_min"]} min'
                       if c.get("edad_viento_min") is not None else "sin dato"),
        "__TEMP__": _sino(c["temp"]["media"]), "__PRES__": _sino(c["presion"]["media"]),
        "__HUM__": _sino(c["humedad"]["media"]), "__CIELO__": c["cielo_txt"] or "s/d",
        "__OLA__": _sino(ola_m), "__OLAP__": _sino(metros_a_pies(ola_m) if ola_m is not None else None),
        "__OLA_FUENTE__": c["modelo"]["ola_fuente"], "__PER__": _sino(c["modelo"]["ola_periodo_s"]),
        "__VMAR__": _sino(round(vmar, 1) if vmar is not None else None),
        "__VMNU__": _sino(c["modelo"]["viento_mar_nudos"]),
        "__VMAR_FUENTE__": c["modelo"]["viento_mar_fuente"],
        "__FC__": tabla, "__FUENTE_FC__": fuente_pron,
        "__REPORTE__": reporte_texto(db, c), "__VERSION__": __version__,
    }
    html = HTML
    for marca, valor in reemplazos.items():
        html = html.replace(marca, str(valor))
    return html


# --------------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    """Manejador HTTP mínimo. Sin logging a stderr (ruido en contenedor)."""

    server_version = f"SIMMOP/{__version__}"

    def log_message(self, format, *args):  # noqa: A002 — firma de la clase base
        """Silencio deliberado: el log del contenedor se reserva a la ingesta."""
        return

    def _envia(self, codigo: int, tipo: str, cuerpo) -> None:
        datos = cuerpo.encode("utf-8") if isinstance(cuerpo, str) else cuerpo
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(datos)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(datos)

    def do_HEAD(self):  # noqa: N802 — API de BaseHTTPRequestHandler
        self._atiende(solo_cabeceras=True)

    def do_GET(self):  # noqa: N802
        self._atiende(solo_cabeceras=False)

    def _atiende(self, solo_cabeceras: bool) -> None:
        """Resuelve la ruta. En HEAD se envía la cabecera con cuerpo vacío."""
        ruta = self.path.split("?")[0]
        try:
            db = almacen.conecta()
            if ruta in ("/", "/index.html"):
                cuerpo, tipo = render(db), "text/html; charset=utf-8"
            elif ruta == "/api/estado.json":
                cuerpo, tipo = _json_estado(db), "application/json; charset=utf-8"
            elif ruta == "/reporte.txt":
                cuerpo, tipo = reporte_texto(db), "text/plain; charset=utf-8"
            elif ruta == "/salud":
                cuerpo, tipo = json.dumps({"ok": True, "version": __version__}), \
                    "application/json"
            elif ruta.startswith("/assets/"):
                db.close()
                self._sirve_activo(ruta, solo_cabeceras)
                return
            else:
                cuerpo, tipo = "no encontrado", "text/plain; charset=utf-8"
                self._envia(404, tipo, "" if solo_cabeceras else cuerpo)
                db.close()
                return
            self._envia(200, tipo, "" if solo_cabeceras else cuerpo)
            db.close()
        except Exception as e:  # noqa: BLE001 — nunca dejar la conexión colgada
            self._envia(500, "text/plain; charset=utf-8", f"error: {e}")

    def _sirve_activo(self, ruta: str, solo_cabeceras: bool) -> None:
        """Sirve un archivo de assets/ (escudo, favicons)."""
        archivo = config.DIR_ASSETS / os.path.basename(ruta)
        if not archivo.is_file():
            self._envia(404, "text/plain; charset=utf-8",
                        "" if solo_cabeceras else "no encontrado")
            return
        tipos = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
                 ".svg": "image/svg+xml"}
        tipo = tipos.get(archivo.suffix.lower(), "application/octet-stream")
        self._envia(200, tipo, b"" if solo_cabeceras else archivo.read_bytes())


def _json_estado(db) -> str:
    """Consolidado + previsión de 72 h, en JSON."""
    c = consolidado(db)
    filas, fuente = pronostico_3dias(db)
    c["pronostico_72h"] = {
        "fuente": fuente,
        "horas": [
            {"hora_cst": f[1].strftime("%Y-%m-%d %H:%M"),
             "temp_c": f[5], "presion_hpa": f[6],
             "viento_kmh": f[2],
             "viento_nudos": kmh_a_nudos(f[2]) if isinstance(f[2], (int, float)) else None,
             "racha_kmh": f[3], "dir_viento_deg": f[4],
             "ola_m": f[8],
             "ola_pies": metros_a_pies(f[8]) if isinstance(f[8], (int, float)) else None,
             "humedad_pct": f[7]}
            for f in filas if f[0] == "hora"],
    }
    return json.dumps(c, ensure_ascii=False, indent=1)


def sirve(puerto: int | None = None) -> None:
    """Arranca el servidor (bloqueante)."""
    puerto = puerto or PUERTO
    almacen.conecta().close()
    print(f"SIMMOP Veracruz v{__version__} — tablero en :{puerto}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", puerto), Handler).serve_forever()
