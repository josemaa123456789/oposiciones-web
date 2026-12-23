# Mejoras de Plaza Abierta

Registro de las mejoras semanales: una línea por mejora, con su fecha. Antes de elegir la siguiente, comprueba que no esté ya aquí.

## Hechas

- 16/12/2026: listados por sistema de acceso (`/sistema` y una página para oposición, concurso-oposición y concurso), enlazados desde el pie, la ficha de cada convocatoria, las estadísticas, la guía y `llms.txt`.
- 17/12/2026 (captación diaria de Titus): títulos de convocatoria más cortos. Si pasan de 65 caracteres, se quita «| Oposiciones AAAA» y, si aún no caben, el puesto va delante («Técnico de gestión en Moaña (Pontevedra) · 1 plaza y 3 más»). Las páginas con título de más de 65 caracteres bajan de 9.220 a unas 2.800, casi todas las que necesitan la referencia del BOE para no repetirse. Corregido también «Oposiciones al Escala» → «a la Escala».
- 21/12/2026 (captación diaria de Titus): `/nuevas-oposiciones`, las convocatorias de acceso publicadas en el BOE en los últimos 7 días (abiertas arriba, por cierre; las que tienen el plazo en las bases, abajo), con FAQ. Enlazada desde plazos abiertos, `llms.txt` y el sitemap.
- 22/12/2026 (bloque 1 de AMPLIACION.md): seguimiento de cada convocatoria en el BOE, en una línea de tiempo dentro de la ficha (PR 5).
- 22/12/2026 (captación diaria de Titus): `/oposiciones-2027`, las convocatorias cuyo plazo termina en 2027 o que se publican ese año, con barras por tipo de plaza y FAQ. Solo lo ya publicado en el BOE, sin previsiones. Enlazada desde la portada, plazos abiertos y `llms.txt`. La URL es fija (`PROX` en `src/build.py`): a finales de 2027, añadir la de 2028 sin borrar esta.
- 23/12/2026: `scripts/extraer.py` ya no cuenta como plaza las frases hechas de las bases («no podrá participar quien ostente una plaza de igual categoría», «un puesto de origen», «un puesto de ordenador con lector de tarjetas»…): lista `NO_PUESTO`. 84 convocatorias dejan de titularse «1 plaza de Idénticos centro» o parecido y pasan a su nombre real («Plazas de profesorado universitario», «Puesto de libre designación en…»), y las estadísticas pierden 97 plazas que no existían. Ninguna dirección cambia: las publicadas hasta el 23/12 conservan la suya (`URL_FIJA` y `plazas_antes`). Quedan sin tocar, porque la cifra sí es real aunque el nombre sea pobre, los «plazas de carácter fijo», «de naturaleza funcionarial», «de titularidad pública» y similares.

## Pendientes

### Seguimiento de convocatorias (bloque 1)

- Nombramientos (revisado el 23/12/2026): la II.A ya está rellena (2.364 nombramientos y 1.178 adjudicaciones). Se enlazan 623 adjudicaciones de concursos y libres designaciones, todas bien en la muestra revisada. Nombramientos: 0. Los de universidad no citan la convocatoria, y los de la Administración del Estado citan convocatorias de 2022 a 2025, anteriores a nuestros datos. Irán apareciendo a medida que los procesos convocados desde diciembre de 2025 lleguen al nombramiento. No enlazar «por cuerpo» sin cita: un nombramiento de 2026 suele ser de una convocatoria de años anteriores del mismo cuerpo.
- Subir la cobertura con las «referencias anteriores» del XML de cada anuncio del BOE (`<analisis><referencias>`), que enlazan oficialmente una corrección con la norma que corrige. Hay que probarlo en `actualizar.yml`, porque desde las sesiones de Claude no se llega a boe.es.
- Universidades que publican dos convocatorias el mismo día con el mismo título: hoy no se enlazan (ambiguas). Se podrían separar por el número de plaza si el título lo trae.
- Indicar en los listados qué convocatorias tienen novedades recientes.

### Pendiente de Jose

- Aviso legal: titular, NIF y correo de contacto.
