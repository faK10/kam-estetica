"""Versiones prolijas del logo actual de KAM.

Toma la geometría exacta del logo original (raw/logo-original.svg, exportado
del .ai) y arma versiones limpias: un solo degradé, sin el texto diminuto,
"RECOLETA" legible en Jost pasado a curvas.

    python3 tools/logos.py   ->  static/img/logo-v1.svg, logo-v1-light.svg, ...
"""
import os
import re

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "raw", "logo-original.svg")
FONT = os.path.join(ROOT, "raw", "jost500.ttf")
OUT = os.path.join(ROOT, "static", "img")

INK, WHITE = "#0d0d0d", "#ffffff"
B1, B2, B_SOLID, B_LIGHT = "#29abe2", "#1b75bc", "#1b75bc", "#5cc3f0"

svg = open(SRC, encoding="utf-8").read()


def clip(n):
    m = re.search(rf'<clipPath\s+id="clip-{n}">\s*<path[^>]*?\sd="([^"]+)"', svg, re.S)
    return m.group(1)


def path(pid):
    m = re.search(rf'd="([^"]+)"\s+id="{pid}"', svg, re.S)
    return m.group(1)


# Símbolo: los clipPath impares son las formas reales (coordenadas con offset).
INNER = [clip(1), clip(3)]          # lazos chicos (doble línea)
OUTER = [clip(5), clip(7)]          # lazos grandes
HEADS = [clip(9), clip(11)]         # las dos cabezas (anillos)
DOTS = [h.split(" m ")[0] + " Z" for h in HEADS]   # cabezas macizas
OFFSET = (-242.92187, -401.98828)
KAM = [path("path60"), path("path61"), path("path62")]
KAM_X0, KAM_X1, KAM_TOP, KAM_BASE = 223.06, 520.5, 13.64, 123.0


def text_paths(text, cap_h, x0, x1, baseline):
    """Texto en Jost 500 pasado a curvas, con tracking para ocupar x0..x1."""
    f = TTFont(FONT)
    gs, cmap = f.getGlyphSet(), f.getBestCmap()
    cap = f["OS/2"].sCapHeight
    scale = cap_h / cap
    names = [cmap[ord(c)] for c in text]
    adv = [f["hmtx"][n][0] * scale for n in names]
    # el ancho visible no incluye el sidebearing derecho de la última letra
    last_rsb = (f["hmtx"][names[-1]][0] - (f["glyf"][names[-1]].xMax)) * scale
    natural = sum(adv) - last_rsb
    track = (x1 - x0 - natural) / (len(text) - 1)
    out, x = [], x0
    for n, a in zip(names, adv):
        pen = SVGPathPen(gs)
        gs[n].draw(TransformPen(pen, (scale, 0, 0, -scale, x, baseline)))
        out.append(pen.getCommands())
        x += a + track
    return " ".join(out)


def gradient(gid, light=False):
    a, b = (B_LIGHT, B1) if light else (B1, B2)
    return (f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="186" y2="0">'
            f'<stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>')


def symbol(shapes, fill, scale=1.0, dx=0.0, dy=0.0):
    ox, oy = OFFSET
    tr = f"translate({dx:.2f} {dy:.2f}) scale({scale:.4f}) translate({ox} {oy})"
    return f'<g transform="{tr}" fill="{fill}">' + "".join(f'<path d="{d}"/>' for d in shapes) + "</g>"


def lockup(name, shapes, light, solid=False, sub_color=None):
    ink = WHITE if light else INK
    gid = f"kg-{name}"
    if solid:
        sym_fill, defs = (B_LIGHT if light else B_SOLID), ""
    else:
        sym_fill, defs = f"url(#{gid})", f"<defs>{gradient(gid, light)}</defs>"
    sub = sub_color or ink
    # símbolo original: alto 151 (y 20..171). Lo escalo para que ocupe del tope
    # de KAM a la base de RECOLETA y quede centrado con el bloque de texto.
    cap_h = 17.0
    rec_base = KAM_BASE + 14 + cap_h
    top, bottom = KAM_TOP, rec_base
    s = (bottom - top) / 151.0
    sym = symbol(shapes, sym_fill, s, 0, top - 20 * s)
    kam = f'<g fill="{ink}">' + "".join(f'<path d="{d}"/>' for d in KAM) + "</g>"
    rec = f'<path fill="{sub}" d="{text_paths("RECOLETA", cap_h, KAM_X0 + 2, KAM_X1 - 2, rec_base)}"/>'
    vb = f"0 {top - 2:.1f} 522 {bottom - top + 4:.1f}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" role="img" aria-label="KAM Recoleta">'
            f"{defs}{sym}{kam}{rec}</svg>\n")


VERSIONS = {
    # 1 · Fiel: el mismo símbolo (doble línea), un solo degradé, sin el texto diminuto
    "v1": dict(shapes=INNER + OUTER + HEADS),
    # 2 · Cabezas macizas: mismo infinito, las figuras se leen mejor en chico
    "v2": dict(shapes=INNER + OUTER + DOTS),
    # 3 · Un color: azul plano, RECOLETA en azul; ideal para imprimir y bordar
    "v3": dict(shapes=INNER + OUTER + HEADS, solid=True, sub=True),
}

CHOSEN = "v1"  # elegida por el cliente

if __name__ == "__main__":
    import sys
    todas = "--todas" in sys.argv  # para volver a comparar las tres
    for v, o in VERSIONS.items():
        if not todas and v != CHOSEN:
            continue
        for light in (False, True):
            sub = None
            if o.get("sub"):
                sub = B_LIGHT if light else B_SOLID
            s = lockup(f"{v}{'l' if light else 'd'}", o["shapes"], light, o.get("solid", False), sub)
            name = f"logo-{v}{'-light' if light else ''}.svg"
            open(os.path.join(OUT, name), "w").write(s)
            print(name, len(s), "bytes")
    # favicon: el símbolo de la versión elegida, con un solo degradé
    fav = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-6 -6 198 166">'
           f'<defs>{gradient("fg")}</defs>{symbol(VERSIONS[CHOSEN]["shapes"], "url(#fg)", 1, 0, -20)}</svg>\n')
    open(os.path.join(ROOT, "static", "favicon.svg"), "w").write(fav)
    # ícono cuadrado (apple-touch-icon y perfil): símbolo centrado sobre blanco
    icon = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 240"><rect width="240" height="240" fill="#ffffff"/>'
            f'<defs>{gradient("ig")}</defs>{symbol(VERSIONS[CHOSEN]["shapes"], "url(#ig)", 0.95, 31.6, 48.3 - 19)}</svg>\n')
    open(os.path.join(ROOT, "raw", "icon.svg"), "w").write(icon)
