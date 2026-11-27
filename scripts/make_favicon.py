#!/usr/bin/env python3
"""Favicon del SIMMOP a partir del escudo de la Capitanía (assets/escudo.jpg).
Recorta el círculo, quita el fondo claro y exporta PNG 512/180/32 + SVG envoltorio."""
import os
from PIL import Image, ImageDraw, ImageOps

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "assets")
SRC = os.path.join(OUT, "escudo.jpg")
FONDO = 247          # valor del fondo claro del JPG
UMBRAL = 14          # tolerancia


def bbox_circulo(im):
    """Caja del contenido (ignora el fondo uniforme claro)."""
    g = im.convert("L")
    w, h = g.size
    px = g.load()
    def fila_vacia(y):
        return all(abs(px[x, y] - FONDO) <= UMBRAL for x in range(0, w, 3))
    def col_vacia(x):
        return all(abs(px[x, y] - FONDO) <= UMBRAL for y in range(0, h, 3))
    top = next(y for y in range(h) if not fila_vacia(y))
    bot = next(y for y in range(h - 1, -1, -1) if not fila_vacia(y))
    izq = next(x for x in range(w) if not col_vacia(x))
    der = next(x for x in range(w - 1, -1, -1) if not col_vacia(x))
    return (izq, top, der + 1, bot + 1)


def circular(im, tam):
    """Recorta cuadrado centrado, escala, máscara circular y aro claro exterior
    (para que no se funda con barras de pestañas oscuras)."""
    w, h = im.size
    lado = min(w, h)
    im = im.crop(((w - lado) // 2, (h - lado) // 2,
                  (w - lado) // 2 + lado, (h - lado) // 2 + lado))
    im = im.resize((tam, tam), Image.LANCZOS)
    m = Image.new("L", (tam * 4, tam * 4), 0)
    ImageDraw.Draw(m).ellipse([0, 0, tam * 4 - 1, tam * 4 - 1], fill=255)
    m = m.resize((tam, tam), Image.LANCZOS)
    salida = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
    salida.paste(im.convert("RGBA"), (0, 0), m)
    # aro claro exterior
    if tam >= 32:
        aro = Image.new("RGBA", (tam * 4, tam * 4), (0, 0, 0, 0))
        g = int(tam * 4 * 0.030)                     # grosor
        ImageDraw.Draw(aro).ellipse(
            [g // 2, g // 2, tam * 4 - 1 - g // 2, tam * 4 - 1 - g // 2],
            outline=(240, 243, 247, 235), width=g)
        aro = aro.resize((tam, tam), Image.LANCZOS)
        salida.alpha_composite(aro)
    return salida


if __name__ == "__main__":
    im = Image.open(SRC).convert("RGB")
    caja = bbox_circulo(im)
    print("contenido en", caja, "de", im.size)
    im = im.crop(caja)
    for tam in (512, 180, 32):
        ic = circular(im, tam)
        ic.save(os.path.join(OUT, f"favicon-{tam}.png"))
    # SVG envoltorio: embebe el PNG de 512 (los navegadores modernos usan el PNG igual)
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" '
           'aria-label="SIMMOP — Capitanía de Puerto Regional en Veracruz">\n'
           '  <image href="/assets/favicon-512.png" x="0" y="0" width="64" height="64"/>\n'
           '</svg>\n')
    with open(os.path.join(OUT, "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(svg)
    print("listo:", sorted(os.listdir(OUT)))
