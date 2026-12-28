# Plan de ampliación de Plaza Abierta

Propuesto el 14/12/2026 por el chat principal de Jose (coordinador), a partir del estado del repositorio, y ajustado ese mismo día por el proyecto plazaabierta.com, que lo mantiene al día. Las reglas de `CLAUDE.md` siguen mandando (ninguna plaza ni plazo inventado, solo AdSense, sin academias ni captación de datos, `python3 src/build.py` en «OK» antes de subir).

## Bloques, por orden

1. **Seguimiento de cada convocatoria**: enlazar en su ficha los anuncios posteriores del BOE (admitidos, fecha de examen, tribunal, nombramientos) como una línea de tiempo.
   - Fuentes: los anuncios posteriores de la II.B ya estaban en `data/` (unos 1.400 al año); los nombramientos están en la II.A, que ahora también se descarga (solo títulos).
   - Límite conocido: en ayuntamientos y diputaciones, admitidos, tribunal y fechas de examen casi nunca salen en el BOE, sino en el boletín provincial. La ficha lo dice en lugar de dejar el hueco sin explicar.
2. **Oferta de empleo público**: páginas por administración y año con las plazas aprobadas, leídas del BOE.
   - Ajuste: la OEP de la Administración del Estado es un real decreto de la sección I (hoy no se descarga); las de comunidades y ayuntamientos salen en sus boletines, no en el BOE. Empezar por la del Estado (sección I, años con datos abiertos) y sumar las demás con el bloque 3.
3. **Boletines autonómicos**: sumar las convocatorias de dos o tres boletines con datos abiertos oficiales, con la misma regla de no inventar.
   - Nota: desde las sesiones de Claude no se llega a boe.es ni a otros boletines (red cerrada); lo que descargue datos nuevos se prueba con datos de ejemplo y se comprueba en la primera ejecución de `actualizar.yml`.
4. **Fichas de puesto completas**: requisitos, grupo, titulación y temario, cada dato enlazado a su norma en el BOE, sin academias.
5. **Asistente «¿A qué puedo opositar?»**: titulación, provincia y tipo de plaza, todo en el navegador y sin pedir datos.
6. **Páginas por organismo** (ayuntamientos, diputaciones, universidades) con el histórico de sus convocatorias.
7. **Informe mensual** «Oposiciones convocadas en [mes]» y series por categoría y año, para que se pueda citar y enlazar.
8. **Calendario ampliado**: «cierran esta semana», y suscripción `.ics` y RSS por categoría y provincia.
9. **Glosario del opositor** (grupos A1 a C2, turno libre, promoción interna, concurso-oposición, bolsa…).
10. **Portada, rendimiento y accesibilidad**, manteniendo el diseño v2.

## Ya hecho, para no repetir

- 14/12/2026, trabajo de visitas de Titus (PR 2, 3 y 4): títulos con la forma de la búsqueda, 155 páginas por puesto y comunidad, `noindex` en 670 listados pobres, fechas reales en el sitemap, `llms.txt` e IndexNow.
- Pendiente solo de Jose: titular, NIF y correo del aviso legal.
- La mejora de los miércoles puede salir de este plan; la revisión mensual sigue igual.

## Reparto con Titus (visitas)

- Este proyecto lleva contenido, datos y herramientas nuevas.
- El trabajo «Aumentar visitas de las webs» de Titus lleva palabras clave, títulos, sitemaps, Bing, Search Console y la revisión de los lunes.
- Antes de crear un tipo de página nuevo, mirar el chat de Titus por si la búsqueda ya está estudiada. Cada publicación se le comunica a Titus en una línea.
- El contador manual de Cloudflare se quitó el 14/12/2026 a propósito (duplicaba el automático): no volver a añadirlo.
- Lo que necesite una decisión de Jose (dinero, textos legales, datos suyos) se le pregunta a él.

## Registro

Al terminar un bloque, se marca aquí con la fecha y una línea de resumen.

- 14/12/2026 · **Bloque 1 (seguimiento) — TERMINADO, publicado en la web el 22/12/2026 (PR 5). El siguiente es el bloque 2.** `scripts/seguimiento.py` enlaza cada anuncio posterior con su convocatoria solo cuando su título la cita (número de la norma, o fecha + mismo departamento y mismo organismo o cuerpo; si hay dos candidatas, no se enlaza). Con los datos de hoy: 620 de 1.421 anuncios posteriores enlazados, en 406 convocatorias; el resto cita convocatorias anteriores a diciembre de 2025 o es ambiguo. La ficha muestra «Seguimiento en el BOE» como línea de tiempo, con aviso si hay anulación, y Novedades enlaza a la ficha. `descargar.py` añade los nombramientos y adjudicaciones de la II.A (se rellenan solos en la próxima actualización diaria).
- 23/12/2026 · Bloque 1, revisión de la II.A: rellenada en la actualización del 23/12. Se enlazan 1.257 de 4.986 anuncios posteriores en 859 convocatorias, 623 de ellos adjudicaciones. Los nombramientos aún no se enlazan porque citan convocatorias anteriores a diciembre de 2025 (detalle en MEJORAS.md).
- 23/12/2026 · **Bloque 2 (oferta de empleo público), primera parte hecha:** oferta del Estado de 2026 en `/oferta-empleo-publico-2026`. `scripts/oep.py` lee los tres reales decretos y comprueba que las filas suman los totales del BOE (20.856 plazas libres y 6.376 de promoción interna, más Policía Nacional y Guardia Civil). Queda 2025, con su corrección de errores; las comunidades y ayuntamientos van con el bloque 3.
