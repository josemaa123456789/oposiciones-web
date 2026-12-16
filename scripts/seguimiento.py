#!/usr/bin/env python3
"""Seguimiento de cada convocatoria: enlaza los anuncios posteriores del BOE (admitidos, fecha de examen, tribunal,
aprobados, correcciones, anulaciones y nombramientos) con la convocatoria a la que se refieren.

Solo se enlaza cuando el propio título del anuncio posterior cita la convocatoria («convocado por Resolución de
10 de octubre de 2026», «corrige errores en la de 9 de abril de 2026», «Orden TDF/1199/2026»…) y esa cita lleva a
una única convocatoria del mismo departamento del BOE y del mismo organismo o del mismo cuerpo. Si hay dudas
(dos candidatas o ninguna), no se enlaza: mejor un hueco que un dato equivocado.

Uso: python3 scripts/seguimiento.py   # informe de cobertura con los datos de data/boe_2b.json.gz
"""
import collections, re, unicodedata

MESES = {m: i + 1 for i, m in enumerate(['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto',
                                          'septiembre', 'octubre', 'noviembre', 'diciembre'])}
NORMA = r'(?:Resoluci[oó]n|Orden|Acuerdo|Decreto|Anuncio|Edicto)'
NUMERO = r'(?:[A-Z]{2,4}/\d{1,5}/\d{4}|\d{1,4}/\d{3,6}/\d{4})'  # «TDF/1199/2026», «430/38506/2025»
FECHA = r'(\d{1,2}) de (' + '|'.join(MESES) + r')(?: de (\d{4}))?'
# Cabecera del título: «Resolución de 5 de febrero de 2026, de la Subsecretaría, por la que…»
CABECERA = re.compile(r'^\s*(' + NORMA + r')\s*(' + NUMERO + r')?,?\s*de ' + FECHA + r',?\s*(.*)$', re.I | re.S)
# Citas a la convocatoria dentro del título de un anuncio posterior
CITA_NUM = re.compile(r'\b(?:Orden|Resoluci[oó]n|Acuerdo)\s+(' + NUMERO + r')', re.I)
CITA_FECHA = re.compile(r'(?:convocad[oa]s?|efectuad[oa]s?|anunciad[oa]s?|publicad[oa]s?|aprobad[oa]s?)\s+(?:por|mediante|en)\s+(?:la\s+)?'
                        + NORMA + r'(?:\s+' + NUMERO + r')?,?\s+de ' + FECHA
                        + r'|\bla\s+(?:' + NORMA + r'\s+)?de ' + FECHA, re.I)

TIPOS = {  # tipo -> (etiqueta, tono)
    'admitidos': ('Admitidos y excluidos', 'azul'),
    'examen': ('Fecha de examen', 'naranja'),
    'tribunal': ('Tribunal', 'violeta'),
    'aprobados': ('Aprobados', 'verde'),
    'nombramiento': ('Nombramientos', 'turquesa'),
    'resuelto': ('Adjudicación', 'turquesa'),
    'desierta': ('Declarada desierta', 'pizarra'),
    'plazo': ('Plazo ampliado', 'pizarra'),
    'correccion': ('Corrección', 'ambar'),
    'anulacion': ('Anulación', 'rojo'),
    'otro': ('Otro anuncio', 'pizarra'),
}
EXAMEN = re.compile(r'fecha,? hora y lugar|fecha y lugar|fecha del? (?:primer |segundo |tercer )?(?:ejercicio|examen|prueba)|'
                    r'se anuncia (?:la )?fecha|celebraci[oó]n del? (?:primer |segundo |tercer )?(?:ejercicio|examen|prueba)', re.I)


def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9/ ]+', ' ', s)).strip()


CUERPO = re.compile(r'\b(?:Cuerpo|Escala|Subescala)\s+(?:de |del )?[^,.;()]{4,120}?(?=,|\.|;| convocad| por el sistema| mediante|$)')
PROVISION = re.compile(r'libre designaci|provisi[oó]n de puestos|concurso (?:general |espec[ií]fico )?de (?:m[eé]ritos|traslados)|concurso espec[ií]fico|concurso general', re.I)


def ep(x):
    return re.sub(r'^(?:cuerpos? |escalas? )(?:de |del )?', '', norm(x.get('ep')))


def _fecha(d, m, y, y_num=None):
    y = y or y_num
    if not y: return None
    return f'{int(y):04d}-{MESES[m.lower()]:02d}-{int(d):02d}'


def cabecera(titulo):
    """(número de la norma o None, fecha ISO o None, emisor normalizado o None) de la cabecera del título."""
    m = CABECERA.match(titulo or '')
    if not m: return None, None, None
    numero = m.group(2)
    y_num = numero.rsplit('/', 1)[1] if numero else None
    f = _fecha(m.group(3), m.group(4), m.group(5), y_num)
    resto = m.group(6)
    e = re.match(r'(?:de la |del |de los |de las |de )(.+?)(?:,\s+(?:por (?:la|el) que|que |referente|sobre|de correcci|en relaci)|,|\s+por (?:la|el) que|$)', resto)
    emisor = norm(e.group(1)) if e and not re.match(r'(?:por|que|referente)\b', resto) else None
    return (numero.upper() if numero else None), f, emisor


def citas(titulo, fecha_pub):
    """Normas que cita el título de un anuncio posterior: números («TDF/1199/2026») y fechas ISO."""
    t = titulo or ''
    m0 = CABECERA.match(t)
    cuerpo = m0.group(6) if m0 else t  # la cabecera es la fecha del propio anuncio, no una cita
    nums = [n.upper() for n in CITA_NUM.findall(cuerpo)]
    fechas = []
    anio_pub = fecha_pub[:4]
    for g in CITA_FECHA.findall(cuerpo):
        for i in range(0, len(g), 3):  # un trío (día, mes, año) por alternativa
            d, m, y = g[i:i + 3]
            if d and m:
                f = _fecha(d, m, y or None)
                if not f:  # «Resolución 430/38506/2025, de 27 de noviembre»: el año va en el número
                    f = _fecha(d, m, None, anio_pub)
                    if f and f > fecha_pub: f = _fecha(d, m, None, str(int(anio_pub) - 1))
                fechas.append(f)
    return nums, [f for f in fechas if f and f <= fecha_pub]


def tipo_seg(x):
    t = x.get('tipo')
    if t in ('nombramiento', 'resuelto'): return t
    if re.search(r'desiert', x.get('titulo') or '', re.I): return 'desierta'
    if t not in ('correccion', 'anulacion') and re.search(r'ampl[ií]a(?:n|ci[oó]n)? (?:de )?el plazo|prorroga|pr[oó]rroga', x.get('titulo') or '', re.I): return 'plazo'
    if t == 'admitidos' and EXAMEN.search(x.get('titulo') or ''): return 'examen'
    if t in ('aprobados', 'tribunal', 'correccion', 'anulacion', 'admitidos'): return t
    if EXAMEN.search(x.get('titulo') or ''): return 'examen'
    return 'otro'


def enlazar(items):
    """items: los anuncios del BOE (dicts con id, fecha, dep, ep, titulo, tipo).
    Devuelve {id de convocatoria: [anuncios posteriores ordenados por fecha]}; cada anuncio lleva 'seg' (tipo de seguimiento)."""
    xs = [x for x in items if x.get('titulo')]
    por_num, por_fecha, todas_fecha = {}, collections.defaultdict(list), collections.defaultdict(list)
    cab = {}
    for x in xs:
        n, f, e = cabecera(x['titulo'])
        cab[x['id']] = (n, f, e)
        if n: por_num.setdefault((x.get('dep'), n), []).append(x)
        if f: por_fecha[(x.get('dep'), f)].append(x)
        if f: todas_fecha[f].append(x)

    def candidatos(x):
        nums, fechas = citas(x['titulo'], x['fecha'])
        _, _, emisor = cab[x['id']]
        for n in nums:
            c = [y for y in por_num.get((x.get('dep'), n), []) if y['id'] != x['id'] and y['fecha'] <= x['fecha']]
            if len(c) == 1: return c[0]
        if nums: return None  # cita una norma por su número y no la tenemos: su fecha no basta para buscarla
        selectivo = x.get('tipo') in ('admitidos', 'aprobados', 'tribunal', 'nombramiento') or EXAMEN.search(x['titulo'])
        cu = CUERPO.search(x['titulo']) if x.get('sec') == '2A' else None
        for f in fechas:
            c = [y for y in por_fecha.get((x.get('dep'), f), []) if y['id'] != x['id'] and y['fecha'] <= x['fecha']]
            if not c and cu:  # los nombramientos de la AGE los firma Función Pública: se busca en todos los departamentos por el cuerpo
                c = [y for y in todas_fecha.get(f, []) if y.get('tipo') == 'convocatoria' and y['fecha'] <= x['fecha'] and norm(cu.group(0)) in norm(y['titulo'])]
                if len(c) == 1: return c[0]
                continue
            if selectivo:  # una lista de admitidos o de aprobados no es de una libre designación ni de un concurso de traslados
                c = [y for y in c if not PROVISION.search(y['titulo'])]
            if not c: continue
            mismo_emisor = [y for y in c if emisor and cab[y['id']][2] == emisor]
            mismo_ep = [y for y in c if x.get('ep') and ep(y) == ep(x)]
            local = (x.get('dep') or '').upper() in ('ADMINISTRACIÓN LOCAL', 'UNIVERSIDADES')
            for grupo in ([y for y in mismo_emisor if y in mismo_ep], mismo_emisor) if local else \
                         ([y for y in mismo_emisor if y in mismo_ep], mismo_ep, mismo_emisor):
                if len(grupo) == 1: return grupo[0]
                if len(grupo) > 1: break  # varias candidatas: no se adivina
        return None

    padre = {}
    for x in xs:
        if x.get('tipo') == 'convocatoria': continue
        p = candidatos(x)
        if p: padre[x['id']] = p
    por_id = {x['id']: x for x in xs}
    out = collections.defaultdict(list)
    for i, p in padre.items():
        vistos = {i}
        while p.get('tipo') != 'convocatoria' and p['id'] in padre and p['id'] not in vistos:  # corrección de una corrección…
            vistos.add(p['id']); p = padre[p['id']]
        if p.get('tipo') == 'convocatoria':
            y = dict(por_id[i]); y['seg'] = tipo_seg(y)
            out[p['id']].append(y)
    for v in out.values(): v.sort(key=lambda y: (y['fecha'], y['id']))
    return dict(out)


if __name__ == '__main__':
    import gzip, json, os
    db = json.load(gzip.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'boe_2b.json.gz'), 'rt'))
    its = list(db['items'].values())
    seg = enlazar(its)
    posteriores = [x for x in its if x['tipo'] != 'convocatoria']
    enl = {y['id'] for v in seg.values() for y in v}
    print(f'Anuncios posteriores: {len(posteriores)}; enlazados: {len(enl)} ({100 * len(enl) // max(1, len(posteriores))} %); convocatorias con seguimiento: {len(seg)}')
    c = collections.Counter(x['tipo'] for x in posteriores if x['id'] in enl); t = collections.Counter(x['tipo'] for x in posteriores)
    for k in t: print(f'  {k}: {c[k]}/{t[k]}')
