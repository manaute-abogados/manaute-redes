"""Compone y graba la fonoteca propia de MANAUTE (marca/musica/).

Solo hace falta para crear piezas NUEVAS: el director de sonido usa las que ya están grabadas.

Uso:
    python3 herramientas/componer_musica.py RUTA_VSCO CARPETA_SALIDA [pieza ...]

Origen de todo lo que suena (ver marca/musica/LICENCIA.md):
- Composición: original, escrita nota a nota en este archivo para el despacho. No imita ni cita ninguna obra.
- Instrumentos: grabaciones de «VSCO 2 Community Edition» (Versilian Studios), licencia CC0 1.0.
    git clone https://github.com/sgossner/VSCO-2-CE && git checkout SFZ
"""
import json, math, os, re, subprocess, sys
import warnings
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt

warnings.filterwarnings('ignore', category=wavfile.WavFileWarning)

SR = 44100
EQ = [-5, -4.5, -2, 0, 4, 8, 9, 6, 0]
VSCO, SALIDA = sys.argv[1], sys.argv[2]
NOTAS = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7,
         'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}


def m(nombre):
    """'C4' -> 60"""
    g = re.match(r'([A-G][#b]?)(-?\d)$', nombre)
    return NOTAS[g.group(1)] + 12 * (int(g.group(2)) + 1)


def filtro(x, tipo, f, orden=2):
    return sosfilt(butter(orden, f, tipo, fs=SR, output='sos'), x, axis=0)


def leer_wav(ruta):
    sr, x = wavfile.read(ruta)
    x = x.astype(np.float64) / (np.iinfo(x.dtype).max if x.dtype.kind == 'i' else 1.0)
    if x.ndim == 1:
        x = np.column_stack([x, x])
    x = x[:, :2]
    if sr != SR:
        g = math.gcd(sr, SR); x = resample_poly(x, SR // g, sr // g, axis=0)
    return x


class Instrumento:
    """Reproductor mínimo de instrumentos SFZ: afina, recorta el silencio inicial e iguala volúmenes."""
    def __init__(self, sfz, recortar=True, seg=6.0, capa=0, octava=0):
        self.capa = capa  # capa>0: elige grabaciones tocadas más fuerte (más brillo) sin subir el volumen
        txt = open(os.path.join(VSCO, sfz), encoding='latin-1').read()
        base = re.search(r'default_path=(.+)', txt).group(1).strip().replace('\\', '/')
        self.reg, grupo = [], {}
        for trozo in re.split(r'(?=<(?:region|group|global)>)', txt):
            op = dict(re.findall(r'(\w+)=([^\r\n]+?)(?=\s+\w+=|\s*[\r\n]|$)', trozo))
            if trozo.startswith('<group>'):
                grupo = op
            elif trozo.startswith('<region>'):
                op = {**grupo, **op}
                key = op.get('key')
                a = lambda k, d: int(re.sub(r'\D', '', op.get(k, key or str(d))) or d)
                self.reg.append(dict(f=os.path.join(VSCO, base, op['sample'].strip().replace('\\', '/')),
                                     c=a('pitch_keycenter', 60) + 12 * octava, lv=int(op.get('lovel', 0)), hv=int(op.get('hivel', 127))))
        self.reg = [r for r in self.reg if os.path.exists(r['f'])]
        assert self.reg, sfz
        self.recortar, self.seg, self.cache, self.desafin = recortar, seg, {}, {}

    def muestra(self, r):
        if r['f'] in self.cache:
            return self.cache[r['f']]
        x = leer_wav(r['f'])
        env = np.abs(x).max(axis=1); pico = env.max()
        ini = int(np.argmax(env > pico * (0.06 if self.recortar else 0.02)))
        x = x[max(0, ini - int(.004 * SR)):][:int(self.seg * SR)]
        x[:90] *= np.linspace(0, 1, 90)[:, None]
        rms = np.sqrt((x[:int(.5 * SR)] ** 2).mean()); x = x * (0.09 / rms)
        # afinación: pico espectral junto a la fundamental (o el 2.º armónico en graves)
        mono = x[int(.05 * SR):int(1.6 * SR)].mean(axis=1); N = 1 << 18
        esp = np.abs(np.fft.rfft(mono * np.hanning(len(mono)), N)); frec = np.fft.rfftfreq(N, 1 / SR)
        f0 = 440 * 2 ** ((r['c'] - 69) / 12); arm = 2 if f0 < 130 else 1
        s = (frec > arm * f0 * 2 ** (-55 / 1200)) & (frec < arm * f0 * 2 ** (55 / 1200))
        cents = 1200 * np.log2(frec[s][np.argmax(esp[s])] / (arm * f0)) if s.any() else 0.0
        self.desafin[os.path.basename(r['f'])] = round(float(cents), 1)
        self.cache[r['f']] = (x, cents if abs(cents) < 30 else 0.0)
        return self.cache[r['f']]

    def nota(self, n, vel, dur, rel=0.25, ataque=0.0):
        cv = min(126, vel + self.capa); cand = [r for r in self.reg if r['lv'] <= cv <= r['hv']] or self.reg
        r = min(cand, key=lambda r: abs(r['c'] - n))
        x, cents = self.muestra(r)
        paso = 2 ** ((n - r['c'] - cents / 100) / 12)
        L = min(int((dur + rel) * SR), int((len(x) - 2) / paso))
        pos = np.arange(L) * paso; i = pos.astype(int); fr = (pos - i)[:, None]
        y = x[i] * (1 - fr) + x[i + 1] * fr
        nr = min(int(rel * SR), L); y[-nr:] *= (np.cos(np.linspace(0, np.pi, nr)) * .5 + .5)[:, None]
        if ataque:
            na = min(int(ataque * SR), L); y[:na] *= (np.sin(np.linspace(0, np.pi / 2, na)) ** 2)[:, None]
        return y * (vel / 100) ** 1.5


class Golpe:
    def __init__(self, *archivos, seg=2.0, graves=None, agudos=None):
        self.x = []
        for a in archivos:
            x = leer_wav(os.path.join(VSCO, 'Percussion', a)); env = np.abs(x).max(axis=1)
            x = x[max(0, int(np.argmax(env > env.max() * .08)) - 80):][:int(seg * SR)]
            if graves: x = filtro(x, 'lowpass', graves)
            if agudos: x = filtro(x, 'highpass', agudos)
            x[-2000:] *= np.linspace(1, 0, len(x[-2000:]))[:, None]
            self.x.append(x / np.abs(x).max() * .5)
        self.k = 0

    def nota(self, vel):
        self.k += 1
        return self.x[self.k % len(self.x)] * (vel / 100) ** 1.5


class Pista:
    def __init__(self, seg): self.b = np.zeros((int((seg + 6) * SR), 2))

    def pon(self, t, y, g=1.0, pan=0.0):
        i = max(0, int(t * SR)); y = y[:len(self.b) - i]
        ang = (pan + 1) * np.pi / 4
        self.b[i:i + len(y)] += y * g * np.array([np.cos(ang), np.sin(ang)]) * 1.414


def sala(seg=1.9, brillo=5200):
    rng = np.random.default_rng(7); n = int(seg * SR)
    ir = rng.standard_normal((n, 2)) * np.exp(-6.9 * np.arange(n) / n)[:, None]
    ir = filtro(filtro(ir, 'lowpass', brillo, 1), 'highpass', 220, 1)
    pre = np.zeros((int(.018 * SR), 2)); ir[:400] *= np.linspace(0, 1, 400)[:, None]
    ir = np.vstack([pre, ir]); return ir / np.sqrt((ir ** 2).sum(axis=0))


class Obra:
    def __init__(self, bpm, compases, semilla):
        self.bpm, self.c = bpm, compases; self.t = 60 / bpm; self.seg = compases * 4 * self.t
        self.rng = np.random.default_rng(semilla); self.p = {}

    def pista(self, nombre, g, rev, pan=0.0):
        self.p[nombre] = dict(b=Pista(self.seg), g=g, rev=rev, pan=pan); return nombre

    def toca(self, pista, inst, nota, compas, tiempo, dur, vel, rel=.25, ataque=0., pan=None, soltura=.007):
        """compas desde 0, tiempo en negras, dur en negras"""
        n = m(nota) if isinstance(nota, str) else nota
        t = (compas * 4 + tiempo) * self.t + (abs(self.rng.normal(0, soltura)) if soltura else 0)
        v = float(np.clip(vel + self.rng.normal(0, 3), 8, 120))
        P = self.p[pista]
        P['b'].pon(t, inst.nota(n, v, dur * self.t, rel, ataque), 1.0, P['pan'] if pan is None else pan)

    def pega(self, pista, golpe, compas, tiempo, vel, pan=None):
        P = self.p[pista]; t = (compas * 4 + tiempo) * self.t + abs(self.rng.normal(0, .004))
        P['b'].pon(t, golpe.nota(vel + self.rng.normal(0, 4)), 1.0, P['pan'] if pan is None else pan)

    def mezcla(self, ruta, lufs=-16):
        n = int((self.seg + 3.0) * SR); seco = np.zeros((n, 2)); envio = np.zeros((n, 2))
        for q in self.p.values():
            x = q['b'].b[:n] * q['g']; seco += x; envio += x * q['rev']
        y = seco + np.column_stack([fftconvolve(envio[:, k], IR[:, k])[:n] for k in (0, 1)]) * .55
        y = ecualiza(filtro(y, 'highpass', 38))
        env = np.sqrt(np.maximum(sosfilt(butter(1, 6, fs=SR, output='sos'), (y ** 2).mean(axis=1)), 1e-12))
        umb = np.percentile(env, 75); gan = np.where(env > umb, (umb / env) ** .45, 1.0)
        y *= gan[:, None]; y /= np.abs(y).max() / .85
        y[-int(2.6 * SR):] *= (np.cos(np.linspace(0, np.pi, int(2.6 * SR))) * .5 + .5)[:, None]
        tmp = ruta + '.wav'; wavfile.write(tmp, SR, (y * 32767).astype(np.int16))
        # volumen en dos pasadas (sin bombeo)
        med = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', tmp, '-af', f'loudnorm=I={lufs}:TP=-1.5:LRA=11:print_format=json',
                              '-f', 'null', '-'], capture_output=True, text=True).stderr
        d = json.loads(med[med.rindex('{'):med.rindex('}') + 1])
        ln = (f"loudnorm=I={lufs}:TP=-1.5:LRA=11:measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}"
              f":measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true")
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-af', ln, '-ar', str(SR), '-c:a', 'aac', '-b:a', '192k',
                        '-map_metadata', '-1', '-metadata', f'title={os.path.basename(ruta)[:-4]}',
                        '-metadata', 'artist=Manaute Abogados (música original)', ruta], check=True)
        os.remove(tmp)


IR = sala()


def ecualiza(y):
    """Tono final pensado para el altavoz de un móvil: menos graves y más presencia."""
    f = np.fft.rfftfreq(len(y), 1 / SR)
    db = np.interp(np.log10(np.maximum(f, 20)), np.log10([20, 110, 260, 700, 1800, 3500, 8000, 14000, 20000]), EQ)
    return np.fft.irfft(np.fft.rfft(y, axis=0) * (10 ** (db / 20))[:, None], len(y), axis=0)


def acorde(*n): return [m(x) for x in n]


# ---------------------------------------------------------------- piezas
def serena():
    """Sobria y tranquila. Piano solo, después viola y chelo. Re mayor, 72."""
    o = Obra(72, 20, 11)
    pn = Instrumento('UprightPiano.sfz', capa=38); ce = Instrumento('CelloEnsSusVib-Quiet.sfz', False, 7); vi = Instrumento('ViolaEnsSusVib-Quiet.sfz', False, 7)
    o.pista('izq', .80, .30, -.18); o.pista('mel', 1.0, .42, .15); o.pista('chelo', .42, .5, .25); o.pista('viola', .30, .6, -.3)
    arm = [('D2', acorde('A2', 'D3', 'E3', 'F#3')), ('C#2', acorde('A2', 'E3', 'A3', 'E3')),
           ('B1', acorde('F#2', 'D3', 'A3', 'D3')), ('G1', acorde('D2', 'B2', 'F#3', 'B2')),
           ('F#1', acorde('D2', 'A2', 'F#3', 'A2')), ('E2', acorde('B2', 'E3', 'G3', 'D3')),
           ('A1', acorde('E2', 'A2', 'D3', 'E3')), ('A1', acorde('E2', 'A2', 'C#3', 'E3'))]
    mel = {0: [(0, 'F#4', 1.5), (1.5, 'E4', .5), (2, 'A4', 2)], 1: [(0, 'E4', 3), (3, 'D4', 1)],
           2: [(0, 'D4', 1.5), (1.5, 'E4', .5), (2, 'F#4', 2)], 3: [(0, 'B4', 2.5), (2.5, 'A4', .5), (3, 'F#4', 1)],
           4: [(0, 'A4', 3), (3, 'B4', 1)], 5: [(0, 'G4', 1.5), (1.5, 'F#4', .5), (2, 'E4', 2)],
           6: [(0, 'D4', 2), (2, 'E4', 2)], 7: [(0, 'E4', 3.5)]}
    ch = ['D3', 'C#3', 'B2', 'G2', 'F#2', 'E2', 'A2', 'A2']; vl = ['F#3', 'E3', 'D3', 'D3', 'D3', 'G3', 'D3', 'C#3']
    for c in range(20):
        k = c % 8
        if c == 19:
            for i, n in enumerate(['D2', 'A2', 'D3', 'F#3', 'A3', 'D4']): o.toca('izq', pn, n, c, i * .06, 4, 50, 1.4)
            o.toca('chelo', ce, 'D3', c, 0, 3.6, 60, 1.2, .6); o.toca('viola', vi, 'F#3', c, 0, 3.6, 60, 1.2, .6); break
        if c in (16, 17, 18): k = {16: 3, 17: 5, 18: 7}[c]
        bajo, cuerpo = arm[k]
        o.toca('izq', pn, bajo, c, 0, 3.8, 54, .5)
        for i in range(1, 8): o.toca('izq', pn, cuerpo[(i - 1) % 4], c, i * .5, 4 - i * .5, 38 + (3 if i == 4 else 0), .4)
        for t, n, d in mel[k]:
            o.toca('mel', pn, n, c, t, d + .3, 66 if c < 8 else 70, .5)
            if c >= 8 and t == 0: o.toca('mel', pn, m(n) + 12, c, t, d, 40, .6)
        if c >= 4:
            o.toca('chelo', ce, ch[k], c, 0, 3.95, 62, .5, .35); o.toca('viola', vi, vl[k], c, 0, 3.95, 58, .5, .4)
    return o


def cercana():
    """Cálida y amable. Piano, contrabajo pizzicato, arpa y pandereta muy suave. Fa mayor, 88."""
    o = Obra(88, 24, 22)
    pn = Instrumento('UprightPiano.sfz', capa=38); cb = Instrumento('ContrabassPizz.sfz'); ha = Instrumento('Harp.sfz'); va = Instrumento('ViolaEnsSusVib-Quiet.sfz', False, 7)
    sh = Golpe('Tamb1-Shake_v1_rr1_Sum.wav', 'Tamb1-Shake_v1_rr2_Sum.wav', seg=.35, agudos=2500); bd = Golpe('BDrumNewhit_v2_rr1_Sum.wav', 'BDrumNewhit_v2_rr2_Sum.wav', seg=.7, graves=300)
    o.pista('ac', .72, .30, -.12); o.pista('mel', .95, .38, .12); o.pista('bajo', .85, .10); o.pista('arpa', .55, .5, .35)
    o.pista('viola', .26, .6, -.35); o.pista('sh', .16, .25, .4); o.pista('bd', .60, .12)
    arm = [('F1', acorde('A2', 'C3', 'E3', 'G3'), 'C2'), ('A1', acorde('G2', 'C3', 'E3', 'G3'), 'E2'), ('A#1', acorde('A2', 'D3', 'F3', 'A3'), 'F2'), ('C2', acorde('G2', 'C3', 'E3', 'A3'), 'G1'),
           ('D2', acorde('A2', 'C3', 'F3', 'A3'), 'A1'), ('A#1', acorde('F2', 'A#2', 'D3', 'F3'), 'F2'), ('G1', acorde('F2', 'A#2', 'D3', 'F3'), 'D2'), ('C2', acorde('G2', 'A#2', 'D3', 'E3'), 'G1')]
    mel = {0: [(.5, 'C5', .5), (1, 'A4', 1), (2.5, 'G4', .5), (3, 'A4', 1)], 1: [(0, 'C5', 1.5), (2, 'G4', 2)],
           2: [(.5, 'D5', .5), (1, 'C5', 1), (2.5, 'A4', .5), (3, 'F4', 1)], 3: [(0, 'G4', 3)],
           4: [(.5, 'A4', .5), (1, 'C5', 1), (2.5, 'D5', .5), (3, 'F5', 1)], 5: [(0, 'D5', 1.5), (2, 'A#4', 2)],
           6: [(.5, 'A4', .5), (1, 'A#4', 1), (2.5, 'A4', .5), (3, 'G4', 1)], 7: [(0, 'E4', 1.5), (2, 'G4', 1.5)]}
    vl = ['A3', 'G3', 'F3', 'E3', 'F3', 'F3', 'D3', 'E3']
    for c in range(24):
        k = c % 8
        if c == 23:
            for i, n in enumerate(['F1', 'C2', 'A2', 'C3', 'E3', 'G3', 'A4']): o.toca('ac', pn, n, c, i * .05, 4, 56, 1.4)
            o.toca('bajo', cb, 'F1', c, 0, 3, 70); o.toca('viola', va, 'A3', c, 0, 3.6, 60, 1.2, .5); break
        bajo, cuerpo, b2 = arm[k]
        for t, d, v in ((0, 1.4, 56), (1.5, 1.0, 46), (2.5, 1.4, 50)):
            for n in cuerpo: o.toca('ac', pn, n, c, t, d, v, .3, soltura=.010)
        if c >= 2 or True: o.toca('bajo', cb, bajo, c, 0, 1.6, 80); o.toca('bajo', cb, b2, c, 2.5, 1.0, 66)
        for t, n, d in mel[k]: o.toca('mel', pn, n, c, t, d + .2, 74, .4)
        if c >= 4:
            o.pega('bd', bd, c, 0, 70); o.pega('bd', bd, c, 2.5, 52)
            for i in range(8): o.pega('sh', sh, c, i * .5, 72 if i % 4 == 2 else 44)
        if c >= 8:
            for i, n in enumerate(cuerpo): o.toca('arpa', ha, n + 12, c, 2 + i * .25, 2.2, 56, .5)
        if c >= 12: o.toca('viola', va, vl[k], c, 0, 3.95, 60, .5, .35)
    return o


def positiva():
    """Alegre y ligera. Marimba, cuerdas en pizzicato, palmas de pandereta y campanillas. Sol mayor, 108."""
    o = Obra(108, 32, 33)
    ma = Instrumento('Marimba.sfz'); vp = Instrumento('ViolinEnsPizz.sfz'); ap = Instrumento('ViolaEnsPizz.sfz'); cb = Instrumento('ContrabassPizz.sfz'); gl = Instrumento('Glockenspiel.sfz', octava=1); pn = Instrumento('UprightPiano.sfz', capa=38)
    tb = Golpe('Tamb1-Hit_v1_rr1_Sum.wav', 'Tamb1-Hit_v1_rr2_Sum.wav', seg=.5, agudos=900); sh = Golpe('Tamb1-Shake_v1_rr1_Sum.wav', 'Tamb1-Shake_v1_rr2_Sum.wav', seg=.3, agudos=2500)
    bd = Golpe('BDrumNewhit_v3_rr1_Sum.wav', 'BDrumNewhit_v3_rr2_Sum.wav', seg=.6, graves=400)
    o.pista('mar', .70, .28, -.2); o.pista('pizz', .62, .32, .25); o.pista('viola', .45, .3, -.35); o.pista('bajo', .85, .08); o.pista('glock', .20, .5, .3); o.pista('pn', .45, .3, .05)
    o.pista('tb', .20, .3, .15); o.pista('sh', .13, .2, -.3); o.pista('bd', .70, .1)
    arm = [('G1', 'D2', ['G3', 'B3', 'D4', 'B3', 'G4', 'D4', 'B3', 'D4']), ('F#1', 'D2', ['F#3', 'A3', 'D4', 'A3', 'F#4', 'D4', 'A3', 'D4']),
           ('E1', 'B1', ['G3', 'B3', 'E4', 'B3', 'G4', 'E4', 'B3', 'D4']), ('C2', 'G1', ['G3', 'C4', 'E4', 'C4', 'G4', 'E4', 'C4', 'D4']),
           ('G1', 'D2', ['G3', 'B3', 'D4', 'B3', 'A4', 'D4', 'B3', 'D4']), ('B1', 'F#1', ['F#3', 'B3', 'D4', 'B3', 'F#4', 'D4', 'B3', 'D4']),
           ('C2', 'G1', ['G3', 'C4', 'E4', 'C4', 'G4', 'E4', 'C4', 'E4']), ('D2', 'A1', ['F#3', 'A3', 'D4', 'A3', 'F#4', 'E4', 'D4', 'A3'])]
    mel = {0: [(0, 'D5', 1), (1, 'B4', .5), (1.5, 'D5', 1), (2.5, 'G5', 1.5)], 1: [(0, 'F#5', 1), (1.5, 'D5', .5), (2, 'A4', 2)],
           2: [(0, 'B4', 1), (1, 'D5', .5), (1.5, 'E5', 1), (2.5, 'D5', 1.5)], 3: [(0, 'E5', 1), (1.5, 'C5', .5), (2, 'G4', 2)],
           4: [(0, 'D5', 1), (1, 'B4', .5), (1.5, 'D5', 1), (2.5, 'A5', 1.5)], 5: [(0, 'F#5', 1.5), (1.5, 'D5', .5), (2, 'B4', 2)],
           6: [(0, 'C5', .5), (.5, 'D5', .5), (1, 'E5', 1), (2, 'G5', 2)], 7: [(0, 'F#5', 1.5), (1.5, 'E5', .5), (2, 'D5', 2)]}
    for c in range(32):
        k = c % 8
        if c == 31:
            for n in ('G1', 'G2', 'D3', 'B3', 'G4'): o.toca('pn', pn, n, c, 0, 3, 72, 1.2)
            o.toca('bajo', cb, 'G1', c, 0, 3, 90); o.toca('mar', ma, 'G4', c, 0, 2, 80, .5); o.toca('glock', gl, 'G6', c, 0, 3, 70, .8); o.pega('bd', bd, c, 0, 80); o.pega('tb', tb, c, 0, 80); break
        bajo, b2, dib = arm[k]
        for i, n in enumerate(dib): o.toca('mar', ma, n, c, i * .5, .6, (76, 52, 60, 50, 72, 54, 58, 50)[i], .2)
        o.toca('bajo', cb, bajo, c, 0, 1.2, 86); o.toca('bajo', cb, bajo, c, 1.5, .5, 62); o.toca('bajo', cb, b2, c, 2.5, 1.0, 74)
        o.pega('bd', bd, c, 0, 78); o.pega('bd', bd, c, 2.5, 60)
        pleno = c >= 4 and not 16 <= c < 20
        if pleno:
            o.pega('tb', tb, c, 1, 74); o.pega('tb', tb, c, 3, 80)
            for i in range(8): o.pega('sh', sh, c, i * .5, 60 if i % 2 else 40)
        for t in (.5, 1.5, 2, 3.5): 
            for n in (dib[1], dib[2]): o.toca('viola', ap, n, c, t, .4, 58, .15)
        if c >= 2:
            for t, n, d in mel[k]:
                o.toca('pizz', vp, n, c, t, d, 80, .2)
                if c >= 8 and not 16 <= c < 20: o.toca('glock', gl, m(n) + 12, c, t, d, 52, .6)
        if c >= 8 and not 16 <= c < 20:
            for t in (0, 1.5, 3):
                for n in (dib[0], dib[1], dib[2]): o.toca('pn', pn, n, c, t, .8, 54, .2)
    return o


def dinamica():
    """Con pulso, para plazos y fechas. Cuerdas en pizzicato, piano y bombo. La menor, 116."""
    o = Obra(116, 32, 44)
    vp = Instrumento('ViolinEnsPizz.sfz'); ap = Instrumento('ViolaEnsPizz.sfz'); cp = Instrumento('CelloEnsPizz.sfz'); cb = Instrumento('ContrabassPizz.sfz'); pn = Instrumento('UprightPiano.sfz', capa=38)
    ce = Instrumento('CelloEnsSusVib.sfz', False, 6); vs = Instrumento('ViolinEnsSusVib-Quiet.sfz', False, 6)
    bd = Golpe('BDrumNewhit_v4_rr1_Sum.wav', 'BDrumNewhit_v4_rr2_Sum.wav', seg=.5, graves=350); cl = Golpe('Claves1_Hit_v1_rr1_Sum.wav', 'Claves1_Hit_v1_rr2_Sum.wav', seg=.4)
    sh = Golpe('Tamb1-Shake_v1_rr1_Sum.wav', 'Tamb1-Shake_v1_rr2_Sum.wav', seg=.25, agudos=3000)
    o.pista('vp', .55, .3, .3); o.pista('ap', .62, .28, -.25); o.pista('cp', .7, .2, .1); o.pista('bajo', .85, .08); o.pista('pn', .75, .32, 0); o.pista('ce', .28, .5, .2); o.pista('vs', .24, .6, -.2)
    o.pista('bd', .72, .1); o.pista('cl', .10, .4, .4); o.pista('sh', .15, .2, -.35)
    arm = [('A1', 'A2', ['E3', 'A3', 'C4', 'A3']), ('F1', 'F2', ['F3', 'A3', 'C4', 'A3']), ('C2', 'C2', ['E3', 'G3', 'C4', 'G3']), ('G1', 'G2', ['D3', 'G3', 'B3', 'G3']),
           ('A1', 'A2', ['E3', 'A3', 'C4', 'A3']), ('F1', 'F2', ['F3', 'A3', 'C4', 'A3']), ('D2', 'D2', ['F3', 'A3', 'D4', 'A3']), ('G1', 'G2', ['D3', 'G3', 'B3', 'D4'])]
    mel = {0: [(0, 'E5', 1.5), (1.5, 'C5', .5), (2, 'D5', 1), (3, 'E5', 1)], 1: [(0, 'C5', 2.5), (3, 'A4', 1)], 2: [(0, 'G4', 1.5), (1.5, 'C5', .5), (2, 'E5', 2)], 3: [(0, 'D5', 3)],
           4: [(0, 'E5', 1.5), (1.5, 'G5', .5), (2, 'E5', 1), (3, 'D5', 1)], 5: [(0, 'C5', 2.5), (3, 'D5', 1)], 6: [(0, 'F5', 1.5), (1.5, 'E5', .5), (2, 'D5', 2)], 7: [(0, 'B4', 1.5), (2, 'D5', 1.5)]}
    sv = ['C5', 'A4', 'G4', 'G4', 'C5', 'A4', 'A4', 'B4']
    for c in range(32):
        k = c % 8
        if c == 31:
            for n in ('A1', 'A2', 'E3', 'A3', 'C4', 'E4'): o.toca('pn', pn, n, c, 0, 3.2, 78, 1.2)
            o.toca('bajo', cb, 'A1', c, 0, 3, 95); o.toca('ce', ce, 'A2', c, 0, 3, 70, 1.0, .1); o.pega('bd', bd, c, 0, 90); break
        bajo, oct_, ar = arm[k]
        for i in range(8):
            o.toca('ap', ap, ar[i % 4], c, i * .5, .4, 78 if i % 4 == 0 else 58, .15)
            o.toca('cp', cp, oct_, c, i * .5, .4, 80 if i in (0, 3, 6) else 46, .15)
            if c >= 4: o.pega('sh', sh, c, i * .5, 58 if i % 2 else 38)
        o.toca('bajo', cb, bajo, c, 0, 1.4, 90); o.toca('bajo', cb, bajo, c, 1.5, 1.4, 70); o.toca('bajo', cb, bajo, c, 3, .9, 74)
        o.pega('bd', bd, c, 0, 84)
        if c >= 2: o.pega('bd', bd, c, 2, 70)
        if c >= 4: o.pega('bd', bd, c, 1, 50); o.pega('bd', bd, c, 3, 58); o.pega('cl', cl, c, 1.5, 60); o.pega('cl', cl, c, 3, 54)
        for t, n, d in mel[k]:
            if c >= 1: o.toca('pn', pn, n, c, t, d + .15, 76, .35); o.toca('pn', pn, m(n) - 12, c, t, d, 58, .35)
            if c >= 8: o.toca('vp', vp, n, c, t, .6, 70, .2)
        if c >= 8: o.toca('ce', ce, oct_, c, 0, 3.95, 66, .35, .12)
        if c >= 16: o.toca('vs', vs, sv[k], c, 0, 3.95, 64, .4, .3)
    return o


def actualidad():
    """Neutra e informativa. Piano con pulso, marimba y contrabajo. Do mayor, 100."""
    o = Obra(100, 28, 55)
    pn = Instrumento('UprightPiano.sfz', capa=38); ma = Instrumento('Marimba.sfz'); cb = Instrumento('ContrabassPizz.sfz'); ce = Instrumento('CelloEnsSusVib-Quiet.sfz', False, 7); vp = Instrumento('ViolinEnsPizz.sfz')
    bd = Golpe('BDrumNewhit_v3_rr1_Sum.wav', 'BDrumNewhit_v3_rr2_Sum.wav', seg=.6, graves=350); sh = Golpe('Tamb1-Shake_v1_rr1_Sum.wav', 'Tamb1-Shake_v1_rr2_Sum.wav', seg=.3, agudos=2800)
    o.pista('pn', .80, .28, -.1); o.pista('mel', .95, .36, .12); o.pista('mar', .42, .3, .35); o.pista('bajo', .85, .08); o.pista('ce', .28, .55, -.25); o.pista('bd', .62, .1); o.pista('sh', .14, .2, -.35); o.pista('vp', .35, .35, .3)
    arm = [('C2', acorde('G3', 'C4', 'D4')), ('C2', acorde('G3', 'C4', 'E4')), ('F1', acorde('A3', 'C4', 'E4')), ('F1', acorde('A3', 'C4', 'D4')),
           ('A1', acorde('G3', 'C4', 'E4')), ('G1', acorde('G3', 'B3', 'D4')), ('F1', acorde('F3', 'A3', 'C4')), ('G1', acorde('G3', 'B3', 'D4'))]
    mel = {0: [(0, 'G4', .5), (.5, 'C5', 1), (1.5, 'D5', 1), (2.5, 'E5', 1.5)], 1: [(1, 'D5', .5), (1.5, 'C5', 1), (2.5, 'G4', 1.5)], 2: [(0, 'A4', .5), (.5, 'C5', 1), (1.5, 'E5', 1), (2.5, 'D5', 1.5)], 3: [(1, 'C5', .5), (1.5, 'A4', 2)],
           4: [(0, 'C5', .5), (.5, 'E5', 1), (1.5, 'G5', 1), (2.5, 'E5', 1.5)], 5: [(0, 'D5', 1.5), (2, 'B4', 2)], 6: [(0, 'A4', .5), (.5, 'C5', 1), (1.5, 'D5', 1), (2.5, 'C5', 1.5)], 7: [(0, 'D5', 1.5), (2, 'G4', 1.5)]}
    cl = ['C3', 'C3', 'A2', 'A2', 'C3', 'B2', 'A2', 'G2']
    for c in range(28):
        k = c % 8
        if c == 27:
            for n in ('C2', 'G2', 'E3', 'G3', 'C4', 'D4', 'G4'): o.toca('pn', pn, n, c, 0, 3.4, 64, 1.3)
            o.toca('bajo', cb, 'C2', c, 0, 3, 86); o.toca('ce', ce, 'C3', c, 0, 3.4, 60, 1.0, .3); o.pega('bd', bd, c, 0, 76); break
        if c >= 24: k = {24: 6, 25: 5, 26: 7}[c]
        bajo, cu = arm[k]
        for i in range(8):
            for n in cu: o.toca('pn', pn, n, c, i * .5, .42, (62, 42, 48, 58, 44, 42, 56, 44)[i], .12, soltura=.005)
        o.toca('bajo', cb, bajo, c, 0, 1.4, 88); o.toca('bajo', cb, bajo, c, 1.5, 1.4, 70); o.toca('bajo', cb, bajo, c, 3, .9, 66)
        o.pega('bd', bd, c, 0, 78)
        if c >= 2: o.pega('bd', bd, c, 2.5, 60)
        if c >= 4:
            for i in range(8): o.pega('sh', sh, c, i * .5, 60 if i % 4 == 2 else 40)
        for t, n, d in mel[k]:
            o.toca('mel', pn, n, c, t, d + .1, 78, .35)
            if c >= 8: o.toca('vp', vp, m(n) - 12, c, t, .6, 66, .2)
        if c >= 8:
            for i, n in enumerate((cu[0], cu[2], cu[1], cu[2])): o.toca('mar', ma, n + 12, c, i + .5, .6, 58, .3)
        if c >= 4: o.toca('ce', ce, cl[k], c, 0, 3.95, 60, .45, .35)
    return o


PIEZAS = dict(serena=serena, cercana=cercana, positiva=positiva, dinamica=dinamica, actualidad=actualidad)

if __name__ == '__main__':
    os.makedirs(SALIDA, exist_ok=True)
    for nombre in (sys.argv[3:] or PIEZAS):
        o = PIEZAS[nombre](); ruta = os.path.join(SALIDA, f'manaute-{nombre}.m4a'); o.mezcla(ruta)
        print(nombre, o.bpm, 'ppm', round(o.seg, 1), 's', ruta)
