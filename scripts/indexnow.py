#!/usr/bin/env python3
"""Avisa a los buscadores que usan IndexNow (Bing, Yandex, Seznam, Naver…) de las URL nuevas o cambiadas.

Lee el sitemap publicado y envía las URL cuyo <lastmod> es de los últimos N días
(o todas con --todo). La clave es pública por diseño: el fichero <clave>.txt está en la raíz de la web.

Uso: python3 scripts/indexnow.py https://dominio.com CLAVE [--dias 2] [--todo]
"""
import argparse, datetime as dt, json, re, sys, time, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument('sitio'); ap.add_argument('clave')
ap.add_argument('--dias', type=int, default=2); ap.add_argument('--todo', action='store_true')
a = ap.parse_args()
sitio = a.sitio.rstrip('/'); host = sitio.split('//', 1)[1]
UA = {'User-Agent': 'indexnow-sitemap/1.0'}


def leer(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read().decode('utf-8', 'replace')


def entradas(url, prof=0):
    xml = leer(url)
    if '<sitemapindex' in xml and prof < 2:
        for loc in re.findall(r'<loc>\s*([^<\s]+)\s*</loc>', xml):
            yield from entradas(loc, prof + 1)
        return
    for bloque in re.findall(r'<url>(.*?)</url>', xml, re.S):
        loc = re.search(r'<loc>\s*([^<\s]+)', bloque); lm = re.search(r'<lastmod>\s*([0-9-]{10})', bloque)
        if loc: yield loc.group(1), (lm.group(1) if lm else None)


# 1. La clave tiene que estar publicada; si el despliegue aún no ha terminado, se espera.
for intento in range(10):
    try:
        if leer(f'{sitio}/{a.clave}.txt').strip() == a.clave: break
    except Exception as e:
        print('Clave aún no publicada:', e)
    time.sleep(30)
else:
    sys.exit('La clave IndexNow no está publicada en la web: no se envía nada.')

limite = (dt.date.today() - dt.timedelta(days=a.dias)).isoformat()
urls = [u for u, lm in entradas(f'{sitio}/sitemap.xml') if a.todo or (lm and lm >= limite)]
urls = [u for u in dict.fromkeys(urls) if host in u]
print(f'{len(urls)} URL para enviar ({"todas" if a.todo else "lastmod desde " + limite})')
for i in range(0, len(urls), 10000):
    lote = urls[i:i + 10000]
    cuerpo = json.dumps({'host': host, 'key': a.clave, 'keyLocation': f'{sitio}/{a.clave}.txt', 'urlList': lote}).encode()
    req = urllib.request.Request('https://api.indexnow.org/indexnow', data=cuerpo, method='POST',
                                 headers={**UA, 'Content-Type': 'application/json; charset=utf-8'})
    for intento in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                print(f'Lote {i // 10000 + 1}: {len(lote)} URL -> HTTP {r.status}'); break
        except urllib.error.HTTPError as e:
            txt = e.read()[:200]
            print(f'Lote {i // 10000 + 1}: HTTP {e.code} {txt!r}')
            # Las primeras veces IndexNow aún está comprobando la clave: se espera y se reintenta.
            if e.code == 403 and intento < 3:
                time.sleep(90); continue
            if e.code == 403:
                print('::warning::IndexNow aún no ha validado la clave; se reenviará en la próxima ejecución.'); break
            sys.exit(1)
