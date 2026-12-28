#!/usr/bin/env python3
"""Oferta de empleo público (OEP) del Estado: lee en el BOE los reales decretos que la aprueban y guarda las plazas en data/oep.json.

Uso: python3 scripts/oep.py      # vuelve a leer los reales decretos de NORMAS y reescribe data/oep.json
No forma parte de la actualización diaria: la oferta se aprueba una vez al año. Para añadir un año, busca sus reales decretos
(sección III del BOE), comprueba si tienen corrección de errores o sentencias que los anulen y añádelos a NORMAS.

Cada fila sale tal cual de las tablas de los anexos. Antes de guardar se comprueba que las filas suman los totales que publica
el propio BOE; si algo no cuadra, el programa termina con error y no escribe nada.
"""
import json, os, re, sys, xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from descargar import get  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'oep.json')
NORMAS = {2026: {'general': 'BOE-A-2026-9946', 'guardia-civil': 'BOE-A-2026-5998', 'policia': 'BOE-A-2026-5999'}}
AMBITOS = {'I': 'age', 'II': 'justicia', 'III': 'docentes', 'IV': 'local', 'V': 'sanidad', 'VI': 'age', 'VII': 'cgpj', 'VIII': 'extra'}
COLS = ('general', 'disc', 'disc_int', 'total')


def limpio(e): return re.sub(r'\s+', ' ', ''.join(e.itertext())).strip()


def n(s):
    s = s.replace('.', '').strip()
    if s and not s.isdigit(): raise ValueError(f'No es un número: {s!r}')
    return int(s) if s else 0


def anexos(texto):
    """Filas de los anexos del real decreto general."""
    filas, anexo = [], None
    for e in texto:
        if e.tag != 'table':
            m = re.fullmatch(r'ANEXO ([IVX]+)', limpio(e))
            if m: anexo = m[1]
            continue
        if anexo is None: continue
        amb = AMBITOS[anexo]
        turno = 'interna' if anexo == 'VI' else 'libre'
        grupo = clase = organo = ''
        reparto, bloque, comprobados = False, [], 0  # bloque: filas de esta tabla; reparto: desglose de plazas ya contadas
        for tr in e.iter('tr'):
            cel = [(limpio(c), int(c.get('colspan') or 1)) for c in tr]
            txt = [t for t, _ in cel]
            if len(cel) == 1:  # encabezado dentro de la tabla
                t = txt[0]; tl = t.lower()
                if tl.startswith('plazas que corresponden'): reparto = True
                elif tl == 'acceso libre': turno, reparto = 'libre', False
                elif tl == 'promoción interna': turno, reparto = 'interna', False
                elif re.match(r'subr?g?r?upo ', tl): grupo = t.split()[-1]
                elif tl == 'personal laboral': clase, grupo = 'laboral', ''
                elif tl == 'personal funcionario': clase = 'funcionario'
                elif tl == 'entes públicos': amb, grupo = 'entes', ''
                elif amb == 'sanidad' and 'personal estatutario' not in tl: organo = t
                continue
            if 'Cupo general' in txt or txt[0].startswith('Personas con discapacidad'): continue
            nc = 3 if anexo in ('II', 'VII') else 4
            nums = txt[-nc:]
            cab = txt[:-nc]
            if not any(nums): continue  # epígrafe sin cifras
            v = [n(x) for x in nums]
            if nc == 3: v = [v[0], v[1], 0, v[2]]
            nombre = cab[-1]
            if sum(v[:3]) != v[3]: raise SystemExit(f'La fila no suma: anexo {anexo}, {txt}')
            if re.match(r'total', nombre, re.I):
                if reparto: continue
                # el total del BOE tiene que ser la suma exacta de las últimas filas leídas (columna a columna)
                ac, ok = [0] * 4, False
                for f in reversed(bloque):
                    ac = [a + f[c] for a, c in zip(ac, COLS)]
                    if ac == v: ok = True; break
                if not ok: raise SystemExit(f'No cuadra con el total del BOE: anexo {anexo}, {txt}')
                comprobados += 1
                continue
            if reparto: continue
            f = {'anexo': anexo, 'ambito': amb, 'turno': turno, 'clase': clase, 'grupo': grupo, 'codigo': cab[0] if len(cab) > 1 else '',
                 'nombre': (organo if organo else nombre).rstrip('.'), **dict(zip(COLS, v))}
            bloque.append(f)
        print(f'  Anexo {anexo}: {len(bloque)} filas, {sum(f["total"] for f in bloque)} plazas, {comprobados} totales comprobados')
        if not comprobados: raise SystemExit(f'Anexo {anexo} sin totales que comprobar')
        filas += bloque
    return filas


def busca(rx, t):
    m = re.search(rx, t)
    if not m: raise SystemExit(f'No se encuentra en el BOE: {rx}')
    return [int(x.replace('.', '')) for x in m.groups()]


def guardia_civil(t):
    (libre,), (mil, col) = busca(r'convocatoria de ([\d.]+) plazas para ingreso directo en la Escala de Cabos y Guardias', t), busca(
        r'se reservan ([\d.]+) a los militares profesionales .{0,260}? y ([\d.]+) plazas para los alumnos del Colegio de Guardias Jóvenes', t)
    (ofi,), (cam,), (sub,) = (busca(r'([\d.]+) plazas para el acceso a la Escala de Oficiales mediante la modalidad de promoción interna', t),
                              busca(r'([\d.]+) plazas para el acceso a la Escala de Oficiales mediante la modalidad de cambio de escala', t),
                              busca(r'([\d.]+) plazas para el acceso a la Escala de Suboficiales', t))
    return [{'nombre': 'Escala de Cabos y Guardias', 'turno': 'libre', 'total': libre, 'militares': mil, 'colegio': col},
            {'nombre': 'Escala de Oficiales (promoción interna)', 'turno': 'interna', 'total': ofi},
            {'nombre': 'Escala de Oficiales (cambio de escala)', 'turno': 'interna', 'total': cam},
            {'nombre': 'Escala de Suboficiales', 'turno': 'interna', 'total': sub}]


def policia(t):
    eje, bas = busca(r'oposición libre en la Policía Nacional de ([\d.]+) plazas en la Escala Ejecutiva, segunda categoría, y ([\d.]+) plazas en la Escala Básica', t)
    (mil,) = busca(r'se reservan ([\d.]+) para militares profesionales', t)
    (pi,) = busca(r'comporta la convocatoria de ([\d.]+) para su provisión por promoción interna', t)
    return [{'nombre': 'Escala Básica', 'turno': 'libre', 'total': bas, 'militares': mil},
            {'nombre': 'Escala Ejecutiva', 'turno': 'libre', 'total': eje},
            {'nombre': 'Escala Ejecutiva', 'turno': 'interna', 'total': pi}]


def main():
    out = {}
    for anio, normas in NORMAS.items():
        print(anio)
        d = out[str(anio)] = {'normas': {}}
        for k, ident in normas.items():
            raw = get(f'https://www.boe.es/diario_boe/xml.php?id={ident}', accept='application/xml')
            if not raw: raise SystemExit(f'No se pudo descargar {ident}')
            root = ET.fromstring(raw)
            m = {x.tag: (x.text or '').strip() for x in root.find('metadatos')}
            if m['judicialmente_anulada'] != 'N' or m['estatus_derogacion'] != 'N': raise SystemExit(f'{ident} consta como anulada o derogada')
            f = m['fecha_publicacion']
            d['normas'][k] = {'id': ident, 'rd': m['numero_oficial'], 'titulo': m['titulo'], 'fecha': f'{f[:4]}-{f[4:6]}-{f[6:]}',
                              'html': f'https://www.boe.es/diario_boe/txt.php?id={ident}'}
            tx = root.find('texto')
            d[k] = anexos(tx) if k == 'general' else (guardia_civil if k == 'guardia-civil' else policia)(limpio(tx))
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1); fh.write('\n')
    print('OK:', os.path.normpath(OUT))


if __name__ == '__main__':
    main()
