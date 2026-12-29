#!/usr/bin/env python3
"""Genera la web «Plaza Abierta» a partir de data/boe_2b.json(.gz) (anuncios del BOE, sección II.B).

Uso:
  python3 src/build.py              # web completa en dist/
  python3 src/build.py --preview    # enlaces con .html para verla sin servidor
  python3 src/build.py --max 60     # solo las N convocatorias más recientes (vista previa ligera)
Monetización: solo AdSense. Pon tu ID en ADSENSE_CLIENT (ca-pub-...) para que aparezcan los anuncios y ads.txt.
"""
import datetime as dt, gzip, html, json, os, re, shutil, sys, collections
from urllib.parse import quote
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from extraer import extraer, slug, genero, CATEGORIAS  # noqa: E402
from guias import GUIAS, FICHAS  # noqa: E402
from seguimiento import enlazar, TIPOS as SEG_TIPOS  # noqa: E402
import oferta as oep  # noqa: E402

SITE = 'Plaza Abierta'
DOMAIN = os.environ.get('SITE_URL', 'https://plazaabierta.com').rstrip('/')
ADSENSE = os.environ.get('ADSENSE_CLIENT', 'ca-pub-2923855278815770')  # ID de editor de AdSense (público, no es una clave)
OUT = os.path.join(ROOT, 'dist')
PREVIEW = '--preview' in sys.argv
MAX = int(sys.argv[sys.argv.index('--max') + 1]) if '--max' in sys.argv else None
HOY = dt.date.fromisoformat(os.environ.get('HOY', dt.date.today().isoformat()))
E = html.escape
CAT = {k: n for k, n, _ in CATEGORIAS}; CAT['otras'] = 'Otras plazas'
MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']

# ---------------- identidad visual: un tono y un icono por categoría
ICONS = {
    'shield': '<path d="M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6z"/>',
    'flame': '<path d="M12 3c1 3 4.5 5.2 4.5 9.5a4.5 4.5 0 0 1-9 0c0-2.2 1-3.6 2.2-4.6 0 2 .9 3.1 2.1 3.1C11.4 8.4 10.8 6 12 3z"/>',
    'briefcase': '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2M3 13h18"/>',
    'scale': '<path d="M12 3v18M7 21h10M5 7h14M5 7l-3 7a3 3 0 0 0 6 0zM19 7l-3 7a3 3 0 0 0 6 0z"/>',
    'file': '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6M8 13h8M8 17h5"/>',
    'folder': '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    'landmark': '<path d="M3 21h18M5 21V10M19 21V10M9.7 21V10M14.3 21V10M2 10l10-6 10 6z"/>',
    'calc': '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 7h8M8 11.5h1M11.5 11.5h1M15 11.5h1M8 15.5h1M11.5 15.5h1M15 15.5h1"/>',
    'users': '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0M16 4.5a3.5 3.5 0 0 1 0 7M18 14a6 6 0 0 1 3.5 6"/>',
    'book': '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5z"/><path d="M4 20.5V5.5M20 18v3H6.5M8 7.5h8"/>',
    'cap': '<path d="M2 9l10-5 10 5-10 5z"/><path d="M6 11v5c3 2.5 9 2.5 12 0v-5M22 9v6"/>',
    'heart': '<path d="M12 20s-8-4.5-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 9c0 6.5-8 11-8 11z"/><path d="M5.5 12H9l1.5-3 3 6 1.5-3h3.5"/>',
    'monitor': '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
    'building': '<path d="M4 21V5l8-2v18M12 9h8v12M3 21h18M7.5 8h1M7.5 12h1M7.5 16h1M15.5 13h1M15.5 17h1"/>',
    'wrench': '<path d="M15 4a5 5 0 0 0-4.6 6.9L4 17.3V20h2.7l6.4-6.4A5 5 0 0 0 20 9l-3 1-2-2 1-3z"/>',
    'key': '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M17 6l3 3M14 9l2 2"/>',
    'sparkle': '<path d="M12 3l2 5.5 5.5 2-5.5 2L12 18l-2-5.5-5.5-2 5.5-2z"/><path d="M19 16l.8 2 2 .8-2 .8-.8 2-.8-2-2-.8 2-.8z"/>',
    'trophy': '<path d="M8 4h8v5a4 4 0 0 1-8 0zM8 6H4.5a3.5 3.5 0 0 0 3.8 4M16 6h3.5a3.5 3.5 0 0 1-3.8 4M12 13v4M8 21h8M9 17h6"/>',
    'gavel': '<path d="M13 4l7 7M10 7l7 7M11.5 5.5l-4 4M18.5 12.5l-4 4M11 13l-8 8M12 21h9"/>',
    'coins': '<ellipse cx="9" cy="7" rx="6" ry="3"/><path d="M3 7v4c0 1.7 2.7 3 6 3s6-1.3 6-3V7M3 11v4c0 1.7 2.7 3 6 3 .9 0 1.8-.1 2.6-.3"/><circle cx="17" cy="16" r="4"/>',
    'star': '<path d="M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6z"/><path d="M12 8.5l1.1 2.2 2.4.3-1.7 1.7.4 2.4-2.2-1.1-2.2 1.1.4-2.4-1.7-1.7 2.4-.3z"/>',
    'grid': '<rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/>',
    'pin': '<path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    'cal': '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    'clock': '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    'search': '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
    'arrow': '<path d="M5 12h14M13 6l6 6-6 6"/>',
    'chev': '<path d="M9 6l6 6-6 6"/>',
    'ext': '<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
    'down': '<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>',
    'check': '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    'info': '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>',
    'bell': '<path d="M6 16V11a6 6 0 0 1 12 0v5l2 2H4zM10 21h4"/>',
    'list': '<path d="M9 6h11M9 12h11M9 18h11M4.5 6h.5M4.5 12h.5M4.5 18h.5"/>',
    'door': '<path d="M5 21V4a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v17M3 21h18M15 12h.5"/>',
    'star2': '<path d="M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8-5.2-2.7-5.2 2.7 1-5.8-4.3-4.1 5.9-.9z"/>',
    'share': '<circle cx="18" cy="5" r="2.5"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="19" r="2.5"/><path d="M8.2 10.8l7.6-4.4M8.2 13.2l7.6 4.4"/>',
    'chat': '<path d="M4 20l1.3-3.9A8 8 0 1 1 8 19z"/>',
    'send': '<path d="M21 3L3 10.5l7 2.5 2.5 7z"/><path d="M10 13l4.5-4.5"/>',
    'copy': '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>',
    'rss': '<path d="M5 19h.5M5 12a7 7 0 0 1 7 7M5 5a14 14 0 0 1 14 14"/>',
    'chart': '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    'map': '<path d="M9 4L3 6.5v13.5L9 17.5l6 2.5 6-2.5V4l-6 2.5z"/><path d="M9 4v13.5M15 6.5V20"/>',
    'route': '<circle cx="6" cy="19" r="2.5"/><circle cx="18" cy="5" r="2.5"/><path d="M8.5 19H17a3.5 3.5 0 0 0 0-7H7a3.5 3.5 0 0 1 0-7h8.5"/>',
}
TONOS = {  # categoría -> (tono, icono)
    'policia-local': ('azul', 'shield'), 'bombero': ('rojo', 'flame'), 'jefaturas': ('pizarra', 'briefcase'),
    'juridico': ('violeta', 'scale'), 'auxiliar-administrativo': ('turquesa', 'file'), 'administrativo': ('azul', 'folder'),
    'tecnico-administracion-general': ('violeta', 'landmark'), 'secretaria-intervencion': ('pizarra', 'calc'),
    'trabajo-social': ('ambar', 'users'), 'educacion': ('naranja', 'book'), 'universidad': ('violeta', 'cap'),
    'sanidad': ('rosa', 'heart'), 'informatica': ('azul', 'monitor'), 'arquitectura-ingenieria': ('naranja', 'building'),
    'oficios': ('ambar', 'wrench'), 'conserje': ('pizarra', 'key'), 'limpieza': ('turquesa', 'sparkle'),
    'cultura-deporte': ('verde', 'trophy'), 'justicia': ('violeta', 'gavel'), 'hacienda': ('verde', 'coins'),
    'seguridad-defensa': ('azul', 'star'), 'otras': ('pizarra', 'grid'),
}
CICLO = ['azul', 'violeta', 'naranja', 'verde', 'rosa', 'turquesa', 'ambar', 'rojo']


def ic(name, extra=''):
    return f'<svg class="i{(" " + extra) if extra else ""}" viewBox="0 0 24 24" aria-hidden="true">{ICONS[name]}</svg>'


def tono(k): return TONOS.get(k, ('pizarra', 'grid'))


def U(path=''):
    if not path: return 'index.html' if PREVIEW else '/'
    return (path.replace('/', '--') + '.html') if PREVIEW else '/' + path


def fecha(iso):
    d = dt.date.fromisoformat(iso); return f'{d.day} de {MESES[d.month - 1]} de {d.year}'


def corta(iso):
    d = dt.date.fromisoformat(iso); return f'{d.day} {MESES[d.month - 1][:3]}'


def num(n): return f'{n:,}'.replace(',', '.')


# ---------------- datos
src = os.environ.get('BOE_DATA', os.path.join(ROOT, 'data', 'boe_2b.json'))
raw = json.load(gzip.open(src + '.gz')) if os.path.exists(src + '.gz') else json.load(open(src))
TODOS = [extraer(x) for x in raw['items'].values()]
CONV = sorted([c for c in TODOS if c['tipo'] == 'convocatoria'], key=lambda c: (c['fecha'], c['id']), reverse=True)
NOV = sorted([c for c in TODOS if c['tipo'] in ('admitidos', 'aprobados', 'tribunal', 'correccion', 'anulacion')], key=lambda c: c['fecha'], reverse=True)
if MAX: CONV = CONV[:MAX]
ACCESO = [c for c in CONV if not c['interno']]
SEG = enlazar(TODOS)  # convocatoria -> anuncios posteriores del BOE que la citan (scripts/seguimiento.py)
SEG_DE = {y['id']: k for k, v in SEG.items() for y in v}
INTERNO = [c for c in CONV if c['interno']]
PROX = 2027  # página «Oposiciones 2027»: cierran su plazo en ese año o se publican en él. La URL es fija: no se borra al cambiar de año.
PROX_PATH = f'oposiciones-{PROX}'
# Fichas ya publicadas cuyo nombre cambió al corregir la lectura de las plazas (27/12/2026): conservan su dirección.
URLS_FIJAS = json.load(open(os.path.join(ROOT, 'data', 'urls_fijas.json')))
# Las dos cuya dirección llevaba una cifra equivocada («704 plazas») cambian de dirección, con redirección 301 (dist/_redirects).
URLS_VIEJAS = {'BOE-A-2026-15055': 'convocatoria/boe-a-2026-15055-704-plazas-de-alumnos-de-la-escuela-nacional-de-policia-de-la-division',
               'BOE-A-2026-17429': 'convocatoria/boe-a-2026-17429-676-plazas-de-las-especialidades-relacionadas-en-los-apartados-1-y-5-d'}

# Oferta de empleo público del Estado (data/oep.json): qué convocatorias citan en su texto el real decreto que la aprueba
OEP_PATH = {a: f'oferta-empleo-publico-{a}' for a in sorted(oep.OEP)}
OEP_DE = {}  # convocatoria -> (año, clave del real decreto)
for _a, _d in oep.OEP.items():
    for _k, _n in _d['normas'].items():
        _rx = oep.cita(_n['rd'])
        for _c in CONV:
            if _c['fecha'] >= _n['fecha'] and _rx.search(raw['items'][_c['id']].get('texto') or ''): OEP_DE.setdefault(_c['id'], (_a, _k))
    # El subgrupo de cada cuerpo lo fija el real decreto: manda sobre el leído en el texto, que a veces es el que se exige para promocionar
    _b = oep.filas(_d['general'])
    oep.enlaza(_b, [c for c in CONV if OEP_DE.get(c['id']) == (_a, 'general')])
    for _, _, _fs in _b:
        for _f in _fs:
            for _c in _f['convs']:
                if _f['grupo']:
                    _c['grupos'], _c['grupo_origen'] = [_f['grupo']], 'oferta'


def abierta(c): return bool(c['plazo']) and c['plazo']['cierre'] >= HOY.isoformat()


def dias(c): return (dt.date.fromisoformat(c['plazo']['cierre']) - HOY).days if c['plazo'] else None


def nivel(c):
    d = dias(c)
    if d is None: return 'sd'
    return 'off' if d < 0 else 'urg' if d <= 3 else 'soon' if d <= 7 else ''


MENORES = {'de', 'del', 'la', 'las', 'el', 'los', 'y', 'e', 'en', 'a', 'para', 'con', 'por'}


def titulo_es(t):
    """«MINISTERIO DE LA PRESIDENCIA, JUSTICIA Y RELACIONES CON LAS CORTES» -> «Ministerio de la Presidencia, Justicia y Relaciones con las Cortes»."""
    ws = t.lower().split(' ')
    return ' '.join(w if (i and w in MENORES) else (w[:1].upper() + w[1:]) for i, w in enumerate(ws))


def nombre(c):
    """Título humano: «2 plazas de Policía Local · Ayuntamiento de X (Madrid)»."""
    org = c['org'] or titulo_es(c['dep'] or '')
    if c['plazas']:
        p = c['plazas'][0]; den = p['den'][0].upper() + p['den'][1:]
        if p.get('turno'):  # convocatorias del Estado: plazas por turno
            art = 'del' if den.startswith('Cuerpo') else 'de la' if den.startswith('Escala') else 'de'
            lab = f"{pl(p['n'], 'plaza', 'plazas')} {art} {den}"
            cuerpos = {q['den'] for q in c['plazas']}
            if len(cuerpos) > 1: lab += f' y {pl(len(cuerpos) - 1, "cuerpo más", "cuerpos más")}'
            elif len(c['plazas']) > 1: lab += f" y {num(c['plazas'][1]['n'])} {'de promoción interna' if c['plazas'][1]['turno'] == 'interna' else 'de acceso libre'}"
            elif p['turno'] == 'interna': lab += ' (promoción interna)'
            return lab, org
        if den.startswith('Formación sanitaria especializada'):
            return f"{pl(p['n'], 'plaza', 'plazas')} de {p['den']} y {pl(len(c['plazas']) - 1, 'titulación más', 'titulaciones más')}", org
        lab = f"{pl(p['n'], 'plaza', 'plazas')} de {den}"
        if len(c['plazas']) > 1: lab += f" y {len(c['plazas']) - 1} {'puesto más' if len(c['plazas']) == 2 else 'puestos más'}"
        return lab, org
    tit = genero(c['titulo'])
    rem = re.split(r'\bpor (?:la|el) que se (?:publica |anuncia )?|\breferente a (?:la )?', tit, maxsplit=1)[-1]
    corto = lambda x, n=110: x if len(x) <= n else x[:n].rsplit(' ', 1)[0] + '…'
    m = re.search(r'categor[ií]as? de (.+?)(?:,? en (?:la|el) (Red [^,.]+|[A-Z][^,.]+))?\.?$', rem)
    if m: lab = 'Proceso selectivo: ' + corto(re.sub(r',? y de |, de ', ', ', m.group(1)), 100) + (f' ({m.group(2)})' if m.group(2) else '')
    elif re.search(r'cuerpos docentes universitarios|profesorado universitario|plaza vinculada', rem, re.I): lab = 'Plazas de profesorado universitario'
    elif re.search(r'libre designaci', rem, re.I):
        e = re.search(r'libre designaci[oó]n(?:,)? (?:en (?:la |el )?)(.+?)\.?$', rem)
        lab = 'Puesto de libre designación' + (f' en {corto(e.group(1), 70)}' if e else '')
    elif re.search(r'concurso (general|espec[ií]fico|de m[eé]ritos|de traslados)', rem, re.I): lab = corto('Concurso de provisión de puestos' + (' ' + re.search(r'puestos de trabajo (en .+?)\.?$', rem).group(1) if re.search(r'puestos de trabajo (en .+?)\.?$', rem) else ''))
    else:
        cu = re.search(r'(?:en el|en la|al|a la) ((?:Cuerpo|Escala|Carrera)[^,.;]{3,90})', rem)
        lab = (('Oposiciones a la ' if re.match(r'(Escala|Carrera)', cu.group(1)) else 'Oposiciones al ') + cu.group(1)) if cu else corto(rem[0].upper() + rem[1:].rstrip('.'))
    return lab, org


# Convocatorias grandes del Estado: nombre con el que se buscan, solo para el título de la pestaña. Se busca en las plazas y en el título del anuncio.
ALIAS = [(r'Cuerpo de Gesti[oó]n Procesal.*Cuerpo de Auxilio Judicial', 'Justicia (Gestión, Tramitación y Auxilio)'),
         (r'Cuerpo General Auxiliar.*Cuerpo General Administrativo', 'Auxiliar y Administrativo del Estado'),
         (r'Agentes de la Hacienda P[uú]blica', 'Agentes de la Hacienda Pública'),
         (r'Cuerpo Administrativo de la Administraci[oó]n de la Seguridad Social', 'Administrativo de la Seguridad Social'),
         (r'Cuerpo de Gesti[oó]n de la Administraci[oó]n de la Seguridad Social', 'Gestión de la Seguridad Social'),
         (r'Cuerpo T[eé]cnico de Hacienda', 'Técnicos de Hacienda'),
         (r'Inspectores de Hacienda del Estado', 'Inspectores de Hacienda'),
         (r'Inspectores de Trabajo y Seguridad Social', 'Inspección de Trabajo'),
         (r'Cuerpo de Ayudantes de Instituciones Penitenciarias', 'Ayudantes de Prisiones'),
         (r'Cuerpo de Letrados de la Administraci[oó]n de Justicia', 'Letrados de Justicia'),
         (r'Escuela Nacional de Polic[ií]a.*Escala B[aá]sica', 'Policía Nacional (Escala Básica)'),
         (r'Escuela Nacional de Polic[ií]a.*Escala Ejecutiva', 'Policía Nacional (Escala Ejecutiva)')]


def alias_estado(c):
    if not c['total'] or c['mun'] or c['interno'] or c['tipo'] != 'convocatoria' or not re.search(r'por (?:la|el) que se (?:convoca|aprueba)', c['titulo']): return None
    if c['plazas'][0]['den'].startswith('formación sanitaria especializada'): return 'MIR, EIR y FIR'
    t = ' '.join(p['den'] for p in c['plazas']) + ' ' + c['titulo']
    return next((n for rx, n in ALIAS if re.search(rx, t)), None)


def titulo_conv(c, con_fecha=False):
    """Título de la página de una convocatoria. Sin municipio se añade el organismo, y si aun así se repite, la fecha del BOE.
    Si pasa de 65 caracteres (lo que Google suele mostrar), se acorta por pasos: primero el sufijo y luego el
    nombre del puesto, que va delante para que coincida con lo que se busca («Técnico de gestión en Moaña»)."""
    lab, org = nombre(c)
    y = dt.date.fromisoformat(c["fecha"]).year
    al = alias_estado(c)
    if al:
        ref = f' ({c["id"]})' if con_fecha else ''
        t = f'Oposiciones {al} {y}{ref}: {pl(c["total"], "plaza", "plazas")}'
        return t if len(t) <= 65 else f'{al} {y}{ref}: {pl(c["total"], "plaza", "plazas")}'
    lugar = (f' en {c["mun"]}' + (f' ({c["prov"]})' if c['prov'] else '')) if c['mun'] else ''
    base = lab + lugar
    if not c['mun'] and org and org.lower() not in base.lower():
        o = org if len(org) <= 60 else org[:60].rsplit(' ', 1)[0] + '…'
        base += f' · {o}'
    ref = f' ({c["id"]})' if con_fecha else ''
    t = f'{base}{ref} | Oposiciones {y}'
    if len(t) <= 65: return t
    t = f'{base}{ref} · {y}'
    if len(t) <= 65: return t
    if c['plazas']:
        p = c['plazas'][0]; n = p['n']; k = len(c['plazas']) - 1
        if p.get('turno'): k = len({q['den'] for q in c['plazas']}) - 1
        cnt = pl(n, 'plaza', 'plazas') + (f' y {k} más' if k else '')
        den = re.sub(r'\s*\([^)]*\)', '', p['den']).strip(' ,.')
        den = re.split(r',| de la plantilla| del cuerpo| de la escala| de la subescala| para | mediante | por el sistema', den, maxsplit=1)[0].strip()
        den = den[:1].upper() + den[1:]
    else:
        cnt, den = '', lab
    corta = lambda x, m: x if len(x) <= m else x[:m].rsplit(' ', 1)[0].rstrip(' ,.-/') + '…'
    if c['mun']: sitios = [lugar, f' en {c["mun"]}']
    elif org and org.lower() not in den.lower(): sitios = [f' · {org}', f' · {corta(org, 40)}']
    else: sitios = ['']
    colas = [x for sitio in sitios for x in ([f'{sitio}{ref} · {cnt}'] if cnt else []) + [f'{sitio}{ref}']]
    cola = next((x for x in colas if len(den) + len(x) <= 65), None)
    if cola is None:
        cola = colas[-1]
        if len(den) > 40 and len(den) + len(cola) > 65:
            corte = den[:max(65 - len(cola) - 1, 40)].rsplit(' ', 1)[0].rstrip(' ,.-/')
            if corte.split(' ')[-1].lower() in MENORES: corte = corte.rsplit(' ', 1)[0]
            den = corte + '…'
    return den + cola


def titulos_unicos(cs):
    vistos = collections.Counter(titulo_conv(c) for c in cs)
    return {c['id']: titulo_conv(c, con_fecha=vistos[titulo_conv(c)] > 1) for c in cs}


def desc_conv(c, con_ref=False):
    """Descripción de la ficha (155 caracteres como máximo). Si se repite, lleva la referencia del BOE."""
    lab, org = nombre(c)
    cola = (f' Plazo de {c["plazo"]["n"]} días {c["plazo"]["clase"]} desde el {fecha(c["fecha"])}.' if c['plazo'] else f' Publicado en el BOE el {fecha(c["fecha"])}.')
    if con_ref: cola += f' Ref. {c["id"]}.'
    cab, cabe = f'{lab}. {org}.', 155 - len(cola)
    if len(cab) > cabe: cab = cab[:cabe - 1].rsplit(' ', 1)[0].rstrip(',.;:(') + '…'
    return ajusta_desc(cab + cola, ('Requisitos, plazo y enlace a las bases.', 'Datos del BOE.'))


def descs_unicas(cs):
    vistos = collections.Counter(desc_conv(c) for c in cs)
    return {c['id']: desc_conv(c, con_ref=vistos[desc_conv(c)] > 1) for c in cs}


def url_c(c):
    if c['id'] in URLS_FIJAS: return URLS_FIJAS[c['id']]
    lab, org = nombre(c)
    return f"convocatoria/{c['id'].lower()}-{slug(lab + ' ' + (c['mun'] or org or ''))[:70].strip('-')}"


TITULOS, DESCS, LASTMOD = {}, {}, {}
TURNO_TXT = {'libre': ' (acceso libre)', 'interna': ' (promoción interna)'}
INDEXNOW_KEY = '9f3c2a7e5b8d4f61a0c7e2b9d5f3a184'
PROVS = collections.defaultdict(list); MUNS = collections.defaultdict(list); CATS = collections.defaultdict(list)
for c in ACCESO:
    if c['prov']: PROVS[c['prov']].append(c)
    if c['mun'] and c['prov']: MUNS[(c['mun'], c['prov'])].append(c)
    CATS[c['cat']].append(c)
url_p = lambda p: f'provincia/{slug(p)}'
url_m = lambda m, p: f'ayuntamiento/{slug(m)}-{slug(p)}'
url_k = lambda k: f'oposiciones/{k}'
url_g = lambda g: f'guia/{g}'
GTONO = {g['slug']: CICLO[i % len(CICLO)] for i, g in enumerate(GUIAS)}
DIAS_S = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo']
COMUNIDADES = {
    'Andalucía': ['Almería', 'Cádiz', 'Córdoba', 'Granada', 'Huelva', 'Jaén', 'Málaga', 'Sevilla'],
    'Aragón': ['Huesca', 'Teruel', 'Zaragoza'], 'Principado de Asturias': ['Asturias'], 'Illes Balears': ['Illes Balears'],
    'Canarias': ['Las Palmas', 'Santa Cruz de Tenerife'], 'Cantabria': ['Cantabria'],
    'Castilla-La Mancha': ['Albacete', 'Ciudad Real', 'Cuenca', 'Guadalajara', 'Toledo'],
    'Castilla y León': ['Ávila', 'Burgos', 'León', 'Palencia', 'Salamanca', 'Segovia', 'Soria', 'Valladolid', 'Zamora'],
    'Cataluña': ['Barcelona', 'Girona', 'Lleida', 'Tarragona'], 'Comunitat Valenciana': ['Alicante', 'Castellón', 'Valencia'],
    'Extremadura': ['Badajoz', 'Cáceres'], 'Galicia': ['A Coruña', 'Lugo', 'Ourense', 'Pontevedra'], 'Comunidad de Madrid': ['Madrid'],
    'Región de Murcia': ['Murcia'], 'Comunidad Foral de Navarra': ['Navarra'], 'País Vasco': ['Álava', 'Bizkaia', 'Gipuzkoa'],
    'La Rioja': ['La Rioja'], 'Ceuta': ['Ceuta'], 'Melilla': ['Melilla'],
}
CCAA_DE = {p: ca for ca, ps in COMUNIDADES.items() for p in ps}
ART_CA = {'País Vasco': 'el ', 'Comunitat Valenciana': 'la '}  # artículo para «en …» y «de …»
url_ca = lambda ca: f'comunidad/{slug(ca)}'
url_kp = lambda k, p: f'oposiciones/{k}-en-{slug(p)}'
url_t = lambda t: f'titulacion/{t}'
# (slug, título, explicación, grupos, tono, icono). Títulos exigidos: art. 76 y disp. adic. 6.ª del TREBEP.
TITULACIONES = [
    ('sin-titulacion', 'Oposiciones sin titulación', 'Agrupaciones profesionales (antiguo grupo E): no se exige ningún título del sistema educativo.', ('E', 'AP'), 'verde', 'key'),
    ('eso', 'Oposiciones con la ESO', 'Grupo C2: se exige el título de Graduado en Educación Secundaria Obligatoria.', ('C2',), 'turquesa', 'book'),
    ('bachillerato', 'Oposiciones con Bachillerato o FP de grado medio', 'Grupo C1: se exige el título de Bachiller o el de Técnico (FP de grado medio).', ('C1',), 'azul', 'file'),
    ('fp-superior', 'Oposiciones con FP de grado superior', 'Grupo B: se exige el título de Técnico Superior.', ('B',), 'naranja', 'wrench'),
    ('universidad', 'Oposiciones con título universitario', 'Grupos A1 y A2: se exige un título universitario de grado.', ('A1', 'A2'), 'violeta', 'cap'),
]
TIT_DE = {g: t[0] for t in TITULACIONES for g in t[3]}
TIT_PESTANA = {  # título de pestaña: con el grupo, que es como también se busca
    'sin-titulacion': 'Oposiciones sin estudios {}: plazas sin titulación',
    'eso': 'Oposiciones con la ESO {}: plazas del grupo C2',
    'bachillerato': 'Oposiciones con Bachillerato {}: plazas del grupo C1',
    'fp-superior': 'Oposiciones con FP superior {}: plazas del grupo B',
    'universidad': 'Oposiciones con carrera {}: plazas A1 y A2',
}
TIT_FAQ = {  # (cómo se nombra el grupo, con su preposición, cómo sigue «oposiciones…») en las preguntas frecuentes
    'sin-titulacion': ('de agrupaciones profesionales (antiguo grupo E)', 'sin titulación'),
    'eso': ('del grupo C2', 'con la ESO'),
    'bachillerato': ('del grupo C1', 'con Bachillerato o FP de grado medio'),
    'fp-superior': ('del grupo B', 'con FP de grado superior'),
    'universidad': ('de los grupos A1 y A2', 'con un título universitario'),
}
url_s = lambda s: f'sistema/{s}'
# (slug, valor de c['sistema'], título, cómo se decide, tono, icono). Art. 61 del TREBEP: los mismos textos que la guía
# «Oposición, concurso-oposición o concurso». Solo los tres sistemas de acceso; la libre designación va en /funcionarios.
SISTEMAS_ACC = [
    ('oposicion', 'oposición', 'Convocatorias por oposición', 'Solo cuentan las pruebas.', 'azul', 'file'),
    ('concurso-oposicion', 'concurso-oposición', 'Convocatorias por concurso-oposición',
     'Se suman las pruebas y una valoración de méritos, como la experiencia o la formación. Los méritos no pueden decidir por sí solos el resultado.', 'violeta', 'scale'),
    ('concurso', 'concurso', 'Convocatorias por concurso', 'Solo se valoran los méritos. Es excepcional para el acceso.', 'naranja', 'trophy'),
]
SIS_SLUG = {v: sl for sl, v, *_ in SISTEMAS_ACC}
TIT = {t[0]: t for t in TITULACIONES}
G_NOMBRE = {'A1': 'A1', 'A2': 'A2', 'B': 'B', 'C1': 'C1', 'C2': 'C2', 'E': 'E', 'AP': 'Agrupaciones profesionales'}
G_TITULO = {'A1': 'grado universitario', 'A2': 'grado universitario', 'B': 'Técnico Superior', 'C1': 'Bachiller o Técnico', 'C2': 'Graduado en ESO', 'E': 'sin titulación', 'AP': 'sin titulación'}
CCAA = collections.defaultdict(list); KP = collections.defaultdict(list); TITS = collections.defaultdict(list); SIS = collections.defaultdict(list)
for c in ACCESO:
    if c['sistema'] in SIS_SLUG: SIS[SIS_SLUG[c['sistema']]].append(c)
    if c['prov'] in CCAA_DE: CCAA[CCAA_DE[c['prov']]].append(c)
    if c['prov'] and c['cat'] != 'otras': KP[(c['cat'], c['prov'])].append(c)
    for t in {TIT_DE[g] for g in c['grupos']}: TITS[t].append(c)
KP = {k: v for k, v in KP.items() if len(v) >= 3}
ANIO = (HOY - dt.timedelta(days=365)).isoformat()  # «último año»: los 365 días anteriores a HOY


def recientes(cs): return sum(1 for c in cs if c['fecha'] >= ANIO)


def pobre(cs):
    """Sin convocatorias abiertas y con menos de 2 en el último año: contenido pobre (noindex y fuera del sitemap)."""
    return not any(abierta(c) for c in cs) and recientes(cs) < 2


# Comunidades de una sola provincia: su página repite la de la provincia (noindex) y no tienen páginas categoría x comunidad.
UNIPROV = {ca for ca, ps in COMUNIDADES.items() if len(ps) == 1}
url_kca = lambda k, ca: f'oposiciones/{k}-en-{slug(ca)}'
CAKP = collections.defaultdict(list)
for c in ACCESO:
    _ca = CCAA_DE.get(c['prov'])
    if _ca and _ca not in UNIPROV and c['cat'] != 'otras': CAKP[(c['cat'], _ca)].append(c)
CAKP = {k: v for k, v in CAKP.items() if recientes(v) >= 3}  # solo combinaciones con 3 o más convocatorias en el último año
assert not {url_kca(k, ca) for k, ca in CAKP} & {url_kp(k, p) for k, p in KP}
MUN_DUP = {m for m, n in collections.Counter(m for m, _ in MUNS).items() if n > 1}  # mismo nombre en dos provincias
NOINDEX = set()


def pl(n, uno, varios): return f'{num(n)} {uno if n == 1 else varios}'


def ajusta_desc(base, colas=('Plazos y bases de cada una.', 'Actualizado cada día con el BOE.', 'Fechas de cierre y enlace oficial.')):
    """Descripción de 120 a 155 caracteres: añade frases de cola mientras quepan y recorta si se pasa."""
    d = base
    for x in colas:
        if len(d) >= 120: break
        if len(d) + 1 + len(x) <= 155: d += ' ' + x
    if len(d) > 155: d = d[:154].rsplit(' ', 1)[0].rstrip(',.;:') + '…'
    return d


def desc_listado(sujeto, cs, ab):
    na, pz = len(ab), sum(c['total'] or 0 for c in cs)
    ab_txt = f'{num(na)} con el plazo abierto hoy' if na else 'ninguna con el plazo abierto hoy'
    d = f'{sujeto}: {pl(len(cs), "convocatoria", "convocatorias")} en el BOE' + (f' con {pl(pz, "plaza", "plazas")}' if pz else '') + f', {ab_txt}.'
    if len(d) > 155: d = f'{sujeto}: {pl(na, "convocatoria abierta", "convocatorias abiertas")} hoy.'
    return ajusta_desc(d)


# ---------------- plantilla
# Bloques de anuncio fijos: los números de bloque de ad() son de ejemplo. Mientras no existan bloques
# reales en AdSense se queda en False y la web solo carga el script (sirve para la revisión y los anuncios automáticos).
BLOQUES_FIJOS = os.environ.get('ADSENSE_BLOQUES', '') == '1'


def ad(slot):
    if not ADSENSE or not BLOQUES_FIJOS: return ''
    return (f'<div class="w"><div class="ad" aria-label="Publicidad"><span>Publicidad</span><ins class="adsbygoogle" style="display:block" data-ad-client="{ADSENSE}" '
            f'data-ad-slot="{slot}" data-ad-format="auto" data-full-width-responsive="true"></ins><script>(adsbygoogle=window.adsbygoogle||[]).push({{}});</script></div></div>')


LOGO = lambda: f'<a class="logo" href="{U()}"><span class="mark">{ic("check")}</span><span>Plaza <b>Abierta</b></span></a>'


def seccion(path):
    s = (path or '').split('/')[0]
    return {'plazos-abiertos': 'plazos', 'mas-plazas': 'plazos', 'ultimos-dias': 'plazos', 'nuevas-oposiciones': 'plazos', 'oposiciones-discapacidad': 'plazos', PROX_PATH: 'plazos', 'oposiciones': 'cat', 'provincia': 'prov', 'provincias': 'prov', 'ayuntamiento': 'prov',
            'comunidad': 'prov', 'comunidades': 'prov', 'titulacion': 'tit', 'guia': 'guias', 'guias': 'guias', 'funcionarios': 'func',
            'calendario': 'cal', 'guardadas': 'fav'}.get(s)


# Cloudflare Web Analytics (sin cookies): lo inyecta Cloudflare solo en cada página (modo automático).
# No añadir aquí el fragmento manual: del 09/12 al 14/12/2026 convivieron los dos en la misma página
# y el contador dejó de registrar visitas. Con un único fragmento (el automático) vuelve a contar.
CF_BEACON = ''


def head(title, desc, path, extra='', noindex=False, rss=None):
    canon = DOMAIN + '/' + path if path else DOMAIN + '/'
    ads = (f'<meta name="google-adsense-account" content="{ADSENSE}">'
           f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE}" crossorigin="anonymous"></script>') if ADSENSE else ''
    base = '' if PREVIEW else '/'
    sec = seccion(path)
    cur = ' aria-current="page"'
    nav = ''.join(f'<a href="{U(h)}"{cur if sec == k else ""}>{t}</a>' for k, h, t in
                  [('plazos', 'plazos-abiertos', 'Plazos abiertos'), ('cat', 'oposiciones', 'Categorías'), ('prov', 'provincias', 'Provincias'),
                   ('tit', 'titulacion', 'Titulación'), ('guias', 'guias', 'Guías')])
    nav += f'<a class="navfav" href="{U("guardadas")}"{cur if sec == "fav" else ""}>{ic("star2")}<span>Guardadas</span><small id="favn" hidden></small></a>'
    feed = f'<link rel="alternate" type="application/rss+xml" title="{E(rss[1])}" href="{base}{rss[0]}">' if rss else f'<link rel="alternate" type="application/rss+xml" title="{SITE}: últimas convocatorias" href="{base}rss.xml">'
    return f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{canon}">{'<meta name="robots" content="noindex">' if noindex else ''}
<meta name="theme-color" content="#0c1a3d"><meta property="og:image" content="{DOMAIN}/og.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image"><meta property="og:type" content="website"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{canon}"><meta property="og:site_name" content="{SITE}"><meta property="og:locale" content="es_ES">
<link rel="icon" href="{base}favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="{base}apple-touch-icon.png"><link rel="manifest" href="{base}manifest.webmanifest">{feed}<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,700;12..96,800&family=Public+Sans:wght@400;600;700&display=swap" rel="stylesheet"><link rel="stylesheet" href="{base}estilo.css">{ads}{CF_BEACON}{extra}</head><body>
<a class="skip" href="#main">Saltar al contenido</a>
<header class="top"><div class="w topin">{LOGO()}
<nav class="menu" aria-label="Principal">{nav}<a class="btn btn-acc btn-sm" href="{U('calendario')}">{ic('cal')}Calendario</a></nav></div></header>'''


def foot():
    base = '' if PREVIEW else '/'
    li = lambda items: '<ul>' + ''.join(f'<li><a href="{U(h)}">{t}</a></li>' for h, t in items) + '</ul>'
    return (f'<footer><div class="w foot"><div>{LOGO()}<p>Cada mañana leemos el Boletín Oficial del Estado y ordenamos todas las convocatorias. '
            f'Comprueba siempre las bases oficiales antes de presentar tu solicitud.</p></div>'
            f'<div><h3>Buscar oposiciones</h3>{li([("plazos-abiertos", "Plazos abiertos"), ("oposiciones", "Por categoría"), ("provincias", "Por provincia"), ("comunidades", "Por comunidad autónoma"), ("titulacion", "Por titulación"), ("sistema", "Por sistema de acceso"), (DISC_PATH, "Con reserva por discapacidad"), ("funcionarios", "Para funcionarios")] + [(OEP_PATH[a], f"Oferta de empleo público {a}") for a in sorted(OEP_PATH)[-1:]])}</div>'
            f'<div><h3>Herramientas</h3>{li([("calendario", "Calendario de cierres"), ("guardadas", "Mis convocatorias guardadas"), ("alertas", "Alertas y RSS"), ("novedades", "Novedades de procesos"), ("estadisticas", "Estadísticas")])}</div>'
            f'<div><h3>La web</h3>{li([("guias", "Guías para opositar"), ("sobre-los-datos", "Sobre los datos"), ("aviso-legal", "Aviso legal"), ("privacidad", "Privacidad y cookies")])}</div></div>'
            f'<div class="w legal">© {HOY.year} {SITE}. Web independiente: no pertenece a ninguna administración. Fuente: Boletín Oficial del Estado.</div></footer>'
            f'<script src="{base}app.js" defer></script></body></html>')


def crumbs(items):
    ld = json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": t, **({"item": DOMAIN + ('/' if h in ('', 'index.html', '/') else '/' + h.lstrip('/').replace('.html', '').replace('--', '/'))} if h is not None else {})}
        for i, (t, h) in enumerate(items)]}, ensure_ascii=False)
    parts = []
    for i, (t, h) in enumerate(items):
        if i: parts.append(ic('chev'))
        parts.append(f'<a href="{h}">{E(t)}</a>' if h is not None else f'<span>{E(t)}</span>')
    return f'<script type="application/ld+json">{ld}</script><nav class="crumbs" aria-label="Migas de pan">{"".join(parts)}</nav>'


def estado(c):
    if not c['plazo']: return '<span class="st sd">Plazo en las bases</span>'
    cl, d, n = c['plazo']['cierre'], dias(c), nivel(c)
    txt = f'Cerrada el {corta(cl)}' if d < 0 else 'Último día, hoy' if d == 0 else f'Cierra en {d} {"día" if d == 1 else "días"} · {corta(cl)}' if d <= 7 else f'Abierta hasta el {corta(cl)}'
    return f'<span class="st{(" " + n) if n else ""}" data-cierre="{cl}">{txt}</span>'


def barra(c):
    if not c['plazo']: return ''
    p, cl = dt.date.fromisoformat(c['fecha']), dt.date.fromisoformat(c['plazo']['cierre'])
    pct = min(100, max(3, (HOY - p).days / max(1, (cl - p).days) * 100))
    n = nivel(c)
    return f'<span class="bar{(" " + n) if n else ""}" data-cierre="{c["plazo"]["cierre"]}" data-pub="{c["fecha"]}" style="--p:{pct:.1f}%" aria-hidden="true"><i></i></span>'


def tag(k):
    t, i = tono(k)
    return f'<span class="tag t-{t}">{ic(i)}{E(CAT[k])}</span>'


def fav_btn(c, grande=False):
    lab, org = nombre(c)
    cl = c['plazo']['cierre'] if c['plazo'] else ''
    cls, txt = ('btn btn-out btn-block fav', '<span>Guardar convocatoria</span>') if grande else ('fav', '')
    return (f'<button type="button" class="{cls}" data-id="{c["id"]}" data-u="{U(url_c(c))}" data-t="{E(lab)}" data-o="{E(org)}" data-c="{cl}" '
            f'data-k="{tono(c["cat"])[0]}" aria-pressed="false" aria-label="Guardar: {E(lab)}" title="Guardar">{ic("star2")}{txt}</button>')


def fila(c, con_tag=True):
    lab, org = nombre(c); t, _ = tono(c['cat'])
    meta = [f'<span>{ic("cal")}{corta(c["fecha"])}</span>']
    if c['total']: meta.append(f'<span>{ic("users")}{num(c["total"])} {"plaza" if c["total"] == 1 else "plazas"}</span>')
    if c['turno'] == 'promoción interna': meta.append('<span>Promoción interna</span>')
    return (f'<li class="cv t-{t}" data-cat="{c["cat"]}"><a class="cv-main" href="{U(url_c(c))}">{tag(c["cat"]) if con_tag else ""}<b class="cv-t">{E(lab)}</b>'
            f'<span class="cv-org">{ic("pin")}{E(org)}</span></a>'
            f'<div class="cv-side"><div class="cv-top">{estado(c)}{fav_btn(c)}</div>{barra(c)}<span class="cv-meta">{"".join(meta)}</span></div></li>')


def lista(cs, vacio='No hay convocatorias en este apartado ahora mismo.', con_tag=True):
    return '<ul class="cvs">' + ''.join(fila(c, con_tag) for c in cs) + '</ul>' if cs else f'<p class="empty">{ic("info")}{vacio}</p>'


def filtros(cs):
    cnt = collections.Counter(c['cat'] for c in cs)
    if len(cnt) < 2: return ''
    chips = [f'<button type="button" class="chip" data-f="*" aria-pressed="true">Todas <small>{num(len(cs))}</small></button>']
    for k, n in sorted(cnt.items(), key=lambda kv: (kv[0] == 'otras', -kv[1])):
        t, i = tono(k)
        chips.append(f'<button type="button" class="chip t-{t}" data-f="{k}" aria-pressed="false">{ic(i)}{E(CAT[k])} <small>{n}</small></button>')
    return f'<div class="filtros" role="group" aria-label="Filtrar por categoría"><div class="chips">{"".join(chips)}</div></div>'


def tiles(items):
    """items: (título, enlace, subtítulo html, tono, icono)"""
    return '<ul class="tiles">' + ''.join(f'<li><a class="tile t-{t}" href="{h}"><span class="ico">{ic(i)}</span><b>{E(tt)}</b><span class="s">{s}</span>{ic("arrow", "go")}</a></li>'
                                          for tt, h, s, t, i in items) + '</ul>'


def guias_html(gs):
    return '<ul class="guides">' + ''.join(f'<li class="t-{GTONO[g["slug"]]}"><a href="{U(url_g(g["slug"]))}"><b>{E(g["titulo"])}</b><span>{E(g["resumen"])}</span>'
                                           f'<em>Leer guía {ic("arrow")}</em></a></li>' for g in gs) + '</ul>'


def ph(items, h1, lede, k_tono='azul', icono=None, derecha=''):
    ico = f'<div class="ph-ico"><span class="ico">{ic(icono)}</span></div>' if icono else ''
    return (f'<section class="ph t-{k_tono}"><div class="w">{crumbs(items)}<div class="ph-in"><div>{ico}<h1>{h1}</h1>'
            f'<p class="lede">{lede}</p></div>{derecha}</div></div></section>')


def sec_h(titulo, sub='', enlace=None):
    s = f'<p>{sub}</p>' if sub else ''
    a = f'<a class="btn btn-out btn-sm" href="{enlace[0]}">{enlace[1]} {ic("arrow", "go")}</a>' if enlace else ''
    return f'<div class="sec-h"><div><h2>{titulo}</h2>{s}</div>{a}</div>'


def write(path, txt):
    f = os.path.join(OUT, 'index.html' if not path else (path.replace('/', '--') + '.html') if PREVIEW else path + '.html')
    os.makedirs(os.path.dirname(f), exist_ok=True)
    open(f, 'w').write(txt)


# ---------------- páginas
NOMBRES_RX = re.compile(r'\b(?:a |de )?(?:don|doña|D\.ª?|Dña\.?)\s+[A-ZÁÉÍÓÚÑ]')


def texto_seg(y):
    """Qué dice el anuncio posterior, sin la cabecera («Resolución de…, de la Subsecretaría, por la que…») ni nombres de personas."""
    t = genero(y['titulo'])
    if NOMBRES_RX.search(t):  # nombramientos con nombre y apellidos: se enlazan, pero el nombre no se copia
        return 'Nombramiento publicado en el BOE.' if y['seg'] == 'nombramiento' else SEG_TIPOS[y['seg']][0] + ': consulta el anuncio en el BOE.'
    rem = re.split(r'\bpor (?:la|el) que (?:se )?|,? que (?=deja|anula)|,? de (?=correcci[oó]n)', t, maxsplit=1)
    rem = (rem[1] if len(rem) > 1 else t).strip()
    rem = rem[0].upper() + rem[1:]
    return rem if len(rem) <= 280 else rem[:280].rsplit(' ', 1)[0].rstrip(',;:') + '…'


def seguimiento_html(c):
    seg = SEG.get(c['id'], [])
    local = (c['dep'] or '').upper() == 'ADMINISTRACIÓN LOCAL'
    pasos = [(c['fecha'], 'Convocatoria', 'azul', 'Se publica la convocatoria en el BOE' + ('; desde el día siguiente corre el plazo de solicitudes.' if c['plazo'] else '.'), c['html'], c['id'])]
    pasos += [(y['fecha'], SEG_TIPOS[y['seg']][0], SEG_TIPOS[y['seg']][1], texto_seg(y), y.get('html'), y['id']) for y in seg]
    li = ''.join(f'<li class="t-{tn}"><span class="tl-dot" aria-hidden="true"></span><div class="tl-c"><div class="tl-h"><time datetime="{f}">{fecha(f)}</time><span class="tag">{E(lab)}</span></div>'
                 f'<p>{E(txt)}</p>' + (f'<a class="tl-a" href="{E(h)}" rel="nofollow">{ic("ext")}Ver en el BOE <small>{E(r)}</small></a>' if h else '') + '</div></li>'
                 for f, lab, tn, txt, h, r in pasos)
    anulada = any(y['seg'] == 'anulacion' for y in seg)
    aviso = (f'<p class="tl-alerta">{ic("info")}El BOE ha publicado después un anuncio que deja sin efecto esta convocatoria o parte de ella. Léelo antes de presentar la solicitud.</p>'
             if anulada else '')
    if seg:
        nota = ('Solo enlazamos un anuncio cuando su título cita esta convocatoria. Puede haber otros que no la citen; '
                'el organismo los publica también en su sede electrónica.')
    elif local:
        nota = ('Todavía no hay anuncios posteriores de esta convocatoria en el BOE. En los ayuntamientos y diputaciones, las listas de admitidos, '
                'el tribunal y las fechas de examen suelen publicarse solo en el boletín de la provincia o en la sede electrónica del organismo.')
    else:
        nota = ('Todavía no hay anuncios posteriores de esta convocatoria en el BOE. Cuando se publiquen las listas de admitidos, el tribunal, '
                'la fecha de examen o los aprobados y su título cite esta convocatoria, aparecerán aquí.')
    return (f'<section class="block" id="seguimiento"><h2>{ic("route")}Seguimiento en el BOE</h2>{aviso}<ol class="tl">{li}</ol>'
            f'<p class="note">{nota}</p></section>')


DISC_PATH = 'oposiciones-discapacidad'


def texto_reserva(c):
    """«1 plaza de Conserje», «88 plazas del turno libre» o, si el anuncio no da la cifra, «Sí, según el anuncio»."""
    r = c['reserva']
    if r['den']: return ' y '.join(f'{pl(d["n"], "plaza", "plazas")} de {d["den"]}' for d in r['den'])
    return pl(r['n'], 'plaza', 'plazas') if r['n'] else 'El anuncio la menciona sin cifra: mira las bases'


def pagina_discapacidad():
    """Convocatorias de acceso cuyo anuncio reserva plazas a personas con discapacidad (campo «reserva» de extraer.py)."""
    cs = [c for c in ACCESO if c['reserva']]
    ab = sorted([c for c in cs if abierta(c)], key=lambda c: c['plazo']['cierre'])
    pz = sum(c['reserva']['n'] or 0 for c in ab)
    filas = ''
    for c in ab:
        lab, org = nombre(c)
        filas += f'<tr><td><a href="{U(url_c(c))}">{E(lab)}</a><br><small>{E(org)}</small></td><td>{E(texto_reserva(c))}</td><td>{corta(c["plazo"]["cierre"])}</td></tr>'
    tabla = (f'<section class="w sec">{sec_h("Cuántas plazas se reservan en cada una", "Lo que dice el anuncio del BOE. No incluye las reservadas dentro de la promoción interna.")}'
             f'<div class="scroll"><table><thead><tr><th>Convocatoria</th><th>Plazas reservadas</th><th>Cierre estimado</th></tr></thead><tbody>{filas}</tbody></table></div></section>') if ab else ''
    por_k = collections.Counter(c['cat'] for c in cs if c['cat'] != 'otras').most_common(3)
    guia = U(url_g('cupo-de-discapacidad'))
    qs = [('¿Qué oposiciones con plazas para personas con discapacidad están abiertas?',
           f'A {fecha(HOY.isoformat())}, {pl(len(ab), "convocatoria con el plazo abierto reserva", "convocatorias con el plazo abierto reservan")} plazas en su anuncio del BOE' + (f', y las que dan la cifra suman {pl(pz, "plaza", "plazas")}' if pz else '')
           + '.' + (f' La primera en cerrar lo hace, según nuestra estimación, el {fecha(ab[0]["plazo"]["cierre"])}.' if ab else '')),
          ('¿Qué grado de discapacidad hace falta?', f'Un grado reconocido igual o superior al 33 %, que hay que acreditar como digan las bases. Lo explicamos en la <a href="{guia}">guía del cupo de reserva</a>.'),
          ('¿Cuántas plazas se reservan por ley?', 'Cada oferta de empleo público tiene que reservar al menos el 7 % de las vacantes, y dentro de ese cupo al menos el 2 % de las plazas para personas con discapacidad intelectual (artículo 59 del Estatuto Básico del Empleado Público). El porcentaje se aplica a la oferta completa, no a cada convocatoria: por eso muchas no tienen plazas reservadas.'),
          ('¿Puedo presentarme si la convocatoria no reserva plazas?', 'Sí, por el turno general y con los mismos requisitos que el resto. También puedes pedir adaptaciones de tiempo y medios para hacer las pruebas: hay que solicitarlas al presentar la instancia, como indiquen las bases.'),
          ('¿Están aquí todas las que tienen reserva?', 'No necesariamente. Aparecen las que lo dicen con claridad en el anuncio del BOE. Muchos ayuntamientos solo lo ponen en las bases, que se publican en el boletín de la provincia o de la comunidad.')]
    if por_k:
        qs.insert(1, ('¿En qué puestos hay más convocatorias con reserva?', f'De las {num(len(cs))} convocatorias con reserva leídas en el BOE desde el {fecha(min(raw["dias"]))}, las que más se repiten son '
                      + ', '.join(f'<a href="{U(url_k(k))}">{E(CAT[k].lower())}</a> ({num(v)})' for k, v in por_k) + '.'))
    write(DISC_PATH, pagina_listado(DISC_PATH, 'Oposiciones con plazas para personas con discapacidad',
                                    'Convocatorias cuyo anuncio en el BOE reserva plazas a personas con discapacidad. Arriba, las que tienen el plazo abierto.', cs,
                                    [('Inicio', U()), ('Plazos abiertos', U('plazos-abiertos')), ('Discapacidad', None)],
                                    ajusta_desc(f'Oposiciones con reserva para personas con discapacidad: {pl(len(ab), "convocatoria abierta", "convocatorias abiertas")} hoy' + (f' y {pl(pz, "plaza reservada", "plazas reservadas")}' if pz else '') + '.'),
                                    ficha=f'«Plazas anunciadas» cuenta todas las de cada convocatoria, no solo las reservadas. Para optar al cupo hay que marcarlo en la solicitud y acreditar un grado del 33 % o más. <a href="{guia}">Cómo funciona el cupo</a>.',
                                    extra=tabla + faq_html(qs), icono='users', con_filtros=True, tono_ph='violeta', ord_abiertas=ab, titulo=f'Oposiciones para personas con discapacidad {HOY.year}'))
    return DISC_PATH


def pagina_conv(c):
    lab, org = nombre(c); t, icono = tono(c['cat'])
    sub = f' en {c["mun"]}' if c['mun'] else ''
    title = TITULOS.get(c['id']) or titulo_conv(c)
    desc = DESCS.get(c['id']) or desc_conv(c)
    boe = f'<a class="btn btn-lg btn-block" href="{E(c["html"])}" rel="nofollow">{ic("ext")}Ver el anuncio en el BOE</a>' if c['html'] else ''
    pdf = f'<a class="btn btn-out btn-block" href="{E(c["pdf"])}" rel="nofollow">{ic("down")}Descargar el PDF</a>' if c['pdf'] else ''
    if c['plazo']:
        d, n = dias(c), nivel(c)
        big = ('Cerrada', f'el {corta(c["plazo"]["cierre"])}') if d < 0 else ('Hoy', 'es el último día') if d == 0 else (str(d), f'{"día" if d == 1 else "días"} para el cierre')
        count = (f'<div class="count{(" " + n) if n else ""}" data-cierre="{c["plazo"]["cierre"]}"><span class="lab">{ic("clock")}Plazo: {c["plazo"]["n"]} días {c["plazo"]["clase"]}</span>'
                 f'<div class="big"><b>{big[0]}</b><span>{big[1]}</span></div>{barra(c)}'
                 f'<div class="dates"><span>Publicada el {corta(c["fecha"])}</span><span>Cierre estimado: {corta(c["plazo"]["cierre"])}</span></div>'
                 f'<div class="btns">{boe}{pdf}</div></div>')
    else:
        count = (f'<div class="count none"><span class="lab">{ic("clock")}Plazo de solicitudes</span><div class="big"><b>Consulta las bases</b></div>'
                 f'<p class="note" style="margin:0">El anuncio no indica el plazo de forma que podamos leerlo con seguridad.</p><div class="btns">{boe}{pdf}</div></div>')
    facts = [('landmark', 'Organismo', E(org), True), ('cal', 'Publicado en el BOE', fecha(c['fecha']), False)]
    if c['total']: facts.append(('users', 'Plazas', num(c['total']), False))
    if c['sistema']:
        sis_txt = c['sistema'].capitalize()
        if c['sistema'] in SIS_SLUG and not c['interno']: sis_txt = f'<a href="{U(url_s(SIS_SLUG[c["sistema"]]))}">{sis_txt}</a>'
        facts.append(('scale', 'Sistema de acceso', sis_txt, False))
    if c['turno']: facts.append(('door', 'Turno', 'Promoción interna: solo para quien ya trabaja en la administración' if c['turno'] == 'promoción interna' else c['turno'].capitalize(), False))
    if c['plazo']:
        facts.append(('clock', 'Plazo de solicitudes', f'{c["plazo"]["n"]} días {c["plazo"]["clase"]}', False))
        facts.append(('bell', 'Fecha estimada de cierre', fecha(c['plazo']['cierre']), False))
    if c['reserva'] and not c['interno']:
        facts.append(('users', 'Reserva por discapacidad', f'{E(texto_reserva(c))} · <a href="{U(DISC_PATH)}">Más con reserva</a>', True))
    if c['bases']: facts.append(('file', 'Bases completas', f'{E(c["bases"]["boletin"])}, n.º {E(c["bases"]["num"])}, de {E(c["bases"]["fecha"])}', True))
    if c['grupos']:
        gtxt = ', '.join(G_NOMBRE[g] for g in c['grupos'])
        titus = list(dict.fromkeys(TIT_DE[g] for g in c['grupos']))
        enl = ' · '.join(f'<a href="{U(url_t(x))}">{E(TIT[x][1].replace("Oposiciones ", ""))}</a>' for x in titus)
        nota = '<small class="sub">Deducido de la subescala: confírmalo en las bases.</small>' if c['grupo_origen'] == 'subescala' else ''
        facts.append(('cap', 'Grupo y titulación', f'{"Grupos" if len(c["grupos"]) > 1 else "Grupo"} {gtxt}: {enl}{nota}', True))
    if c['id'] in OEP_DE:
        oa, ok = OEP_DE[c['id']]
        facts.append(('coins', 'Oferta de empleo público', f'<a href="{U(OEP_PATH[oa])}">Cita la oferta del Estado de {oa}</a> (Real Decreto {E(oep.OEP[oa]["normas"][ok]["rd"])})', True))
    facts.append((icono, 'Categoría', f'<a href="{U(url_k(c["cat"]))}">{E(CAT[c["cat"]])}</a>', False))
    if c['prov']: facts.append(('pin', 'Provincia', f'<a href="{U(url_p(c["prov"]))}">{E(c["prov"])}</a>', False))
    if c['prov'] in CCAA_DE: facts.append(('map', 'Comunidad autónoma', f'<a href="{U(url_ca(CCAA_DE[c["prov"]]))}">{E(CCAA_DE[c["prov"]])}</a>', False))
    facts_html = ''.join(f'<div{" class=wide" if w else ""}><span class="ico">{ic(i)}</span><span><dt>{k}</dt><dd>{v}</dd></span></div>' for i, k, v, w in facts)
    tabla_p = ''
    if len(c['plazas']) > 1:
        tabla_p = (f'<section class="block"><h2>{ic("list")}Plazas convocadas</h2><div class="scroll"><table><thead><tr><th>Plazas</th><th>Denominación</th></tr></thead><tbody>'
                   + ''.join(f'<tr><td><b>{num(p["n"])}</b></td><td>{E(p["den"][0].upper() + p["den"][1:])}{TURNO_TXT.get(p.get("turno"), "")}</td></tr>' for p in c['plazas']) + '</tbody></table></div></section>')
    rel = [x for x in ACCESO if x['id'] != c['id'] and (x['cat'] == c['cat'] and x['prov'] == c['prov']) and abierta(x)][:6] or \
          [x for x in ACCESO if x['id'] != c['id'] and x['cat'] == c['cat'] and abierta(x)][:6]
    texto = raw['items'][c['id']].get('texto') or ''
    ld = json.dumps({"@context": "https://schema.org", "@type": "JobPosting", "title": lab, "description": (texto or lab)[:4000],
                     "datePosted": c['fecha'], "hiringOrganization": {"@type": "Organization", "name": org},
                     **({"validThrough": c['plazo']['cierre'] + 'T23:59:59+01:00'} if c['plazo'] else {}),
                     **({"totalJobOpenings": c['total']} if c['total'] else {}),
                     "jobLocation": {"@type": "Place", "address": {"@type": "PostalAddress", "addressCountry": "ES", **({"addressLocality": c['mun']} if c['mun'] else {}), **({"addressRegion": c['prov']} if c['prov'] else {})}},
                     "employmentType": "FULL_TIME"}, ensure_ascii=False) if not c['interno'] else None
    items = [('Inicio', U())]
    items.append(('Para funcionarios', U('funcionarios')) if c['interno'] else (CAT[c['cat']], U(url_k(c['cat']))))
    items.append((lab, None))
    tags = tag(c['cat'])
    if c['interno']: tags += '<span class="tag t-violeta">Para funcionarios</span>'
    if any(y['seg'] == 'anulacion' for y in SEG.get(c['id'], [])): tags += f'<a class="tag t-rojo" href="#seguimiento">{ic("info")}Anuncio de anulación</a>'
    if c['turno'] == 'promoción interna': tags += '<span class="tag t-pizarra">Promoción interna</span>'
    elif c['turno'] and 'libre' in c['turno']: tags += f'<span class="tag t-verde">{ic("check")}Turno libre</span>'
    bases = f" en el {E(c['bases']['boletin'])}" if c['bases'] else ''
    cierre_txt = f", que termina aproximadamente el {fecha(c['plazo']['cierre'])}" if c['plazo'] else ''
    pasos = [('Lee las bases', f'Están{bases or " en el boletín oficial"}. Comprueba que cumples los requisitos de titulación, edad y nacionalidad.'),
             ('Presenta la solicitud', f'Dentro del plazo{cierre_txt}. Normalmente se hace en la sede electrónica o en el registro del organismo.'),
             ('Paga la tasa', 'Si las bases exigen tasa de examen, págala y guarda el justificante.'),
             ('Sigue el proceso', 'Las listas de admitidos y las fechas de examen se publican en el boletín o en la web del organismo. Las que salen en el BOE las enlazamos arriba, en «Seguimiento».')]
    guias_lat = ''.join(f'<a class="btn btn-ghost btn-sm" style="justify-content:flex-start" href="{U(url_g(s))}">{ic("arrow")}{E(tt)}</a>'
                        for s, tt in [('calcular-plazos', 'Cómo se calcula el plazo'), ('requisitos-generales', 'Requisitos generales'), ('grupos-y-titulacion', 'Qué título necesitas')])
    mas = f'<a class="chip t-{t}" href="{U(url_k(c["cat"]))}">{ic(icono)}Más de {E(CAT[c["cat"]])} <small>{sum(1 for x in CATS[c["cat"]] if abierta(x))}</small></a>'
    if c['prov'] and c['prov'] in PROVS: mas += f'<a class="chip" href="{U(url_p(c["prov"]))}">{ic("pin")}Más en {E(c["prov"])} <small>{sum(1 for x in PROVS[c["prov"]] if abierta(x))}</small></a>'
    if (c['cat'], c['prov']) in KP and not c['interno']:
        kp_cs = KP[(c['cat'], c['prov'])]
        mas = f'<a class="chip t-{t}" href="{U(url_kp(c["cat"], c["prov"]))}">{ic(icono)}{E(CAT[c["cat"]])} en {E(c["prov"])} <small>{sum(1 for x in kp_cs if abierta(x))}</small></a>' + mas
    for g_sl in dict.fromkeys(TIT_DE[g] for g in c['grupos']):
        mas += f'<a class="chip t-{TIT[g_sl][4]}" href="{U(url_t(g_sl))}">{ic(TIT[g_sl][5])}{E(TIT[g_sl][1])}</a>'
    texto_html = (f'<section class="block"><h2>{ic("file")}Texto del anuncio</h2><div class="oficialtxt"><p>{E(texto)}</p></div>'
                  f'<p class="note">Texto tal y como se publicó en el Boletín Oficial del Estado. Referencia: {E(c["id"])}.</p></section>') if texto else ''
    pasos_html = ''.join(f'<li><b>{a}</b><span>{b}</span></li>' for a, b in pasos)
    boe_side = f'<a class="btn btn-out btn-sm" href="{E(c["html"])}" rel="nofollow">{ic("ext")}Abrir en el BOE</a>' if c['html'] else ''
    url_abs = DOMAIN + '/' + url_c(c)
    aviso = ''
    if abierta(c):
        cl = dt.date.fromisoformat(c['plazo']['cierre'])
        gcal = ('https://calendar.google.com/calendar/render?action=TEMPLATE&text=' + quote('Cierra el plazo: ' + lab)
                + f'&dates={cl:%Y%m%d}/{cl + dt.timedelta(days=1):%Y%m%d}&details=' + quote(f'{org}. Fecha estimada: compruébala en las bases. {url_abs}'))
        base = '' if PREVIEW else '/'
        aviso = (f'<a class="btn btn-ghost btn-sm" href="{base}ics/{c["id"].lower()}.ics" download>{ic("cal")}Añadir a mi calendario (.ics)</a>'
                 f'<a class="btn btn-ghost btn-sm" href="{E(gcal)}" rel="nofollow noopener" target="_blank">{ic("cal")}Añadir a Google Calendar</a>')
    txt_sh = quote(f'{lab} · {org}: {url_abs}')
    compartir = (f'<div class="share"><a class="sh sh-wa" href="https://wa.me/?text={txt_sh}" rel="nofollow noopener" target="_blank">{ic("chat")}WhatsApp</a>'
                 f'<a class="sh sh-tg" href="https://t.me/share/url?url={quote(url_abs)}&text={quote(lab)}" rel="nofollow noopener" target="_blank">{ic("send")}Telegram</a>'
                 f'<button type="button" class="sh sh-cp" data-copy="{E(url_abs)}">{ic("copy")}<span>Copiar enlace</span></button></div>')
    rel_html = ''
    if rel:
        rel_html = (f'<section class="w sec">{sec_h("Otras convocatorias abiertas parecidas", "Más plazas de " + E(CAT[c["cat"]].lower()) + " con el plazo abierto.", (U(url_k(c["cat"])), "Ver todas"))}'
                    f'{lista(rel)}</section>')
    return (head(title, desc, url_c(c), f'<script type="application/ld+json">{ld}</script>' if ld else '')
            + f'''<main id="main" class="t-{t}"><section class="ph"><div class="w">{crumbs(items)}
<div class="conv-h"><div><div class="tags">{tags}</div><h1>{E(lab)}</h1><p class="org">{ic('pin')}{E(org)}</p></div>{count}</div></div></section>
<div class="w body2"><div><dl class="facts">{facts_html}</dl>{tabla_p}
{seguimiento_html(c)}
{texto_html}
<section class="block"><h2>{ic('list')}Cómo presentarte</h2><ol class="steps">{pasos_html}</ol></section></div>
<aside><div class="side-card"><h3>{ic('bell')}Que no se te pase</h3><p>Guárdala en este navegador o añade el cierre a tu calendario, con aviso tres días antes.</p>
{fav_btn(c, True)}{aviso}</div>
<div class="side-card"><h3>{ic('share')}Compartir</h3>{compartir}</div>
<div class="side-card"><h3>{ic('file')}Documentos oficiales</h3><p>Antes de presentar la solicitud, lee las bases completas: allí están los requisitos, el temario y cómo se presenta la instancia.</p>
{boe_side}</div>
<div class="side-card"><h3>{ic('book')}Guías útiles</h3><div style="display:grid;gap:2px">{guias_lat}</div></div>
<div class="side-card"><h3>{ic('search')}Seguir buscando</h3><div class="chips">{mas}</div></div></aside></div>
{ad('1000000001')}
{rel_html}</main>''' + foot())


def pagina_listado(path, h1, lede, cs, crumbs_items, desc, ficha='', extra='', k=None, icono=None, con_filtros=False, tono_ph='azul', ord_abiertas=None, rss=None, noindex=False, titulo=None):
    """desc: texto fijo, o None para generarla con las cifras de la página (sujeto = h1 con el año). titulo: el de la pestaña, si no es el h1."""
    ab = ord_abiertas if ord_abiertas is not None else [c for c in cs if abierta(c)]
    if noindex: NOINDEX.add(path)
    resto = [c for c in cs if not abierta(c)][:60]
    if k: tono_ph, icono = tono(k)
    k2 = ('Cierran en 7 días', sum(1 for c in ab if dias(c) <= 7)) if ord_abiertas is not None else ('Último año', recientes(cs))
    kpis = (f'<dl class="kpis"><div><dt>Plazo abierto</dt><dd>{num(len(ab))}</dd></div><div><dt>{k2[0]}</dt><dd>{num(k2[1])}</dd></div>'
            f'<div><dt>Plazas anunciadas</dt><dd>{num(sum(c["total"] or 0 for c in cs))}</dd></div></dl>')
    call = (f'<section class="w sec t-{tono_ph}"><div class="callout"><span class="ico">{ic("info")}</span><div><h2>Qué tienes que saber</h2><p>{ficha}</p></div></div></section>') if ficha else ''
    if cs: LASTMOD[path] = max(c['fecha'] for c in cs)
    t_h1 = f'{h1} {HOY.year}' if h1.startswith('Oposiciones') and not re.search(r'\b20\d\d\b', h1) else h1
    titulo = titulo or t_h1
    if len(titulo) + len(SITE) + 3 <= 65: titulo += f' | {SITE}'
    if desc is None: desc = desc_listado(t_h1, cs, ab)
    return (head(titulo, desc, path, rss=rss, noindex=noindex) + '<main id="main">' + ph(crumbs_items, E(t_h1), lede, tono_ph, icono, kpis) + call
            + f'''<section class="w sec">{sec_h(f'Con plazo abierto <span class="badge t-verde">{num(len(ab))}</span>', 'Las primeras son las que cierran antes.' if ord_abiertas is not None else '')}
{filtros(ab) if con_filtros else ''}{lista(ab, 'Ahora mismo no hay convocatorias con el plazo abierto. Abajo tienes las más recientes.', con_tag=not k)}</section>{ad('1000000002')}
{f'<section class="w sec">{sec_h("Convocatorias recientes", "Con el plazo cerrado o con el plazo en las bases.")}{lista(resto, con_tag=not k)}</section>' if resto else ''}{extra}</main>''' + foot())


def faq_html(qs):
    """Preguntas frecuentes visibles + FAQPage con el mismo texto."""
    ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub('<[^>]+>', '', a)}} for q, a in qs]}, ensure_ascii=False)
    return (f'<section class="w sec faq">{sec_h("Preguntas frecuentes")}' + ''.join(f'<details><summary>{E(q)}</summary><p>{a}</p></details>' for q, a in qs)
            + f'</section><script type="application/ld+json">{ld}</script>')


def abiertas_n(cs): return sum(1 for c in cs if abierta(c))


def solo_tit(sl):
    """Convocatorias en las que todos los puestos son de esa titulación: las que mezclan grupos no sirven de ejemplo."""
    return [c for c in TITS.get(sl, []) if {TIT_DE[g] for g in c['grupos']} == {sl}]


def cats_tit(sl):
    """Categorías con más convocatorias en el último año de una titulación: [(categoría, convocatorias)]."""
    return collections.Counter(c['cat'] for c in solo_tit(sl) if c['cat'] != 'otras' and c['fecha'] >= ANIO).most_common(8)


def faq_tit(sl):
    """FAQ de una titulación, solo con cifras de las convocatorias del BOE en las que consta (o se deduce) el grupo."""
    grupo, con = TIT_FAQ[sl]
    cs = solo_tit(sl)
    ab = sorted([c for c in cs if abierta(c)], key=lambda c: c['plazo']['cierre'])
    hoy = fecha(HOY.isoformat())
    qs = []
    todas = abiertas_n(TITS.get(sl, []))
    if todas:
        pl_ab = sum(c['total'] or 0 for c in ab)
        prox = sum(1 for c in ab if dias(c) <= 7)
        txt = f'A {hoy} hay {pl(todas, "convocatoria", "convocatorias")} con el plazo abierto en el BOE que incluyen puestos {grupo}'
        if ab:
            txt += f'. En {num(len(ab))} de ellas todos los puestos son {grupo}' if len(ab) < todas else ''
            txt += (f', con al menos {pl(pl_ab, "plaza", "plazas")} anunciadas' if pl_ab else '') + (f', y {num(prox)} {"cierra" if prox == 1 else "cierran"} en los próximos 7 días' if prox else '')
        qs.append((f'¿Cuántas oposiciones {con} hay abiertas ahora?', txt + '. Puede haber más, porque muchos anuncios no dicen el grupo: confirma siempre el título y la fecha en las bases.'))
    else:
        qs.append((f'¿Hay oposiciones {con} abiertas ahora?', f'A {hoy} no consta ninguna convocatoria con puestos {grupo} y el plazo abierto en el BOE. Muchos anuncios no dicen el grupo: revisa también las listas por tipo de plaza.'))
    top = cats_tit(sl)
    if len(top) >= 3:
        qs.append((f'¿A qué oposiciones me puedo presentar {con}?',
                   f'Lo que más se ha convocado en el último año en el BOE, contando solo las convocatorias en las que todos los puestos son {grupo}, es '
                   + ', '.join(f'<a href="{U(url_k(k))}">{E(CAT[k].lower())}</a> ({num(n)})' for k, n in top[:5])
                   + '. Hay que cumplir también los <a href="' + U(url_g('requisitos-generales')) + '">requisitos generales</a> y los que pidan las bases.'))
    provs = collections.Counter(c['prov'] for c in cs if c['prov'] and c['fecha'] >= ANIO).most_common(5)
    if len(provs) >= 3:
        qs.append((f'¿Dónde se convocan más oposiciones {con}?',
                   f'En el último año, las provincias con más convocatorias solo {grupo} son ' + ', '.join(f'{E(p)} ({num(n)})' for p, n in provs) + '.'))
    return faq_html(qs)


def faq_cat(k, kps):
    """FAQ de una categoría, solo con cifras sacadas de las convocatorias del BOE que tiene la web."""
    cs, nom = CATS[k], CAT[k].lower()
    ab = sorted([c for c in cs if abierta(c)], key=lambda c: c['plazo']['cierre'])
    qs = []
    if ab:
        pl_ab = sum(c['total'] or 0 for c in ab)
        prox = ab[0]; lab, org = nombre(prox)
        qs.append((f'¿Cuántas oposiciones de {nom} hay abiertas ahora?',
                   f'A {fecha(HOY.isoformat())} hay {pl(len(ab), "convocatoria", "convocatorias")} de {E(nom)} con el plazo abierto según el BOE'
                   + (f', con al menos {pl(pl_ab, "plaza", "plazas")} anunciadas' if pl_ab else '') + '. '
                   + f'La primera en cerrar es «{E(lab)}»' + ('' if org.split(' (')[0] in lab else f' ({E(org)})') + f', con cierre estimado el {fecha(prox["plazo"]["cierre"])}: confirma siempre la fecha en las bases.'))
    else:
        qs.append((f'¿Hay oposiciones de {nom} abiertas ahora?', f'A {fecha(HOY.isoformat())} no hay ninguna convocatoria de {E(nom)} con el plazo abierto en el BOE. Abajo tienes las más recientes.'))
    if len(kps) >= 3:
        qs.append((f'¿Dónde se convocan más oposiciones de {nom}?',
                   'Entre las convocatorias publicadas en el BOE que recoge esta web, las provincias con más son '
                   + ', '.join(f'{E(pp)} ({len(KP[(k, pp)])})' for pp in kps[:3]) + '.'))
    qs.append((f'¿Cómo me entero de las nuevas convocatorias de {nom}?',
               f'Sin registrarte: suscríbete al <a href="{U(f"rss/{k}.xml")}">feed RSS de {E(nom)}</a>, que se actualiza cada día con el BOE, o guarda las que te interesen y descarga su fecha de cierre en tu calendario.'))
    return faq_html(qs)


def faq_zona(zona, cs, rss=None, art='', kk_url=None, muns=(), provs=()):
    """FAQ de una provincia o comunidad, solo con cifras de las convocatorias del BOE que tiene la web.
    kk_url(k): URL de la página categoría x zona, o None si no existe. muns y provs: [(nombre, URL, nº en el último año)], de más a menos."""
    en = f'en {art}{zona}'
    ab = sorted([c for c in cs if abierta(c)], key=lambda c: c['plazo']['cierre'])
    hoy_t, qs = fecha(HOY.isoformat()), []
    if ab:
        pz = sum(c['total'] or 0 for c in ab)
        prox = ab[0]; lab, org = nombre(prox)
        qs.append((f'¿Qué oposiciones hay abiertas {en} ahora?',
                   f'A {hoy_t} hay {pl(len(ab), "convocatoria", "convocatorias")} {E(en)} con el plazo abierto según el BOE'
                   + (f', con al menos {pl(pz, "plaza anunciada", "plazas anunciadas")}' if pz else '') + '. '
                   + f'La primera en cerrar es «{E(lab)}»' + ('' if org.split(' (')[0] in lab else f' ({E(org)})')
                   + f', con cierre estimado el {fecha(prox["plazo"]["cierre"])}: confirma siempre la fecha en las bases.'))
    else:
        qs.append((f'¿Hay oposiciones abiertas {en} ahora?', f'A {hoy_t} no hay ninguna convocatoria {E(en)} con el plazo abierto en el BOE. Arriba tienes las más recientes.'))
    por_k = collections.Counter(c['cat'] for c in cs if c['cat'] != 'otras' and c['fecha'] >= ANIO).most_common(3)
    if len(por_k) == 3:
        def enl(k):
            u = kk_url(k) if kk_url else None
            return f'<a href="{U(u)}">{E(CAT[k].lower())}</a>' if u else E(CAT[k].lower())
        qs.append((f'¿Qué plazas se convocan más {en}?', 'En el último año, por número de convocatorias en el BOE: ' + ', '.join(f'{enl(k)} ({num(n)})' for k, n in por_k) + '.'))
    for preg, xs in ((f'¿Qué ayuntamientos convocan más oposiciones {en}?', muns), (f'¿En qué provincias hay más oposiciones {en}?', provs)):
        if len(xs) >= 3:
            qs.append((preg, 'En el último año, por número de convocatorias en el BOE: ' + ', '.join(f'<a href="{U(u)}">{E(m)}</a> ({num(n)})' for m, u, n in xs[:3]) + '.'))
    qs.append((f'¿Salen aquí todas las oposiciones de {art}{zona}?'.replace(' de el ', ' del '),
               'Salen las que se anuncian en la sección II.B del BOE. Las bases completas de los ayuntamientos y diputaciones se publican en el boletín de la provincia o de la comunidad, y algunas convocatorias autonómicas y bolsas de empleo solo aparecen allí. Cada ficha enlaza a su anuncio en el BOE.'))
    if rss:
        qs.append((f'¿Cómo me entero de las nuevas oposiciones {en}?', f'Sin registrarte: suscríbete al <a href="{U(rss)}">RSS de {E(zona)}</a>, que se actualiza cada día con el BOE, o guarda las que te interesen y descarga su fecha de cierre en tu calendario.'))
    return faq_html(qs)


def faq_mun(m, p, cs):
    """FAQ de un ayuntamiento, solo con cifras de sus convocatorias del BOE del último año."""
    ayto = f'Ayuntamiento de {m}'
    ult = [c for c in cs if c['fecha'] >= ANIO]
    ab = sorted([c for c in cs if abierta(c)], key=lambda c: c['plazo']['cierre'])
    hoy, qs = fecha(HOY.isoformat()), []
    if ab:
        qs.append((f'¿Hay oposiciones abiertas en el {ayto}?',
                   f'Sí. A {hoy} hay {pl(len(ab), "convocatoria", "convocatorias")} con el plazo abierto según el BOE. ' + ('Es' if len(ab) == 1 else 'La primera en cerrar es')
                   + f' «{E(nombre(ab[0])[0])}», con cierre estimado el {fecha(ab[0]["plazo"]["cierre"])}: confirma siempre la fecha en las bases.'))
    elif sin := [c for c in ult if not c['plazo'] and (HOY - dt.date.fromisoformat(c['fecha'])).days <= 45]:
        rec = max(sin, key=lambda c: c['fecha'])
        qs.append((f'¿Hay oposiciones abiertas en el {ayto}?',
                   f'Puede que sí: el BOE del {fecha(rec["fecha"])} publicó «{E(nombre(rec)[0])}», pero el anuncio no permite calcular la fecha de cierre. Consulta el plazo en las bases.'))
    else:
        ulti = max(ult, key=lambda c: c['fecha'])
        qs.append((f'¿Hay oposiciones abiertas en el {ayto}?',
                   f'A {hoy} no hay ninguna con el plazo abierto en el BOE. La última convocatoria publicada es «{E(nombre(ulti)[0])}», del {fecha(ulti["fecha"])}.'))
    con = [c for c in ult if c['total']]
    por_k = collections.Counter(c['cat'] for c in ult if c['cat'] != 'otras').most_common(3)
    txt = f'En el último año el BOE ha publicado {num(len(ult))} convocatorias del {E(ayto)}'
    if con:
        txt += f'; {"todas indican" if len(con) == len(ult) else num(len(con)) + (" indica" if len(con) == 1 else " indican")} el número de plazas, que suman {num(sum(c["total"] for c in con))}'
    txt += '.'
    if por_k:
        def enl(k):
            u = url_kp(k, p) if (k, p) in KP and not pobre(KP[(k, p)]) else None
            return (f'<a href="{U(u)}">{E(CAT[k].lower())}</a>' if u else E(CAT[k].lower()))
        txt += ' Por tipo: ' + ', '.join(f'{enl(k)} ({num(n)})' for k, n in por_k) + '.'
    qs.append((f'¿Cuántas plazas convoca el {ayto}?', txt))
    qs.append((f'¿Dónde están las bases de las oposiciones del {ayto}?',
               f'El anuncio del BOE cita el boletín en el que se publican las bases completas. Cada ficha de esta página enlaza a su anuncio. Las bolsas de empleo municipales no suelen salir en el BOE: consulta también la web y la sede electrónica del ayuntamiento.'))
    return faq_html(qs)


def cerca_mun(m, p):
    """Otros ayuntamientos de la provincia con el plazo abierto hoy (hasta 12, del que cierra antes al que cierra después)."""
    xs = []
    for (m2, p2), cs2 in MUNS.items():
        ab = [c for c in cs2 if abierta(c)]
        if p2 == p and m2 != m and ab: xs.append((min(c['plazo']['cierre'] for c in ab), m2, len(ab)))
    if not xs: return ''
    chips = ''.join(f'<a class="chip" href="{U(url_m(m2, p))}">{ic("landmark")}{E(m2)} <small>{n}</small></a>' for _, m2, n in sorted(xs)[:12])
    return f'<section class="w sec">{sec_h(f"Otros ayuntamientos de {p} con plazo abierto", "Convocatorias a las que puedes presentarte hoy, primero las que cierran antes.", (U(url_p(p)), "Ver toda la provincia"))}<div class="chips">{chips}</div></section>'


def faq_kca(k, ca, cs, provs):
    """FAQ de una categoría en una comunidad, solo con cifras de las convocatorias del BOE que tiene la web. provs: provincias, de más a menos convocatorias."""
    nom = CAT[k].lower()
    en = 'en ' + {'País Vasco': 'el ', 'Comunitat Valenciana': 'la '}.get(ca, '') + ca
    ult = [c for c in cs if c['fecha'] >= ANIO]
    ab = sorted([c for c in cs if abierta(c)], key=lambda c: c['plazo']['cierre'])
    hoy, qs = fecha(HOY.isoformat()), []
    if ab:
        prox = ab[0]; lab, org = nombre(prox)
        qs.append((f'¿Cuántas oposiciones de {nom} hay abiertas {en}?',
                   f'A {hoy} hay {pl(len(ab), "convocatoria", "convocatorias")} de {E(nom)} {E(en)} con el plazo abierto según el BOE. ' + ('Es' if len(ab) == 1 else 'La primera en cerrar es') + f' «{E(lab)}»'
                   + ('' if org.split(' (')[0] in lab else f' ({E(org)})') + f', con cierre estimado el {fecha(prox["plazo"]["cierre"])}: confirma siempre la fecha en las bases.'))
    else:
        qs.append((f'¿Hay oposiciones de {nom} abiertas {en}?',
                   f'A {hoy} no hay ninguna convocatoria de {E(nom)} {E(en)} con el plazo abierto en el BOE. En el último año se han publicado {num(len(ult))}: arriba tienes las más recientes.'))
    por_p = collections.Counter(c['prov'] for c in ult)
    top = sorted([p for p in provs if por_p[p]], key=lambda p: (-por_p[p], p))[:3]
    if len(top) >= 2:
        def enl(p):
            u = url_kp(k, p) if (k, p) in KP and not pobre(KP[(k, p)]) else url_p(p)
            return f'<a href="{U(u)}">{E(p)}</a> ({num(por_p[p])})'
        qs.append((f'¿En qué provincias hay más convocatorias de {nom} {en}?', 'En el último año, según el BOE: ' + ', '.join(enl(p) for p in top) + '.'))
    sis = collections.Counter(c['sistema'] for c in ult if c['sistema'] in SIS_SLUG)
    if sum(sis.values()) >= 3:
        qs.append((f'¿Las plazas de {nom} {en} son por oposición o por concurso-oposición?',
                   f'De las {num(sum(sis.values()))} convocatorias del último año en las que el anuncio del BOE lo dice: '
                   + ', '.join(f'{num(n)} por <a href="{U(url_s(SIS_SLUG[v]))}">{E(v.lower())}</a>' for v, n in sis.most_common()) + '. El sistema exacto y las pruebas están en las bases de cada convocatoria.'))
    qs.append(('¿Dónde se publican las bases de estas convocatorias?',
               'El anuncio del BOE abre el plazo, pero las bases completas suelen estar en el boletín de la provincia o de la comunidad, que el propio anuncio cita. Cada ficha enlaza a su anuncio en el BOE.'))
    return faq_html(qs)


def cerca_kp(k, p):
    """Convocatorias abiertas del mismo tipo de plaza fuera de la provincia: primero las de su comunidad, luego por cierre. Sin las que cierran hoy ni las de promoción interna."""
    ca = CCAA_DE.get(p)
    xs = [c for c in CATS[k] if not c['interno'] and c['turno'] != 'promoción interna' and abierta(c) and dias(c) >= 1 and c['prov'] and c['prov'] != p]
    if not xs: return ''
    xs.sort(key=lambda c: (CCAA_DE.get(c['prov']) != ca, c['plazo']['cierre'], c['id']))
    sub = f'{pl(len(xs), "convocatoria abierta", "convocatorias abiertas")} fuera de {p}, sin contar las de promoción interna ni las que cierran hoy. ' + (f'Primero, las de {ca}.' if any(CCAA_DE.get(c['prov']) == ca for c in xs) else 'Primero, las que cierran antes.')
    return f'<section class="w sec">{sec_h(f"{CAT[k]}: plazo abierto en otras provincias", E(sub), (U(url_k(k)), "Ver todas"))}{lista(xs[:6], con_tag=False)}</section>'


def faq_kp(k, p, cs):
    """FAQ de una categoría en una provincia, solo con cifras de las convocatorias del BOE que tiene la web."""
    nom = CAT[k].lower()
    ult = [c for c in cs if c['fecha'] >= ANIO]
    ab = sorted([c for c in cs if abierta(c)], key=lambda c: c['plazo']['cierre'])
    hoy_t, qs = fecha(HOY.isoformat()), []
    if ab:
        prox = ab[0]; lab, org = nombre(prox)
        qs.append((f'¿Hay oposiciones de {nom} abiertas en {p}?',
                   f'Sí. A {hoy_t} hay {pl(len(ab), "convocatoria", "convocatorias")} con el plazo abierto según el BOE. ' + ('Es' if len(ab) == 1 else 'La primera en cerrar es') + f' «{E(lab)}»'
                   + ('' if org.split(' (')[0] in lab else f' ({E(org)})') + f', con cierre estimado el {fecha(prox["plazo"]["cierre"])}: confirma siempre la fecha en las bases.'))
    else:
        u = max(cs, key=lambda c: (c['fecha'], c['id'])); lab, org = nombre(u)
        qs.append((f'¿Hay oposiciones de {nom} abiertas en {p}?',
                   f'A {hoy_t} no hay ninguna con el plazo abierto en el BOE. La última publicada es <a href="{U(url_c(u))}">«{E(lab)}»</a>'
                   + ('' if org.split(' (')[0] in lab else f' ({E(org)})') + f', del {fecha(u["fecha"])}.'))
    pz = sum(c['total'] or 0 for c in ult)
    if len(ult) >= 2:
        qs.append((f'¿Cuántas plazas de {nom} se han convocado en {p} en el último año?',
                   f'El BOE ha publicado {num(len(ult))} convocatorias' + (f' que suman al menos {pl(pz, "plaza", "plazas")}' if pz else '') + '. Solo cuentan las plazas que el anuncio indica; un mismo anuncio puede incluir también otros puestos.'))
    por_m = collections.Counter(c['mun'] for c in ult if c['mun']).most_common(3)
    if len(por_m) == 3 and por_m[0][1] >= 2:
        qs.append((f'¿Qué ayuntamientos de {p} publican más convocatorias de {nom}?', 'En el último año, por número de convocatorias en el BOE: '
                   + ', '.join(f'<a href="{U(url_m(m, p))}">{E(m)}</a> ({num(n)})' for m, n in por_m) + '.'))
    qs.append(('¿Dónde están las bases de estas convocatorias?',
               'El anuncio del BOE abre el plazo, pero las bases completas suelen estar en el boletín de la provincia o de la comunidad, que el propio anuncio cita. Cada ficha enlaza a su anuncio en el BOE.'))
    return faq_html(qs)


# ---------------- ampliaciones: .ics, RSS, comunidades, titulación, categoría x provincia, calendario, estadísticas
def ics_bytes(c):
    lab, org = nombre(c)
    cl = dt.date.fromisoformat(c['plazo']['cierre'])

    def esc(x): return x.replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')
    url = DOMAIN + '/' + url_c(c)
    uid = c['id'].lower() + '@plazaabierta'
    lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Plaza Abierta//ES', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH', 'BEGIN:VEVENT',
             'UID:' + uid, 'DTSTAMP:' + HOY.strftime('%Y%m%d') + 'T070000Z',
             'DTSTART;VALUE=DATE:' + cl.strftime('%Y%m%d'), 'DTEND;VALUE=DATE:' + (cl + dt.timedelta(days=1)).strftime('%Y%m%d'),
             'SUMMARY:' + esc('Cierra el plazo: ' + lab),
             'DESCRIPTION:' + esc(org + '. Fecha de cierre estimada: compruébala en las bases. ' + url), 'URL:' + url,
             'BEGIN:VALARM', 'TRIGGER:-P3D', 'ACTION:DISPLAY', 'DESCRIPTION:' + esc('Quedan 3 días: ' + lab), 'END:VALARM',
             'END:VEVENT', 'END:VCALENDAR']

    def fold(line):  # RFC 5545: líneas de 75 octetos como máximo
        b, out = line.encode(), []
        while len(b) > (75 if not out else 74):
            cut = 75 if not out else 74
            while (b[cut] & 0xC0) == 0x80: cut -= 1
            out.append(b[:cut]); b = b[cut:]
        out.append(b)
        return b'\r\n '.join(out)
    return b'\r\n'.join(fold(x) for x in lines) + b'\r\n'


DIAS_EN = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
MESES_EN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


def rfc822(iso):
    d = dt.date.fromisoformat(iso)
    return f'{DIAS_EN[d.weekday()]}, {d.day:02d} {MESES_EN[d.month - 1]} {d.year} 07:00:00 +0000'


def rss_xml(path, titulo, enlace, desc, cs):
    def X(x): return html.escape(x or '', quote=False)
    items = []
    for c in cs[:100]:
        lab, org = nombre(c)
        pl = ('Plazo hasta el ' + fecha(c['plazo']['cierre']) + ' (fecha estimada).') if c['plazo'] else 'Plazo: consulta las bases.'
        u = DOMAIN + '/' + url_c(c)
        items.append(f'<item><title>{X(lab)}</title><link>{u}</link><guid isPermaLink="true">{u}</guid><pubDate>{rfc822(c["fecha"])}</pubDate>'
                     f'<category>{X(CAT[c["cat"]])}</category><description>{X(org + ". " + pl)}</description></item>')
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel><title>{X(titulo)}</title>'
            f'<link>{DOMAIN}/{enlace}</link><description>{X(desc)}</description><language>es-es</language><lastBuildDate>{rfc822(HOY.isoformat())}</lastBuildDate>'
            f'<atom:link href="{DOMAIN}/{path}" rel="self" type="application/rss+xml"/>' + ''.join(items) + '</channel></rss>\n')


def hbars(items, total=None):
    """items: (etiqueta html, valor, enlace o None). Barras horizontales de un solo tono con el valor escrito."""
    mx = max([v for _, v, _ in items] + [1])
    out = []
    for lab, v, h in items:
        pct = max(v / mx * 100, 1.5)
        share = f' · {v / total * 100:.0f} %' if total else ''
        txt = html.escape(re.sub('<[^>]+>', '', lab).strip())
        l = f'<a href="{h}">{lab}</a>' if h else lab
        out.append(f'<li title="{txt}: {num(v)}{share}"><span class="hl">{l}</span>'
                   f'<span class="hb"><i style="width:{pct:.1f}%"></i></span><span class="hv">{num(v)}<small>{share}</small></span></li>')
    return '<ul class="hbars">' + ''.join(out) + '</ul>'


def calendario_html(ab):
    prox = [c for c in ab if dias(c) <= 62]
    por_dia = collections.defaultdict(list)
    for c in prox: por_dia[c['plazo']['cierre']].append(c)
    mx = max([len(v) for v in por_dia.values()] + [1])

    def nivel_dia(n):
        r = n / mx
        return 1 if r <= .15 else 2 if r <= .35 else 3 if r <= .65 else 4

    meses, d0 = [], HOY.replace(day=1)
    fin = HOY + dt.timedelta(days=62)
    while d0 <= fin:
        if d0.month == HOY.month or any(x[:7] == d0.isoformat()[:7] for x in por_dia): meses.append(d0)
        d0 = (d0 + dt.timedelta(days=32)).replace(day=1)
    grids = []
    for m0 in meses:
        celdas = [f'<span class="dow">{x}</span>' for x in ('L', 'M', 'X', 'J', 'V', 'S', 'D')]
        d = m0 - dt.timedelta(days=m0.weekday())
        while d <= m0 or d.month == m0.month:
            for _ in range(7):
                iso = d.isoformat()
                hoy = ' hoy' if d == HOY else ''
                if d.month != m0.month: celdas.append('<span class="day out"></span>')
                elif iso in por_dia:
                    n = len(por_dia[iso])
                    tt = f'{d.day} de {MESES[d.month - 1]}: cierran {n}'
                    celdas.append(f'<a class="day lv{nivel_dia(n)}{hoy}" href="#d-{iso}" title="{tt}"><b>{d.day}</b><small>{n}</small></a>')
                else:
                    past = ' past' if d < HOY else ''
                    celdas.append(f'<span class="day{past}{hoy}"><b>{d.day}</b></span>')
                d += dt.timedelta(days=1)
        grids.append(f'<div class="month"><h3>{MESES[m0.month - 1].capitalize()} {m0.year}</h3><div class="cal">' + ''.join(celdas) + '</div></div>')
    leyenda = '<div class="cal-leg"><span>Cierres ese día: menos</span><i class="lv1"></i><i class="lv2"></i><i class="lv3"></i><i class="lv4"></i><span>más</span></div>'
    secs = []
    for iso, cs in sorted(por_dia.items()):
        d = dt.date.fromisoformat(iso)
        t = f'{DIAS_S[d.weekday()].capitalize()}, {fecha(iso)} <span class="badge">{len(cs)}</span>'
        secs.append(f'<section class="w sec day-sec" id="d-{iso}">{sec_h(t, "Último día de plazo (fecha estimada).")}{lista(cs)}</section>')
    return prox, ''.join(grids), leyenda, ''.join(secs)


ORDEN_GR = ['A1', 'A2', 'B', 'C1', 'C2', 'E', 'AP']


def paginas_extra(ab):
    urls = []

    def abiertas_de(cs): return sum(1 for c in cs if abierta(c))
    base = '' if PREVIEW else '/'
    # .ics de cada convocatoria abierta
    os.makedirs(os.path.join(OUT, 'ics'), exist_ok=True)
    for c in ACCESO + INTERNO:
        if abierta(c):
            with open(os.path.join(OUT, 'ics', c['id'].lower() + '.ics'), 'wb') as f: f.write(ics_bytes(c))
    # RSS
    os.makedirs(os.path.join(OUT, 'rss'), exist_ok=True)

    def wr(p, t):
        with open(os.path.join(OUT, p), 'w') as f: f.write(t)
    wr('rss.xml', rss_xml('rss.xml', SITE + ': últimas convocatorias', '', 'Convocatorias de oposiciones publicadas cada día en el BOE.', ACCESO))
    for k in CATS:
        wr(f'rss/{k}.xml', rss_xml(f'rss/{k}.xml', SITE + ': ' + CAT[k], url_k(k), 'Convocatorias de ' + CAT[k].lower() + ' publicadas en el BOE.', CATS[k]))
    for p in PROVS:
        sp = slug(p)
        wr(f'rss/provincia-{sp}.xml', rss_xml(f'rss/provincia-{sp}.xml', SITE + ': ' + p, url_p(p), 'Convocatorias de oposiciones en ' + p + '.', PROVS[p]))

    # comunidades
    for ca, cs in CCAA.items():
        provs = [p for p in COMUNIDADES[ca] if p in PROVS]
        chips = ''.join(f'<a class="chip" href="{U(url_p(p))}">{ic("pin")}{E(p)} <small>{abiertas_de(PROVS[p])}</small></a>' for p in provs)
        extra = (f'<section class="w sec">{sec_h("Provincias de " + E(ca), "Convocatorias abiertas hoy en cada provincia.")}<div class="chips">{chips}</div></section>'
                 if len(provs) > 1 else '')
        kcas = sorted([kk for (kk, cc) in CAKP if cc == ca], key=lambda kk: -len(CAKP[(kk, ca)]))
        if kcas:
            extra = (f'<section class="w sec">{sec_h("Por tipo de plaza", "Convocatorias de " + E(ca) + " agrupadas por categoría.")}<div class="chips">'
                     + ''.join(f'<a class="chip t-{tono(kk)[0]}" href="{U(url_kca(kk, ca))}">{ic(tono(kk)[1])}{E(CAT[kk])} <small>{len(CAKP[(kk, ca)])}</small></a>' for kk in kcas)
                     + '</div></section>') + extra
        if ca not in UNIPROV:
            extra += faq_zona(ca, cs, art=ART_CA.get(ca, ''), kk_url=lambda k: url_kca(k, ca) if (k, ca) in CAKP else None,
                              provs=sorted([(p, url_p(p), recientes(PROVS[p])) for p in provs], key=lambda t: (-t[2], t[0])))
        uni = ca in UNIPROV  # misma lista que la página de la provincia: no se indexa dos veces
        write(url_ca(ca), pagina_listado(url_ca(ca), f'Oposiciones en {ca}',
                                         f'Convocatorias de ayuntamientos, diputaciones, universidades y otros organismos de {E(ca)} publicadas en el BOE.', cs,
                                         [('Inicio', U()), ('Comunidades', U('comunidades')), (ca, None)], None,
                                         extra=extra, icono='map', con_filtros=True, tono_ph='violeta', noindex=uni))
        if not uni: urls.append(url_ca(ca))
    cas = sorted(CCAA)
    t_ca = tiles([(ca, U(url_ca(ca)), f'<span class="n">{num(abiertas_de(CCAA[ca]))}</span> abiertas · {num(len(CCAA[ca]))} en total', CICLO[i % len(CICLO)], 'map')
                  for i, ca in enumerate(cas)])
    write('comunidades', head(f'Oposiciones por comunidad autónoma | {SITE}', ajusta_desc(f'Oposiciones en cada comunidad autónoma: {pl(sum(len(v) for v in CCAA.values()), "convocatoria", "convocatorias")} de ayuntamientos, diputaciones, universidades y otros organismos.'), 'comunidades')
          + '<main id="main">' + ph([('Inicio', U()), ('Comunidades', None)], 'Oposiciones por comunidad autónoma',
                                    'Ayuntamientos, diputaciones, universidades y otros organismos de cada comunidad.', 'violeta', 'map')
          + f'<section class="w sec">{t_ca}</section></main>' + foot())
    urls.append('comunidades')

    # categoría x provincia
    for (k, p), cs in KP.items():
        ca = CCAA_DE.get(p)
        extra = ''
        if (k, ca) in CAKP:
            extra = (f'<section class="w sec">{sec_h("En toda la comunidad", "Convocatorias de " + E(CAT[k].lower()) + " en las demás provincias de " + E(ca) + ".")}<div class="chips">'
                     f'<a class="chip t-{tono(k)[0]}" href="{U(url_kca(k, ca))}">{ic(tono(k)[1])}{E(CAT[k])} en {E(ca)} <small>{len(CAKP[(k, ca)])}</small></a></div></section>')
        np = pobre(cs)
        extra = cerca_kp(k, p) + extra + ('' if np else faq_kp(k, p, cs))
        write(url_kp(k, p), pagina_listado(url_kp(k, p), f'Oposiciones de {CAT[k]} en {p}',
                                           f'Convocatorias de {E(CAT[k].lower())} en la provincia de {E(p)} publicadas en el BOE.', cs,
                                           [('Inicio', U()), (CAT[k], U(url_k(k))), (p, None)], None, FICHAS.get(k, ''), k=k, extra=extra, noindex=np))
        LASTMOD[url_kp(k, p)] = max(LASTMOD[url_kp(k, p)], '2026-12-28')  # ese día ganaron FAQ y abiertas en otras provincias
        if not np: urls.append(url_kp(k, p))

    # categoría x comunidad autónoma (solo comunidades de varias provincias y 3 o más convocatorias en el último año)
    for (k, ca), cs in CAKP.items():
        provs = sorted({c['prov'] for c in cs}, key=lambda p: -sum(1 for c in cs if c['prov'] == p))
        chips = ''.join(f'<a class="chip" href="{U(url_kp(k, p) if (k, p) in KP else url_p(p))}">{ic("pin")}{E(p)} <small>{sum(1 for c in cs if c["prov"] == p)}</small></a>' for p in provs)
        chips += f'<a class="chip" href="{U(url_ca(ca))}">{ic("map")}Todas las oposiciones en {E(ca)}</a>'
        extra = f'<section class="w sec">{sec_h("Por provincia", "Convocatorias de " + E(CAT[k].lower()) + " en cada provincia de " + E(ca) + ".")}<div class="chips">{chips}</div></section>'
        write(url_kca(k, ca), pagina_listado(url_kca(k, ca), f'Oposiciones de {CAT[k]} en {ca}',
                                             f'Convocatorias de {E(CAT[k].lower())} en ayuntamientos y organismos de {E(ca)} publicadas en el BOE.', cs,
                                             [('Inicio', U()), (CAT[k], U(url_k(k))), (ca, None)], None, FICHAS.get(k, ''), k=k, extra=extra + faq_kca(k, ca, cs, provs)))
        urls.append(url_kca(k, ca))

    # titulación
    nota_t = ('Aparecen las convocatorias en las que el anuncio del BOE indica el grupo, o en las que se deduce de la subescala porque la ley fija la equivalencia. '
              'Muchas convocatorias no lo dicen en el anuncio: revisa siempre las bases.')
    for sl, tt, expl, grs, tn, icn in TITULACIONES:
        cs = TITS.get(sl, [])
        top_t = [(CAT[k], U(url_k(k)), f'<span class="n">{num(n)}</span> en el último año', *tono(k)) for k, n in cats_tit(sl)]
        ext_t = f'<section class="w sec">{sec_h("Qué plazas se convocan más", "Tipos de plaza con más convocatorias en el BOE en el último año solo para esta titulación. Cada enlace lleva a todas las de ese tipo.")}{tiles(top_t)}</section>' if len(top_t) >= 3 else ''
        write(url_t(sl), pagina_listado(url_t(sl), tt, E(expl), cs, [('Inicio', U()), ('Titulación', U('titulacion')), (tt, None)], None,
                                        ficha=E(expl) + ' ' + nota_t, icono=icn, con_filtros=True, tono_ph=tn, extra=ext_t + faq_tit(sl),
                                        titulo=TIT_PESTANA[sl].format(HOY.year)))
        urls.append(url_t(sl))
    filas_t = ''
    for sl, tt, expl, grs, tn, icn in TITULACIONES:
        gn = ', '.join(G_NOMBRE[g] for g in grs)
        filas_t += f'<tr><td><b>{gn}</b></td><td>{E(expl)}</td><td><a href="{U(url_t(sl))}">{num(abiertas_de(TITS.get(sl, [])))} abiertas</a></td></tr>'
    t_t = tiles([(tt, U(url_t(sl)), f'<span class="n">{num(abiertas_de(TITS.get(sl, [])))}</span> abiertas · ' + ', '.join(G_NOMBRE[g] for g in grs), tn, icn)
                 for sl, tt, expl, grs, tn, icn in TITULACIONES])
    write('titulacion', head(f'Oposiciones según tu titulación | {SITE}', ajusta_desc('Oposiciones sin titulación, con la ESO, con Bachillerato, con FP o con título universitario: qué grupo pide cada título y qué plazas tienen hoy el plazo abierto.'), 'titulacion')
          + '<main id="main">' + ph([('Inicio', U()), ('Titulación', None)], 'Oposiciones según tu titulación',
                                    'Cada plaza pertenece a un grupo, y cada grupo exige un título. Elige el tuyo.', 'naranja', 'cap')
          + f'<section class="w sec">{t_t}</section><section class="w sec">'
          + sec_h('Qué título pide cada grupo', 'Artículo 76 y disposición adicional sexta del Estatuto Básico del Empleado Público.')
          + f'<div class="scroll"><table><thead><tr><th>Grupo</th><th>Título que se exige</th><th>Ahora</th></tr></thead><tbody>{filas_t}</tbody></table></div>'
          + f'<p class="note">{nota_t}</p></section></main>' + foot())
    urls.append('titulacion')

    # sistema de acceso
    n_sis = sum(len(v) for v in SIS.values())
    nota_s = ('Aparecen las convocatorias de acceso en las que el anuncio del BOE nombra el sistema. Si el anuncio no lo dice, la convocatoria no sale en estas listas: '
              'el sistema está en las bases.')
    guia_s = U(url_g('oposicion-concurso-oposicion-concurso'))
    fichas_s = {
        'oposicion': 'En el sistema de oposición el resultado depende solo de las pruebas (artículo 61 del Estatuto Básico del Empleado Público). '
                     'Cuántas pruebas hay y qué temario entra está en las bases de cada convocatoria.',
        'concurso-oposicion': 'En el concurso-oposición se suman las pruebas y una valoración de méritos, como la experiencia o la formación. Los méritos no pueden decidir '
                              'por sí solos el resultado (artículo 61 del Estatuto Básico del Empleado Público). Qué méritos cuentan y cuánto puntúan está en las bases.',
        'concurso': 'El Estatuto Básico del Empleado Público (artículo 61) llama concurso al sistema en el que solo se valoran los méritos, y lo deja como excepción para el acceso. '
                    'Esta lista reúne los anuncios que dicen «concurso», de tipos muy distintos, y cada uno se rige por sus propias normas: cómo se valora está en sus bases.',
    }
    ledes_s = {'concurso': 'Anuncios de acceso que dicen «concurso». Los hay de tipos muy distintos: mira las bases de cada uno.'}
    for sl, val, tt, expl, tn, icn in SISTEMAS_ACC:
        cs = SIS.get(sl, [])
        por_k = collections.Counter(c['cat'] for c in cs if c['cat'] != 'otras').most_common(3)
        cats_s = ('' if not por_k else ' Las categorías con más convocatorias en esta lista: '
                  + ', '.join(f'<a href="{U(url_k(k))}">{E(CAT[k])}</a> ({num(v)})' for k, v in por_k) + '.')
        otros = ''.join(f'<a class="chip t-{tn2}" href="{U(url_s(sl2))}">{ic(icn2)}{E(val2.capitalize())} <small>{num(abiertas_de(SIS.get(sl2, [])))}</small></a>'
                        for sl2, val2, tt2, expl2, tn2, icn2 in SISTEMAS_ACC if sl2 != sl)
        extra = (f'<section class="w sec">{sec_h("Otros sistemas de acceso", "Convocatorias abiertas hoy con cada sistema.")}<div class="chips">{otros}'
                 f'<a class="chip" href="{guia_s}">{ic("book")}Guía: en qué se diferencian</a></div></section>')
        write(url_s(sl), pagina_listado(url_s(sl), tt, E(ledes_s.get(sl, expl)), cs, [('Inicio', U()), ('Sistema de acceso', U('sistema')), (val.capitalize(), None)], None,
                                        ficha=fichas_s[sl] + cats_s + ' ' + nota_s, extra=extra, icono=icn, con_filtros=True, tono_ph=tn))
        urls.append(url_s(sl))
    filas_s = ''.join(f'<tr><td><b>{E(val.capitalize())}</b></td><td>{E(expl)}</td><td><a href="{U(url_s(sl))}">{num(abiertas_de(SIS.get(sl, [])))} abiertas</a></td></tr>'
                      for sl, val, tt, expl, tn, icn in SISTEMAS_ACC)
    t_s = tiles([(val.capitalize(), U(url_s(sl)), f'<span class="n">{num(abiertas_de(SIS.get(sl, [])))}</span> abiertas · {num(len(SIS.get(sl, [])))} en total', tn, icn)
                 for sl, val, tt, expl, tn, icn in SISTEMAS_ACC])
    write('sistema', head(f'Oposiciones por sistema de acceso | {SITE}', ajusta_desc('Convocatorias por oposición, por concurso-oposición y por concurso: en qué se diferencia cada sistema de acceso y cuáles tienen hoy el plazo abierto.'), 'sistema')
          + '<main id="main">' + ph([('Inicio', U()), ('Sistema de acceso', None)], 'Oposiciones por sistema de acceso',
                                    'Solo pruebas, pruebas y méritos o solo méritos: elige cómo se decide la plaza.', 'violeta', 'scale')
          + f'<section class="w sec">{t_s}</section><section class="w sec">'
          + sec_h('Cómo se decide en cada sistema', 'Artículo 61 del Estatuto Básico del Empleado Público.', (guia_s, 'Leer la guía'))
          + f'<div class="scroll"><table><thead><tr><th>Sistema</th><th>Cómo se decide</th><th>Ahora</th></tr></thead><tbody>{filas_s}</tbody></table></div>'
          + f'<p class="note">{nota_s} Lo indican {num(n_sis)} de {num(len(ACCESO))} convocatorias de acceso.</p></section></main>' + foot())
    urls.append('sistema')

    # calendario de cierres
    prox, grids, leyenda, secs = calendario_html(ab)
    write('calendario', head(f'Calendario de cierres de oposiciones | {SITE}', 'Qué día termina el plazo de cada oposición abierta: calendario de los próximos dos meses.', 'calendario')
          + '<main id="main">' + ph([('Inicio', U()), ('Calendario', None)], 'Calendario de cierres',
                                    f'Qué día termina el plazo de cada convocatoria abierta: {num(len(prox))} cierres en los próximos dos meses. Pulsa un día para ver cuáles.', 'rojo', 'cal')
          + f'<section class="w sec"><div class="months">{grids}</div>{leyenda}'
          + '<p class="note">Las fechas son estimaciones: no cuentan los festivos autonómicos ni locales. Confírmalas en las bases.</p></section>'
          + secs + '</main>' + foot())
    urls.append('calendario')

    # estadísticas
    sem = collections.Counter()
    for c in CONV:
        f = dt.date.fromisoformat(c['fecha']); sem[f - dt.timedelta(days=f.weekday())] += 1
    semanas = sorted(sem)
    mxs = max(sem.values()) if sem else 1
    paso = max(1, len(semanas) // 8)
    vb = ''
    for i, w in enumerate(semanas):
        et = corta(w.isoformat()) if i % paso == 0 else ''
        if et and (i // paso) % 2: et = f'<b class="alt">{et}</b>'
        vb += (f'<div class="vb" title="Semana del {corta(w.isoformat())}: {sem[w]} convocatorias">'
               f'<i style="height:{max(sem[w] / mxs * 100, 2):.1f}%"><em>{sem[w]}</em></i><span>{et}</span></div>')
    tabla_sem = ''.join(f'<tr><td>Semana del {fecha(w.isoformat())}</td><td>{sem[w]}</td></tr>' for w in semanas)
    plazas_tot = sum(c['total'] or 0 for c in ACCESO)
    orgs = len({nombre(c)[1] for c in CONV})
    por_cat = [(ic(tono(k)[1]) + ' ' + E(CAT[k]), len(CATS[k]), U(url_k(k))) for k in sorted(CATS, key=lambda k: (k == 'otras', -len(CATS[k])))]
    por_ca = sorted(((E(ca), len(v), U(url_ca(ca))) for ca, v in CCAA.items()), key=lambda x: -x[1])
    sis = collections.Counter(c['sistema'] for c in ACCESO if c['sistema'])
    tur = collections.Counter(c['turno'] for c in ACCESO if c['turno'])
    gru = collections.Counter(g for c in ACCESO for g in c['grupos'])
    con_g = sum(1 for c in ACCESO if c['grupos'])
    kp = (f'<dl class="kpis"><div><dt>Convocatorias</dt><dd>{num(len(CONV))}</dd></div><div><dt>Plazas en los anuncios</dt><dd>{num(plazas_tot)}</dd></div>'
          f'<div><dt>Organismos</dt><dd>{num(orgs)}</dd></div></dl>')
    n = len(ACCESO)
    write('estadisticas', head(f'Estadísticas del empleo público en el BOE | {SITE}', 'Cuántas oposiciones se convocan, de qué tipo y dónde, según los anuncios del BOE.', 'estadisticas')
          + '<main id="main">' + ph([('Inicio', U()), ('Estadísticas', None)], 'El empleo público en cifras',
                                    f'Lo que dicen los anuncios de oposiciones publicados en el BOE desde el {fecha(min(raw["dias"]))}.', 'turquesa', 'chart', kp)
          + '<section class="w sec"><div class="panel">' + sec_h('Convocatorias publicadas cada semana', 'Anuncios de la sección II.B del BOE (acceso y provisión de puestos).', (U(OEP_PATH[max(OEP_PATH)]), f'Oferta de empleo público {max(OEP_PATH)}') if OEP_PATH else None)
          + f'<div class="vbars" role="img" aria-label="Convocatorias publicadas por semana">{vb}</div>'
          + '<details class="tabla"><summary>Ver los datos en una tabla</summary><div class="scroll"><table><thead><tr><th>Semana</th><th>Convocatorias</th></tr></thead>'
          + f'<tbody>{tabla_sem}</tbody></table></div></details></div></section>'
          + f'<section class="w sec two"><div class="panel"><h2>{ic("grid")}Por categoría</h2>{hbars(por_cat, n)}</div>'
          + f'<div class="panel"><h2>{ic("map")}Por comunidad autónoma</h2>{hbars(por_ca, n)}</div></section>'
          + f'<section class="w sec two"><div class="panel"><h2>{ic("scale")}Sistema de acceso</h2>' + hbars([(E(k.capitalize()), v, U(url_s(SIS_SLUG[k])) if k in SIS_SLUG else None) for k, v in sis.most_common()], sum(sis.values())) + f'<p class="note">{num(sum(sis.values()))} de {num(n)} anuncios lo indican.</p>'
          + f'<h2 class="mt">{ic("door")}Turno</h2>' + hbars([(E(k.capitalize()), v, None) for k, v in tur.most_common()], sum(tur.values())) + f'<p class="note">{num(sum(tur.values()))} de {num(n)} anuncios lo indican.</p>' + '</div>'
          + f'<div class="panel"><h2>{ic("cap")}Grupo de la plaza</h2>'
          + hbars([(G_NOMBRE[g], gru[g], U(url_t(TIT_DE[g]))) for g in ORDEN_GR if gru[g]])
          + f'<p class="note">Solo cuentan las convocatorias en las que el grupo consta en el anuncio o se deduce de la subescala ({num(con_g)} de {num(n)}).</p></div></section>'
          + '<section class="w sec"><p class="note">Las gráficas por categoría, comunidad, sistema, turno y grupo cuentan solo convocatorias de acceso (sin concursos entre funcionarios). '
          + 'Las plazas suman lo que dicen los anuncios: si un anuncio no indica el número, no cuenta.</p></section></main>' + foot())
    urls.append('estadisticas')
    if any(c['reserva'] for c in ACCESO): urls.append(pagina_discapacidad())
    for a in OEP_PATH: urls.append(pagina_oep(a))

    # guardadas (solo en el navegador)
    write('guardadas', head(f'Mis convocatorias guardadas | {SITE}', 'Las convocatorias que has guardado en este navegador.', 'guardadas', noindex=True)
          + '<main id="main">' + ph([('Inicio', U()), ('Guardadas', None)], 'Mis convocatorias guardadas',
                                    'Se guardan solo en este navegador: no hace falta registrarse y no recogemos ningún dato.', 'ambar', 'star2')
          + f'<section class="w sec"><div id="favs"><p class="empty">{ic("star2")}Todavía no has guardado ninguna. Pulsa la estrella de cualquier convocatoria para tenerla aquí.</p></div>'
          + '<p class="note">Si borras los datos del navegador, la lista se pierde. Para no olvidar un plazo, añádelo también a tu calendario desde la ficha de la convocatoria.</p></section></main>'
          + foot())

    # alertas y RSS
    orden = sorted(CATS, key=lambda k: (k == 'otras', -len(CATS[k])))
    feeds_cat = tiles([(CAT[k], f'{base}rss/{k}.xml', f'Feed RSS · {num(len(CATS[k]))} convocatorias', *tono(k)) for k in orden])
    feeds_prov = ''.join(f'<a class="chip" href="{base}rss/provincia-{slug(p)}.xml">{ic("rss")}{E(p)}</a>' for p in sorted(PROVS))
    arrow = ic('arrow')
    guia3 = (f'<ul class="guides">'
             f'<li class="t-naranja"><a href="{base}rss.xml"><b>Feeds RSS</b><span>Suscríbete a una categoría o a tu provincia con un lector de RSS (por ejemplo Feedly o Inoreader) y verás cada convocatoria nueva el día que sale.</span><em>Feed general {arrow}</em></a></li>'
             f'<li class="t-rojo"><a href="{U("calendario")}"><b>Calendario de cierres</b><span>En cada convocatoria puedes añadir el último día de plazo a tu calendario, con aviso tres días antes.</span><em>Ver calendario {arrow}</em></a></li>'
             f'<li class="t-ambar"><a href="{U("guardadas")}"><b>Convocatorias guardadas</b><span>Pulsa la estrella para guardar las que te interesan. Se quedan en tu navegador, sin cuentas ni contraseñas.</span><em>Mis guardadas {arrow}</em></a></li></ul>')
    write('alertas', head(f'Alertas de oposiciones y feeds RSS | {SITE}', 'Cómo enterarte de las nuevas convocatorias sin registrarte: RSS por categoría y provincia, calendario y convocatorias guardadas.', 'alertas')
          + '<main id="main">' + ph([('Inicio', U()), ('Alertas y RSS', None)], 'Que no se te escape ninguna',
                                    'Tres formas de seguir las convocatorias sin registrarte ni darnos tu correo.', 'verde', 'bell')
          + f'<section class="w sec">{guia3}</section>'
          + f'<section class="w sec">{sec_h("RSS por categoría", "Un feed para cada tipo de plaza.")}{feeds_cat}</section>'
          + f'<section class="w sec">{sec_h("RSS por provincia", "Un feed para cada provincia.")}<div class="chips">{feeds_prov}</div></section></main>' + foot())
    urls.append('alertas')
    return urls


def pagina_oep(anio):
    """Oferta de empleo público del Estado de un año: plazas por cuerpo (data/oep.json) y convocatorias que la citan. Devuelve la ruta."""
    d, path = oep.OEP[anio], OEP_PATH[anio]
    nor, bloques = d['normas'], oep.filas(d['general'])
    convs = sorted([c for c in CONV if OEP_DE.get(c['id'], ('',))[0] == anio], key=lambda c: (not abierta(c), c['plazo']['cierre'] if abierta(c) else ''))
    ab = [c for c in convs if abierta(c)]
    cerr = sorted([c for c in convs if not abierta(c)], key=lambda c: c['fecha'], reverse=True)
    oep.enlaza(bloques, sorted([c for c in convs if OEP_DE[c['id']][1] == 'general'], key=lambda c: c['fecha']))
    suma = lambda fs, t: sum(f[t] for f in fs)
    libre, interna = (sum(suma(fs, t) for _, _, fs in bloques) for t in ('libre', 'interna'))
    fcs = [('Policía Nacional', 'policia'), ('Guardia Civil', 'guardia-civil')]
    fc_libre = sum(f['total'] for _, k in fcs for f in d[k] if f['turno'] == 'libre')
    boe = lambda k: f'<a href="{E(nor[k]["html"])}" rel="nofollow">Real Decreto {E(nor[k]["rd"])}</a>'
    guion = '<span aria-label="ninguna">–</span>'
    v = lambda x: num(x) if x else guion

    def conv_li(c):
        tu = oep.turno_de(c['titulo'])
        return f'<a class="oep-c" href="{U(url_c(c))}">{ic("arrow")}Convocada el {corta(c["fecha"])} de {c["fecha"][:4]}{f" ({tu})" if tu else ""}{" · plazo abierto" if abierta(c) else ""}</a>'
    tablas = ''
    for i, (k, tt, fs) in enumerate(bloques):
        filas = ''.join(f'<tr><td>{E(f["nombre"])}{"".join(conv_li(c) for c in f["convs"])}</td>' + (f'<td>{f["grupo"] or "Laboral"}</td>' if k == 'extra' else '')
                        + f'<td class="n"><b>{v(f["libre"])}</b></td><td class="n">{v(f["disc"])}</td><td class="n">{v(f["interna"])}</td></tr>' for f in fs)
        tablas += (f'<details class="tabla oep" id="{k}"{" open" if i == 0 else ""}><summary>{E(tt)} <small>{pl(suma(fs, "libre"), "plaza libre", "plazas libres")} · {num(suma(fs, "interna"))} de promoción interna</small></summary>'
                   f'<div class="scroll" tabindex="0" role="region" aria-label="{E(tt)}"><table><thead><tr><th>Cuerpo, escala o colectivo</th>{"<th>Grupo</th>" if k == "extra" else ""}<th class="n">Libre</th><th class="n">Reserva discap.</th><th class="n">Prom. interna</th></tr></thead>'
                   f'<tbody>{filas}</tbody></table></div></details>')
    ambitos = [('Administración General del Estado', ('a1', 'a2', 'c1', 'c2', 'laboral')), ('Administración de Justicia', ('justicia',)), ('Sanidad: INGESA y Defensa', ('sanidad',)),
               ('Entes públicos', ('entes',)), ('Oferta extraordinaria', ('extra',)), ('Habilitados nacionales', ('local',)), ('Secundaria', ('docentes',)), ('Consejo del Poder Judicial', ('cgpj',))]
    por = {k: suma(fs, 'libre') for k, _, fs in bloques}
    top = sorted([(f['nombre'], f['libre']) for k, _, fs in bloques if k not in ('laboral', 'sanidad', 'entes', 'extra') for f in fs], key=lambda x: -x[1])[:12]
    fc_tab = ''
    for tt, k in fcs:
        for f in d[k]:
            res = [f'{num(f["militares"])} para militares de tropa y marinería' if f.get('militares') else '', f'{num(f["colegio"])} para el Colegio de Guardias Jóvenes' if f.get('colegio') else '']
            fc_tab += f'<tr><td>{tt} · {E(f["nombre"])}</td><td>{"Libre" if f["turno"] == "libre" else "Promoción interna"}</td><td class="n"><b>{num(f["total"])}</b></td><td>{" y ".join(r for r in res if r) or guion}</td></tr>'
    kp = (f'<dl class="kpis"><div><dt>Turno libre</dt><dd>{num(libre)}</dd></div><div><dt>Promoción interna</dt><dd>{num(interna)}</dd></div>'
          f'<div><dt>Policía y Guardia Civil, libre</dt><dd>{num(fc_libre)}</dd></div></dl>')
    may = max(((f['nombre'], f['libre']) for k, _, fs in bloques if k in ('a1', 'a2', 'c1', 'c2') for f in fs), key=lambda x: x[1])
    qs = [(f'¿Cuántas plazas tiene la oferta de empleo público de {anio}?', f'El {boe("general")} aprueba {num(libre)} plazas de turno libre y {num(interna)} de promoción interna: es la suma de sus anexos. Aparte, otros dos reales decretos autorizan {num(fc_libre)} plazas de ingreso libre en la Policía Nacional y la Guardia Civil. El cuerpo de la Administración General del Estado con más plazas libres es el «{E(may[0])}», con {num(may[1])}.'),
          ('¿Aparecer en la oferta significa que ya puedo presentarme?', 'No. La oferta solo autoriza las plazas. Para presentar la solicitud hay que esperar a la convocatoria de cada cuerpo, que se publica en el BOE con sus bases y su plazo.'),
          ('¿Cuándo se publican las convocatorias?', f'El artículo 3 del real decreto dice que deben publicarse en el mismo año natural que la oferta, es decir, en {anio}, y ejecutarse en un máximo de dos años desde su publicación, con la fase de oposición en un año, salvo causa motivada.'),
          ('¿Qué pasa con las plazas que quedan sin cubrir?', 'Pueden volver a convocarse mientras no pasen más de tres años desde la publicación de la oferta que las autorizó (artículo 2 del real decreto).'),
          ('¿Cuántas plazas se reservan para personas con discapacidad?', 'El real decreto reserva un 10 % de las plazas: un 2 % para personas con discapacidad intelectual y el resto para cualquier otro tipo de discapacidad. La reserva de cada cuerpo está en la tabla. Más detalle en <a href="' + U(url_g('cupo-de-discapacidad')) + '">la guía del cupo de discapacidad</a>.'),
          ('¿Están aquí las plazas de comunidades autónomas y ayuntamientos?', 'No. Cada administración aprueba su propia oferta y la publica en su boletín. Aquí solo está la del Estado; de las demás recogemos las <a href="' + U('provincias') + '">convocatorias que salen en el BOE</a>.')]
    titulo = f'Oferta de empleo público {anio}: plazas por cuerpo'
    LASTMOD[path] = max([n['fecha'] for n in nor.values()] + [c['fecha'] for c in convs])
    write(path, head(f'{titulo} | {SITE}', ajusta_desc(f'Oferta de empleo público {anio} del Estado: {num(libre)} plazas libres y {num(interna)} de promoción interna, cuerpo a cuerpo.', ('Con las convocatorias ya publicadas en el BOE.', 'Datos del BOE.')), path)
          + '<main id="main">' + ph([('Inicio', U()), ('Estadísticas', U('estadisticas')), (f'Oferta de empleo público {anio}', None)], f'Oferta de empleo público {anio} del Estado',
                                    f'Las plazas que el Gobierno ha autorizado para {anio}, cuerpo a cuerpo, y las convocatorias que ya han salido en el BOE.', 'verde', 'coins', kp)
          + f'<section class="w sec t-verde"><div class="callout"><span class="ico">{ic("info")}</span><div><h2>Qué tienes que saber</h2><p>La oferta autoriza plazas; no abre ningún plazo de solicitud. Las cifras salen de los anexos del {boe("general")}, publicado el {fecha(nor["general"]["fecha"])}, y del {boe("policia")} (Policía Nacional) y el {boe("guardia-civil")} (Guardia Civil).</p></div></div></section>'
          + f'<section class="w sec two"><div class="panel oep-top"><h2>{ic("landmark")}Turno libre por ámbito</h2>{hbars([(E(tt), sum(por.get(k, 0) for k in ks), None) for tt, ks in ambitos if sum(por.get(k, 0) for k in ks)], libre)}</div>'
          + f'<div class="panel oep-top"><h2>{ic("users")}Cuerpos con más plazas libres</h2>{hbars([(E(a), b, None) for a, b in top])}<p class="note">No incluye los colectivos que el BOE agrupa sin separar por categorías, como el personal laboral o el sanitario.</p></div></section>'
          + f'<section class="w sec" id="cuerpos">{sec_h("Plazas de cada cuerpo", "Pulsa un grupo para verlo o busca por nombre.")}'
          + f'<div class="oep-q"><label for="oepq">Buscar un cuerpo o escala</label><input id="oepq" type="search" placeholder="Por ejemplo: auxiliar, hacienda, informática" autocomplete="off"><p class="note" id="oepn" role="status"></p></div>{tablas}'
          + '<p class="note">Las plazas reservadas a personas con discapacidad están incluidas en las de turno libre. Los nombres son los del real decreto, con las abreviaturas desarrolladas. Debajo de un cuerpo aparece su convocatoria cuando el título lo nombra y el texto cita este real decreto. Si no aparece ninguna, puede que se haya convocado junto con otros cuerpos: mira la lista de abajo.</p></section>'
          + f'<section class="w sec">{sec_h("Policía Nacional y Guardia Civil", "Tienen sus propios reales decretos y no se suman a las cifras de arriba.")}<div class="scroll" tabindex="0" role="region" aria-label="Policía Nacional y Guardia Civil"><table><thead><tr><th>Escala</th><th>Turno</th><th class="n">Plazas</th><th>Reservas incluidas</th></tr></thead><tbody>{fc_tab}</tbody></table></div></section>{ad("1000000002")}'
          + f'<section class="w sec">{sec_h(f"Convocatorias que citan esta oferta <span class=badge>{num(len(convs))}</span>", "Su texto en el BOE cita uno de los tres reales decretos. Algunas suman plazas de ofertas de otros años.")}'
          + (f'<h3>Con plazo abierto ({num(len(ab))})</h3>{lista(ab)}' if ab else '') + (f'<h3>Con el plazo cerrado o en las bases ({num(len(cerr))})</h3>{lista(cerr)}' if cerr else '') + '</section>'
          + faq_html(qs) + '</main>' + foot())
    return path


def llms_txt(ab):
    A = lambda path: DOMAIN + '/' + path
    cats = sorted(CATS, key=lambda k: (k == 'otras', -len(CATS[k])))
    L = [f'# {SITE}', '',
         f'> Convocatorias de oposiciones y empleo público en España sacadas cada día de la sección II.B («Oposiciones y concursos») del Boletín Oficial del Estado (BOE). '
         f'Una página por convocatoria con organismo, plazas, sistema de acceso, turno, plazo de solicitudes, fecha estimada de cierre y enlace al anuncio oficial.', '',
         f'- Fuente: datos abiertos del BOE (https://www.boe.es), descargados cada día. Datos desde el {fecha(min(raw["dias"]))}; última actualización: {fecha(HOY.isoformat())}.',
         f'- Ahora mismo: {num(len(CONV))} convocatorias, {num(len(ab))} con el plazo abierto.',
         '- La lectura es automática: lo que no se puede leer con seguridad se deja en blanco y se enlaza al BOE. No se inventan plazas ni plazos.',
         '- La fecha de cierre es una estimación (cuenta fines de semana y festivos nacionales, no los autonómicos ni locales). La referencia válida son las bases oficiales.',
         f'- Web independiente: no pertenece a ninguna administración. Se financia con publicidad (AdSense). Metodología: {A("sobre-los-datos")}', '',
         '## Secciones principales', '',
         f'- [Oposiciones con el plazo abierto]({A("plazos-abiertos")}): todas las convocatorias en plazo, ordenadas por fecha de cierre',
         f'- [Oposiciones abiertas con más plazas]({A("mas-plazas")}): convocatorias en plazo ordenadas por número de plazas',
         f'- [Oposiciones que cierran esta semana]({A("ultimos-dias")}): convocatorias cuyo plazo termina en los próximos 7 días',
         f'- [Nuevas oposiciones de esta semana]({A("nuevas-oposiciones")}): convocatorias de acceso publicadas en el BOE en los últimos 7 días',
         f'- [Oposiciones {PROX}]({A(PROX_PATH)}): convocatorias cuyo plazo termina en {PROX} o publicadas ese año',
         f'- [Oposiciones con plazas para personas con discapacidad]({A(DISC_PATH)}): convocatorias cuyo anuncio del BOE reserva plazas, con cuántas',
         f'- [Calendario de cierres]({A("calendario")}): último día de plazo de cada convocatoria en los próximos dos meses',
         f'- [Por categoría]({A("oposiciones")})', f'- [Por provincia]({A("provincias")})', f'- [Por comunidad autónoma]({A("comunidades")})',
         f'- [Por titulación]({A("titulacion")})', f'- [Por sistema de acceso]({A("sistema")})', f'- [Para funcionarios: concursos y libre designación]({A("funcionarios")})',
         f'- [Novedades de procesos: admitidos, aprobados, tribunales]({A("novedades")})', f'- [Estadísticas]({A("estadisticas")})',
         *[f'- [Oferta de empleo público del Estado {a}]({A(p)}): plazas aprobadas por real decreto, cuerpo a cuerpo, y convocatorias que la citan' for a, p in OEP_PATH.items()],
         f'- [Alertas y RSS]({A("alertas")}): feed general en {A("rss.xml")}', '', '## Categorías', '']
    L += [f'- [Oposiciones de {CAT[k]}]({A(url_k(k))})' if k != 'otras' else f'- [Otras oposiciones]({A(url_k(k))})' for k in cats]
    L += ['', '## Comunidades autónomas', '']
    L += [f'- [Oposiciones en {ca}]({A(url_ca(ca) if ca not in UNIPROV else url_p(COMUNIDADES[ca][0]))})' for ca in sorted(CCAA)]
    L += ['', '## Provincias', '']
    L += [f'- [Oposiciones en {p}]({A(url_p(p))})' for p in sorted(PROVS)]
    L += ['', '## Según la titulación', '']
    L += [f'- [{tt}]({A(url_t(sl))}): {expl}' for sl, tt, expl, *_ in TITULACIONES]
    L += ['', '## Según el sistema de acceso', '']
    L += [f'- [{tt}]({A(url_s(sl))}): {expl}' for sl, val, tt, expl, *_ in SISTEMAS_ACC]
    L += ['', '## Guías', '']
    L += [f'- [{g["titulo"]}]({A(url_g(g["slug"]))}): {g["resumen"]}' for g in GUIAS]
    L += ['', '## Optional', '', f'- [Sitemap]({A("sitemap.xml")}): todas las páginas indexables, con fecha de la última convocatoria',
          f'- [Listado de convocatorias en JSON]({A("convocatorias.json")}): título, organismo, URL, provincia, cierre estimado y categoría']
    return '\n'.join(L) + '\n'


if __name__ == '__main__':
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
    for f in ('estilo.css', 'app.js', 'favicon.svg', 'og.png', 'apple-touch-icon.png', 'icon-192.png', 'icon-512.png', 'manifest.webmanifest'):
        if os.path.exists(os.path.join(HERE, f)): shutil.copy(os.path.join(HERE, f), OUT)
    urls = ['']
    TITULOS.update(titulos_unicos(CONV)); DESCS.update(descs_unicas(CONV))
    for c in CONV:
        write(url_c(c), pagina_conv(c)); urls.append(url_c(c)); LASTMOD[url_c(c)] = max([c['fecha']] + [y['fecha'] for y in SEG.get(c['id'], [])] + (['2026-12-29'] if c['reserva'] and not c['interno'] else []))  # ese día la ficha ganó la reserva por discapacidad
    abiertas_de = lambda cs: sum(1 for c in cs if abierta(c))
    # categorías
    cats = sorted(CATS, key=lambda k: (k == 'otras', -len(CATS[k])))
    for k in cats:
        kps = sorted([pp for (kk, pp) in KP if kk == k], key=lambda pp: -len(KP[(k, pp)]))
        extra_k = (f'<section class="w sec">{sec_h("Por provincia", "Las provincias con más convocatorias de " + E(CAT[k].lower()) + ".")}<div class="chips">'
                   + ''.join(f'<a class="chip" href="{U(url_kp(k, pp))}">{ic("pin")}{E(pp)} <small>{len(KP[(k, pp)])}</small></a>' for pp in kps) + '</div></section>') if kps else ''
        kcas = sorted([cc for (kk, cc) in CAKP if kk == k], key=lambda cc: -len(CAKP[(k, cc)]))
        if kcas:
            extra_k = (f'<section class="w sec">{sec_h("Por comunidad autónoma", "Las comunidades con más convocatorias de " + E(CAT[k].lower()) + ".")}<div class="chips">'
                       + ''.join(f'<a class="chip" href="{U(url_kca(k, cc))}">{ic("map")}{E(cc)} <small>{len(CAKP[(k, cc)])}</small></a>' for cc in kcas) + '</div></section>') + extra_k
        write(url_k(k), pagina_listado(url_k(k), f'Oposiciones de {CAT[k]}' if k != 'otras' else 'Otras oposiciones', f'Convocatorias de {E(CAT[k].lower())} publicadas en el BOE, con su plazo y sus bases.',
                                       CATS[k], [('Inicio', U()), ('Categorías', U('oposiciones')), (CAT[k], None)], None, FICHAS.get(k, ''), k=k,
                                       extra=extra_k + (faq_cat(k, kps) if k != 'otras' else ''), rss=(f'rss/{k}.xml', f'{SITE}: {CAT[k]}')))
        urls.append(url_k(k))
    ab_top = [c for c in ACCESO if abierta(c)]
    write('oposiciones', head(f'Oposiciones por categoría | {SITE}', ajusta_desc(f'Oposiciones por categoría: policía local, bomberos, auxiliar administrativo, conserjes, oficios y {len(cats) - 5} tipos de plaza más, con {pl(len(ab_top), "convocatoria abierta", "convocatorias abiertas")} hoy.'), 'oposiciones') + '<main id="main">'
          + ph([('Inicio', U()), ('Categorías', None)], 'Oposiciones por categoría', 'Elige el tipo de plaza que buscas. Cada categoría tiene su color para que la reconozcas en los listados.', 'violeta', 'grid')
          + '<section class="w sec">' + tiles([(CAT[k], U(url_k(k)), f'<span class="n">{num(abiertas_de(CATS[k]))}</span> abiertas · {num(len(CATS[k]))} en el último año', *tono(k)) for k in cats])
          + '</section></main>' + foot())
    urls.append('oposiciones')
    # provincias y ayuntamientos
    for p, cs in PROVS.items():
        muns = sorted({m for (m, pp) in MUNS if pp == p})
        extra = (f'<section class="w sec">{sec_h("Ayuntamientos con convocatorias", f"{len(muns)} municipios de {E(p)} con anuncios en el BOE.")}<ul class="cols">' + ''.join(
            f'<li><a href="{U(url_m(m, p))}">{E(m)}<small>{len(MUNS[(m, p)])}</small></a></li>' for m in muns) + '</ul></section>') if muns else ''
        kps = sorted([kk for (kk, pp) in KP if pp == p], key=lambda kk: -len(KP[(kk, p)]))
        chips_p = ''.join(f'<a class="chip t-{tono(kk)[0]}" href="{U(url_kp(kk, p))}">{ic(tono(kk)[1])}{E(CAT[kk])} <small>{len(KP[(kk, p)])}</small></a>' for kk in kps)
        if p in CCAA_DE and CCAA_DE[p] not in UNIPROV: chips_p += f'<a class="chip" href="{U(url_ca(CCAA_DE[p]))}">{ic("map")}Toda {E(CCAA_DE[p])}</a>'
        if chips_p: extra = f'<section class="w sec">{sec_h("Por tipo de plaza", "Convocatorias de " + E(p) + " agrupadas por categoría.")}<div class="chips">{chips_p}</div></section>' + extra
        muns_n = sorted([(m, url_m(m, p), recientes(MUNS[(m, p)])) for m in muns if recientes(MUNS[(m, p)]) >= 2], key=lambda t: (-t[2], t[0]))
        extra += faq_zona(p, cs, rss=f'rss/provincia-{slug(p)}.xml', kk_url=lambda k: url_kp(k, p) if (k, p) in KP and not pobre(KP[(k, p)]) else None, muns=muns_n)
        write(url_p(p), pagina_listado(url_p(p), f'Oposiciones en {p}', f'Convocatorias de ayuntamientos, diputación y otros organismos de la provincia de {E(p)}.', cs,
                                       [('Inicio', U()), ('Provincias', U('provincias')), (p, None)], None,
                                       extra=extra, icono='pin', con_filtros=True, tono_ph='azul', rss=(f'rss/provincia-{slug(p)}.xml', f'{SITE}: {p}')))
        urls.append(url_p(p))
    for (m, p), cs in MUNS.items():
        np = pobre(cs)
        h1 = f'Oposiciones Ayuntamiento de {m}' + (f' ({p})' if m in MUN_DUP else '')
        write(url_m(m, p), pagina_listado(url_m(m, p), h1, f'Convocatorias del Ayuntamiento de {E(m)} ({E(p)}) publicadas en el BOE.', cs,
                                          [('Inicio', U()), ('Provincias', U('provincias')), (p, U(url_p(p))), (m, None)], None,
                                          extra='' if np else cerca_mun(m, p) + (faq_mun(m, p, cs) if recientes(cs) >= 3 else ''),
                                          icono='landmark', con_filtros=True, tono_ph='turquesa', noindex=np))
        if not np: urls.append(url_m(m, p))
    provs = sorted(PROVS)
    write('provincias', head(f'Oposiciones por provincia | {SITE}', ajusta_desc(f'Oposiciones en las {len(PROVS)} provincias: plazas de {num(len(MUNS))} ayuntamientos, diputaciones y otros organismos locales, con las convocatorias abiertas hoy.'), 'provincias') + '<main id="main">'
          + ph([('Inicio', U()), ('Provincias', None)], 'Oposiciones por provincia', 'Plazas de ayuntamientos, diputaciones y otros organismos locales.', 'azul', 'pin')
          + '<section class="w sec">' + tiles([(p, U(url_p(p)), f'<span class="n">{num(abiertas_de(PROVS[p]))}</span> abiertas · {num(len(PROVS[p]))} en el último año', CICLO[i % len(CICLO)], 'pin') for i, p in enumerate(provs)])
          + '</section></main>' + foot())
    urls.append('provincias')
    # plazos
    ab = sorted([c for c in ACCESO if abierta(c)], key=lambda c: c['plazo']['cierre'])
    write('plazos-abiertos', pagina_listado('plazos-abiertos', 'Oposiciones con el plazo abierto', f'Todas las convocatorias en las que hoy puedes presentar la solicitud, ordenadas por fecha de cierre. <a href="{U("ultimos-dias")}">Ver las que cierran esta semana</a>, <a href="{U("mas-plazas")}">las que tienen más plazas</a>, <a href="{U("nuevas-oposiciones")}">las nuevas de esta semana</a>, <a href="{U(DISC_PATH)}">las que reservan plazas a personas con discapacidad</a> o <a href="{U(PROX_PATH)}">las que cierran en {PROX}</a>.', ab,
                                            [('Inicio', U()), ('Plazos abiertos', None)], ajusta_desc(f'{pl(len(ab), "oposición", "oposiciones")} con el plazo de solicitudes abierto hoy y {pl(sum(c["total"] or 0 for c in ab), "plaza", "plazas")}, ordenadas por fecha de cierre.'),
                                            icono='bell', con_filtros=True, tono_ph='verde', ord_abiertas=ab))
    urls.append('plazos-abiertos')
    # oposiciones abiertas con más plazas (solo las que dicen cuántas en el anuncio)
    mp = sorted([c for c in ab if c['total']], key=lambda c: (-c['total'], c['plazo']['cierre']))
    if mp:
        pz_mp = sum(c['total'] for c in mp)
        por_k = {}
        for c in mp: por_k[c['cat']] = por_k.get(c['cat'], 0) + c['total']
        top = mp[0]; lab0, org0 = nombre(top)
        qs_mp = [('¿Qué oposición abierta tiene más plazas ahora?',
                  f'A {fecha(HOY.isoformat())}, «{E(lab0)}»' + ('' if org0.split(' (')[0] in lab0 else f' ({E(org0)})') + (f', con {pl(top["total"], "plaza", "plazas")},' if not lab0.startswith(num(top["total"]) + " ") else ',') + f' con cierre estimado el {fecha(top["plazo"]["cierre"])}. Confirma siempre el plazo en las bases.'),
                 ('¿Cuántas plazas hay en las oposiciones abiertas?', f'Las {num(len(mp))} convocatorias abiertas que indican el número de plazas suman {pl(pz_mp, "plaza", "plazas")}. Otras {num(len(ab) - len(mp))} abiertas no lo dicen en el anuncio del BOE y no cuentan aquí.'),
                 ('¿En qué tipo de plaza hay más oportunidades?', 'Por plazas abiertas hoy: ' + ', '.join(f'{E(CAT[kk].lower())} ({num(v)})' for kk, v in sorted(por_k.items(), key=lambda t: -t[1])[:3]) + '.'),
                 ('¿Más plazas significa más fácil aprobar?', 'No necesariamente: también cuentan los aspirantes que se presentan y el sistema de acceso. En un concurso-oposición los méritos pesan, y en un concurso solo cuentan los méritos. Lo explicamos en la <a href="' + U('sistema') + '">guía de sistemas de acceso</a>.')]
        extra_mp = (f'<section class="w sec">{sec_h("Plazas abiertas por tipo de plaza", "Suma de las plazas que anuncian las convocatorias abiertas hoy.")}'
                    + hbars([(f'{E(CAT[kk])}', v, U(url_k(kk))) for kk, v in sorted(por_k.items(), key=lambda t: -t[1])], pz_mp) + '</section>' + faq_html(qs_mp))
        write('mas-plazas', pagina_listado('mas-plazas', 'Oposiciones abiertas con más plazas', f'Las {num(len(mp))} convocatorias con el plazo abierto hoy que indican cuántas plazas ofrecen, de más a menos plazas.', mp,
                                           [('Inicio', U()), ('Plazos abiertos', U('plazos-abiertos')), ('Con más plazas', None)],
                                           ajusta_desc(f'Oposiciones con el plazo abierto ordenadas por número de plazas: {pl(pz_mp, "plaza", "plazas")} en {pl(len(mp), "convocatoria", "convocatorias")}, la mayor con {num(top["total"])}.'),
                                           ficha='Las plazas son las que dice el anuncio del BOE. Un anuncio puede agrupar varios puestos, y algunas convocatorias amplían o reducen plazas después: confírmalo en las bases.',
                                           extra=extra_mp, icono='users', tono_ph='verde'))
        urls.append('mas-plazas')
    # oposiciones cuyo plazo termina en los próximos 7 días (fecha de cierre estimada, igual que en el resto de la web)
    ud = [c for c in ab if dias(c) is not None and dias(c) < 7]  # hoy y los seis días siguientes
    if ud:
        hoy_n = sum(1 for c in ud if dias(c) == 0); pz_ud = sum(c['total'] or 0 for c in ud)
        ult = max(ud, key=lambda c: c['plazo']['cierre'])
        qs_ud = [('¿Qué oposiciones cierran esta semana?', f'A {fecha(HOY.isoformat())}, {pl(len(ud), "convocatoria termina", "convocatorias terminan")} su plazo en los próximos siete días' + (f', {pl(hoy_n, "una de ellas hoy mismo", "de ellas hoy mismo")}' if hoy_n else '') + '. Están en la lista de arriba, de la que cierra antes a la que cierra después.'),
                 ('¿Cómo se cuenta el plazo de una oposición?', 'Lo fijan las bases, casi siempre en días hábiles a partir del día siguiente a la publicación del extracto en el BOE. Los días hábiles no incluyen sábados, domingos ni festivos (artículo 30 de la Ley 39/2015). Aquí la fecha de cierre es una estimación que descuenta los festivos nacionales, no los autonómicos ni los locales: si estás al límite, cuenta tú los días con el calendario de tu comunidad o pregunta al organismo.'),
                 ('¿Hasta qué hora puedo presentar la solicitud el último día?', 'En el registro electrónico se puede presentar a cualquier hora, y el plazo acaba al terminar el último día, salvo que las bases digan otra cosa. Aun así, no lo dejes para el final: la sede electrónica puede ir lenta y algunas convocatorias piden pagar antes la tasa.'),
                 ('¿Qué pasa si se me pasa el plazo?', 'La solicitud presentada fuera de plazo queda excluida. Lo que sí puedes hacer es preparar la siguiente: guarda las convocatorias que te interesen en este navegador o suscríbete al RSS de tu categoría o provincia en <a href="' + U('alertas') + '">alertas</a> para enterarte el mismo día que salen.')]
        write('ultimos-dias', pagina_listado('ultimos-dias', 'Oposiciones que cierran esta semana', f'Las {pl(len(ud), "convocatoria", "convocatorias")} con el plazo de solicitudes abierto que terminan en los próximos siete días, de la más urgente a la última. <a href="{U("plazos-abiertos")}">Ver todos los plazos abiertos</a> o el <a href="{U("calendario")}">calendario de cierres</a>.', ud,
                                             [('Inicio', U()), ('Plazos abiertos', U('plazos-abiertos')), ('Cierran esta semana', None)],
                                             ajusta_desc(f'Oposiciones a punto de cerrar: {pl(len(ud), "convocatoria termina", "convocatorias terminan")} el plazo en los próximos 7 días' + (f', con {pl(pz_ud, "plaza", "plazas")}' if pz_ud else '') + '. Fechas de cierre estimadas del BOE.'),
                                             ficha='La fecha de cierre es una estimación a partir del anuncio del BOE: cuenta fines de semana y festivos nacionales, no los autonómicos ni locales. La referencia válida son las bases.',
                                             extra=faq_html(qs_ud), icono='bell', con_filtros=True, tono_ph='verde', ord_abiertas=ud))
        urls.append('ultimos-dias')
    # convocatorias de acceso publicadas en el BOE en los últimos 7 días (hoy y los seis anteriores)
    desde_nv = (HOY - dt.timedelta(days=6)).isoformat()
    nv = sorted([c for c in ACCESO if c['fecha'] >= desde_nv], key=lambda c: (c['fecha'], c['id']), reverse=True)
    if nv:
        nv_ab = sorted([c for c in nv if abierta(c)], key=lambda c: c['plazo']['cierre'])
        pz_nv = sum(c['total'] or 0 for c in nv); dias_boe = sorted({c['fecha'] for c in nv})
        por_k_nv = {}
        for c in nv: por_k_nv[c['cat']] = por_k_nv.get(c['cat'], 0) + 1
        qs_nv = [('¿Qué oposiciones nuevas han salido esta semana?', f'Del {fecha(dias_boe[0])} al {fecha(dias_boe[-1])}, el BOE ha publicado {pl(len(nv), "convocatoria", "convocatorias")} de acceso' + (f' con {pl(pz_nv, "plaza anunciada", "plazas anunciadas")}' if pz_nv else '') + f', {pl(len(nv_ab), "con el plazo abierto hoy", "con el plazo abierto hoy")}. Por tipo de plaza: ' + ', '.join([f'{E(CAT[kk].lower())} ({num(v)})' for kk, v in sorted(por_k_nv.items(), key=lambda t: -t[1]) if kk != 'otras'][:3]) + '.'),
                 ('¿Cuándo empieza el plazo de una oposición nueva?', 'Casi siempre al día siguiente de que el extracto de la convocatoria salga en el BOE, y dura lo que digan las bases (en los ayuntamientos suele ser de 20 días, naturales o hábiles según las bases). Si el anuncio del BOE no dice el plazo, aquí sale sin fecha de cierre y hay que mirarlo en las bases o en el boletín de la provincia o de la comunidad.'),
                 ('¿Salen aquí todas las oposiciones?', 'Salen las que se publican en la sección II.B del BOE, que recoge las convocatorias de la Administración del Estado y los anuncios de ayuntamientos, diputaciones y universidades. Algunas convocatorias autonómicas solo se publican en el diario de su comunidad.'),
                 ('¿Cómo me entero el mismo día que salen?', 'Sin registrarte: suscríbete al RSS de tu categoría o de tu provincia, o guarda las que te interesen en este navegador. Está todo en <a href="' + U('alertas') + '">alertas</a>.')]
        write('nuevas-oposiciones', pagina_listado('nuevas-oposiciones', 'Nuevas oposiciones publicadas esta semana', f'Las {pl(len(nv), "convocatoria", "convocatorias")} de acceso que ha publicado el BOE en los últimos siete días, del {corta(dias_boe[0])} al {corta(dias_boe[-1])}. Arriba, las que ya tienen el plazo abierto; abajo, las que lo tienen en las bases. <a href="{U("ultimos-dias")}">Ver las que cierran esta semana</a>.', nv,
                                                   [('Inicio', U()), ('Plazos abiertos', U('plazos-abiertos')), ('Nuevas esta semana', None)],
                                                   ajusta_desc(f'Oposiciones nuevas en el BOE de los últimos 7 días: {pl(len(nv), "convocatoria", "convocatorias")}' + (f' y {pl(pz_nv, "plaza", "plazas")}' if pz_nv else '') + ', con su fecha de cierre.'),
                                                   ficha='Se actualiza cada día con el BOE. La fecha de cierre es una estimación a partir del anuncio: la referencia válida son las bases oficiales.',
                                                   extra=faq_html(qs_nv), icono='bell', con_filtros=True, tono_ph='verde', ord_abiertas=nv_ab))
        urls.append('nuevas-oposiciones')
    # «Oposiciones 2027»: plazo que termina ese año o publicadas en él (solo lo que ya está en el BOE)
    ini_px, fin_px = f'{PROX}-01-01', f'{PROX}-12-31'
    px = [c for c in ACCESO if ini_px <= c['fecha'] <= fin_px or (c['plazo'] and ini_px <= c['plazo']['cierre'] <= fin_px)]
    if px:
        px_ab = sorted([c for c in px if abierta(c)], key=lambda c: c['plazo']['cierre'])
        pz_px = sum(c['total'] or 0 for c in px_ab); por_k_px = {}
        for c in px_ab: por_k_px[c['cat']] = por_k_px.get(c['cat'], 0) + 1
        top_px = [kk for kk, v in sorted(por_k_px.items(), key=lambda t: -t[1]) if kk != 'otras'][:3]
        ult_px = f' La última cierra, según nuestra estimación, el {fecha(px_ab[-1]["plazo"]["cierre"])}.' if px_ab else ''
        qs_px = [(f'¿Qué oposiciones hay para {PROX}?', f'A {fecha(HOY.isoformat())} hay {pl(len(px_ab), "convocatoria abierta", "convocatorias abiertas")} en el BOE cuyo plazo termina en {PROX}' + (f', con {pl(pz_px, "plaza anunciada", "plazas anunciadas")}' if pz_px else '') + '.' + (' Por tipo de plaza, las que más se repiten son ' + ', '.join(f'<a href="{U(url_k(kk))}">{E(CAT[kk].lower())}</a> ({num(por_k_px[kk])})' for kk in top_px) + '.' if top_px else '') + ult_px),
                 (f'¿Cuándo saldrán las demás oposiciones de {PROX}?', 'No hay una fecha única: cada administración convoca cuando quiere dentro de sus plazos. La ley la obliga a aprobar cada año su oferta de empleo público, a publicarla en el diario oficial y a ejecutarla en un máximo de tres años (artículo 70 del Estatuto Básico del Empleado Público). Por eso muchas plazas que se convoquen este año vienen de ofertas anteriores. Aquí aparecen cuando su convocatoria sale en el BOE, no antes.'),
                 ('¿Los festivos de Navidad cuentan para el plazo?', 'Depende de las bases. Si el plazo va en días hábiles, no cuentan los sábados, los domingos ni los festivos, como el 25 de diciembre o el 1 de enero (artículo 30 de la Ley 39/2015). Si va en días naturales, cuentan todos, y si el último día es inhábil el plazo pasa al siguiente día hábil. Los festivos autonómicos y locales no entran en nuestra estimación.'),
                 ('¿Puedo presentarme si acabo el título más tarde?', 'Por regla general, los requisitos, también la titulación, se deben cumplir el último día del plazo de solicitudes. Las bases de cada convocatoria lo concretan. Mira qué pide cada grupo en <a href="' + U('titulacion') + '">oposiciones por titulación</a>.')]
        extra_px = (f'<section class="w sec">{sec_h("Por tipo de plaza", f"Convocatorias abiertas hoy que cierran en {PROX}.")}'
                    + hbars([(E(CAT[kk]), v, U(url_k(kk))) for kk, v in sorted(por_k_px.items(), key=lambda t: -t[1])], len(px_ab)) + '</section>') if px_ab else ''
        write(PROX_PATH, pagina_listado(PROX_PATH, f'Oposiciones {PROX}: convocatorias y plazos', f'Las convocatorias publicadas en el BOE a las que te puedes presentar en {PROX}, de la que cierra antes a la que cierra después. Se añaden las nuevas cada día. <a href="{U("plazos-abiertos")}">Ver todos los plazos abiertos</a> o el <a href="{U("calendario")}">calendario de cierres</a>.', px,
                                        [('Inicio', U()), ('Plazos abiertos', U('plazos-abiertos')), (f'Oposiciones {PROX}', None)],
                                        ajusta_desc(f'Oposiciones {PROX}: {pl(len(px_ab), "convocatoria abierta", "convocatorias abiertas")} en el BOE' + (f' y {pl(pz_px, "plaza", "plazas")}' if pz_px else '') + f' cuyo plazo termina en {PROX}.'),
                                        ficha='Solo salen convocatorias ya publicadas en el BOE, no previsiones. La fecha de cierre es una estimación a partir del anuncio: la referencia válida son las bases oficiales.',
                                        extra=extra_px + faq_html(qs_px), icono='cal', con_filtros=True, tono_ph='verde', ord_abiertas=px_ab))
        urls.append(PROX_PATH)
    write('funcionarios', pagina_listado('funcionarios', 'Para funcionarios: concursos y libre designación', 'Convocatorias para cambiar de puesto dentro de la administración. Solo pueden presentarse funcionarios de carrera.',
                                         INTERNO, [('Inicio', U()), ('Para funcionarios', None)], ajusta_desc(f'Concursos de méritos y puestos de libre designación para funcionarios de carrera: {pl(sum(1 for c in INTERNO if abierta(c)), "convocatoria abierta", "convocatorias abiertas")} hoy en el BOE.'),
                                         icono='briefcase', con_filtros=True, tono_ph='violeta'))
    urls.append('funcionarios')
    TIPOS = {'admitidos': ('Admitidos', 'azul'), 'aprobados': ('Aprobados', 'verde'), 'tribunal': ('Tribunal', 'violeta'), 'correccion': ('Corrección', 'ambar'), 'anulacion': ('Anulación', 'rojo')}
    conv_id = {c['id']: c for c in CONV}

    def nov_li(n):
        cv = conv_id.get(SEG_DE.get(n['id']))  # si sabemos de qué convocatoria es, el enlace lleva a su ficha
        href = (U(url_c(cv)) + '#seguimiento') if cv else (n['html'] or '#')
        boe = f'<a href="{E(n["html"])}" rel="nofollow">{ic("ext")}BOE</a>' if cv and n['html'] else f'<span>{ic("ext")}BOE</span>'
        return (f'<li class="cv t-{TIPOS[n["tipo"]][1]}"><a class="cv-main" href="{E(href)}"{"" if cv else " rel=nofollow"}><span class="tag">{TIPOS[n["tipo"]][0]}</span><b class="cv-t">{E(n["titulo"][:220])}</b>'
                f'<span class="cv-org">{ic("landmark")}{E(titulo_es(n["dep"] or ""))}</span></a><div class="cv-side"><span class="cv-meta"><span>{ic("cal")}{corta(n["fecha"])}</span>{boe}</span></div></li>')
    nov = ''.join(nov_li(n) for n in NOV[:200])
    write('novedades', head(f'Novedades de procesos selectivos | {SITE}', ajusta_desc('Novedades de los procesos selectivos: listas de admitidos y excluidos, aprobados, tribunales, correcciones y anulaciones publicadas en el BOE.'), 'novedades') + '<main id="main">'
          + ph([('Inicio', U()), ('Novedades', None)], 'Novedades de procesos selectivos', 'Listas de admitidos, aprobados, tribunales y correcciones publicadas en el BOE.', 'ambar', 'bell')
          + f'<section class="w sec"><ul class="cvs">{nov}</ul></section></main>' + foot())
    urls.append('novedades')
    # guías
    for g in GUIAS:
        otras = [x for x in GUIAS if x['slug'] != g['slug']][:3]
        write(url_g(g['slug']), head(f'{g["titulo"]} | {SITE}', ajusta_desc(g['resumen'], ('Explicado sin rodeos y con la ley en la mano.', f'Guía para opositar de {SITE}.', 'Con enlaces a las convocatorias abiertas.')), url_g(g['slug'])) + '<main id="main">'
              + ph([('Inicio', U()), ('Guías', U('guias')), (g['titulo'], None)], E(g['titulo']), E(g['resumen']), GTONO[g['slug']], 'book')
              + f'<article class="w prose">{g["cuerpo"]}</article>{ad("1000000003")}'
              + f'<section class="w sec"><div class="cta"><span class="ico">{ic("bell")}</span><div><h2>¿Buscas plaza?</h2><p>{num(len(ab))} convocatorias tienen hoy el plazo abierto.</p></div>'
              + f'<a class="btn btn-acc btn-lg" href="{U("plazos-abiertos")}">Ver plazos abiertos {ic("arrow", "go")}</a></div></section>'
              + f'<section class="w sec">{sec_h("Sigue leyendo")}{guias_html(otras)}</section></main>' + foot())
        urls.append(url_g(g['slug']))
    write('guias', head(f'Guías de oposiciones | {SITE}', ajusta_desc(f'{len(GUIAS)} guías para opositar: cómo funcionan las oposiciones, requisitos, grupos y titulación, plazos, cupo de discapacidad y concursos para funcionarios.'), 'guias') + '<main id="main">'
          + ph([('Inicio', U()), ('Guías', None)], 'Guías para opositar', 'Lo básico que conviene saber antes de presentarse, explicado sin rodeos y con la ley en la mano.', 'naranja', 'book')
          + f'<section class="w sec">{guias_html(GUIAS)}</section></main>' + foot())
    urls.append('guias')
    # portada
    cierran = [c for c in ab if dias(c) <= 7]
    ultimas = ACCESO[:8]
    plazas_ab = sum(c['total'] or 0 for c in ab)
    lista_js = [[nombre(c)[0], nombre(c)[1], U(url_c(c)), c['prov'] or '', c['plazo']['cierre'] if c['plazo'] else '', tono(c['cat'])[0], CAT[c['cat']]] for c in ACCESO]
    json.dump(lista_js, open(os.path.join(OUT, 'convocatorias.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    # El buscador de la portada lee ?q= (app.js), así que la SearchAction lleva a una búsqueda que funciona.
    ld = json.dumps({"@context": "https://schema.org", "@type": "WebSite", "name": SITE, "url": DOMAIN + '/', "inLanguage": "es-ES",
                     "potentialAction": {"@type": "SearchAction", "target": {"@type": "EntryPoint", "urlTemplate": DOMAIN + '/?q={search_term_string}'},
                                         "query-input": "required name=search_term_string"}}, ensure_ascii=False)
    top_cats = sorted(cats, key=lambda k: -abiertas_de(CATS[k]))
    cats_home = sorted(cats, key=lambda k: (k == 'otras', -abiertas_de(CATS[k])))
    quick = ''.join(f'<a class="chip" href="{U(url_k(k))}">{ic(tono(k)[1])}{E(CAT[k])} <small>{abiertas_de(CATS[k])}</small></a>' for k in top_cats[:5] if k != 'otras') + f'<a class="chip" href="{U(PROX_PATH)}">{ic("cal")}Oposiciones {PROX}</a>'
    top_prov = sorted(PROVS, key=lambda p: -abiertas_de(PROVS[p]))[:18]
    prov_chips = ''.join(f'<a class="chip t-{CICLO[i % len(CICLO)]}" href="{U(url_p(p))}">{ic("pin")}{E(p)} <small>{abiertas_de(PROVS[p])}</small></a>' for i, p in enumerate(top_prov))
    stat = lambda i, k, v: f'<div class="stat"><span class="ico">{ic(i)}</span><span><span class="k">{k}</span><b class="v">{v}</b></span></div>'
    write('', head(f'Oposiciones abiertas hoy | {SITE}', f'{num(len(ab))} oposiciones con el plazo abierto hoy, sacadas cada día del BOE: plazas, plazos y bases.', '', f'<script type="application/ld+json">{ld}</script>')
          + f'''<main id="main"><section class="hero"><div class="w hero-in"><div>
<span class="eyebrow"><i></i>Actualizado el {fecha(HOY.isoformat())}</span>
<h1>Oposiciones con el <mark>plazo abierto</mark> hoy</h1>
<p class="lede">Cada mañana leemos el BOE y ordenamos todas las convocatorias: cuántas plazas hay, hasta cuándo puedes apuntarte y dónde están las bases.</p>
<form class="search" id="buscar" role="search" action="{U('plazos-abiertos')}"><label for="q">Busca por plaza, ayuntamiento o provincia</label>
<div class="sbox">{ic('search')}<input id="q" type="search" autocomplete="off" placeholder="Por ejemplo, policía local Sevilla" aria-controls="res"><button class="btn" type="submit">{ic('arrow', 'go')}<span>Buscar</span></button></div><ul id="res" class="res" hidden></ul></form>
<div class="quick"><span>Lo más buscado:</span>{quick}</div></div>
<div class="stats">{stat('bell', 'Convocatorias con plazo abierto', num(len(ab)))}{stat('users', 'Plazas en esas convocatorias', num(plazas_ab))}{stat('clock', 'Cierran en los próximos 7 días', num(len(cierran)))}</div></div></section>
<section class="w sec two"><div class="panel t-rojo"><h2>{ic('clock')}Cierran esta semana<span class="badge">{num(len(cierran))}</span></h2>{lista(cierran[:6], 'Ninguna convocatoria cierra en los próximos siete días.')}
<a class="more" href="{U('plazos-abiertos')}">Ver todos los plazos abiertos {ic('arrow')}</a></div>
<div class="panel t-azul"><h2>{ic('sparkle')}Las últimas publicadas<span class="badge">Nuevas</span></h2>{lista(ultimas[:6])}<a class="more" href="{U('plazos-abiertos')}">Ver más convocatorias {ic('arrow')}</a></div></section>
{ad('1000000004')}
<section class="w sec">{sec_h('Por tipo de plaza', 'Cada categoría tiene su color: así la reconoces en todos los listados.', (U('oposiciones'), 'Todas las categorías'))}
{tiles([(CAT[k], U(url_k(k)), f'<span class="n">{num(abiertas_de(CATS[k]))}</span> abiertas', *tono(k)) for k in cats_home[:12]])}</section>
<section class="w sec">{sec_h('Por provincia', 'Las provincias con más convocatorias abiertas hoy.', (U('provincias'), 'Todas las provincias'))}<div class="chips">{prov_chips}</div></section>
<section class="w sec">{sec_h('Según tu titulación', 'Cada plaza pide un título distinto. Mira solo las que puedes pedir.', (U('titulacion'), 'Qué pide cada grupo'))}
{tiles([(tt, U(url_t(sl)), f'<span class="n">{num(abiertas_de(TITS.get(sl, [])))}</span> abiertas', tn, icn) for sl, tt, expl, grs, tn, icn in TITULACIONES])}</section>
<section class="w sec"><ul class="guides tools">
<li class="t-rojo"><a href="{U('calendario')}"><b>Calendario de cierres</b><span>Qué día termina cada plazo en los próximos dos meses.</span><em>Abrir calendario {ic('arrow')}</em></a></li>
<li class="t-ambar"><a href="{U('guardadas')}"><b>Guarda las que te interesan</b><span>Pulsa la estrella y tenlas a mano, sin registrarte.</span><em>Mis guardadas {ic('arrow')}</em></a></li>
<li class="t-verde"><a href="{U('alertas')}"><b>Alertas por RSS</b><span>Un feed por categoría y por provincia para enterarte el mismo día.</span><em>Ver feeds {ic('arrow')}</em></a></li>
<li class="t-turquesa"><a href="{U('estadisticas')}"><b>El empleo público en cifras</b><span>Cuántas plazas se convocan, de qué tipo y dónde.</span><em>Ver estadísticas {ic('arrow')}</em></a></li></ul></section>
<section class="w sec"><div class="cta"><span class="ico">{ic('briefcase')}</span><div><h2>¿Ya eres funcionario?</h2><p>Concursos de méritos y puestos de libre designación para cambiar de destino: {num(len(INTERNO))} convocatorias en el BOE.</p></div>
<a class="btn btn-acc btn-lg" href="{U('funcionarios')}">Ver concursos {ic('arrow', 'go')}</a></div></section>
<section class="w sec">{sec_h('Antes de presentarte', 'Guías cortas para no perderte en el proceso.', (U('guias'), 'Todas las guías'))}{guias_html(GUIAS[:4])}</section></main>''' + foot())
    urls += paginas_extra(ab)
    # metodología, legales, 404
    write('sobre-los-datos', head(f'Sobre los datos | {SITE}', ajusta_desc('De dónde sale la información de Plaza Abierta: los anuncios diarios de la sección II.B del BOE, cómo se leen y cómo se estima la fecha de cierre del plazo.'), 'sobre-los-datos') + '<main id="main">'
          + ph([('Inicio', U()), ('Sobre los datos', None)], 'Sobre los datos', 'Toda la información sale del Boletín Oficial del Estado, a través de su servicio de datos abiertos.', 'turquesa', 'info')
          + f'''<article class="w prose">
<p>Cada día se descarga el sumario del BOE y se leen los anuncios de la sección II.B, «Oposiciones y concursos». De cada convocatoria se extraen el organismo, las plazas, el sistema de acceso, el plazo y el boletín donde están las bases. Ahora mismo la web reúne {num(len(CONV))} convocatorias desde el {fecha(min(raw["dias"]))}.</p>
<p>La lectura es automática. Si un dato no se puede leer con seguridad, se deja en blanco en lugar de suponerlo. La fecha de cierre es una estimación que no tiene en cuenta los festivos autonómicos ni locales: consulta siempre las bases y el anuncio oficial, enlazado en cada convocatoria.</p>
<p>El texto de los anuncios es el publicado en el BOE, que permite reutilizar sus contenidos citando la fuente. Esta web no pertenece a ninguna administración.</p></article></main>''' + foot())
    TIT, NIF, MAIL = '[NOMBRE Y APELLIDOS DEL TITULAR]', '[NIF]', '[CORREO DE CONTACTO]'
    write('aviso-legal', head(f'Aviso legal | {SITE}', 'Aviso legal.', 'aviso-legal', noindex=True) + '<main id="main">'
          + ph([('Inicio', U()), ('Aviso legal', None)], 'Aviso legal', 'Quién está detrás de esta web.', 'pizarra')
          + f'<article class="w prose"><p>Titular: {TIT}, NIF {NIF}. Contacto: {MAIL}.</p><p>{SITE} es una web informativa independiente. No es una administración pública ni actúa en su nombre. La información procede del Boletín Oficial del Estado y puede contener errores de lectura: la única referencia válida son las bases y los anuncios oficiales.</p><p>La web se financia con publicidad.</p></article></main>' + foot())
    write('privacidad', head(f'Privacidad y cookies | {SITE}', 'Privacidad y cookies.', 'privacidad', noindex=True) + '<main id="main">'
          + ph([('Inicio', U()), ('Privacidad y cookies', None)], 'Privacidad y cookies', 'Qué datos se usan en esta web.', 'pizarra')
          + f'<article class="w prose"><p>Responsable: {TIT}, {MAIL}.</p><p>La web no tiene formularios ni registro y no recoge datos personales. El buscador funciona en tu navegador.</p>'
          + ('<p>La web muestra anuncios de Google AdSense. Google y sus socios pueden usar cookies para mostrar anuncios. Antes de instalarlas te pedimos el consentimiento mediante el mensaje de privacidad de Google, que puedes cambiar en cualquier momento. Más información en las políticas de Google sobre publicidad.</p>' if ADSENSE else '<p>Ahora mismo no se usan cookies. Si se añade publicidad, se pedirá tu consentimiento antes de instalar ninguna.</p>')
          + '</article></main>' + foot())
    write('404', head(f'Página no encontrada | {SITE}', 'No existe.', '404', noindex=True)
          + f'''<main id="main"><section class="w e404"><div class="big">404</div><h1>Esta página no existe</h1><p class="lede">Puede que la convocatoria ya no esté en la web. Busca otra o mira los plazos abiertos.</p>
<div class="chips"><a class="btn" href="{U('plazos-abiertos')}">{ic('bell')}Plazos abiertos</a><a class="btn btn-out" href="{U()}">Ir a la portada</a></div></section></main>''' + foot())
    urls += ['sobre-los-datos', 'guias']
    if ADSENSE: open(os.path.join(OUT, 'ads.txt'), 'w').write(f'google.com, {ADSENSE.replace("ca-", "")}, DIRECT, f08c47fec0942fa0\n')
    with open(os.path.join(OUT, '_redirects'), 'w') as f:
        f.write(''.join(f'/{URLS_VIEJAS[c["id"]]} /{url_c(c)} 301\n' for c in CONV if c['id'] in URLS_VIEJAS))
    open(os.path.join(OUT, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\nSitemap: {DOMAIN}/sitemap.xml\n')
    open(os.path.join(OUT, 'sitemap.xml'), 'w').write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + ''.join(f'<url><loc>{DOMAIN}/{u}</loc><lastmod>{LASTMOD.get(u, HOY.isoformat())}</lastmod></url>' for u in dict.fromkeys(urls) if u not in NOINDEX) + '</urlset>')
    # llms.txt: resumen de la web para asistentes y buscadores con IA (https://llmstxt.org)
    open(os.path.join(OUT, 'llms.txt'), 'w').write(llms_txt(ab))
    # IndexNow (Bing, Yandex, Seznam…): fichero de clave público; scripts/indexnow.py avisa de las URL nuevas.
    open(os.path.join(OUT, f'{INDEXNOW_KEY}.txt'), 'w').write(INDEXNOW_KEY)
    n_sm = sum(1 for u in dict.fromkeys(urls) if u not in NOINDEX)
    print(f'OK: {len(CONV)} convocatorias ({len(ACCESO)} de acceso, {len(INTERNO)} para funcionarios), {len(ab)} abiertas, {len(CATS)} categorías, '
          f'{len(PROVS)} provincias, {len(MUNS)} ayuntamientos, {len(CAKP)} categoría x comunidad, {n_sm} URLs en el sitemap, {len(NOINDEX)} listados con noindex -> {OUT}')
