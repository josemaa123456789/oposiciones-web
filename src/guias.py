"""Textos fijos de la web: guías generales y una ficha por categoría.

Base legal: Real Decreto Legislativo 5/2015 (Estatuto Básico del Empleado Público, TREBEP) y Ley 39/2015
(Procedimiento Administrativo Común). Nada de sueldos ni cifras que cambian cada año: lo concreto está en las bases.
"""

GUIAS = [
 dict(slug='como-funcionan-las-oposiciones', titulo='Cómo funcionan las oposiciones', resumen='Del anuncio en el BOE al nombramiento, paso a paso.',
  cuerpo='''<p>Una oposición es el proceso para conseguir una plaza fija en una administración pública. Casi todas siguen el mismo camino:</p>
<ol><li><b>Oferta de Empleo Público.</b> Cada administración aprueba cada año qué plazas va a cubrir. Según el TREBEP, la convocatoria debe hacerse dentro de un plazo improrrogable de tres años desde esa oferta.</li>
<li><b>Bases.</b> Son las reglas del proceso: requisitos, temario, pruebas y baremo. En los ayuntamientos, diputaciones y otras entidades locales se publican en el boletín oficial de la provincia o de la comunidad autónoma.</li>
<li><b>Anuncio en el BOE.</b> Cuando el extracto de la convocatoria sale en el Boletín Oficial del Estado empieza a contar el plazo para presentar solicitudes. Esta web recoge esos anuncios cada día.</li>
<li><b>Solicitud y tasa.</b> Se presenta la instancia en el plazo indicado y se paga la tasa de examen, si la hay. Muchas administraciones la reducen o eximen en casos concretos: compruébalo en las bases.</li>
<li><b>Lista de admitidos y excluidos.</b> Primero sale provisional, con un plazo para subsanar errores, y después definitiva.</li>
<li><b>Pruebas.</b> Exámenes teóricos, prácticos, físicos o entrevistas, según el puesto. En el concurso-oposición se suman además los méritos.</li>
<li><b>Aprobados y nombramiento.</b> Se publica la lista de personas que superan el proceso, que presentan su documentación y toman posesión de la plaza.</li></ol>
<p>Los anuncios de cada fase de un proceso (admitidos, tribunal, aprobados) también se publican en los boletines. Esta web muestra en cada categoría las novedades que publica el BOE.</p>'''),
 dict(slug='grupos-y-titulacion', titulo='Grupos A1, A2, B, C1, C2 y E: qué título necesitas', resumen='Qué titulación pide cada grupo de funcionarios.',
  cuerpo='''<p>El artículo 76 del TREBEP clasifica a los funcionarios en grupos según el título que se exige para entrar:</p>
<div class="scroll"><table><thead><tr><th>Grupo</th><th>Título que se exige</th><th>Ejemplos habituales</th></tr></thead><tbody>
<tr><td>A1</td><td>Grado universitario</td><td>Técnico de Administración General, arquitecto, médico, inspector</td></tr>
<tr><td>A2</td><td>Grado universitario</td><td>Gestión, trabajo social, enfermería, arquitecto técnico</td></tr>
<tr><td>B</td><td>Técnico Superior (FP de grado superior)</td><td>Técnicos especialistas</td></tr>
<tr><td>C1</td><td>Bachiller o Técnico (FP de grado medio)</td><td>Administrativo, Policía Local en muchas comunidades</td></tr>
<tr><td>C2</td><td>Graduado en ESO</td><td>Auxiliar administrativo, oficiales de oficios</td></tr>
<tr><td>E (agrupaciones profesionales)</td><td>Sin titulación</td><td>Conserjes, ordenanzas, peones</td></tr></tbody></table></div>
<p>Dentro del grupo A, la ley no separa A1 y A2 por el título: los distingue el nivel de responsabilidad de las funciones y las pruebas. Cada convocatoria indica el grupo o subgrupo de la plaza.</p>'''),
 dict(slug='requisitos-generales', titulo='Requisitos para presentarse a una oposición', resumen='Nacionalidad, edad, título y el resto de requisitos comunes.',
  cuerpo='''<p>El artículo 56 del TREBEP fija los requisitos generales. Las bases de cada convocatoria pueden añadir otros relacionados con el puesto.</p>
<ul><li><b>Nacionalidad:</b> española, aunque los ciudadanos de la Unión Europea y algunos otros pueden acceder a muchos puestos (artículo 57), salvo los que implican ejercer autoridad pública.</li>
<li><b>Edad:</b> tener 16 años y no superar la edad de jubilación forzosa. Solo una ley puede fijar otra edad máxima, como ocurre en algunos cuerpos de seguridad.</li>
<li><b>Capacidad funcional</b> para desempeñar las tareas del puesto.</li>
<li><b>No haber sido separado</b> del servicio público ni estar inhabilitado para empleos o cargos públicos.</li>
<li><b>Titulación</b> exigida para el grupo de la plaza.</li></ul>
<p>Además, al menos el 7 % de las plazas de cada oferta se reserva a personas con discapacidad (artículo 59), y una parte de ese cupo a personas con discapacidad intelectual.</p>'''),
 dict(slug='calcular-plazos', titulo='Cómo calcular el plazo de una convocatoria', resumen='Días hábiles y naturales: cuándo empieza y cuándo acaba el plazo.',
  cuerpo='''<p>El plazo para presentar la solicitud empieza el día siguiente a la publicación del anuncio en el BOE. Lo que cambia es cómo se cuentan los días.</p>
<ul><li><b>Días hábiles:</b> según el artículo 30 de la Ley 39/2015, no cuentan los sábados, los domingos ni los festivos. Un plazo de veinte días hábiles suele durar cuatro semanas.</li>
<li><b>Días naturales:</b> cuentan todos los días del calendario. Si el último día es inhábil, el plazo se alarga hasta el siguiente día hábil.</li></ul>
<p>Las fechas de cierre que ves en esta web son una estimación: tienen en cuenta los fines de semana y los festivos nacionales, pero no los autonómicos ni los locales, que pueden alargar el plazo uno o dos días. Si vas justo, comprueba la fecha en las bases o en la sede electrónica del organismo.</p>'''),
 dict(slug='oposicion-concurso-oposicion-concurso', titulo='Oposición, concurso-oposición o concurso', resumen='Las tres formas de acceso y en qué se diferencian.',
  cuerpo='''<p>El artículo 61 del TREBEP permite tres sistemas para seleccionar al personal:</p>
<ul><li><b>Oposición:</b> solo cuentan las pruebas. Es el sistema más habitual para funcionarios.</li>
<li><b>Concurso-oposición:</b> se suman las pruebas y una valoración de méritos como la experiencia o la formación. Los méritos no pueden decidir por sí solos el resultado.</li>
<li><b>Concurso:</b> solo se valoran los méritos. Es excepcional para el acceso y se usa sobre todo para la provisión de puestos entre quienes ya son funcionarios.</li></ul>
<p>Además, las convocatorias distinguen entre <b>turno libre</b>, abierto a cualquiera que cumpla los requisitos, y <b>promoción interna</b>, reservado a quien ya es empleado público.</p>
<p>Puedes ver las convocatorias separadas <a href="/sistema">por sistema de acceso</a>, según lo que dice cada anuncio del BOE.</p>'''),
 dict(slug='libre-designacion-y-concursos-de-puestos', titulo='Libre designación y concursos de méritos', resumen='Convocatorias para quienes ya son funcionarios.',
  cuerpo='''<p>Muchos anuncios del BOE no son para entrar en la administración, sino para cambiar de puesto dentro de ella. Solo pueden presentarse quienes ya son funcionarios de carrera del cuerpo o grupo indicado.</p>
<ul><li><b>Concurso de méritos (o de traslados):</b> se valoran la antigüedad, el grado, la formación y otros méritos.</li>
<li><b>Libre designación:</b> el órgano competente elige a la persona entre los candidatos, normalmente para puestos de confianza o de dirección.</li></ul>
<p>En esta web estas convocatorias aparecen en una sección propia, <a href="/funcionarios">para funcionarios</a>, separadas de las oposiciones de acceso.</p>'''),
 dict(slug='oposiciones-sin-titulacion', titulo='Oposiciones sin titulación: las agrupaciones profesionales', resumen='Qué plazas no piden ningún título y cómo encontrarlas.',
  cuerpo='''<p>La disposición adicional sexta del TREBEP permite que las administraciones tengan <b>agrupaciones profesionales</b> en las que no se exige ninguno de los títulos del sistema educativo. Es lo que antes se llamaba grupo E.</p>
<ul><li><b>Qué puestos son:</b> suelen ser ordenanzas, conserjes, subalternos, peones, operarios o personal de limpieza. La subescala subalterna de la Administración local pertenece a este grupo.</li>
<li><b>Qué se exige:</b> los requisitos generales del artículo 56 (nacionalidad, edad, capacidad, no estar inhabilitado). Algunas bases piden además un carné de conducir u otra acreditación relacionada con el puesto.</li>
<li><b>Cómo son las pruebas:</b> normalmente un examen sencillo de temario general y una prueba práctica del oficio. Al haber pocas plazas y muchos aspirantes, la competencia suele ser alta.</li></ul>
<p>Hay muchas plazas de oficios que se convocan como personal laboral y no como funcionario: también aparecen aquí si el anuncio sale en el BOE. Mira la lista en <a href="/titulacion/sin-titulacion">oposiciones sin titulación</a>.</p>'''),
 dict(slug='bolsas-de-empleo-e-interinos', titulo='Bolsas de empleo e interinidades', resumen='Cómo trabajar en la administración sin plaza fija, y cuánto puede durar.',
  cuerpo='''<p>Además de las plazas fijas, las administraciones nombran <b>funcionarios interinos</b> para cubrir necesidades urgentes. El artículo 10 del TREBEP solo lo permite en cuatro casos:</p>
<ol><li>Plazas vacantes que no se pueden cubrir con funcionarios de carrera. Desde la reforma de 2021, la interinidad en una vacante no puede durar más de tres años, salvo excepciones.</li>
<li>Sustituir transitoriamente a la persona titular de la plaza.</li>
<li>Ejecutar programas de carácter temporal, de tres años como máximo (ampliables doce meses más si lo permite su ley).</li>
<li>Exceso o acumulación de tareas, por un máximo de nueve meses dentro de un periodo de dieciocho.</li></ol>
<p>La selección debe ser ágil, pero respetando la igualdad, el mérito, la capacidad y la publicidad. Por eso muchas administraciones crean <b>bolsas de empleo</b>: listas ordenadas de candidatos, a menudo formadas con quienes aprobaron algún examen de una oposición sin conseguir plaza, a los que se llama por orden cuando hace falta.</p>
<p>Las bolsas se convocan sobre todo en los boletines provinciales y autonómicos, y no siempre llegan al BOE. Si te interesa un organismo, consulta su sede electrónica.</p>'''),
 dict(slug='funcionario-o-personal-laboral', titulo='Funcionario, interino o personal laboral: diferencias', resumen='Las clases de empleado público y qué cambia en cada una.',
  cuerpo='''<p>El artículo 8 del TREBEP distingue cuatro clases de empleados públicos:</p>
<ul><li><b>Funcionarios de carrera</b> (artículo 9): vinculados por una relación regulada por el derecho administrativo. Solo ellos pueden ejercer funciones que implican potestades públicas o la salvaguardia de los intereses generales, como la inspección, la policía o la fe pública.</li>
<li><b>Funcionarios interinos</b> (artículo 10): ocupan un puesto de funcionario de forma temporal, en los casos que permite la ley.</li>
<li><b>Personal laboral</b> (artículo 11): tiene un contrato de trabajo regido por la legislación laboral y el convenio colectivo. Puede ser fijo, por tiempo indefinido o temporal. Es habitual en oficios, mantenimiento, servicios sociales o instalaciones deportivas.</li>
<li><b>Personal eventual</b> (artículo 12): de confianza o asesoramiento especial, nombrado libremente y sin oposición. Cesa cuando cesa la autoridad que lo nombró.</li></ul>
<p>Para el personal laboral fijo también hay procesos selectivos con los mismos principios (igualdad, mérito, capacidad y publicidad), y el anuncio indica si la plaza es de funcionario o laboral. Los grupos A1 a E son de funcionarios; el personal laboral se clasifica según su convenio.</p>'''),
 dict(slug='cupo-de-discapacidad', titulo='El cupo de reserva para personas con discapacidad', resumen='Qué parte de las plazas se reserva y qué adaptaciones puedes pedir.',
  cuerpo='''<p>El artículo 59 del TREBEP obliga a reservar en cada oferta de empleo público <b>al menos el 7 % de las vacantes</b> para personas con discapacidad, entendida como un grado reconocido igual o superior al 33 %.</p>
<ul><li>Dentro de ese cupo, <b>al menos el 2 % de las plazas</b> se reserva a personas con discapacidad intelectual, y el resto a personas con cualquier otro tipo de discapacidad.</li>
<li>Para optar al cupo hay que indicarlo en la solicitud y acreditar el grado de discapacidad, como digan las bases.</li>
<li>Se pueden pedir <b>adaptaciones razonables</b> de tiempos y medios para hacer las pruebas (más tiempo, formatos accesibles, ayuda técnica) y, una vez aprobada la oposición, adaptaciones del puesto de trabajo.</li>
<li>Si las plazas reservadas no se cubren, algunas normas permiten acumularlas a la oferta siguiente o pasarlas al turno general: depende de cada administración.</li></ul>
<p>Cuántas plazas de cada convocatoria son de cupo de discapacidad lo dicen las bases, y a veces también el anuncio del BOE: el texto completo del anuncio está en cada ficha de esta web. Reunimos las que lo indican en <a href="/oposiciones-discapacidad">oposiciones con plazas para personas con discapacidad</a>.</p>'''),
]

# Fichas por categoría: qué es, grupo habitual, pruebas típicas. Lo concreto siempre en las bases.
FICHAS = {
 'policia-local': '''La Policía Local depende de cada ayuntamiento. En la mayoría de comunidades la escala básica (agente) es del grupo C1, por lo que se pide Bachiller o Técnico. Las bases suelen exigir permisos de conducir, y algunas comunidades fijan una estatura mínima. Las pruebas habituales son físicas, de conocimientos, psicotécnicas y un reconocimiento médico, y después un curso en la academia de policía de la comunidad.''',
 'bombero': '''Los bomberos dependen de ayuntamientos, diputaciones o consorcios provinciales. Las pruebas físicas son muy exigentes y suelen pedirse permisos de conducir de vehículos pesados. El grupo varía según la administración.''',
 'auxiliar-administrativo': '''El auxiliar administrativo hace tareas de oficina: registro, archivo, atención al público y tramitación sencilla. Es del grupo C2, por lo que basta con el Graduado en ESO. Es una de las oposiciones con más plazas y más aspirantes. El temario suele incluir la Constitución, el procedimiento administrativo y ofimática.''',
 'administrativo': '''El administrativo tramita expedientes y gestiona procedimientos con más responsabilidad que el auxiliar. Es del grupo C1 (Bachiller o Técnico). Muchas plazas se cubren por promoción interna desde auxiliar.''',
 'tecnico-administracion-general': '''El Técnico de Administración General (TAG) es del grupo A1 y hace funciones de gestión, estudio y propuesta de nivel superior. Se pide un grado universitario, y el temario es amplio y sobre todo jurídico.''',
 'secretaria-intervencion': '''Secretaría, Intervención y Tesorería son puestos de funcionarios de la administración local con habilitación de carácter nacional, del grupo A1. Llevan el asesoramiento legal, el control económico y la tesorería de los ayuntamientos. Su selección se convoca de forma centralizada, aunque los puestos concretos los anuncian las entidades locales.''',
 'trabajo-social': '''Plazas de trabajador social, educador social y otros perfiles de servicios sociales, normalmente del grupo A2. Se exige el grado correspondiente.''',
 'educacion': '''Plazas de maestros, profesores y educación infantil. Las oposiciones docentes de colegios e institutos las convocan las comunidades autónomas; en esta categoría aparecen también plazas de escuelas infantiles y centros municipales.''',
 'universidad': '''Plazas de profesorado de universidades públicas: catedráticos, profesores titulares y figuras contratadas. Para los cuerpos docentes universitarios suele exigirse la acreditación previa de la ANECA o de la agencia autonómica correspondiente.''',
 'sanidad': '''Plazas de enfermería, medicina, técnicos en cuidados y otros perfiles sanitarios. Las grandes ofertas del sistema de salud las convocan los servicios autonómicos; aquí aparecen también plazas de ayuntamientos, diputaciones y otros organismos.''',
 'informatica': '''Plazas de informática y sistemas en distintos grupos, según el nivel: técnicos superiores (A1), gestión (A2) y técnicos de apoyo (C1).''',
 'arquitectura-ingenieria': '''Arquitectos, ingenieros, arquitectos técnicos y delineantes, sobre todo en urbanismo y obras municipales. El grupo depende del título: A1 para arquitectos e ingenieros, A2 para los grados técnicos.''',
 'oficios': '''Oficiales y operarios de mantenimiento, jardinería, electricidad, conducción y otros oficios. Suelen ser del grupo C2 o agrupaciones profesionales, y las pruebas incluyen una parte práctica.''',
 'conserje': '''Conserjes, ordenanzas y subalternos de colegios y edificios públicos. Suelen pertenecer a agrupaciones profesionales, sin titulación exigida.''',
 'limpieza': '''Plazas de limpieza de edificios y servicios municipales, normalmente en agrupaciones profesionales o como personal laboral.''',
 'cultura-deporte': '''Bibliotecarios, archiveros, monitores deportivos, socorristas y técnicos de cultura y turismo. El grupo depende del puesto: desde agrupaciones profesionales hasta A1 para los cuerpos facultativos.''',
 'justicia': '''Cuerpos de la Administración de Justicia (Gestión Procesal, Tramitación Procesal, Auxilio Judicial), carrera judicial y fiscal, y otros puestos del ámbito judicial.''',
 'hacienda': '''Plazas de la Agencia Tributaria y de los cuerpos de Hacienda: agentes, técnicos e inspectores.''',
 'seguridad-defensa': '''Guardia Civil, Policía Nacional, Fuerzas Armadas e Instituciones Penitenciarias. Tienen requisitos específicos de edad, aptitud física y otros que fijan sus propias normas.''',
 'otras': '''Convocatorias que no encajan en las categorías anteriores. Revisa la denominación de cada plaza.''',
}
