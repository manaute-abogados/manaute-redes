"""Convierte las imágenes de un carrusel en un vídeo vertical (Reel) 1080x1920.

Uso:
    python3 herramientas/generar_reel.py SALIDA.mp4 img1.png img2.png ... [--audio pista.m4a]

- Cada diapositiva (1080x1350) se centra sobre su propio color de fondo hasta 1080x1920.
- Portada 3 s, interiores 5 s, cierre 4 s, con transición deslizante de 0,4 s.
- Sin --audio, el vídeo lleva una pista de audio en silencio (Instagram la acepta).
  Solo se puede usar música con licencia para uso comercial o sin derechos.
"""
import os, subprocess, sys
from PIL import Image

args = sys.argv[1:]
audio = None
if '--audio' in args:
    k = args.index('--audio'); audio = args[k + 1]; del args[k:k + 2]
salida, imgs = args[0], args[1:]
n = len(imgs)
dur = [3.0] + [5.0] * (n - 2) + [4.0]
T = 0.4
tmp = os.path.join(os.path.dirname(os.path.abspath(salida)), '_reel_tmp')
os.makedirs(tmp, exist_ok=True)

marcos = []
for k, ruta in enumerate(imgs):
    im = Image.open(ruta).convert('RGB')
    fondo = im.getpixel((5, 5))
    lienzo = Image.new('RGB', (1080, 1920), fondo)
    lienzo.paste(im, (0, (1920 - im.height) // 2))
    p = os.path.join(tmp, f'm{k}.png'); lienzo.save(p); marcos.append(p)

cmd = ['ffmpeg', '-y', '-loglevel', 'error']
for k, p in enumerate(marcos):
    cmd += ['-loop', '1', '-t', str(dur[k] + (T if k < n - 1 else 0)), '-framerate', '30', '-i', p]
if audio:
    cmd += ['-i', audio]
else:
    cmd += ['-f', 'lavfi', '-t', str(sum(dur) + T), '-i', 'anullsrc=r=44100:cl=stereo']

filtros, prev, t = [], '0:v', 0.0
for k in range(1, n):
    t += dur[k - 1]
    out = f'v{k}'
    filtros.append(f'[{prev}][{k}:v]xfade=transition=slideleft:duration={T}:offset={t:.2f}[{out}]')
    prev = out
filtros.append(f'[{prev}]format=yuv420p[vout]')
cmd += ['-filter_complex', ';'.join(filtros), '-map', '[vout]', '-map', f'{n}:a',
        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-r', '30',
        '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', salida]
subprocess.run(cmd, check=True)
for p in marcos:
    os.remove(p)
os.rmdir(tmp)
print(salida)
