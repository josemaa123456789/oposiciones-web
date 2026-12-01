#!/usr/bin/env python3
"""Genera la web «Oposiciones al Día» a partir de data/boe_2b.json(.gz) (anuncios del BOE, sección II.B).

Uso:
  python3 src/build.py              # web completa en dist/
  python3 src/build.py --preview    # enlaces con .html para verla sin servidor
  python3 src/build.py --max 60     # solo las N convocatorias más recientes (vista previa ligera)
Monetización: solo AdSense. Pon tu ID en ADSENSE_CLIENT (ca-pub-...) para que aparezcan los anuncios y ads.txt.
"""
import datetime as dt, gzip, html, json, os, re, shutil, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from extraer import extraer, slug, genero, CATEGORIAS  # noqa: E402
from guias import GUIAS, FICHAS  # noqa: E402

SITE = 'Oposiciones al Día'  # nombre provisional
DOMAIN = os.environ.get('SITE_URL', 'https://oposicionesaldia.es').rstrip('/')
ADSENSE = os.environ.get('ADSENSE_CLIENT', '')  # p. ej. ca-pub-1234567890123456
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
INTERNO = [c for c in CONV if c['interno']]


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
        lab = f"{p['n']} {'plaza' if p['n'] == 1 else 'plazas'} de {den}"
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
        lab = ('Oposiciones al ' + cu.group(1)) if cu else corto(rem[0].upper() + rem[1:].rstrip('.'))
    return lab, org


def url_c(c):
    lab, org = nombre(c)
    return f"convocatoria/{c['id'].lower()}-{slug(lab + ' ' + (c['mun'] or org or ''))[:70].strip('-')}"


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


# ---------------- plantilla
def ad(slot):
    if not ADSENSE: return ''
    return (f'<div class="w"><div class="ad" aria-label="Publicidad"><span>Publicidad</span><ins class="adsbygoogle" style="display:block" data-ad-client="{ADSENSE}" '
            f'data-ad-slot="{slot}" data-ad-format="auto" data-full-width-responsive="true"></ins><script>(adsbygoogle=window.adsbygoogle||[]).push({{}});</script></div></div>')


LOGO = lambda: f'<a class="logo" href="{U()}"><span class="mark">{ic("check")}</span><span>Oposiciones <b>al Día</b></span></a>'


def seccion(path):
    s = (path or '').split('/')[0]
    return {'plazos-abiertos': 'plazos', 'oposiciones': 'cat', 'provincia': 'prov', 'provincias': 'prov', 'ayuntamiento': 'prov',
            'guia': 'guias', 'guias': 'guias', 'funcionarios': 'func'}.get(s)


def head(title, desc, path, extra='', noindex=False):
    canon = DOMAIN + '/' + path if path else DOMAIN + '/'
    ads = f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE}" crossorigin="anonymous"></script>' if ADSENSE else ''
    base = '' if PREVIEW else '/'
    sec = seccion(path)
    nav = ''.join(f'<a href="{U(h)}"{" aria-current=\"page\"" if sec == k else ""}>{t}</a>' for k, h, t in
                  [('plazos', 'plazos-abiertos', 'Plazos abiertos'), ('cat', 'oposiciones', 'Categorías'), ('prov', 'provincias', 'Provincias'),
                   ('func', 'funcionarios', 'Funcionarios'), ('guias', 'guias', 'Guías')])
    return f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{canon}">{'<meta name="robots" content="noindex">' if noindex else ''}
<meta name="theme-color" content="#0c1a3d"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{canon}"><meta property="og:site_name" content="{SITE}"><meta property="og:locale" content="es_ES">
<link rel="icon" href="{base}favicon.svg" type="image/svg+xml"><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,700;12..96,800&family=Public+Sans:wght@400;600;700&display=swap" rel="stylesheet"><link rel="stylesheet" href="{base}estilo.css">{ads}{extra}</head><body>
<a class="skip" href="#main">Saltar al contenido</a>
<header class="top"><div class="w topin">{LOGO()}
<nav class="menu" aria-label="Principal">{nav}<a class="btn btn-acc btn-sm" href="{U('plazos-abiertos')}">{ic('bell')}Cierran pronto</a></nav></div></header>'''


def foot():
    base = '' if PREVIEW else '/'
    li = lambda items: '<ul>' + ''.join(f'<li><a href="{U(h)}">{t}</a></li>' for h, t in items) + '</ul>'
    return (f'<footer><div class="w foot"><div>{LOGO()}<p>Cada mañana leemos el Boletín Oficial del Estado y ordenamos todas las convocatorias. '
            f'Comprueba siempre las bases oficiales antes de presentar tu solicitud.</p></div>'
            f'<div><h3>Buscar oposiciones</h3>{li([("plazos-abiertos", "Plazos abiertos"), ("oposiciones", "Por categoría"), ("provincias", "Por provincia"), ("funcionarios", "Para funcionarios"), ("novedades", "Novedades de procesos")])}</div>'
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


def fila(c, con_tag=True):
    lab, org = nombre(c); t, _ = tono(c['cat'])
    meta = [f'<span>{ic("cal")}{corta(c["fecha"])}</span>']
    if c['total']: meta.append(f'<span>{ic("users")}{num(c["total"])} {"plaza" if c["total"] == 1 else "plazas"}</span>')
    if c['turno'] == 'promoción interna': meta.append('<span>Promoción interna</span>')
    return (f'<li class="cv t-{t}" data-cat="{c["cat"]}"><a class="cv-main" href="{U(url_c(c))}">{tag(c["cat"]) if con_tag else ""}<b class="cv-t">{E(lab)}</b>'
            f'<span class="cv-org">{ic("pin")}{E(org)}</span></a>'
            f'<div class="cv-side">{estado(c)}{barra(c)}<span class="cv-meta">{"".join(meta)}</span></div></li>')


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
def pagina_conv(c):
    lab, org = nombre(c); t, icono = tono(c['cat'])
    sub = f' en {c["mun"]}' if c['mun'] else ''
    title = f'{lab}{sub}' + (f' ({c["prov"]})' if c['prov'] and c['mun'] else '') + f' | Oposiciones {dt.date.fromisoformat(c["fecha"]).year}'
    desc = f'{lab}. {org}. ' + (f'Plazo de {c["plazo"]["n"]} días {c["plazo"]["clase"]} desde el {fecha(c["fecha"])}.' if c['plazo'] else f'Publicado en el BOE el {fecha(c["fecha"])}.')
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
    if c['sistema']: facts.append(('scale', 'Sistema de acceso', c['sistema'].capitalize(), False))
    if c['turno']: facts.append(('door', 'Turno', 'Promoción interna: solo para quien ya trabaja en la administración' if c['turno'] == 'promoción interna' else c['turno'].capitalize(), False))
    if c['plazo']:
        facts.append(('clock', 'Plazo de solicitudes', f'{c["plazo"]["n"]} días {c["plazo"]["clase"]}', False))
        facts.append(('bell', 'Fecha estimada de cierre', fecha(c['plazo']['cierre']), False))
    if c['bases']: facts.append(('file', 'Bases completas', f'{E(c["bases"]["boletin"])}, n.º {E(c["bases"]["num"])}, de {E(c["bases"]["fecha"])}', True))
    facts.append((icono, 'Categoría', f'<a href="{U(url_k(c["cat"]))}">{E(CAT[c["cat"]])}</a>', False))
    if c['prov']: facts.append(('pin', 'Provincia', f'<a href="{U(url_p(c["prov"]))}">{E(c["prov"])}</a>', False))
    facts_html = ''.join(f'<div{" class=\"wide\"" if w else ""}><span class="ico">{ic(i)}</span><span><dt>{k}</dt><dd>{v}</dd></span></div>' for i, k, v, w in facts)
    tabla_p = ''
    if len(c['plazas']) > 1:
        tabla_p = (f'<section class="block"><h2>{ic("list")}Plazas convocadas</h2><div class="scroll"><table><thead><tr><th>Plazas</th><th>Denominación</th></tr></thead><tbody>'
                   + ''.join(f'<tr><td><b>{p["n"]}</b></td><td>{E(p["den"])}</td></tr>' for p in c['plazas']) + '</tbody></table></div></section>')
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
    if c['turno'] == 'promoción interna': tags += '<span class="tag t-pizarra">Promoción interna</span>'
    elif c['turno'] and 'libre' in c['turno']: tags += f'<span class="tag t-verde">{ic("check")}Turno libre</span>'
    bases = f" en el {E(c['bases']['boletin'])}" if c['bases'] else ''
    cierre_txt = f", que termina aproximadamente el {fecha(c['plazo']['cierre'])}" if c['plazo'] else ''
    pasos = [('Lee las bases', f'Están{bases or " en el boletín oficial"}. Comprueba que cumples los requisitos de titulación, edad y nacionalidad.'),
             ('Presenta la solicitud', f'Dentro del plazo{cierre_txt}. Normalmente se hace en la sede electrónica o en el registro del organismo.'),
             ('Paga la tasa', 'Si las bases exigen tasa de examen, págala y guarda el justificante.'),
             ('Sigue el proceso', 'Las listas de admitidos y las fechas de examen se publican en el boletín o en la web del organismo.')]
    guias_lat = ''.join(f'<a class="btn btn-ghost btn-sm" style="justify-content:flex-start" href="{U(url_g(s))}">{ic("arrow")}{E(tt)}</a>'
                        for s, tt in [('calcular-plazos', 'Cómo se calcula el plazo'), ('requisitos-generales', 'Requisitos generales'), ('grupos-y-titulacion', 'Qué título necesitas')])
    mas = f'<a class="chip t-{t}" href="{U(url_k(c["cat"]))}">{ic(icono)}Más de {E(CAT[c["cat"]])} <small>{sum(1 for x in CATS[c["cat"]] if abierta(x))}</small></a>'
    if c['prov'] and c['prov'] in PROVS: mas += f'<a class="chip" href="{U(url_p(c["prov"]))}">{ic("pin")}Más en {E(c["prov"])} <small>{sum(1 for x in PROVS[c["prov"]] if abierta(x))}</small></a>'
    return (head(title, desc, url_c(c), f'<script type="application/ld+json">{ld}</script>' if ld else '')
            + f'''<main id="main" class="t-{t}"><section class="ph"><div class="w">{crumbs(items)}
<div class="conv-h"><div><div class="tags">{tags}</div><h1>{E(lab)}</h1><p class="org">{ic('pin')}{E(org)}</p></div>{count}</div></div></section>
<div class="w body2"><div><dl class="facts">{facts_html}</dl>{tabla_p}
{f'<section class="block"><h2>{ic("file")}Texto del anuncio</h2><div class="oficialtxt"><p>{E(texto)}</p></div><p class="note">Texto tal y como se publicó en el Boletín Oficial del Estado. Referencia: {E(c["id"])}.</p></section>' if texto else ''}
<section class="block"><h2>{ic('route')}Cómo presentarte</h2><ol class="steps">{"".join(f"<li><b>{a}</b><span>{b}</span></li>" for a, b in pasos)}</ol></section></div>
<aside><div class="side-card"><h3>{ic('file')}Documentos oficiales</h3><p>Antes de presentar la solicitud, lee las bases completas: allí están los requisitos, el temario y cómo se presenta la instancia.</p>
{f'<a class="btn btn-out btn-sm" href="{E(c["html"])}" rel="nofollow">{ic("ext")}Abrir en el BOE</a>' if c['html'] else ''}</div>
<div class="side-card"><h3>{ic('book')}Guías útiles</h3><div style="display:grid;gap:2px">{guias_lat}</div></div>
<div class="side-card"><h3>{ic('search')}Seguir buscando</h3><div class="chips">{mas}</div></div></aside></div>
{ad('1000000001')}
{f'<section class="w sec">{sec_h("Otras convocatorias abiertas parecidas", f"Más plazas de {E(CAT[c['cat']].lower())} con el plazo abierto.", (U(url_k(c["cat"])), "Ver todas"))}{lista(rel)}</section>' if rel else ''}</main>''' + foot())


def pagina_listado(path, h1, lede, cs, crumbs_items, desc, ficha='', extra='', k=None, icono=None, con_filtros=False, tono_ph='azul', ord_abiertas=None):
    ab = ord_abiertas if ord_abiertas is not None else [c for c in cs if abierta(c)]
    resto = [c for c in cs if not abierta(c)][:60]
    if k: tono_ph, icono = tono(k)
    k2 = ('Cierran en 7 días', sum(1 for c in ab if dias(c) <= 7)) if ord_abiertas is not None else ('Último año', len(cs))
    kpis = (f'<dl class="kpis"><div><dt>Plazo abierto</dt><dd>{num(len(ab))}</dd></div><div><dt>{k2[0]}</dt><dd>{num(k2[1])}</dd></div>'
            f'<div><dt>Plazas anunciadas</dt><dd>{num(sum(c["total"] or 0 for c in cs))}</dd></div></dl>')
    call = (f'<section class="w sec t-{tono_ph}"><div class="callout"><span class="ico">{ic("info")}</span><div><h2>Qué tienes que saber</h2><p>{ficha}</p></div></div></section>') if ficha else ''
    return (head(f'{h1} | {SITE}', desc, path) + '<main id="main">' + ph(crumbs_items, E(h1), lede, tono_ph, icono, kpis) + call
            + f'''<section class="w sec">{sec_h(f'Con plazo abierto <span class="badge t-verde">{num(len(ab))}</span>', 'Las primeras son las que cierran antes.' if ord_abiertas is not None else '')}
{filtros(ab) if con_filtros else ''}{lista(ab, 'Ahora mismo no hay convocatorias con el plazo abierto. Abajo tienes las más recientes.', con_tag=not k)}</section>{ad('1000000002')}
{f'<section class="w sec">{sec_h("Convocatorias recientes", "Con el plazo cerrado o con el plazo en las bases.")}{lista(resto, con_tag=not k)}</section>' if resto else ''}{extra}</main>''' + foot())


if __name__ == '__main__':
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
    for f in ('estilo.css', 'app.js', 'favicon.svg'): shutil.copy(os.path.join(HERE, f), OUT)
    urls = ['']
    for c in CONV:
        write(url_c(c), pagina_conv(c)); urls.append(url_c(c))
    abiertas_de = lambda cs: sum(1 for c in cs if abierta(c))
    # categorías
    cats = sorted(CATS, key=lambda k: (k == 'otras', -len(CATS[k])))
    for k in cats:
        write(url_k(k), pagina_listado(url_k(k), f'Oposiciones de {CAT[k]}' if k != 'otras' else 'Otras oposiciones', f'Convocatorias de {E(CAT[k].lower())} publicadas en el BOE, con su plazo y sus bases.',
                                       CATS[k], [('Inicio', U()), ('Categorías', U('oposiciones')), (CAT[k], None)], f'Oposiciones de {CAT[k].lower()}: convocatorias con plazo abierto y recientes.', FICHAS.get(k, ''), k=k))
        urls.append(url_k(k))
    write('oposiciones', head(f'Oposiciones por categoría | {SITE}', 'Todas las oposiciones ordenadas por tipo de plaza.', 'oposiciones') + '<main id="main">'
          + ph([('Inicio', U()), ('Categorías', None)], 'Oposiciones por categoría', 'Elige el tipo de plaza que buscas. Cada categoría tiene su color para que la reconozcas en los listados.', 'violeta', 'grid')
          + '<section class="w sec">' + tiles([(CAT[k], U(url_k(k)), f'<span class="n">{num(abiertas_de(CATS[k]))}</span> abiertas · {num(len(CATS[k]))} en el último año', *tono(k)) for k in cats])
          + '</section></main>' + foot())
    urls.append('oposiciones')
    # provincias y ayuntamientos
    for p, cs in PROVS.items():
        muns = sorted({m for (m, pp) in MUNS if pp == p})
        extra = (f'<section class="w sec">{sec_h("Ayuntamientos con convocatorias", f"{len(muns)} municipios de {E(p)} con anuncios en el BOE.")}<ul class="cols">' + ''.join(
            f'<li><a href="{U(url_m(m, p))}">{E(m)}<small>{len(MUNS[(m, p)])}</small></a></li>' for m in muns) + '</ul></section>') if muns else ''
        write(url_p(p), pagina_listado(url_p(p), f'Oposiciones en {p}', f'Convocatorias de ayuntamientos, diputación y otros organismos de la provincia de {E(p)}.', cs,
                                       [('Inicio', U()), ('Provincias', U('provincias')), (p, None)], f'Oposiciones en {p}: plazas de ayuntamientos y organismos con el plazo abierto.',
                                       extra=extra, icono='pin', con_filtros=True, tono_ph='azul'))
        urls.append(url_p(p))
    for (m, p), cs in MUNS.items():
        write(url_m(m, p), pagina_listado(url_m(m, p), f'Oposiciones en el Ayuntamiento de {m}', f'Convocatorias del Ayuntamiento de {E(m)} ({E(p)}) publicadas en el BOE.', cs,
                                          [('Inicio', U()), ('Provincias', U('provincias')), (p, U(url_p(p))), (m, None)], f'Oposiciones del Ayuntamiento de {m} ({p}): plazas, plazos y bases.',
                                          icono='landmark', con_filtros=True, tono_ph='turquesa'))
        urls.append(url_m(m, p))
    provs = sorted(PROVS)
    write('provincias', head(f'Oposiciones por provincia | {SITE}', 'Oposiciones de ayuntamientos y organismos locales en cada provincia.', 'provincias') + '<main id="main">'
          + ph([('Inicio', U()), ('Provincias', None)], 'Oposiciones por provincia', 'Plazas de ayuntamientos, diputaciones y otros organismos locales.', 'azul', 'pin')
          + '<section class="w sec">' + tiles([(p, U(url_p(p)), f'<span class="n">{num(abiertas_de(PROVS[p]))}</span> abiertas · {num(len(PROVS[p]))} en el último año', CICLO[i % len(CICLO)], 'pin') for i, p in enumerate(provs)])
          + '</section></main>' + foot())
    urls.append('provincias')
    # plazos
    ab = sorted([c for c in ACCESO if abierta(c)], key=lambda c: c['plazo']['cierre'])
    write('plazos-abiertos', pagina_listado('plazos-abiertos', 'Oposiciones con el plazo abierto', 'Todas las convocatorias en las que hoy puedes presentar la solicitud, ordenadas por fecha de cierre.', ab,
                                            [('Inicio', U()), ('Plazos abiertos', None)], 'Todas las oposiciones con el plazo de solicitudes abierto hoy.',
                                            icono='bell', con_filtros=True, tono_ph='verde', ord_abiertas=ab))
    urls.append('plazos-abiertos')
    write('funcionarios', pagina_listado('funcionarios', 'Para funcionarios: concursos y libre designación', 'Convocatorias para cambiar de puesto dentro de la administración. Solo pueden presentarse funcionarios de carrera.',
                                         INTERNO, [('Inicio', U()), ('Para funcionarios', None)], 'Concursos de méritos y libre designación publicados en el BOE.',
                                         icono='briefcase', con_filtros=True, tono_ph='violeta'))
    urls.append('funcionarios')
    TIPOS = {'admitidos': ('Admitidos', 'azul'), 'aprobados': ('Aprobados', 'verde'), 'tribunal': ('Tribunal', 'violeta'), 'correccion': ('Corrección', 'ambar'), 'anulacion': ('Anulación', 'rojo')}
    nov = ''.join(f'<li class="cv t-{TIPOS[n["tipo"]][1]}"><a class="cv-main" href="{E(n["html"] or "#")}" rel="nofollow"><span class="tag">{TIPOS[n["tipo"]][0]}</span><b class="cv-t">{E(n["titulo"][:220])}</b>'
                  f'<span class="cv-org">{ic("landmark")}{E(titulo_es(n["dep"] or ""))}</span></a><div class="cv-side"><span class="cv-meta"><span>{ic("cal")}{corta(n["fecha"])}</span><span>{ic("ext")}BOE</span></span></div></li>' for n in NOV[:200])
    write('novedades', head(f'Novedades de procesos selectivos | {SITE}', 'Listas de admitidos, aprobados y tribunales publicadas en el BOE.', 'novedades') + '<main id="main">'
          + ph([('Inicio', U()), ('Novedades', None)], 'Novedades de procesos selectivos', 'Listas de admitidos, aprobados, tribunales y correcciones publicadas en el BOE.', 'ambar', 'bell')
          + f'<section class="w sec"><ul class="cvs">{nov}</ul></section></main>' + foot())
    urls.append('novedades')
    # guías
    for g in GUIAS:
        otras = [x for x in GUIAS if x['slug'] != g['slug']][:3]
        write(url_g(g['slug']), head(f'{g["titulo"]} | {SITE}', g['resumen'], url_g(g['slug'])) + '<main id="main">'
              + ph([('Inicio', U()), ('Guías', U('guias')), (g['titulo'], None)], E(g['titulo']), E(g['resumen']), GTONO[g['slug']], 'book')
              + f'<article class="w prose">{g["cuerpo"]}</article>{ad("1000000003")}'
              + f'<section class="w sec"><div class="cta"><span class="ico">{ic("bell")}</span><div><h2>¿Buscas plaza?</h2><p>{num(len(ab))} convocatorias tienen hoy el plazo abierto.</p></div>'
              + f'<a class="btn btn-acc btn-lg" href="{U("plazos-abiertos")}">Ver plazos abiertos {ic("arrow", "go")}</a></div></section>'
              + f'<section class="w sec">{sec_h("Sigue leyendo")}{guias_html(otras)}</section></main>' + foot())
        urls.append(url_g(g['slug']))
    write('guias', head(f'Guías de oposiciones | {SITE}', 'Cómo funcionan las oposiciones, requisitos, grupos y plazos.', 'guias') + '<main id="main">'
          + ph([('Inicio', U()), ('Guías', None)], 'Guías para opositar', 'Lo básico que conviene saber antes de presentarse, explicado sin rodeos y con la ley en la mano.', 'naranja', 'book')
          + f'<section class="w sec">{guias_html(GUIAS)}</section></main>' + foot())
    urls.append('guias')
    # portada
    cierran = [c for c in ab if dias(c) <= 7]
    ultimas = ACCESO[:8]
    plazas_ab = sum(c['total'] or 0 for c in ab)
    lista_js = [[nombre(c)[0], nombre(c)[1], U(url_c(c)), c['prov'] or '', c['plazo']['cierre'] if c['plazo'] else '', tono(c['cat'])[0], CAT[c['cat']]] for c in ACCESO]
    json.dump(lista_js, open(os.path.join(OUT, 'convocatorias.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    ld = json.dumps({"@context": "https://schema.org", "@type": "WebSite", "name": SITE, "url": DOMAIN + '/'}, ensure_ascii=False)
    top_cats = sorted(cats, key=lambda k: -abiertas_de(CATS[k]))
    cats_home = sorted(cats, key=lambda k: (k == 'otras', -abiertas_de(CATS[k])))
    quick = ''.join(f'<a class="chip" href="{U(url_k(k))}">{ic(tono(k)[1])}{E(CAT[k])} <small>{abiertas_de(CATS[k])}</small></a>' for k in top_cats[:5] if k != 'otras')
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
<section class="w sec"><div class="cta"><span class="ico">{ic('briefcase')}</span><div><h2>¿Ya eres funcionario?</h2><p>Concursos de méritos y puestos de libre designación para cambiar de destino: {num(len(INTERNO))} convocatorias en el BOE.</p></div>
<a class="btn btn-acc btn-lg" href="{U('funcionarios')}">Ver concursos {ic('arrow', 'go')}</a></div></section>
<section class="w sec">{sec_h('Antes de presentarte', 'Guías cortas para no perderte en el proceso.', (U('guias'), 'Todas las guías'))}{guias_html(GUIAS[:4])}</section></main>''' + foot())
    # metodología, legales, 404
    write('sobre-los-datos', head(f'Sobre los datos | {SITE}', 'De dónde sale la información y cómo se calcula el plazo.', 'sobre-los-datos') + '<main id="main">'
          + ph([('Inicio', U()), ('Sobre los datos', None)], 'Sobre los datos', 'Toda la información sale del Boletín Oficial del Estado, a través de su servicio de datos abiertos.', 'turquesa', 'info')
          + f'''<article class="w prose">
<p>Cada día se descarga el sumario del BOE y se leen los anuncios de la sección II.B, «Oposiciones y concursos». De cada convocatoria se extraen el organismo, las plazas, el sistema de acceso, el plazo y el boletín donde están las bases. Ahora mismo la web reúne {num(len(CONV))} convocatorias desde el {fecha(raw["dias"][0])}.</p>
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
    open(os.path.join(OUT, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\nSitemap: {DOMAIN}/sitemap.xml\n')
    open(os.path.join(OUT, 'sitemap.xml'), 'w').write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + ''.join(f'<url><loc>{DOMAIN}/{u}</loc><lastmod>{HOY.isoformat()}</lastmod></url>' for u in dict.fromkeys(urls)) + '</urlset>')
    print(f'OK: {len(CONV)} convocatorias ({len(ACCESO)} de acceso, {len(INTERNO)} para funcionarios), {len(ab)} abiertas, {len(CATS)} categorías, '
          f'{len(PROVS)} provincias, {len(MUNS)} ayuntamientos, {len(urls)} URLs -> {OUT}')
