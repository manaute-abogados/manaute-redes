"""Comprueba y ordena el contenido de la pantalla del escaparate (pantalla/pantalla.json).

Uso:
    python3 herramientas/actualizar_pantalla.py

Hace tres cosas:
  1. Quita las diapositivas cuya fecha «hasta» ya ha pasado.
  2. Comprueba que cada mitad es válida y que las imágenes y vídeos existen en el repositorio.
  3. Copia el contenido dentro de pantalla/index.html (copia de reserva para cuando no hay internet).
Si encuentra un error, lo dice y no guarda nada.
"""
import json, os, re, sys
from datetime import datetime, timedelta, timezone

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PANTALLA = os.path.join(BASE, 'pantalla')
JSON = os.path.join(PANTALLA, 'pantalla.json')
HTML = os.path.join(PANTALLA, 'index.html')
BLOQUES = {'marca', 'servicios', 'quienes', 'instagram', 'contacto', 'tiempo-hoy', 'tiempo-dias'}


def hoy_madrid():
    u = datetime.now(timezone.utc)
    return (u + timedelta(hours=1)).strftime('%Y-%m-%d')  # basta con la fecha; el cambio de hora no afecta


def revisar_mitad(m, donde, errores):
    tipos = [k for k in ('imagen', 'video', 'bloque', 'texto') if k in m]
    if len(tipos) != 1:
        errores.append('%s: debe tener exactamente uno de imagen, video, bloque o texto' % donde); return
    t = tipos[0]
    if t in ('imagen', 'video'):
        ruta = os.path.normpath(os.path.join(PANTALLA, m[t]))
        if not os.path.isfile(ruta):
            errores.append('%s: no existe el archivo %s' % (donde, m[t]))
    elif t == 'bloque' and m[t] not in BLOQUES:
        errores.append('%s: bloque desconocido «%s»' % (donde, m[t]))
    elif t == 'texto':
        x = m[t]
        if not (x.get('titulo') or x.get('lista') or x.get('cuerpo')):
            errores.append('%s: texto sin titulo, lista ni cuerpo' % donde)
        for campo in ('titulo', 'antetitulo', 'cuerpo', 'pie', 'fuente'):
            if re.search(r'\d %|\d €', str(x.get(campo, ''))):
                errores.append('%s: usa espacio de no separación en «%s» (1.500 €, 10 %%)' % (donde, campo))


def main():
    cfg = json.load(open(JSON, encoding='utf-8'))
    hoy = hoy_madrid()
    antes = len(cfg['diapositivas'])
    cfg['diapositivas'] = [s for s in cfg['diapositivas'] if not s.get('hasta') or s['hasta'] >= hoy]
    quitadas = antes - len(cfg['diapositivas'])
    errores = []
    for i, s in enumerate(cfg['diapositivas'], 1):
        for lado in ('izq', 'der'):
            if lado not in s:
                errores.append('diapositiva %d: falta «%s»' % (i, lado))
            else:
                revisar_mitad(s[lado], 'diapositiva %d (%s)' % (i, lado), errores)
        for f in ('desde', 'hasta'):
            if f in s and not re.fullmatch(r'\d{4}-\d{2}-\d{2}', s[f]):
                errores.append('diapositiva %d: fecha «%s» mal escrita (AAAA-MM-DD)' % (i, f))
    if errores:
        print('ERRORES, no se guarda nada:'); print('\n'.join(' - ' + e for e in errores)); return 1
    texto = json.dumps(cfg, ensure_ascii=False, indent=2) + '\n'
    open(JSON, 'w', encoding='utf-8').write(texto)
    html = open(HTML, encoding='utf-8').read()
    nuevo, n = re.subn(r'var RESERVA = .*?;\nvar QR_INSTAGRAM',
                       lambda _: 'var RESERVA = ' + json.dumps(cfg, ensure_ascii=False) + ';\nvar QR_INSTAGRAM',
                       html, count=1, flags=re.S)
    if n != 1:
        print('ERROR: no encuentro la copia de reserva en index.html'); return 1
    open(HTML, 'w', encoding='utf-8').write(nuevo)
    print('Pantalla correcta: %d diapositivas (%d caducadas quitadas).' % (len(cfg['diapositivas']), quitadas))
    return 0


if __name__ == '__main__':
    sys.exit(main())
