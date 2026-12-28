"""Oferta de empleo público del Estado: prepara data/oep.json (scripts/oep.py) para la web. Aquí no hay cifras escritas a mano."""
import json, os, re, unicodedata

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'oep.json')
OEP = json.load(open(RUTA, encoding='utf-8')) if os.path.exists(RUTA) else {}

# Bloques de la página, en orden: (clave, título, condición sobre la fila)
BLOQUES = [
    ('a1', 'Administración General del Estado · Subgrupo A1', lambda f: f['ambito'] == 'age' and f['grupo'] == 'A1'),
    ('a2', 'Administración General del Estado · Subgrupo A2', lambda f: f['ambito'] == 'age' and f['grupo'] == 'A2'),
    ('c1', 'Administración General del Estado · Subgrupo C1', lambda f: f['ambito'] == 'age' and f['grupo'] == 'C1'),
    ('c2', 'Administración General del Estado · Subgrupo C2', lambda f: f['ambito'] == 'age' and f['grupo'] == 'C2'),
    ('laboral', 'Administración General del Estado · Personal laboral', lambda f: f['ambito'] == 'age' and f['clase'] == 'laboral'),
    ('justicia', 'Administración de Justicia', lambda f: f['ambito'] == 'justicia'),
    ('sanidad', 'Personal estatutario sanitario (INGESA y Defensa)', lambda f: f['ambito'] == 'sanidad'),
    ('entes', 'Entes públicos', lambda f: f['ambito'] == 'entes'),
    ('local', 'Administración local con habilitación nacional', lambda f: f['ambito'] == 'local'),
    ('docentes', 'Enseñanza secundaria en el ámbito del Ministerio', lambda f: f['ambito'] == 'docentes'),
    ('cgpj', 'Consejo General del Poder Judicial', lambda f: f['ambito'] == 'cgpj'),
    ('extra', 'Oferta extraordinaria (Real Decreto-ley 5/2026)', lambda f: f['ambito'] == 'extra'),
]

# Abreviaturas de las tablas del BOE que se pueden desarrollar sin duda
ABREV = [(r'\badm[óo]n\.? ?est\.', 'administración del estado'), (r'\badm[óo]n\.', 'administración '), (r'\bde la s\.s\.', 'de la seguridad social'),
         (r'\bs\.v\.a\.', 'servicio de vigilancia aduanera'), (r'oo\.? ?aa\.?', 'organismos autónomos '), (r'\boo\. ?públicos', 'organismos públicos'),
         (r'\binvest\.', 'investigación'), (r'\btit\. ?', 'titulados de '), (r'\bc\. ?c\. ', 'convenio colectivo '), (r'\(?\besp\. ?', lambda m: '(especialidad ' if m[0][0] == '(' else 'especialidad '),
         (r'\ba\.g\.e\b\.?', 'administración general del estado'), (r'\btecnolog\. ?informaci', 'tecnologías de la informaci'), (r'\bsup\. ?', 'superior '),
         (r'\bespec\. ', 'especialistas en '), (r'\btransp\.', 'transporte'), (r'\binfraestr\.', 'infraestructuras'), (r'\bseg\.', 'seguridad'), (r'\bae mitma', 'agencias estatales del mitma'),
         (r'\bdel c\. de', 'del consejo de'), (r'\bprotec\.radiolog\b\.?', 'protección radiológica'), (r'\bc\.inspecci', 'cuerpo de inspecci'), (r'\bdel m\. medio', 'del ministerio de medio'),
         (r'administrativo administración', 'administrativo de la administración'), (r'información administración', 'información de la administración'),
         (r'especialidad agentes hacienda', 'especialidad agentes de la hacienda'), (r'consejo administración patrimonio', 'consejo de administración del patrimonio'),
         (r'\bsta\.', 'santa'), (r'\bag\.est\. ', 'agencia estatal '), (r'\bii\.pp\b\.?', 'instituciones penitenciarias')]
PROPIOS = ['Estado', 'Seguridad Social', 'Hacienda Pública', 'Hacienda', 'Armada', 'Patrimonio Nacional', 'Ministerio', 'Defensa', 'Medio Ambiente', 'Tráfico', 'Prado', 'Reina Sofía', 'Cervantes', 'Boletín Oficial',
           'Barcelona', 'Cádiz', 'Gran Canaria', 'Sevilla', 'Santa Cruz de Tenerife', 'Vigo', 'Justicia', 'Administración General', 'Administración Civil', 'Consejo Económico y Social', 'Consejo General del Poder Judicial',
           'Agencia Estatal de Administración Tributaria', 'Agencia Estatal', 'Instituto Nacional', 'Seguridad e Higiene en el Trabajo', 'Gestión Sanitaria', 'Comisión Nacional', 'Museo Nacional', 'Centro de Arte',
           'Sociedad Estatal de Participaciones Industriales', 'Autoridad Independiente de Responsabilidad Fiscal', 'Zona Franca', 'Zona Especial Canaria', 'Autoridades Portuarias', 'Centros Universitarios', 'Instituto Social de la Marina', 'Seguridad Nuclear', 'Agricultura, Pesca y Alimentación', 'Industria, Turismo y Comercio', 'Transportes, Movilidad y Agenda Urbana',
           'Presidencia', 'Relaciones con las Cortes', 'Mercado de Valores', 'Mercados y la Competencia', 'Servicio de Vigilancia Aduanera', 'Administración de la Seguridad Social', 'Administración del Estado', 'Administración de Justicia']
SIGLAS = ['SOIVRE', 'INTCF', 'CNMV', 'MITMA', 'AECID', 'CELAD', 'CSD', 'IMSERSO', 'INAEM', 'ISM', 'MCU', 'MAPA', 'IV']


def titulo(t):
    """«GENERAL ADMINISTRATIVO ADMÓN.EST., ESP. ESTADÍSTICA» -> «General administrativo Administración del Estado, especialidad estadística»."""
    t = t.lower()
    for rx, por in ABREV: t = re.sub(rx, por, t)
    t = re.sub(r'\s+', ' ', t).replace(' ,', ',').replace(' )', ')').strip(' .')
    for p in PROPIOS: t = re.sub(r'(?<!\w)' + re.escape(p) + r'(?!\w)', p, t, flags=re.I)
    for s in SIGLAS: t = re.sub(r'\b' + s + r'\b', s, t, flags=re.I)
    return t[:1].upper() + t[1:]


VACIAS = set('cuerpo escala subescala de del la las el los en y e a al para por especialidad categoria aa ss administracion organismos'.split())


def fichas(t):
    t = unicodedata.normalize('NFD', t.lower())
    t = ''.join(ch for ch in t if not unicodedata.combining(ch))
    return frozenset(w for w in re.findall(r'[a-z0-9]+', t) if w not in VACIAS)


def cuerpo_de(tit):
    """Cuerpo o escala que nombra el título de una convocatoria, o None."""
    m = re.search(r'\b(?:en|al|a) (?:el |la )?((?:Cuerpo|Escala|Subescala|Carrera) .+)$', tit)
    return re.split(r',? y (?:para el )?cambio de|, y para|, convocad| para plazas|, de la Escala de funcionarios', m[1])[0] if m else None


def turno_de(tit):
    l, p = 'acceso libre' in tit or 'oposición libre' in tit, 'promoción interna' in tit
    return 'acceso libre y promoción interna' if l and p else 'acceso libre' if l else 'promoción interna' if p else ''


def cita(rd): return re.compile(r'Real\s+Decreto\s+' + re.escape(rd) + r'(?!\d)')


def filas(general):
    """Une el turno libre y la promoción interna de cada cuerpo, por bloques: [(clave, título, [fila…])]."""
    out = []
    for k, tt, cond in BLOQUES:
        d = {}
        for f in general:
            if not cond(f): continue
            x = d.setdefault((f['clase'], f['grupo'], f['codigo'] or titulo(f['nombre'])), {'nombre': titulo(f['nombre']), 'libre': 0, 'disc': 0, 'interna': 0, 'grupo': f['grupo']})
            x[f['turno']] += f['total']
            if f['turno'] == 'libre': x['disc'] += f['disc'] + f['disc_int']
        if d: out.append((k, tt, sorted(d.values(), key=lambda x: (-x['libre'], -x['interna'], x['nombre']))))
    return out


def enlaza(bloques, convs):
    """Añade a cada fila «convs»: las convocatorias (ya filtradas: citan el real decreto) cuyo título nombra ese mismo cuerpo o escala."""
    idx = {}
    for k, _, fs in bloques:
        for f in fs:
            f['convs'] = []
            if k != 'extra': idx.setdefault(fichas(f['nombre']), []).append(f)
    for c in convs:
        cu = cuerpo_de(c['titulo'].rstrip('.'))
        if not cu: continue
        base = cu.split(', especialidad')[0]  # el decreto no siempre separa las especialidades que luego se convocan
        fs = idx.get(fichas(cu)) or idx.get(fichas(base)) or []
        if len(fs) == 1: fs[0]['convs'].append(c)
