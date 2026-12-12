"""Descarga de AEMET OpenData la previsión de Arahal y escribe pantalla/tiempo.json.

Lo ejecuta cada hora la acción de GitHub .github/workflows/tiempo.yml.
La clave de AEMET va en el secreto del repositorio AEMET_API_KEY (nunca en un archivo:
el repositorio es público). La clave caduca a los 3 meses: si falla, la pantalla
deja de mostrar el tiempo sola (ver index.html) y basta con pedir una clave nueva.

Uso local (para probar con datos ya descargados):
    python3 herramientas/tiempo_aemet.py --prueba diaria.json horaria.json
"""
import json, os, sys, time, urllib.request
from datetime import datetime, timedelta, timezone

MUNICIPIO = '41011'  # Arahal (código INE)
BASE = 'https://opendata.aemet.es/opendata/api/prediccion/especifica/municipio/'
SALIDA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'pantalla', 'tiempo.json')
DIAS = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']


def ahora_madrid():
    """Hora oficial peninsular sin depender de zoneinfo (último domingo de marzo/octubre)."""
    u = datetime.now(timezone.utc)
    def ultimo_domingo(mes):
        d = datetime(u.year, mes, 31 if mes in (3, 10) else 30, 1, tzinfo=timezone.utc)
        return d - timedelta(days=(d.weekday() + 1) % 7)
    verano = ultimo_domingo(3) <= u < ultimo_domingo(10)
    return (u + timedelta(hours=2 if verano else 1)).replace(tzinfo=None)


def bajar(url, clave=None, intentos=3):
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, headers={'api_key': clave} if clave else {})
            with urllib.request.urlopen(req, timeout=30) as r:
                bruto = r.read()
            try:
                return json.loads(bruto.decode('utf-8'))
            except UnicodeDecodeError:
                return json.loads(bruto.decode('latin-1'))  # AEMET suele servir ISO-8859-15
        except Exception as e:
            if i == intentos - 1:
                raise
            time.sleep(10)


def pedir(tipo, clave):
    meta = bajar(BASE + tipo + '/' + MUNICIPIO, clave)
    if str(meta.get('estado')) != '200' or not meta.get('datos'):
        raise RuntimeError('AEMET respondió: %s %s' % (meta.get('estado'), meta.get('descripcion')))
    return bajar(meta['datos'])


def icono(codigo):
    c = str(codigo or '').rstrip('n')
    noche = str(codigo or '').endswith('n')
    try:
        n = int(c)
    except ValueError:
        return 'nubes'
    if n == 11: return 'luna' if noche else 'sol'
    if n in (12, 13, 17): return 'luna-nubes' if noche else 'sol-nubes'
    if 14 <= n <= 16: return 'nubes'
    if 51 <= n <= 54 or 61 <= n <= 64: return 'tormenta'
    if 33 <= n <= 36 or 71 <= n <= 74: return 'nieve'
    if 23 <= n <= 26 or 43 <= n <= 46: return 'lluvia'
    if n >= 81: return 'niebla'
    return 'nubes'


def entero(v):
    try:
        return int(round(float(v)))
    except (TypeError, ValueError):
        return None


def periodo(lista, preferidos):
    """Primer elemento con valor entre los periodos preferidos (p. ej. '00-24', '12-24')."""
    for p in preferidos:
        for x in lista or []:
            if x.get('periodo', '00-24') == p and str(x.get('value', '')).strip() != '':
                return x
    for x in lista or []:
        if str(x.get('value', '')).strip() != '':
            return x
    return {}


def construir(diaria, horaria, ahora):
    hoy_txt = ahora.strftime('%Y-%m-%d')
    dias = diaria[0]['prediccion']['dia']
    horas = horaria[0]['prediccion']['dia']

    # Lo actual: la previsión horaria de AEMET para la hora en curso (Arahal no tiene estación propia).
    hora = '%02d' % ahora.hour
    dh = next((d for d in horas if d.get('fecha', '').startswith(hoy_txt)), horas[0])
    temp = next((x for x in dh.get('temperatura', []) if x.get('periodo') == hora), None)
    cielo = next((x for x in dh.get('estadoCielo', []) if x.get('periodo') == hora), None)
    if temp is None:  # si la hora no está, la más cercana
        temp = min(dh.get('temperatura', []), key=lambda x: abs(int(x['periodo']) - ahora.hour))
    if cielo is None:
        cielo = min(dh.get('estadoCielo', []), key=lambda x: abs(int(x['periodo']) - ahora.hour))

    d0 = next((d for d in dias if d.get('fecha', '').startswith(hoy_txt)), dias[0])
    resultado = {
        'fuente': 'AEMET',
        'actualizado': ahora.strftime('%Y-%m-%dT%H:%M'),
        'hoy': {
            'temp': entero(temp.get('value')),
            'estado': cielo.get('descripcion') or '',
            'icono': icono(cielo.get('value')),
            'max': entero(d0['temperatura'].get('maxima')),
            'min': entero(d0['temperatura'].get('minima')),
        },
        'dias': [],
    }
    for d in dias:
        f = d.get('fecha', '')[:10]
        if f <= hoy_txt:
            continue
        cie = periodo(d.get('estadoCielo'), ['00-24', '12-24', '12-18'])
        llu = periodo(d.get('probPrecipitacion'), ['00-24', '12-24', '12-18'])
        fecha = datetime.strptime(f, '%Y-%m-%d')
        resultado['dias'].append({
            'dia': DIAS[fecha.weekday()],
            'estado': cie.get('descripcion') or '',
            'icono': icono(cie.get('value')),
            'max': entero(d['temperatura'].get('maxima')),
            'min': entero(d['temperatura'].get('minima')),
            'lluvia': entero(llu.get('value')) or 0,
        })
        if len(resultado['dias']) == 4:
            break
    if resultado['hoy']['temp'] is None or not resultado['dias']:
        raise RuntimeError('Datos de AEMET incompletos')
    return resultado


def main():
    if len(sys.argv) == 4 and sys.argv[1] == '--prueba':
        diaria, horaria = json.load(open(sys.argv[2])), json.load(open(sys.argv[3]))
    else:
        clave = os.environ.get('AEMET_API_KEY', '').strip()
        if not clave:
            print('Falta el secreto AEMET_API_KEY: no se actualiza el tiempo.')
            return 0
        diaria, horaria = pedir('diaria', clave), pedir('horaria', clave)
    datos = construir(diaria, horaria, ahora_madrid())
    with open(SALIDA, 'w', encoding='utf-8') as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('Tiempo actualizado:', datos['hoy'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
