# Guía del repositorio para Claude

Web «Plaza Abierta» (plazaabierta.com): convocatorias de la sección II.B del BOE, una página por convocatoria. Se despliega en Cloudflare (Worker `oposiciones-al-dia`, `wrangler.jsonc` en la raíz).

- `scripts/descargar.py` (BOE → `data/boe_2b.json.gz`, versionado), `scripts/extraer.py` (texto → datos), `src/build.py` (→ `dist/`, no versionado). Nunca edites `dist/` a mano.
- Nunca inventar plazas ni plazos: lo que no se lee se deja vacío y se enlaza al BOE.
- Solo AdSense: sin academias, afiliados ni captación de datos.
- Diseño en `src/estilo.css`; tonos e iconos por categoría en `TONOS` e `ICONS` (`src/build.py`).
- Herramientas sin datos personales: las guardadas viven en `localStorage` del visitante; alertas solo por RSS y `.ics`.
- `.github/workflows/actualizar.yml` actualiza los datos cada día; no lo conviertas en un despliegue.
- Compatibilidad con Python 3.11: nada de barras invertidas ni comillas iguales anidadas dentro de las expresiones de una f-string.
- Antes de subir: `python3 src/build.py` debe terminar con «OK».
