# Mejoras pendientes de Plaza Abierta

El plan por bloques está en `AMPLIACION.md`. Aquí van las mejoras sueltas y lo que queda abierto de cada bloque.

## Seguimiento de convocatorias (bloque 1)

- Comprobar tras la primera actualización diaria con la II.A (15/12/2026) cuántos nombramientos y adjudicaciones se han enlazado, y revisar una muestra a mano.
- Subir la cobertura con las «referencias anteriores» del XML de cada anuncio del BOE (`<analisis><referencias>`), que enlazan oficialmente una corrección con la norma que corrige. Hay que probarlo en `actualizar.yml`, porque desde las sesiones de Claude no se llega a boe.es.
- Universidades que publican dos convocatorias el mismo día con el mismo título: hoy no se enlazan (ambiguas). Se podrían separar por el número de plaza si el título lo trae.
- Indicar en los listados qué convocatorias tienen novedades recientes.

## Pendiente de Jose

- Aviso legal: titular, NIF y correo de contacto.
