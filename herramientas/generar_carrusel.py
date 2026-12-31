"""Genera un carrusel (varias imágenes 1080x1350) con la identidad de MANAUTE.

Uso:
    python3 herramientas/generar_carrusel.py publicaciones/AAAA-MM-DD/carrusel-xxx.json

Estructura del JSON:
{
  "prefijo": "2026-12-04-novedades-2027",          # nombre base de los PNG
  "portada": {"antetitulo": "...", "titular": "...", "subtitulo": "...", "nota": "..."},
  "diapositivas": [
     {"antetitulo": "...", "titular": "...", "texto": "...", "destacado": "Hasta 85.000 €"}
  ],
  "cierre": {"titular": "...", "texto": "..."}
}
Portada y cierre van en negativo sobre verde (versión permitida por el manual);
las interiores sobre hueso, con número grande, titular, texto y una cifra destacada.

Para el vídeo (generar_reel.py), cada función admite «cortes»: una lista donde anota la altura en la que
acaba cada bloque, para que entren uno a uno. Con «video=True» la portada no lleva «DESLIZA».
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generar_imagen import (BASE, FU, CG5, IN4, IN5, SELLO, TINTA, VERDE, HUESO, ARENA,
                            GRAFITO, W, H, ancho, escribir, partir)

CG6 = os.path.join(FU, 'cormorant-garamond-latin-600-normal.ttf')
M = 100  # margen
VERDE_CLARO = (120, 150, 136)  # verde aclarado para texto secundario sobre verde (derivado del verde de marca)


def sello(color, tam):
    s = Image.open(SELLO).convert('RGBA').resize((tam, tam), Image.LANCZOS)
    capa = Image.new('RGBA', s.size, color + (0,))
    capa.putalpha(s.getchannel('A'))
    return capa


def puntos_progreso(d, i, n, color_on, color_off, y=1262):
    total = n * 14 + (n - 1) * 12
    x = M
    for k in range(n):
        c = color_on if k == i else color_off
        r = 7
        d.ellipse([x, y - r, x + 2 * r, y + r], fill=c)
        x += 2 * r + 12
    return total


def bloque_titular(d, texto, x, y, maximo, color, tamanos, max_lineas=4, inter=1.08):
    for t in tamanos:
        f = ImageFont.truetype(CG5, t)
        ls = partir(d, texto, f, maximo)
        if len(ls) <= max_lineas:
            break
    for l in ls:
        y += int(f.size * inter)
        escribir(d, x, y, l, f, color, -0.005)
    return y


def logotipo(im, x, y, D, color_nombre, color_desc, color_sello):
    """Logotipo horizontal según el manual (D = diámetro del sello)."""
    d = ImageDraw.Draw(im)
    im.alpha_composite(sello(color_sello, D), (x, y))
    lo, hi = 10, 400
    while hi - lo > 1:
        m = (lo + hi) // 2
        if -ImageFont.truetype(CG6, m).getbbox('M', anchor='ls')[1] <= 0.60 * D:
            lo = m
        else:
            hi = m
    fn = ImageFont.truetype(CG6, lo)
    fd = ImageFont.truetype(CG6, max(8, round(lo * 0.27)))
    cap = -fn.getbbox('M', anchor='ls')[1]
    top = y + (D - (cap + 0.30 * D)) / 2
    xb = x + D + 0.48 * D
    escribir(d, xb, top + cap, 'MANAUTE', fn, color_nombre, 0.130)
    escribir(d, xb, top + cap + 0.30 * D, 'ABOGADOS Y ASESORES FISCALES', fd, color_desc, 0.220)


def portada(p, n, cortes=None, video=False):
    cortes = [] if cortes is None else cortes
    im = Image.new('RGBA', (W, H), VERDE + (255,)); d = ImageDraw.Draw(im)
    im.alpha_composite(sello(HUESO, 96), (M, 100))
    escribir(d, M + 96 + 28, 100 + 48 + 9, p['antetitulo'].upper(), ImageFont.truetype(IN5, 24), HUESO, 0.18)
    y = bloque_titular(d, p['titular'], M, 330, W - 2 * M, HUESO, (124, 116, 108, 100, 92))
    y += 40
    d.line([(M, y), (M + 90, y)], fill=HUESO, width=4)
    cortes.append(y + 12)
    fs = ImageFont.truetype(IN4, 38)
    for l in partir(d, p['subtitulo'], fs, W - 2 * M):
        y += 56
        escribir(d, M, y + 20, l, fs, HUESO)
    cortes.append(y + 36)
    if p.get('nota'):
        fn = ImageFont.truetype(IN4, 22)
        yy = 1150
        for l in partir(d, p['nota'], fn, W - 2 * M):
            escribir(d, M, yy, l, fn, VERDE_CLARO); yy += 32
    puntos_progreso(d, 0, n, HUESO, VERDE_CLARO)
    if video:
        return im
    fd = ImageFont.truetype(IN5, 26)
    txt = 'DESLIZA'
    xa = W - M - 54
    escribir(d, xa - 22 - ancho(d, txt, fd, 0.18), 1271, txt, fd, HUESO, 0.18)
    d.line([(xa, 1262), (W - M, 1262)], fill=HUESO, width=3)
    d.line([(W - M - 14, 1250), (W - M, 1262), (W - M - 14, 1274)], fill=HUESO, width=3)
    return im


def interior(p, i, n, cortes=None):
    cortes = [] if cortes is None else cortes
    im = Image.new('RGBA', (W, H), HUESO + (255,)); d = ImageDraw.Draw(im)
    fnum = ImageFont.truetype(CG5, 260)
    escribir(d, M - 10, 330, f'{i:02d}', fnum, VERDE)
    escribir(d, M, 470, p['antetitulo'].upper(), ImageFont.truetype(IN5, 26), VERDE, 0.18)
    y = bloque_titular(d, p['titular'], M, 490, W - 2 * M, TINTA, (96, 88, 80, 72), max_lineas=3)
    cortes.append(y + 34)
    y += 40
    fb = ImageFont.truetype(IN4, 40)
    for l in partir(d, p['texto'], fb, W - 2 * M):
        y += 60
        escribir(d, M, y, l, fb, GRAFITO)
    cortes.append(y + 24)
    if p.get('destacado'):
        fh = ImageFont.truetype(IN5, 40)
        tw = ancho(d, p['destacado'], fh, 0.01)
        y += 60
        d.rounded_rectangle([M, y, M + tw + 64, y + 84], radius=42, fill=VERDE)
        escribir(d, M + 32, y + 56, p['destacado'], fh, HUESO, 0.01)
        y += 84
        cortes.append(y + 6)
    if y > 1180:
        print(f"AVISO: diapositiva {i} con demasiado texto (y={y}); acórtala.")
    puntos_progreso(d, i, n, VERDE, (205, 196, 184))
    fm = ImageFont.truetype(IN5, 20)
    firma = 'MANAUTE'
    escribir(d, W - M - ancho(d, firma, fm, 0.2), 1270, firma, fm, ARENA, 0.2)
    return im


def pregunta(p, i, n, cortes=None):
    """Diapositiva pregunta-respuesta (ideal para sentencias): tribunal y fecha, pregunta, respuesta grande, explicación y clave."""
    cortes = [] if cortes is None else cortes
    del cortes[:]
    im = Image.new('RGBA', (W, H), HUESO + (255,)); d = ImageDraw.Draw(im)
    fn = ImageFont.truetype(IN5, 24)
    escribir(d, M, 150, p['tribunal'].upper(), fn, VERDE, 0.18)
    cont = f'{i:02d} / {n - 2:02d}'
    escribir(d, W - M - ancho(d, cont, fn, 0.1), 150, cont, fn, ARENA, 0.1)
    d.line([(M, 180), (W - M, 180)], fill=(205, 196, 184), width=2)
    y0 = p.get('_y0', 200)
    y = bloque_titular(d, p['pregunta'], M, y0, W - 2 * M, TINTA, (78, 72, 66, 60), max_lineas=4)
    cortes.append(y + 30)
    fr = ImageFont.truetype(CG5, 190)
    y += 200
    escribir(d, M - 6, y, p['respuesta'], fr, VERDE)
    cortes.append(y + 14)
    y += 24
    fb = ImageFont.truetype(IN4, 37)
    for l in partir(d, p['texto'], fb, W - 2 * M):
        y += 56
        escribir(d, M, y, l, fb, GRAFITO)
    if p.get('clave'):
        fh = ImageFont.truetype(IN5, 34)
        tw = ancho(d, p['clave'], fh, 0.01)
        y += 50
        d.rounded_rectangle([M, y, M + tw + 56, y + 74], radius=37, fill=VERDE)
        escribir(d, M + 28, y + 49, p['clave'], fh, HUESO, 0.01)
        y += 74
    cortes.append(y + 20)
    if '_y0' not in p:
        # segunda pasada: centrar el bloque verticalmente entre la cabecera y el pie
        hueco = 1190 - y
        if hueco > 0:
            q = dict(p, _y0=200 + int(hueco * 0.45))
            return pregunta(q, i, n, cortes)
    if y > 1200:
        print(f"AVISO: diapositiva {i} con demasiado texto (y={y}); acórtala.")
    puntos_progreso(d, i, n, VERDE, (205, 196, 184))
    fm = ImageFont.truetype(IN5, 20)
    escribir(d, W - M - ancho(d, 'MANAUTE', fm, 0.2), 1270, 'MANAUTE', fm, ARENA, 0.2)
    return im


def cierre(p, n, cortes=None):
    cortes = [] if cortes is None else cortes
    im = Image.new('RGBA', (W, H), VERDE + (255,)); d = ImageDraw.Draw(im)
    y = bloque_titular(d, p['titular'], M, 260, W - 2 * M, HUESO, (104, 96, 88, 80))
    y += 40
    d.line([(M, y), (M + 90, y)], fill=HUESO, width=4)
    cortes.append(y + 12)
    fs = ImageFont.truetype(IN4, 38)
    for l in partir(d, p['texto'], fs, W - 2 * M):
        y += 56
        escribir(d, M, y + 20, l, fs, HUESO)
    cortes.append(y + 36)
    logotipo(im, M, 960, 96, HUESO, HUESO, HUESO)
    fc = ImageFont.truetype(IN4, 24)
    escribir(d, M, 1150, 'Plaza de la Corredera, 10 · Arahal (Sevilla)', fc, VERDE_CLARO)
    cortes.append(1180)
    puntos_progreso(d, n - 1, n, HUESO, VERDE_CLARO)
    return im


if __name__ == '__main__':
    ruta = sys.argv[1]
    carpeta = os.path.dirname(os.path.abspath(ruta))
    c = json.load(open(ruta, encoding='utf-8'))
    n = len(c['diapositivas']) + 2
    imgs = [portada(c['portada'], n)] + [(pregunta(s, k + 1, n) if 'pregunta' in s else interior(s, k + 1, n)) for k, s in enumerate(c['diapositivas'])] + [cierre(c['cierre'], n)]
    for k, im in enumerate(imgs, 1):
        out = os.path.join(carpeta, f"{c['prefijo']}-{k}.png")
        im.convert('RGB').save(out, optimize=True)
        print(out)
