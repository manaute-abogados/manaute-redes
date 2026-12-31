"""Genera la imagen de una publicación con la identidad de MANAUTE.

Uso:
    python3 herramientas/generar_imagen.py publicaciones/AAAA-MM-DD/ficha.json

La ficha JSON lleva una lista "publicaciones"; cada una con:
    archivo     nombre del PNG de salida (sin espacios), p. ej. "verifactu-2028.png"
    antetitulo  materia en versalitas, p. ej. "FISCAL · VERIFACTU"
    titular     frase corta (se parte sola en líneas)
    puntos      lista de 2 a 4 frases breves
    fuente      referencia oficial breve, p. ej. "BOE 25/11/2026 · RDL 43/2026"

Formato: 1080 x 1350 px (4:5), válido para Instagram y Facebook.
Colores, tipografías y proporciones según el Manual de identidad visual v1.0.
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FU = os.path.join(BASE, 'marca', 'fuentes')
CG5 = os.path.join(FU, 'cormorant-garamond-latin-500-normal.ttf')
IN4 = os.path.join(FU, 'inter-latin-400-normal.ttf')
IN5 = os.path.join(FU, 'inter-latin-500-normal.ttf')
SELLO = os.path.join(BASE, 'marca', 'sello-anillo.png')

TINTA = (28, 26, 24); VERDE = (31, 68, 56); HUESO = (239, 234, 225)
ARENA = (168, 153, 138); GRAFITO = (74, 71, 66)
W, H = 1080, 1350
MARGEN = 110


def ancho(d, texto, fuente, track=0.0):
    return sum(d.textlength(c, font=fuente) for c in texto) + fuente.size * track * max(len(texto) - 1, 0)


def escribir(d, x, y, texto, fuente, color, track=0.0):
    for i, c in enumerate(texto):
        d.text((x, y), c, font=fuente, fill=color, anchor='ls')
        x += d.textlength(c, font=fuente) + (fuente.size * track if i < len(texto) - 1 else 0)


def partir(d, texto, fuente, maximo):
    lineas, actual = [], ''
    for palabra in texto.split():
        prueba = (actual + ' ' + palabra).strip()
        if ancho(d, prueba, fuente) <= maximo:
            actual = prueba
        else:
            lineas.append(actual); actual = palabra
    if actual:
        lineas.append(actual)
    return lineas


def generar(p, salida=None, cortes=None):
    """Crea la imagen. Si se pasa la lista «cortes», anota dónde acaba cada bloque (para animarla en el vídeo)."""
    cortes = [] if cortes is None else cortes
    im = Image.new('RGBA', (W, H), HUESO + (255,))
    d = ImageDraw.Draw(im)
    util = W - 2 * MARGEN

    # Sello pequeño arriba a la izquierda + antetítulo
    s = 92
    sello = Image.open(SELLO).resize((s, s), Image.LANCZOS)
    im.alpha_composite(sello, (MARGEN, 110))
    fa = ImageFont.truetype(IN5, 24)
    escribir(d, MARGEN + s + 28, 110 + s / 2 + 9, p['antetitulo'].upper(), fa, VERDE, 0.18)

    # Titular (Cormorant Garamond Medium), tamaño adaptado a la longitud
    y = 300
    for tam in (96, 88, 80, 72, 66):
        ft = ImageFont.truetype(CG5, tam)
        lt = partir(d, p['titular'], ft, util)
        if len(lt) <= 3:
            break
    inter_t = int(ft.size * 1.12)
    for l in lt:
        y += inter_t
        escribir(d, MARGEN, y, l, ft, TINTA, -0.005)

    # Filete verde corto
    y += 56
    d.line([(MARGEN, y), (MARGEN + 90, y)], fill=VERDE, width=4)
    y += 30
    cortes.append(y - 6)

    # Puntos (Inter Regular)
    fp = ImageFont.truetype(IN4, 36)
    for punto in p['puntos']:
        lineas = partir(d, punto, fp, util - 44)
        y += 26
        d.ellipse([MARGEN, y + 33, MARGEN + 12, y + 45], fill=VERDE)
        for l in lineas:
            y += 52
            escribir(d, MARGEN + 44, y, l, fp, GRAFITO)
        cortes.append(y + 16)
    if y > 1110:
        print(f"AVISO: '{p['archivo']}' tiene demasiado texto (y={y}); acórtalo.")

    # Pie: fuente + firma
    ff = ImageFont.truetype(IN4, 22)
    d.line([(MARGEN, 1180), (W - MARGEN, 1180)], fill=ARENA, width=1)
    escribir(d, MARGEN, 1225, 'Fuente: ' + p['fuente'], ff, ARENA)
    fm = ImageFont.truetype(IN5, 22)
    firma = 'MANAUTE · ABOGADOS Y ASESORES FISCALES'
    escribir(d, W - MARGEN - ancho(d, firma, fm, 0.12), 1265, firma, fm, ARENA, 0.12)

    if salida is None:
        return im.convert('RGB')
    im.convert('RGB').save(salida, optimize=True)
    return salida


if __name__ == '__main__':
    ficha = sys.argv[1]
    carpeta = os.path.dirname(os.path.abspath(ficha))
    datos = json.load(open(ficha, encoding='utf-8'))
    for p in datos['publicaciones']:
        print(generar(p, os.path.join(carpeta, p['archivo'])))
