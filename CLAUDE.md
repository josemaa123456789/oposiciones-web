# Guía del repositorio para Claude

Web «Oposiciones al Día»: convocatorias de la sección II.B del BOE, una página por convocatoria. Se despliega en Cloudflare (Worker `oposiciones-al-dia`, `wrangler.jsonc` en la raíz).

- `scripts/descargar.py` (BOE → `data/boe_2b.json.gz`, versionado), `scripts/extraer.py` (texto → datos), `src/build.py` (→ `dist/`, no versionado). Nunca edites `dist/` a mano.
- Nunca inventar plazas ni plazos: lo que no se lee se deja vacío y se enlaza al BOE.
- Solo AdSense: sin academias, afiliados ni captación de datos.
- Diseño en `src/estilo.css`; tonos e iconos por categoría en `TONOS` e `ICONS` (`src/build.py`).
- Antes de subir: `python3 src/build.py` debe terminar con «OK».
