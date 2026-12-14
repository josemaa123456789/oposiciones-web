#!/usr/bin/env python3
"""Descarga del BOE (datos abiertos) la sección II.B «Oposiciones y concursos» y la guarda en data/boe_2b.json.

Uso:
  python3 descargar.py --desde 2025-12-01            # rellena desde esa fecha hasta hoy (incremental)
  python3 descargar.py --dias 7                      # solo los últimos 7 días (para la actualización diaria)
  python3 descargar.py --textos                      # además descarga el texto de las convocatorias nuevas
Fuente: https://www.boe.es/datosabiertos/  (sumario diario y documentos en XML). Sin clave.

De la sección II.A («Nombramientos, situaciones e incidencias») se guardan solo los títulos de los nombramientos de
personal y de las resoluciones de concursos y libres designaciones, para el seguimiento de cada convocatoria
(scripts/seguimiento.py). Los días leídos antes de existir esta parte se repasan solos (lista «dias_2a»).
"""
import argparse, datetime as dt, gzip, json, os, re, sys, time, urllib.request, urllib.error
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')
OUT = os.path.join(DATA, 'boe_2b.json.gz')  # comprimido: los textos completos ocupan mucho
LEGACY = os.path.join(DATA, 'boe_2b.json')
UA = 'ingresos-pasivos-oposiciones/1.0 (datos abiertos BOE)'


def get(url, accept='application/json', tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'Accept': accept, 'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 * (i + 1))
        except Exception:
            time.sleep(2 * (i + 1))
    return None


def lista(x):
    return [] if x is None else x if isinstance(x, list) else [x]


def tipo(t):
    t = t.lower()
    if 'corrig' in t or 'correcci' in t: return 'correccion'
    if 'admitid' in t or 'excluid' in t: return 'admitidos'
    if 'aprobad' in t or 'superado' in t or 'calificaciones' in t: return 'aprobados'
    if 'tribunal' in t and ('composici' in t or 'nombra' in t or 'designa' in t or 'convoca' not in t): return 'tribunal'
    if 'anula' in t or 'deja sin efecto' in t or 'desist' in t: return 'anulacion'
    if 'desiert' in t or 'prorroga' in t or 'amplía el plazo' in t or 'amplia el plazo' in t: return 'otro'
    if re.search(r'convoca|proveer|provisión|se anuncia|oferta de empleo|bolsa de', t): return 'convocatoria'
    return 'otro'


# II.A: qué anuncios sirven para seguir una convocatoria
NOMBRA = re.compile(r'\bnombra|nombramiento', re.I)
PERSONAL = re.compile(r'funcionari|personal laboral|personal estatutari|profesor|catedr[aá]tic|carrera judicial|carrera fiscal|letrad|'
                      r'cuerpo|escala|subescala|polic[ií]a|bomber|agente|auxiliar|administrativ|t[eé]cnic', re.I)
RESUELVE = re.compile(r'se resuelve|resuelve (?:la|el|parcialmente)|se adjudica|adjudicaci[oó]n de (?:puestos|destinos)', re.I)


def tipo_2a(t):
    if RESUELVE.search(t) and re.search(r'convocatoria|concurso|libre designaci|provisi[oó]n', t, re.I): return 'resuelto'
    if NOMBRA.search(t) and PERSONAL.search(t) and not re.search(r'\bcese|\bcesa\b|jubila|excedencia|comisi[oó]n de servicios', t, re.I): return 'nombramiento'
    return None


def sumario(fecha):
    """Anuncios de la II.B y, de la II.A, los que sirven para seguir una convocatoria. None si no hay sumario ese día."""
    raw = get(f'https://www.boe.es/datosabiertos/api/boe/sumario/{fecha:%Y%m%d}')
    if not raw: return None
    d = json.loads(raw)
    out = []
    for dia in lista(d.get('data', {}).get('sumario', {}).get('diario')):
        for sec in lista(dia.get('seccion')):
            if sec.get('codigo') not in ('2B', '2A'): continue
            es_2a = sec.get('codigo') == '2A'
            for dep in lista(sec.get('departamento')):
                grupos = [(e.get('nombre'), lista(e.get('item'))) for e in lista(dep.get('epigrafe'))] + [(None, lista(dep.get('item')))]
                for ep, items in grupos:
                    for it in items:
                        if not it or not it.get('identificador'): continue
                        tit = (it.get('titulo') or '').strip()
                        t = tipo_2a(tit) if es_2a else tipo(tit)
                        if not t: continue
                        u = lambda k: (it.get(k) or {}).get('texto') if isinstance(it.get(k), dict) else it.get(k)
                        x = {'id': it['identificador'], 'fecha': f'{fecha:%Y-%m-%d}', 'dep': dep.get('nombre'), 'ep': ep,
                             'titulo': tit, 'pdf': u('url_pdf'), 'html': u('url_html'), 'tipo': t}
                        if es_2a: x['sec'] = '2A'
                        out.append(x)
    return out


def texto(ident):
    raw = get(f'https://www.boe.es/diario_boe/xml.php?id={ident}', accept='application/xml')
    if not raw: return None
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return None
    t = root.find('texto')
    return re.sub(r'\s+', ' ', ' '.join(t.itertext())).strip() if t is not None else None


def guardar(db):
    tmp = OUT + '.tmp'
    # mtime=0: el mismo contenido da el mismo archivo, así git solo ve cambios reales
    with open(tmp, 'wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', compresslevel=9, mtime=0) as gz:
        gz.write(json.dumps(db, ensure_ascii=False, separators=(',', ':')).encode())
    os.replace(tmp, OUT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--desde'); ap.add_argument('--dias', type=int); ap.add_argument('--textos', action='store_true')
    a = ap.parse_args()
    os.makedirs(DATA, exist_ok=True)
    db = json.load(gzip.open(OUT, 'rt')) if os.path.exists(OUT) else json.load(open(LEGACY)) if os.path.exists(LEGACY) else {'dias': [], 'items': {}}
    hoy = dt.date.today()
    ini = hoy - dt.timedelta(days=a.dias) if a.dias else dt.date.fromisoformat(a.desde) if a.desde else hoy - dt.timedelta(days=7)
    hechos, hechos_2a = set(db['dias']), set(db.setdefault('dias_2a', []))
    # Días a leer: los del intervalo pedido y los ya leídos de los que aún falta la II.A (se rellenan solos una vez)
    fechas = {ini + dt.timedelta(days=i) for i in range((hoy - ini).days + 1)} | {dt.date.fromisoformat(k) for k in hechos - hechos_2a}
    n = 0
    for f in sorted(fechas):
        k = f'{f:%Y-%m-%d}'
        if k not in hechos or k not in hechos_2a or (hoy - f).days < 3:  # el BOE sale de lunes a sábado; se repasan los 3 últimos días
            its = sumario(f)
            for it in its or []:
                db['items'].setdefault(it['id'], {}).update(it); n += 1
            if k not in hechos: db['dias'].append(k); hechos.add(k)
            if (its or f.weekday() == 6) and k not in hechos_2a: db['dias_2a'].append(k); hechos_2a.add(k)  # domingo: no hay BOE
            time.sleep(0.3)
    if a.textos:
        pend = [i for i, x in db['items'].items() if x['tipo'] == 'convocatoria' and 'texto' not in x]
        for j, i in enumerate(pend):
            db['items'][i]['texto'] = texto(i)
            time.sleep(0.3)
            if j % 200 == 0:
                print(f'  textos {j}/{len(pend)}', file=sys.stderr); guardar(db)
    db['dias'].sort(); db['dias_2a'].sort()
    guardar(db)
    c = {}
    for x in db['items'].values(): c[x['tipo']] = c.get(x['tipo'], 0) + 1
    print(f'OK: {len(db["items"])} anuncios ({n} leídos ahora), días {db["dias"][0]} a {db["dias"][-1]}. Por tipo: {c}')


if __name__ == '__main__':
    main()
