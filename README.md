# Plaza Abierta

Web que lee cada día la sección II.B («Oposiciones y concursos») del BOE y publica una página por convocatoria, con plazas, sistema de acceso, turno, plazo y fecha estimada de cierre, más páginas por categoría, provincia, comunidad autónoma, categoría y provincia, titulación y ayuntamiento; plazos abiertos, calendario de cierres, estadísticas, novedades y guías. Se financia solo con AdSense.

**Estado:** generador, diseño (v2) y herramientas terminados. Datos desde el 1 de diciembre de 2025 en `data/boe_2b.json.gz` con los textos completos del último año. Sin publicar. Dominio elegido: plazaabierta.com.

## Estructura

| Ruta | Qué hace |
|---|---|
| `scripts/descargar.py` | BOE (datos abiertos, sin clave) → `data/boe_2b.json.gz` |
| `scripts/seguimiento.py` | Enlaza los anuncios posteriores (admitidos, examen, tribunal, aprobados, correcciones, anulaciones, nombramientos) con su convocatoria; `python3 scripts/seguimiento.py` da la cobertura |
| `scripts/oep.py` | Oferta de empleo público del Estado: reales decretos del BOE → `data/oep.json`. Se ejecuta a mano, una vez al año; `src/oferta.py` la prepara para la web |
| `scripts/extraer.py` | Texto de cada anuncio → organismo, municipio, provincia, plazas, categoría, sistema, turno, plazo y bases |
| `src/build.py` | Genera la web estática en `dist/` (no versionado) |
| `src/guias.py` | Guías y fichas por categoría |
| `src/estilo.css`, `src/app.js`, `src/favicon.svg` | Diseño y comportamiento en el navegador |
| `src/og.png`, `src/icon-*.png`, `src/apple-touch-icon.png`, `src/manifest.webmanifest` | Imagen para redes, iconos y manifest |
| `.github/workflows/actualizar.yml` | Actualización diaria automática |

Reglas: nunca inventar plazas ni plazos (lo que no se lee se deja vacío y se enlaza al BOE). Solo AdSense: sin academias ni captación de datos.

## Datos

- `python3 scripts/descargar.py --desde 2025-12-01 --textos` rellena desde esa fecha (incremental; tarda horas para un año).
- `python3 scripts/descargar.py --dias 5 --textos` para el día a día.
- La fecha de cierre es una estimación (fines de semana y festivos nacionales; no autonómicos ni locales). Cada página lo dice y enlaza al BOE.

## Generar

```bash
python3 src/build.py             # web completa en dist/
python3 src/build.py --preview   # enlaces con .html, para verla sin servidor
```

## Páginas y herramientas

- **Plazas del Estado:** `plazas_estado()` en `scripts/extraer.py` lee las fórmulas fijas de la Administración del Estado y separa acceso libre y promoción interna. `data/urls_fijas.json` guarda la dirección de las fichas publicadas antes de esa corrección: no lo borres.
- **Seguimiento en el BOE** (en cada ficha, `#seguimiento`): línea de tiempo con los anuncios posteriores que citan la convocatoria, con aviso si alguno la deja sin efecto. Solo se enlaza cuando el título del anuncio la cita y no hay dos candidatas. Los nombramientos salen de la II.A, de la que solo se guardan títulos; si el título lleva el nombre de una persona, la ficha no lo copia.
- **Por comunidad** (`/comunidades`, `/comunidad/…`), **por categoría y provincia** (`/oposiciones/policia-local-en-sevilla`, solo combinaciones con 3 o más convocatorias) y **por titulación** (`/titulacion/…`: sin titulación, ESO, Bachillerato, FP superior, universidad).
- **Por categoría y comunidad** (`/oposiciones/policia-local-en-andalucia`): solo comunidades de varias provincias y combinaciones con 3 o más convocatorias en el último año (`CAKP`).
- **Contenido pobre fuera del índice:** los listados sin convocatorias abiertas y con menos de 2 en el último año (`pobre()`) llevan `noindex` y no van al sitemap; también las comunidades de una sola provincia, que repiten la página de la provincia.
- **Títulos y descripciones:** «Oposiciones Ayuntamiento de X 2026», «Oposiciones de <categoría> en <provincia> 2026»…, con el año de `HOY`; las descripciones (120-155 caracteres) llevan las cifras de la página.
- **`/llms.txt`:** qué es la web, de dónde salen los datos y las secciones principales con su URL.
- **Grupo de la plaza:** `extraer.py` lo lee del anuncio o lo deduce de la subescala cuando la ley fija la equivalencia (marcado como deducido en la ficha). Lo que no se lee se deja vacío.
- **Oferta de empleo público** (`/oferta-empleo-publico-2026`): plazas por cuerpo según el real decreto anual. Una convocatoria se enlaza solo si su texto cita el real decreto y su título nombra ese cuerpo; entonces su ficha toma también el subgrupo del real decreto.
- **Calendario de cierres** (`/calendario`) y **estadísticas** (`/estadisticas`).
- **Por sistema de acceso** (`/sistema`, `/sistema/oposicion`, `/sistema/concurso-oposicion`, `/sistema/concurso`): solo convocatorias de acceso cuyo anuncio nombra el sistema (`SISTEMAS_ACC` en `src/build.py`). Los textos repiten lo que dice la guía sobre el artículo 61 del TREBEP; el listado de «concurso» mezcla tipos muy distintos (profesorado universitario, jefaturas) y por eso no promete nada sobre cómo se valora. Enlazan aquí el pie, la ficha de cada convocatoria, las estadísticas, la guía y `llms.txt`.
- **Guardadas** (`/guardadas`): estrella en cada convocatoria; se guarda en `localStorage` del visitante, sin cuentas ni datos enviados.
- **Calendario personal:** cada convocatoria abierta tiene su `.ics` (`/ics/…`, aviso 3 días antes) y enlace a Google Calendar.
- **Compartir:** WhatsApp, Telegram y copiar enlace (en móvil, el menú nativo de compartir).
- **RSS:** `/rss.xml`, `/rss/{categoría}.xml` y `/rss/provincia-{provincia}.xml`; página `/alertas` con todos.
- **10 guías**, entre ellas oposiciones sin titulación, bolsas e interinos, funcionario o laboral y cupo de discapacidad.

## Diseño (v2)

- **Marca:** azul tinta `#2346d8` + amarillo subrayador `#ffd23f`, fondo `#f6f7fb`, banda de portada y pie en azul noche `#0c1a3d`. Modo oscuro automático.
- **Tipografía:** Bricolage Grotesque (titulares) y Public Sans (texto).
- **Categorías:** cada una tiene un tono (azul, verde, violeta, naranja, rosa, turquesa, ámbar, rojo, pizarra) y un icono propio (`TONOS` en `build.py`).
- **Estado del plazo:** verde (abierta), naranja (cierra en 7 días o menos), rojo parpadeante (3 días o menos), gris (cerrada o plazo en las bases). Lo recalcula `app.js` con la fecha del visitante.
- **Barra de plazo** en cada convocatoria y **cuenta atrás** grande en la ficha.
- **Botones:** `.btn` (principal), `.btn-acc` (amarillo), `.btn-out` (contorno), `.btn-ghost`, tamaños `.btn-sm`/`.btn-lg`; `.chip` para filtros y accesos rápidos.
- **Filtros por categoría** en plazos abiertos, provincias, ayuntamientos y funcionarios.

## Publicar

1. Comprar plazaabierta.com y conectarlo al Worker en Cloudflare (`SITE_URL` ya vale `https://plazaabierta.com` por defecto).
2. Cloudflare > Workers y Pages > Crear > Importar repositorio `oposiciones-web` (directorio raíz: la raíz del repositorio; usa `wrangler.jsonc`).
3. Rellenar titular, NIF y correo del aviso legal (`TIT`, `NIF`, `MAIL` en `src/build.py`).
4. Google Search Console: dar de alta el dominio y enviar `sitemap.xml`.
5. AdSense: pedir el alta con la web ya publicada. Cuando la aprueben, poner el ID `ca-pub-…` en `ADSENSE_CLIENT`: aparecen los anuncios y se genera `ads.txt`. Activar el mensaje de consentimiento de cookies de Google (obligatorio en la UE).

## Actualización diaria

`.github/workflows/actualizar.yml` se ejecuta de lunes a sábado a las 07:17 UTC (y a mano desde la pestaña Actions): descarga los últimos 5 días del BOE, comprueba que `build.py` termina con «OK» y sube `data/boe_2b.json.gz` solo si ha cambiado (el gzip se escribe sin fecha para que el archivo sea idéntico si no hay novedades). Cloudflare regenera la web con cada subida.

Requisito: en GitHub, Settings > Actions > General > Workflow permissions, dejar «Read and write permissions».
