"""Director de sonido de MANAUTE: pone música a los vídeos y comprueba cómo suenan.

Uso:
    python3 herramientas/director_sonido.py catalogo
        Lista las piezas de la fonoteca propia (marca/musica/) y para qué temas sirve cada una.

    python3 herramientas/director_sonido.py musicar ENTRADA.mp4 SALIDA.mp4 --pieza cercana
        Pone música a un vídeo ya montado. Si el vídeo tiene voz, la música baja sola por debajo de ella.

    python3 herramientas/director_sonido.py comprobar VIDEO.mp4 [VIDEO2.mp4 ...]
        Control final: sonido presente, volumen, picos, silencios, formato y duración. Termina con error si algo falla.

Los carruseles e imágenes sueltas se convierten en vídeo con música con herramientas/generar_reel.py.
Solo se usa música de marca/musica/ (ver marca/musica/LICENCIA.md).
"""
import json, os, re, subprocess, sys
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MUSICA = os.path.join(BASE, 'marca', 'musica')
SR = 44100


def catalogo():
    return {p['pieza']: p for p in json.load(open(os.path.join(MUSICA, 'catalogo.json'), encoding='utf-8'))['piezas']}


def pieza(nombre):
    if json.load(open(os.path.join(MUSICA, 'catalogo.json'), encoding='utf-8')).get('descartada'):
        sys.exit('Miguel descartó la fonoteca propia (31/12/2026). Usa generar_reel.py --sin-musica y la música de Instagram en Buffer.')
    c = catalogo()
    if nombre not in c:
        sys.exit(f"La pieza «{nombre}» no está en la fonoteca. Opciones: {', '.join(c)}")
    p = dict(c[nombre]); p['tiempo'] = 60 / p['bpm']; p['compas'] = 4 * p['tiempo']
    return p


def leer_audio(ruta):
    crudo = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', ruta, '-vn', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'],
                           capture_output=True, check=True).stdout
    return np.frombuffer(crudo, np.float32).reshape(-1, 2).astype(np.float64)


def banda(p, segundos, cambios=()):
    """Banda sonora de la duración pedida: arranca en el primer tiempo de una frase y termina con el acorde
    final de la pieza (no con un corte). «cambios» = segundos en los que pasa de diapositiva."""
    x = leer_audio(os.path.join(MUSICA, p['archivo'])); c = p['compas']
    n = max(2, int(segundos / c + 1e-6)); ultimo = p['compases'] - 1
    orden, k = [], p['arranque']
    while len(orden) < n - 1:
        orden.append(k); k = k + 1 if k + 1 < ultimo else p['bucle']
    trozo = lambda a, b: x[int(round(a * c * SR)):int(round(b * c * SR))].copy()
    y = np.zeros((int(segundos * SR) + SR, 2)); pos = 0; i = 0
    while i < len(orden):
        j = i
        while j + 1 < len(orden) and orden[j + 1] == orden[j] + 1:
            j += 1
        t = trozo(orden[i], orden[j] + 1); m = 700
        t[:m // 4] *= np.linspace(0, 1, m // 4)[:, None]; t[-m:] *= np.linspace(1, 0, m)[:, None]
        a = int(round(pos * c * SR)); y[a:a + len(t)] += t[:len(y) - a]; pos += j + 1 - i; i = j + 1
    fin = x[int(round(ultimo * c * SR)):].copy(); fin[:170] *= np.linspace(0, 1, 170)[:, None]
    a = int(round((n - 1) * c * SR)); fin = fin[:len(y) - a]; y[a:a + len(fin)] += fin
    if p['efectos']:
        rng = np.random.default_rng(3)
        for s in cambios:
            L = int(.55 * SR); r = rng.standard_normal((L, 2)); f = np.fft.rfft(r, axis=0); w = np.fft.rfftfreq(L, 1 / SR)
            f *= np.exp(-((np.log2(np.maximum(w, 1) / 1500)) ** 2) / 1.6)[:, None]; r = np.fft.irfft(f, L, axis=0)
            env = np.interp(np.arange(L) / L, [0, .62, 1], [0, 1, 0]) ** 2.2; r *= env[:, None] / np.abs(r).max() * .10
            a = int((s - .36) * SR)
            if a > 0: y[a:a + L] += r[:max(0, len(y) - a)]
    y = y[:int(segundos * SR)]; m = int(.7 * SR); y[-m:] *= (np.cos(np.linspace(0, np.pi, m)) * .5 + .5)[:, None]
    return y


def guardar_wav(y, ruta):
    d = (np.clip(y, -.999, .999) * 32767).astype('<i2').tobytes()
    orden = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-']
    subprocess.run(orden + [ruta], input=d, check=True)
    ajuste = -15.0 - medir(ruta)['volumen']  # todas las publicaciones salen con el mismo volumen
    subprocess.run(orden + ['-af', f'volume={ajuste:.2f}dB,alimiter=limit=0.82:level=0', ruta], input=d, check=True)


def medir(ruta):
    e = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', ruta, '-vn', '-af', 'silencedetect=n=-45dB:d=1.2,ebur128=peak=true',
                        '-f', 'null', '-'], capture_output=True, text=True).stderr
    fin = e[e.rfind('Summary:'):]
    v = lambda k: float(m.group(1)) if (m := re.search(k + r':\s+(-?[\d.]+|-inf)', fin)) and m.group(1) != '-inf' else -99.0
    return dict(volumen=v('I'), pico=v('Peak'), silencios=[round(float(s), 1) for s in re.findall(r'silence_start: (-?[\d.]+)', e)])


def datos(ruta):
    j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', ruta], capture_output=True, text=True, check=True).stdout)
    v = next((s for s in j['streams'] if s['codec_type'] == 'video'), None); a = next((s for s in j['streams'] if s['codec_type'] == 'audio'), None)
    return v, a, float(j['format']['duration'])


def musicar(entrada, salida, nombre):
    p = pieza(nombre); v, a, dur = datos(entrada)
    con_voz = bool(a) and medir(entrada)['volumen'] > -45
    tmp = salida + '.musica.wav'; guardar_wav(banda(p, dur), tmp)
    if con_voz:
        f = ('[0:a]aresample=44100,loudnorm=I=-15:TP=-1.5:LRA=11,aresample=44100,asplit[v1][v2];[1:a]volume=-13dB[m];'
             '[m][v2]sidechaincompress=threshold=0.03:ratio=5:attack=40:release=500[mb];'
             '[v1][mb]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.80:level=0[a]')
    else:
        f = '[1:a]anull[a]'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', entrada, '-i', tmp, '-filter_complex', f, '-map', '0:v', '-map', '[a]',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', str(SR), '-t', f'{dur:.3f}', '-movflags', '+faststart', salida], check=True)
    os.remove(tmp); print(salida, '· música:', nombre, '· con voz' if con_voz else '· sin voz'); comprobar([salida])


def comprobar(rutas):
    mal = 0
    for r in rutas:
        v, a, dur = datos(r); fallos = []
        if not a: fallos.append('no tiene pista de sonido')
        s = medir(r) if a else dict(volumen=-99, pico=-99, silencios=[])
        if not -18 <= s['volumen'] <= -13: fallos.append(f"volumen {s['volumen']} LUFS (debe estar entre -18 y -13)")
        if s['pico'] > -0.8: fallos.append(f"picos demasiado altos ({s['pico']} dB)")
        if [x for x in s['silencios'] if x < dur - 2.5]: fallos.append(f"silencios en los segundos {s['silencios']}")
        if (v['width'], v['height']) != (1080, 1920): fallos.append(f"tamaño {v['width']}x{v['height']} (debe ser 1080x1920)")
        if v['codec_name'] != 'h264' or (a and a['codec_name'] != 'aac'): fallos.append('códec no admitido (H.264 + AAC)')
        if not 5 <= dur <= 90: fallos.append(f'dura {dur:.0f} s (entre 5 y 90)')
        print(('SONIDO OK' if not fallos else 'REVISAR') + f" · {os.path.basename(r)} · {dur:.1f} s · {s['volumen']} LUFS" + (' · ' + '; '.join(fallos) if fallos else ''))
        mal += bool(fallos)
    if mal: sys.exit(1)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['catalogo']:
        for p in catalogo().values(): print(f"- {p['pieza']} ({p['bpm']} ppm). {p['caracter']}\n    Para: {p['para']}\n    No:   {p['no_para']}")
    elif a[:1] == ['musicar'] and '--pieza' in a and len(a) >= 5:
        musicar(a[1], a[2], a[a.index('--pieza') + 1])
    elif a[:1] == ['comprobar'] and len(a) > 1:
        comprobar(a[1:])
    else:
        sys.exit(__doc__)
