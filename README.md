# Oposiciones al Día

Web que lee cada día la sección II.B («Oposiciones y concursos») del BOE y publica una página por convocatoria, con plazas, sistema de acceso, turno, plazo y fecha estimada de cierre, más páginas por categoría, provincia y ayuntamiento, plazos abiertos, novedades y guías. Se financia solo con AdSense.

**Estado:** generador y diseño (v2) terminados. Datos desde el 1 de noviembre de 2026 en `data/boe_2b.json.gz`; hay que rellenar el último año. Sin publicar: falta el dominio.

## Estructura

| Ruta | Qué hace |
|---|---|
| `scripts/descargar.py` | BOE (datos abiertos, sin clave) → `data/boe_2b.json.gz` |
| `scripts/extraer.py` | Texto de cada anuncio → organismo, municipio, provincia, plazas, categoría, sistema, turno, plazo y bases |
| `src/build.py` | Genera la web estática en `dist/` (no versionado) |
| `src/guias.py` | Guías y fichas por categoría |
| `src/estilo.css`, `src/app.js`, `src/favicon.svg` | Diseño y comportamiento en el navegador |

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

## Diseño (v2)

- **Marca:** azul tinta `#2346d8` + amarillo subrayador `#ffd23f`, fondo `#f6f7fb`, banda de portada y pie en azul noche `#0c1a3d`. Modo oscuro automático.
- **Tipografía:** Bricolage Grotesque (titulares) y Public Sans (texto).
- **Categorías:** cada una tiene un tono (azul, verde, violeta, naranja, rosa, turquesa, ámbar, rojo, pizarra) y un icono propio (`TONOS` en `build.py`).
- **Estado del plazo:** verde (abierta), naranja (cierra en 7 días o menos), rojo parpadeante (3 días o menos), gris (cerrada o plazo en las bases). Lo recalcula `app.js` con la fecha del visitante.
- **Barra de plazo** en cada convocatoria y **cuenta atrás** grande en la ficha.
- **Botones:** `.btn` (principal), `.btn-acc` (amarillo), `.btn-out` (contorno), `.btn-ghost`, tamaños `.btn-sm`/`.btn-lg`; `.chip` para filtros y accesos rápidos.
- **Filtros por categoría** en plazos abiertos, provincias, ayuntamientos y funcionarios.

## Publicar

1. Comprar el dominio y ponerlo en `SITE_URL` (variable de compilación en Cloudflare).
2. Cloudflare > Workers y Pages > Crear > Importar repositorio `oposiciones-web` (directorio raíz: la raíz del repositorio; usa `wrangler.jsonc`).
3. Rellenar titular, NIF y correo del aviso legal (`TIT`, `NIF`, `MAIL` en `src/build.py`).
4. Google Search Console: dar de alta el dominio y enviar `sitemap.xml`.
5. AdSense: pedir el alta con la web ya publicada. Cuando la aprueben, poner el ID `ca-pub-…` en `ADSENSE_CLIENT`: aparecen los anuncios y se genera `ads.txt`. Activar el mensaje de consentimiento de cookies de Google (obligatorio en la UE).

## Actualización diaria

Falta automatizarla. Propuesta: un workflow de GitHub Actions que de lunes a sábado ejecute `descargar.py --dias 5 --textos`, compruebe que `build.py` funciona y suba `data/boe_2b.json.gz`. Cloudflare regenera la web con cada subida.
