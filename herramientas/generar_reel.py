"""Convierte una publicación (carrusel o imagen suelta) en un vídeo vertical 1080x1920 con música.

Uso habitual: añadir --sin-musica en lugar de --pieza; la canción se pone en Buffer (CLAUDE.md, 4 ter).

Uso:
    python3 herramientas/generar_reel.py publicaciones/SEMANA/carrusel-xxx.json --pieza positiva
    python3 herramientas/generar_reel.py publicaciones/SEMANA/ficha.json --dia AAAA-MM-DD --pieza cercana
    python3 herramientas/generar_reel.py SALIDA.mp4 img1.png img2.png ... --pieza actualidad     (imágenes ya hechas)

- La pieza la elige el director de sonido (python3 herramientas/director_sonido.py catalogo).
- Deja el vídeo junto a la ficha, con el nombre de la publicación acabado en «-video.mp4», y no toca los PNG.
- Los cambios de diapositiva y la entrada de cada bloque van a compás; la duración de cada una depende de su texto.
- El titular se ve desde el primer instante y el vídeo acaba con el acorde final de la pieza.
- Al terminar imprime «portada_ms»: el instante que se pone en Buffer como miniatura (thumbnailOffset).
"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import director_sonido as ds

W, H, FPS = 1080, 1920, 30


def palabras(*textos):
    return sum(len(str(t or '').split()) for t in textos)


def desde_carrusel(ruta):
    import generar_carrusel as gc
    c = json.load(open(ruta, encoding='utf-8')); n = len(c['diapositivas']) + 2; out = []
    def add(f, texto, *a, **k):
        cortes = []; im = f(*a, cortes=cortes, **k); out.append((im.convert('RGB'), cortes, palabras(*texto)))
    p = c['portada']; add(gc.portada, (p['titular'], p['subtitulo']), p, n, video=True)
    for i, s in enumerate(c['diapositivas'], 1):
        campos = ('pregunta', 'respuesta', 'texto', 'clave') if 'pregunta' in s else ('titular', 'texto', 'destacado')
        add(gc.pregunta if 'pregunta' in s else gc.interior, [s.get(k) for k in campos], s, i, n)
    q = c['cierre']; add(gc.cierre, (q['titular'], q['texto']), q, n)
    return out, os.path.join(os.path.dirname(os.path.abspath(ruta)), c['prefijo'] + '-video.mp4')


def desde_ficha(ruta, dia):
    import generar_imagen as gi
    p = next((p for p in json.load(open(ruta, encoding='utf-8'))['publicaciones'] if p['dia'] == dia), None)
    if not p: sys.exit(f'No hay ninguna publicación con el día {dia} en {ruta}')
    cortes = []; im = gi.generar(p, None, cortes)
    return [(im, cortes, palabras(p['titular'], *p['puntos']))], os.path.join(os.path.dirname(os.path.abspath(ruta)), p['archivo'].rsplit('.', 1)[0] + '-video.mp4')


def lienzo(im):
    fondo = im.getpixel((5, 5)); l = Image.new('RGB', (W, H), fondo); y0 = (H - im.height) // 2; l.paste(im, (0, y0))
    return np.asarray(l), np.array(fondo, np.float32), y0


def suave(x):
    x = min(max(x, 0.0), 1.0); return 1 - (1 - x) ** 3


def montar(diapos, salida, nombre):
    # sin música: pista en silencio y un pulso de 100 por minuto, solo para ordenar los tiempos
    p = ds.pieza(nombre) if nombre else dict(tiempo=.6, compas=2.4)
    medio, tiempo = p['compas'] / 2, p['tiempo']
    # duración de cada diapositiva según las palabras que hay que leer, en medios compases
    if len(diapos) == 1:
        dur = [math.ceil(max(9, 1.2 + diapos[0][2] / 4.0) / medio)]
    else:
        dur = [max(2, round(max(3.2, .8 + n / 5.2) / medio)) for _, _, n in diapos]
    if sum(dur) % 2: dur[-1] += 1
    ini = [sum(dur[:k]) * medio for k in range(len(dur) + 1)]; cola = .6; total = ini[-1] + cola
    L = [lienzo(im) for im, _, _ in diapos]; ent = []
    for k, (_, cortes, _) in enumerate(diapos):
        d = ini[k + 1] - ini[k]; m = len(cortes) - 1
        ent.append([max(1, round(d * (.12 + .5 * j / max(m, 1)) / tiempo)) * tiempo for j in range(m)])

    def cuadro(k, t):
        """Diapositiva k a los t segundos de empezar: el primer bloque siempre visible; los demás entran a tiempo."""
        base, fondo, y0 = L[k]; cortes = diapos[k][1]; estado = tuple(round(suave((t - e) / .45), 3) for e in ent[k])
        if (k, estado) == cuadro.clave: return cuadro.ult
        f = base.copy()
        for j, q in enumerate(estado):
            if q >= 1: continue
            a, b = int(y0 + cortes[j]), int(y0 + cortes[j + 1]); zona = base[a:b].astype(np.float32); dy = int(round(26 * (1 - q)))
            mov = np.empty_like(zona); mov[:] = fondo
            if dy < len(zona): mov[dy:] = zona[:len(zona) - dy]
            f[a:b] = (mov * q + fondo * (1 - q)).astype(np.uint8)
        cuadro.clave, cuadro.ult = (k, estado), f
        return f
    cuadro.clave = cuadro.ult = None

    wav = salida + '.musica.wav'; 
    if nombre:
        ds.guardar_wav(ds.banda(p, total, ini[1:-1]), wav)
    else:
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'lavfi', '-t', f'{total:.3f}', '-i', 'anullsrc=r=44100:cl=stereo', wav], check=True)
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-i', wav, '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19',
                           '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-shortest',
                           '-movflags', '+faststart', salida], stdin=subprocess.PIPE)
    antes, despues = .34, .10  # el paso de diapositiva termina justo en el primer tiempo
    for q in range(int(round(total * FPS))):
        t = q / FPS; k = max(i for i in range(len(L)) if t >= ini[i] - 1e-9); f = None
        for s in range(1, len(L)):
            if ini[s] - antes <= t < ini[s] + despues:
                x = (t - ini[s] + antes) / (antes + despues); x = x * x * (3 - 2 * x); dx = int(round(W * x))
                f = np.concatenate([cuadro(s - 1, 99)[:, dx:], cuadro(s, 0)[:, :dx]], axis=1)
        ff.stdin.write((cuadro(k, t - ini[k]) if f is None else f).tobytes())
    ff.stdin.close()
    if ff.wait(): sys.exit('ffmpeg ha fallado')
    os.remove(wav)
    listo = (max(ent[0]) + .5) if ent[0] else 1.0
    print(salida); print(f'música: {nombre or "ninguna (se añade en Buffer)"} · {total:.1f} s · portada_ms: {int(min(listo, ini[1] - .4) * 1000)}')
    if nombre:
        ds.comprobar([salida])


if __name__ == '__main__':
    a = sys.argv[1:]
    def opcion(o):
        if o not in a: return None
        i = a.index(o); v = a[i + 1]; del a[i:i + 2]; return v
    muda = '--sin-musica' in a
    if muda: a.remove('--sin-musica')
    nombre, dia = opcion('--pieza'), opcion('--dia')
    if bool(nombre) == muda or not a: sys.exit(__doc__)
    if a[0].endswith('.json'):
        diapos, salida = desde_ficha(a[0], dia) if dia else desde_carrusel(a[0])
    else:
        salida = a[0]; diapos = [(Image.open(r).convert('RGB'), [], 20) for r in a[1:]]
    montar(diapos, salida, nombre)
