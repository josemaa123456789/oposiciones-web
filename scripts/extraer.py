#!/usr/bin/env python3
"""Convierte cada anuncio del BOE (data/boe_2b.json) en datos estructurados para la web.

Extrae del título y del texto: organismo, municipio y provincia, plazas, categoría, sistema de acceso,
plazo de solicitudes y fecha estimada de cierre, y el boletín donde están las bases.
Todo sale del texto oficial; si algo no se puede leer con seguridad, se deja vacío.
"""
import datetime as dt, re, unicodedata
from descargar import tipo as tipo_de

NUM = {'un': 1, 'una': 1, 'uno': 1, 'dos': 2, 'tres': 3, 'cuatro': 4, 'cinco': 5, 'seis': 6, 'siete': 7, 'ocho': 8, 'nueve': 9,
       'diez': 10, 'once': 11, 'doce': 12, 'trece': 13, 'catorce': 14, 'quince': 15, 'dieciséis': 16, 'dieciseis': 16,
       'diecisiete': 17, 'dieciocho': 18, 'diecinueve': 19, 'veinte': 20, 'veintiún': 21, 'veintiuno': 21, 'veintiuna': 21,
       'veintidós': 22, 'veinticinco': 25, 'treinta': 30, 'cuarenta': 40, 'cincuenta': 50}

# Festivos nacionales (fecha fija) para estimar días hábiles. Los autonómicos y locales no se cuentan: la fecha es orientativa.
FESTIVOS = {(1, 1), (1, 6), (5, 1), (8, 15), (10, 12), (11, 1), (12, 6), (12, 8), (12, 25)}

PROVINCIAS = ['Álava', 'Araba/Álava', 'Albacete', 'Alicante', 'Almería', 'Asturias', 'Ávila', 'Badajoz', 'Barcelona', 'Burgos', 'Cáceres',
              'Cádiz', 'Cantabria', 'Castellón', 'Ciudad Real', 'Córdoba', 'A Coruña', 'La Coruña', 'Cuenca', 'Girona', 'Gerona', 'Granada',
              'Guadalajara', 'Gipuzkoa', 'Guipúzcoa', 'Huelva', 'Huesca', 'Illes Balears', 'Islas Baleares', 'Baleares', 'Jaén', 'León', 'Lleida',
              'Lérida', 'Lugo', 'Madrid', 'Málaga', 'Murcia', 'Navarra', 'Ourense', 'Orense', 'Palencia', 'Las Palmas', 'Pontevedra',
              'La Rioja', 'Salamanca', 'Santa Cruz de Tenerife', 'Segovia', 'Sevilla', 'Soria', 'Tarragona', 'Teruel', 'Toledo',
              'Valencia', 'València', 'Valladolid', 'Bizkaia', 'Vizcaya', 'Zamora', 'Zaragoza', 'Ceuta', 'Melilla', 'Castelló', 'Alacant']
CANON = {'Araba/Álava': 'Álava', 'La Coruña': 'A Coruña', 'Gerona': 'Girona', 'Guipúzcoa': 'Gipuzkoa', 'Islas Baleares': 'Illes Balears',
         'Baleares': 'Illes Balears', 'Lérida': 'Lleida', 'Orense': 'Ourense', 'València': 'Valencia', 'Vizcaya': 'Bizkaia', 'Castelló': 'Castellón',
         'Alacant': 'Alicante'}

# Categoría por palabras de la denominación de la plaza (orden importa: lo más específico primero)
CATEGORIAS = [
    ('policia-local', 'Policía Local', r'polic[ií]a (local|municipal)|agente (primero )?de (la )?polic|oficial de polic|subinspector|inspector de polic|intendente'),
    ('bombero', 'Bomberos y emergencias', r'bomber|extinci[oó]n de incendios|salvamento|protecci[oó]n civil|emergencias'),
    ('jefaturas', 'Jefaturas y puestos directivos', r'^jef[ea]|jefatura|director|subdirector|coordinador general|gerente'),
    ('juridico', 'Asesoría jurídica', r'letrad[oa](?! de la administraci[oó]n de justicia)|asesor jur[ií]dic|jur[ií]dic|en derecho|administraci[oó]n especial letrad'),
    ('auxiliar-administrativo', 'Auxiliar administrativo', r'auxiliar administrativ|auxiliar de administraci[oó]n general'),
    ('administrativo', 'Administrativo y gestión', r'(?<!procesal y )\badministrativ[oa]s?\b(?! de)|subescala administrativa|escala de gesti[oó]n|cuerpo de gesti[oó]n(?! procesal)|gesti[oó]n universitaria|t[eé]cnic[oa] de gesti[oó]n|cuerpo (?:general )?administrativo'),
    ('tecnico-administracion-general', 'Técnico de Administración General', r't[eé]cnic[oa]s? (de )?administraci[oó]n general|\btag\b|cuerpo superior de administradores|t[eé]cnicos? superiores? de administraci'),
    ('secretaria-intervencion', 'Secretaría, Intervención y Tesorería', r'secretar[ií]a[- ]intervenci|intervenci[oó]n|tesorer[ií]a|secretar[ií]o general'),
    ('trabajo-social', 'Trabajo social y servicios sociales', r'trabajador[a]? social|educador[a]? (social|de familia)|servicios sociales|integraci[oó]n social'),
    ('educacion', 'Educación y docencia', r'maestr[oa]|profesor[a]? de|educador[a]? infantil|t[eé]cnic[oa] (auxiliar )?de educaci[oó]n|escuela infantil|educaci[oó]n infantil'),
    ('universidad', 'Profesorado universitario', r'catedr[aá]tic|profesor[a]? titular de universidad|cuerpos docentes universitarios|profesor contratado doctor|ayudante doctor'),
    ('sanidad', 'Sanidad', r'enfermer|m[eé]dic|fisioterap|auxiliar de enfermer|t[eé]cnic[oa] en cuidados|farmac|psic[oó]log|sanitari|servicios de salud|salud p[uú]blica|veterinari|estatutari|facultativ[oa] especialista'),
    ('informatica', 'Informática', r'inform[aá]tic|sistemas de informaci|tecnolog[ií]as de la informaci|programador|analista'),
    ('arquitectura-ingenieria', 'Arquitectura, ingeniería y urbanismo', r'arquitect|ingenier|aparejador|delineante|urbanis|territorio|medio ambiente|sostenibilidad|topograf'),
    ('oficios', 'Oficios y mantenimiento', r'oficial|operari|pe[oó]n|electricista|fontaner|jardiner|alba[ñn]il|mantenimiento|mec[aá]nic|carpinter|pintor|conductor|chofer'),
    ('conserje', 'Conserjes y ordenanzas', r'conserje|ordenanza|subalterno|portero|vigilante'),
    ('limpieza', 'Limpieza', r'limpi'),
    ('cultura-deporte', 'Cultura, deporte y turismo', r'bibliotec|archiv|monitor|socorrist|deport|cultur|turism|museo|animador'),
    ('justicia', 'Justicia', r'justicia|procesal|tramitaci[oó]n|auxilio judicial|letrad[oa] de la administraci[oó]n de justicia|carrera judicial|fiscal'),
    ('hacienda', 'Hacienda', r'hacienda|agencia estatal de administraci[oó]n tributaria|inspector de hacienda|agente de la hacienda|aduanas'),
    ('seguridad-defensa', 'Seguridad y defensa', r'guardia civil|polic[ií]a nacional|nacional de polic[ií]a|fuerzas armadas|militar|prisiones|instituciones penitenciarias'),
]
SISTEMAS = [('libre designación', r'libre designaci'), ('concurso-oposición', r'concurso[- ]oposici'), ('oposición', r'\boposici[oó]n\b'),
            ('concurso', r'\bconcurso\b'), ('bolsa de trabajo', r'bolsa')]


def genero(t):
    """«Técnico/a» -> «Técnico»; «Jefe/a» -> «Jefe»; «Trabajador/a» -> «Trabajador»."""
    return re.sub(r'(\w)/(?:a|o|as|os|es|ra|ras|ora|oras)\b', r'\1', re.sub(r'\((?:a|as|os)\)', '', t or ''))


def slug(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def n_(w):
    w = re.sub(r'(?<=\d)\.(?=\d{3}\b)', '', w.lower())  # «2.704» -> 2704
    return int(w) if w.isdigit() else NUM.get(w)


def habil(d):
    return d.weekday() < 5 and (d.month, d.day) not in FESTIVOS


def cierre(fecha_boe, n, clase):
    """Último día del plazo contando desde el día siguiente a la publicación."""
    d = dt.date.fromisoformat(fecha_boe)
    if clase == 'naturales':
        f = d + dt.timedelta(days=n)
    else:
        f, k = d, 0
        while k < n:
            f += dt.timedelta(days=1)
            if habil(f): k += 1
    while not habil(f) and clase == 'naturales' and f.weekday() >= 5:  # si acaba en fin de semana pasa al lunes
        f += dt.timedelta(days=1)
    return f.isoformat()


def organismo(titulo):
    m = re.search(r',\s+(?:de la |del |de los |de )((?:Ayuntamiento|Diputaci[oó]n|Cabildo|Consell|Consejo Insular|Mancomunidad|Comarca|Consorcio|'
                  r'Entidad|Agrupaci[oó]n|Junta Vecinal|Instituto Municipal|Patronato|Organismo Aut[oó]nomo|Universidad|Gerencia)[^,]*?)'
                  r'(?:,| referente| por la que| sobre)', titulo)
    org = m.group(1).strip() if m else None
    mun = prov = None
    if org:
        p = re.search(r'\(([^()]+)\)\s*$', org)
        if p:
            cand = p.group(1).strip().split('/')[0].strip()
            prov = CANON.get(cand, cand) if cand in PROVINCIAS or cand in CANON else None
        mm = re.match(r'Ayuntamiento (?:de |d\'|del |de la |de los |de las )?(.+?)(?:\s*\(|$)', org)
        if mm: mun = mm.group(1).strip()
        if not prov:
            dd = re.match(r'(?:Diputaci[oó]n (?:Provincial|Foral) de |Cabildo Insular de |Consell Insular de )(.+?)(?:\s*\(|$)', org)
            if dd: prov = CANON.get(dd.group(1).strip(), dd.group(1).strip()) if dd.group(1).strip() in PROVINCIAS or dd.group(1).strip() in CANON else None
    if mun and not prov:
        m0 = mun.split('/')[0].strip()
        if m0 in PROVINCIAS or m0 in CANON: prov = CANON.get(m0, m0)  # capitales: «Ayuntamiento de Palencia»
    return org, mun, prov


# Cifra con separador de miles opcional. Sin él, «2.704 plazas» se leía como 704.
CIFRA = r'(?<!\d)(?<!\d[.,])\d{1,3}(?:\.\d{3})+|(?<!\d)(?<!\d[.,])\d{1,4}'
# Fórmulas fijas de las convocatorias del Estado.
_TURNOS = r'(?:de|por) (acceso libre|promoci[oó]n interna)'
ESTADO_RX = re.compile(rf'para cubrir\s+({CIFRA}|un[ao]?)\s+plazas?\s+{_TURNOS}(?:,?\s+y\s+({CIFRA}|un[ao]?)\s+(?:plazas?\s+)?{_TURNOS})?,?\s+en\s+(?:el|la)\s+'
                       r'(?:categor[ií]a\s+de\s+)?([A-ZÁÉÍÓÚ][^.;:]{3,170}?)(?=,?\s+c[oó]digo|[.;:])', re.I)
AGE_RX = re.compile(rf'(Cuerpo [^,.;:]{{3,120}}?) por el sistema de (ingreso libre|promoci[oó]n interna), c[oó]digo \w+, ser[aá] de ({CIFRA})(?: plazas)?\b', re.I)
JUSTICIA_RX = re.compile(rf'– (Cuerpo de [^:;.–]{{3,80}}): ({CIFRA}) plazas')
JUSTICIA_PI_RX = re.compile(rf'por promoci[oó]n interna[^.]{{0,80}}, un total de ({CIFRA}) plazas en el (Cuerpo [^,.;:(]{{3,120}})')
FSE_RX = re.compile(rf'\d\. (?:[AÁ]mbito de la )?(Medicina|Farmacia|Enfermer[ií]a|Psicolog[ií]a|Qu[ií]mica|Biolog[ií]a|F[ií]sica): ({CIFRA}) plazas')


def plazas_estado(texto):
    """Plazas de las convocatorias del Estado, por turno («turno»: 'libre' o 'interna'). Lista vacía si el texto no usa sus fórmulas."""
    tur = lambda x: 'interna' if x.lower().startswith('promo') else 'libre'
    m = ESTADO_RX.search(texto)
    if m and n_(m.group(1)):
        den = m.group(5).strip(' ,')
        pares = [(m.group(1), m.group(2))] + ([(m.group(3), m.group(4))] if m.group(3) else [])
        return [{'n': n_(n), 'den': den, 'turno': tur(t)} for n, t in pares if n_(n)]
    vistos = {}
    for m in AGE_RX.finditer(texto): vistos.setdefault((m.group(1), tur(m.group(2))), n_(m.group(3)))
    if vistos: return [{'n': n, 'den': d, 'turno': t} for (d, t), n in vistos.items()]
    m = JUSTICIA_PI_RX.search(texto)
    if m: return [{'n': n_(m.group(1)), 'den': m.group(2).strip(), 'turno': 'interna'}]
    m = re.search(r'para cubrir por turno libre y sistema selectivo de oposici[oó]n: (.+?) Del total', texto)
    if m: return [{'n': n_(x.group(2)), 'den': x.group(1).strip(), 'turno': 'libre'} for x in JUSTICIA_RX.finditer(m.group(1))]
    if 'formación sanitaria especializada' in texto:
        fse = {}
        for m in FSE_RX.finditer(texto): fse.setdefault(m.group(1), n_(m.group(2)))
        if len(fse) >= 2: return [{'n': n, 'den': f'formación sanitaria especializada en {d}'} for d, n in fse.items()]
    return []


def plazas(texto):
    out = []
    texto = genero(texto)
    est = plazas_estado(texto)
    if est: return est
    m = re.search(rf'(?:cubrir|proveer)\s+({CIFRA}|un[ao]?|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez)\s+plazas?\s+(?:del?|en el|en la|de la)\s+((?:Cuerpo|Escala|categor[ií]a)[^,.;:]{{3,120}})', texto, flags=re.I)
    if m and n_(m.group(1)):
        return [{'n': n_(m.group(1)), 'den': m.group(2).strip()}]
    for m in re.finditer(rf'({CIFRA}|\b(?:un[ao]?|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|trece|catorce|quince|veinte|treinta))\s+'
                         r'(plazas?|puestos?)\s+de\s+([^,.;:]{3,140}?)(?:,|\.|;| perteneciente| mediante| por el sistema| en r[eé]gimen| de la escala| encuadrad)',
                         texto, flags=re.I):
        k = n_(m.group(1))
        den = m.group(3).strip(' –-')
        if k and not re.match(r'(trabajo|acceso|promoci[oó]n|turno|nuevo ingreso|ingreso|titularidad)\b', den, flags=re.I): out.append({'n': k, 'den': den})
    return out[:30]


def categoria(texto):
    t = genero(texto).lower()
    if re.search(r'procesal y administrativ|auxilio judicial', t): return 'justicia'  # antes que «Turismo, Justicia…» o «Justicia y Deportes» del departamento
    for k, nombre, rx in CATEGORIAS:
        if re.search(rx, t): return k
    return 'otras'


# Grupo de clasificación (art. 76 y disp. adic. 6.ª del TREBEP).
# 1) Literal en el texto («Subgrupo C1», «Grupo A2», «Agrupaciones Profesionales»).
# 2) Solo si no aparece: deducido de la subescala, donde la equivalencia la fija la ley
#    (art. 169 del TRRL y disp. trans. 3.ª del TREBEP) y de los cuerpos docentes universitarios (A1).
GRUPO_RX = re.compile(r'\b(?:sub)?grupo\s*(?:de\s+clasificaci[oó]n\s*(?:profesional\s*)?)?:?\s*(A1|A2|B|C1|C2|E)\b|agrupaci[oó]n(?:es)?\s+profesional', re.I)
SUBESCALAS = [
    (r'administraci[oó]n general,?\s+subescala\s+t[eé]cnica\b(?![,\s]+(?:y\s+)?clase)', 'A1'),
    (r'subescala\s+(?:de\s+)?gesti[oó]n\b', 'A2'),
    (r'subescala\s+administrativa\b', 'C1'),
    (r'subescala\s+auxiliar\b(?![^.]{0,30}clase)', 'C2'),
    (r'subescala\s+subalterna\b', 'AP'),
    (r't[eé]cnica,?\s+(?:y\s+)?clase\s+superior|clase\s+t[eé]cnicos?\s+superiores?', 'A1'),
    (r't[eé]cnica,?\s+(?:y\s+)?clase\s+media|clase\s+t[eé]cnicos?\s+medios?', 'A2'),
    (r'cuerpos?\s+docentes\s+universitarios|catedr[aá]tic[oa]s?\s+de\s+universidad|profesor[ae]s?\s+titulares?\s+de\s+universidad', 'A1'),
]
ORDEN_G = ['A1', 'A2', 'B', 'C1', 'C2', 'E', 'AP']


def grupos(texto):
    if not texto: return [], None
    g = {m.group(1).upper() if m.group(1) else 'AP' for m in GRUPO_RX.finditer(texto)}
    if g: return sorted(g, key=ORDEN_G.index), 'texto'
    t = texto.lower()
    g = {gr for rx, gr in SUBESCALAS if re.search(rx, t)}
    return (sorted(g, key=ORDEN_G.index), 'subescala') if g else ([], None)


INTERNO_RX = re.compile(r'libre designaci|concurso (general |espec[ií]fico )?de (m[eé]ritos|traslados)|provisi[oó]n de puestos')


# Plazas reservadas a personas con discapacidad. Solo fórmulas inequívocas del anuncio; las menciones sueltas (tasas, adaptaciones) no cuentan.
_DISC = r'(?:discapacidad|diversidad funcional)'
RES_TURNO_RX = re.compile(r'(?:en |\()?(?:el )?turno (?:de )?reserv(?:a|ado) (?:a|para|de) (?:las )?personas con ' + _DISC, re.I)
RES_TOTAL_RX = re.compile(r'\bse reservar?[áa]?n? (\w+)(?: plazas?)? (?:para ser cubiertas? por|para el acceso a) (?:las )?personas con (?:un grado de )?' + _DISC, re.I)
RES_TABLA_RX = re.compile(r'Turno libre N[uú]mero de plazas convocadas:? Acceso general Discapacidad Total (\d[\d.]*) (\d+) (\d[\d.]*)')
RES_TITULO_RX = re.compile(r'(?:reserva|turno)(?: de plazas)? (?:para|de|por) (?:las )?(?:personas con )?' + _DISC, re.I)


def reserva(titulo, texto):
    """Reserva para personas con discapacidad fuera de la promoción interna: {'n': plazas o None, 'den': [denominaciones]}, o None si el anuncio no lo dice claro."""
    if not re.search(_DISC, titulo + ' ' + (texto or ''), re.I): return None
    t = re.sub(r'\s+', ' ', texto or '')
    m = RES_TABLA_RX.search(t)
    if m:
        a, r, tot = (int(x.replace('.', '')) for x in m.groups())
        if a + r == tot: return {'n': r, 'den': []} if r else None  # el cuadro manda; si no suma, la tabla se ha leído mal
    for m in RES_TOTAL_RX.finditer(t):
        antes = t[max(0, m.start() - 110):m.start()].lower()
        antes = antes[max(0, antes.rfind('total')):]
        if 'interna' in antes or not n_(m.group(1)): continue
        return {'n': n_(m.group(1)), 'den': []}
    n, den, hay = 0, [], False
    if len(t) < 6000:  # en los anuncios largos la fórmula aparece en normas de procedimiento, no en la lista de plazas
        for f in re.split(r'(?<=[a-záéíóú)])[.;] (?=[A-ZÁÉÍÓÚ–-])', t):
            if 'interna' in f.lower() or not RES_TURNO_RX.search(f): continue
            hay = True
            q = plazas(f + '.')
            if len(q) != 1 or len(re.findall(r'\bplazas?\b', f, re.I)) != 1:
                n = None
                break
            n += q[0]['n']
            den.append({'n': q[0]['n'], 'den': re.sub(r' de la plantilla de personal.*', '', q[0]['den'])})
    if hay: return {'n': n or None, 'den': den if n else []}
    if RES_TITULO_RX.search(titulo) and 'libre' in titulo.lower(): return {'n': None, 'den': []}
    return None


def extraer(x):
    t = x.get('texto') or ''
    tit = x['titulo']
    org, mun, prov = organismo(tit)
    pz = plazas(t) if t else []
    base = ' '.join(p['den'] for p in pz) + ' ' + tit + ' ' + (x.get('ep') or '')
    sistema = next((s for s, rx in SISTEMAS if re.search(rx, (t[:1500] + ' ' + tit).lower())), None)
    pl = re.search(r'plazo de presentaci[oó]n de (?:solicitudes|instancias)[^.]{0,80}?(\d{1,2}|\w+) d[ií]as (h[aá]biles|naturales)', t, flags=re.I)
    plazo = None
    if pl and n_(pl.group(1)):
        n, clase = n_(pl.group(1)), 'naturales' if 'natur' in pl.group(2).lower() else 'hábiles'
        plazo = {'n': n, 'clase': clase, 'cierre': cierre(x['fecha'], n, 'naturales' if clase == 'naturales' else 'habiles')}
    bo = re.search(r'«([^»]{5,120})»\s*n[uú]mero\s*(\d+),?\s*de\s*(\d{1,2} de \w+ de \d{4})', t)
    tl = (tit + ' ' + t[:2500]).lower()
    libre, promo = bool(re.search(r'turno (de )?(acceso )?libre|acceso libre|sistema general de acceso libre|turno libre', tl)), 'promoci' in tl and 'interna' in tl
    turno = 'libre y promoción interna' if libre and promo else 'promoción interna' if promo else 'libre' if libre else None
    tp = {p['turno'] for p in pz if p.get('turno')}  # si las plazas vienen por turno, son más fiables que buscar palabras en el texto
    if tp: turno = 'libre y promoción interna' if len(tp) == 2 else 'promoción interna' if tp == {'interna'} else 'libre'
    gr, gr_origen = grupos(t)
    # El texto de una oposición también puede citar el Reglamento «de provisión de puestos»: si el título convoca un proceso selectivo, manda el título.
    selectivo = re.search(r'convoca[^.]{0,30}(?:procesos?|pruebas?) (?:selectiv|de selecci)', tit.lower())
    interno = bool(INTERNO_RX.search(tit.lower() if selectivo else (tit + ' ' + t[:600]).lower()))
    return {'id': x['id'], 'fecha': x['fecha'], 'tipo': x['tipo'] if x.get('sec') == '2A' else tipo_de(tit), 'sec': x.get('sec', '2B'), 'titulo': tit, 'dep': x['dep'], 'ep': x.get('ep'),
            'org': org, 'mun': mun, 'prov': prov, 'plazas': pz, 'total': sum(p['n'] for p in pz) or None,
            'cat': categoria(base), 'sistema': sistema, 'turno': turno, 'plazo': plazo, 'interno': interno,
            'grupos': gr, 'grupo_origen': gr_origen, 'reserva': reserva(tit, t),
            'bases': {'boletin': bo.group(1), 'num': bo.group(2), 'fecha': bo.group(3)} if bo else None,
            'html': x.get('html'), 'pdf': x.get('pdf'), 'resumen': t[:600] if t else None}


if __name__ == '__main__':
    ejemplo = {'id': 'X', 'fecha': '2026-10-27', 'tipo': 'convocatoria', 'dep': 'ADMINISTRACIÓN LOCAL',
               'titulo': 'Resolución de 19 de octubre de 2026, del Ayuntamiento de Pozuelo de Alarcón (Madrid), referente a la convocatoria para proveer dos plazas de Policía Local.',
               'texto': 'En el «Boletín Oficial de la Comunidad de Madrid» número 246, de 15 de octubre de 2026, se han publicado las bases que han de regir la convocatoria para proveer, mediante oposición libre: Dos plazas de Policía Local, pertenecientes a la escala de Administración Especial. El plazo de presentación de solicitudes será de veinte días naturales a contar desde el siguiente al de la publicación.'}
    import json; print(json.dumps(extraer(ejemplo), ensure_ascii=False, indent=1))
