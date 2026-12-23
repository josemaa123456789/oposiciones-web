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
    ('administrativo', 'Administrativo y gestión', r'\badministrativ[oa]s?\b(?! de)|subescala administrativa|escala de gesti[oó]n|cuerpo de gesti[oó]n(?! procesal)|gesti[oó]n universitaria|t[eé]cnic[oa] de gesti[oó]n|cuerpo general administrativo'),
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
    ('seguridad-defensa', 'Seguridad y defensa', r'guardia civil|polic[ií]a nacional|fuerzas armadas|militar|prisiones|instituciones penitenciarias'),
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
    w = w.lower()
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


# Frases hechas de las bases que dicen «una plaza de…» o «un puesto de…» sin ser lo que se convoca: «no podrá participar quien
# ostente una plaza de igual categoría», «un puesto de origen», «un puesto de ordenador con lector de tarjetas»…
NO_PUESTO = re.compile(r'(?:igual(?:es)?\b|id[eé]ntic[oa]s?\b|la nueva especialidad\b|los incluidos\b|las anunciadas\b|esta misma\b|dich[ao]s?\b|origen\b'
                       r'|ordenador\b|cuerpos docentes universitarios (?:en (?:esta|otra)\b|\(funcionarios\) y no)|libre designaci[oó]n (?:ser[aá]|o que|gozar))', flags=re.I)


def plazas(texto, limpio=True):
    """Plazas que dice el anuncio. Con limpio=False no descarta las frases hechas (solo para conservar direcciones ya publicadas)."""
    out = []
    texto = genero(texto)
    m = re.search(r'(?:cubrir|proveer)\s+(\d{1,4}|un[ao]?|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez)\s+plazas?\s+(?:del?|en el|en la|de la)\s+((?:Cuerpo|Escala|categor[ií]a)[^,.;:]{3,120})', texto, flags=re.I)
    if m and n_(m.group(1)):
        return [{'n': n_(m.group(1)), 'den': m.group(2).strip()}]
    for m in re.finditer(r'\b(\d{1,4}|un[ao]?|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|trece|catorce|quince|veinte|treinta)\s+'
                         r'(plazas?|puestos?)\s+de\s+([^,.;:]{3,140}?)(?:,|\.|;| perteneciente| mediante| por el sistema| en r[eé]gimen| de la escala| encuadrad)',
                         texto, flags=re.I):
        k = n_(m.group(1))
        den = m.group(3).strip(' –-')
        if k and not re.match(r'(trabajo|acceso|promoci[oó]n|turno|nuevo ingreso|ingreso)\b', den, flags=re.I) and not (limpio and NO_PUESTO.match(den)): out.append({'n': k, 'den': den})
    return out[:30]


def categoria(texto):
    t = genero(texto).lower()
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


def extraer(x):
    t = x.get('texto') or ''
    tit = x['titulo']
    org, mun, prov = organismo(tit)
    pz = plazas(t) if t else []
    pz0 = plazas(t, limpio=False) if t else []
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
    gr, gr_origen = grupos(t)
    interno = bool(re.search(r'libre designaci|concurso (general |espec[ií]fico )?de (m[eé]ritos|traslados)|provisi[oó]n de puestos', (tit + ' ' + t[:600]).lower()))
    return {'id': x['id'], 'fecha': x['fecha'], 'tipo': x['tipo'] if x.get('sec') == '2A' else tipo_de(tit), 'sec': x.get('sec', '2B'), 'titulo': tit, 'dep': x['dep'], 'ep': x.get('ep'),
            'org': org, 'mun': mun, 'prov': prov, 'plazas': pz, 'plazas_antes': pz0 if pz0 != pz else None, 'total': sum(p['n'] for p in pz) or None,
            'cat': categoria(base), 'sistema': sistema, 'turno': turno, 'plazo': plazo, 'interno': interno,
            'grupos': gr, 'grupo_origen': gr_origen,
            'bases': {'boletin': bo.group(1), 'num': bo.group(2), 'fecha': bo.group(3)} if bo else None,
            'html': x.get('html'), 'pdf': x.get('pdf'), 'resumen': t[:600] if t else None}


if __name__ == '__main__':
    ejemplo = {'id': 'X', 'fecha': '2026-10-27', 'tipo': 'convocatoria', 'dep': 'ADMINISTRACIÓN LOCAL',
               'titulo': 'Resolución de 19 de octubre de 2026, del Ayuntamiento de Pozuelo de Alarcón (Madrid), referente a la convocatoria para proveer dos plazas de Policía Local.',
               'texto': 'En el «Boletín Oficial de la Comunidad de Madrid» número 246, de 15 de octubre de 2026, se han publicado las bases que han de regir la convocatoria para proveer, mediante oposición libre: Dos plazas de Policía Local, pertenecientes a la escala de Administración Especial. El plazo de presentación de solicitudes será de veinte días naturales a contar desde el siguiente al de la publicación.'}
    import json; print(json.dumps(extraer(ejemplo), ensure_ascii=False, indent=1))
