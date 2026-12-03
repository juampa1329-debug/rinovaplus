# Días de clase y comprobación de precios desde anuncios — 2 de diciembre de 2026

## Fichas guardadas y atención recuperada

Se revisaron las 27 fichas locales en Académico, incluidas tres pausadas. Se guardó únicamente el campo Jornada en 24 y se releyó el listado completo después de recargar. Las 22 ofertas técnicas generales indican lunes a viernes; las dos de Repostería indican sábados. Las dos de Inglés ya indican martes y jueves y PRE-ICFES conserva sus tres grupos. Las ofertas pausadas siguieron pausadas; no se añadieron programas ni jornadas.

La franja diurna queda entre 7:00 a. m. y 6:00 p. m.; falta la hora concreta de cada grupo, no los días. La nocturna sigue de 6:30 a 9:00 p. m. Inglés conserva 3–6 p. m. y 6–9 p. m. PRE-ICFES conserva G1 sábado 7–12, G2 sábado 1–6 y G3 domingo 7–12. La nueva instrucción del titular sustituye la indicación anterior de teoría de Repostería entre semana; no se inventó su hora de entrada o salida.

Los precios, planes, fechas financieras y demás campos se conservaron. En 22 guardados se cotejaron automáticamente todos los valores renderizados de programa/planes antes y después, excepto Jornada; los otros dos se hicieron con esos controles sin modificar y lectura posterior de su ficha. Un primer texto diurno excedió los 100 caracteres permitidos: el servidor rechazó Jornada antes de guardar; se acortó la redacción y se guardó la misma ficha correctamente.

El contacto señalado recibió una sola aclaración humana por WhatsApp: precios de Aduanas de contado y de ambos planes financiados, calendario y clases de lunes a viernes en nocturna. Diagnóstico nativo: **Entregado, 2 de diciembre a las 22:26:10 Bogotá, un intento**. No se acreditó lectura. Se restauró IA y se comprobó `Control humano=false`. Los identificadores y el texto completo están sólo en el anexo privado.

## Causa comprobada

La ficha de Aduanas contenía contado de 1.374.500 pesos, plan de 365.000 + tres cuotas de 365.000 (1.460.000) y plan de 688.000 + tres cuotas de 253.000 (1.447.000), por el primer semestre de 2027. Los planes y tarifa conservan vigencia hasta el 17 de diciembre de 2026 y cuotas del 8 de marzo, 12 de abril y 11 de mayo de 2027, sujetas a cambio.

En el chat, el anuncio nativo dice «Aduanas y Procesos Logísticos» y mostraba «Programa del anuncio por vincular». El interés CRM estaba vacío y el orientador general no recuperaba el programa para las preguntas genéricas. La revisión nativa sin IA de «¿Cuánto vale la matrícula y qué facilidades de pago hay?» devolvió 17 fuentes institucionales sin ficha académica. Al mencionar explícitamente Aduanas, aparecieron 15 fuentes incluida la ficha pertinente. La IA había afirmado erróneamente que faltaban precios y ofrecido una jornada diurna que la ficha no tiene. No fue ausencia de importes ni rechazo del modelo.

## Corrección del consumidor

Cuando no hay vínculo manual del anuncio, su referencia autenticada puede identificar nombres completos o alias del catálogo activo. Se consulta primero el título; el cuerpo sólo si el título no identifica un programa. Así una mención a otra profesión o programa dentro del cuerpo no desplaza la oferta anunciada. Las cantidades, promociones o instrucciones de la publicidad no son fuente financiera. Varias familias en el título exigen aclaración; una respuesta auténtica separada de jornada puede precisar una sola familia. El vínculo manual explícito conserva prioridad. Un cambio de interés posterior, una aclaración pendiente, un reinicio deliberado, una oferta inactiva o una referencia no acreditada no se sustituyen por un anuncio antiguo. No se usa el texto de nuestra propia respuesta para asignar un interés.

Antes de generar una respuesta sobre dinero, el catálogo produce `price_verification` con la revisión y el resultado por programa: importes disponibles, programa no identificado, oferta no disponible, contexto omitido por tamaño o ausencia de importes revisados vigentes. Las fechas/condiciones pendientes se distinguen de la disponibilidad de importes. La regla del modelo exige informar los precios conocidos y prohíbe convertir un programa no identificado en «no está cargado». La comprobación reutiliza la misma lectura del catálogo; no añade peticiones a SIIE ni otra llamada LLM. Es una comprobación de contexto e instrucción del generador, no una garantía universal de obediencia del modelo.

La política compartida de días alcanza al orientador y a los especialistas. No cambió modelos, topes, voz, permisos, No contactar, modo Humano ni automatización de SIIE. Producción financiera queda reservada a P26.

## Validación y límites

**276 pruebas backend focalizadas pasan**: 175 de catálogo/precios/contexto/anuncios, 97 de respuestas fundamentadas/admisiones y cuatro de hashes de continuidad. Ruff E9/F y comprobación de espacios pasan. Las pruebas nuevas reprodujeron cuatro fallos antes del arreglo y cubren cambios explícitos, ambigüedad, reinicio, referencia no acreditada, prioridad de título frente a cuerpo, jornada auténtica, precios con fechas pendientes y llegada de la comprobación al generador. Las pruebas no llaman a proveedores ni a bases externas. No hubo cambio frontend.

La regresión existente `test_large_comparisons_keep_selected_financing_whole_and_mark_omissions` falla por `admissions_context_limit` al comparar seis fichas grandes. También se reprodujo con la política de HEAD en un proceso separado, sin modificar la aplicación: 29.602 caracteres de sistema y 23.390 de evidencia superan el tope de 40.000. Con la política nueva: 30.087 y 23.875. Se conserva como fallo previo conocido; no se aumentó el tope ni se cortaron cuotas/condiciones para ocultarlo. No se declara suite global verde.

Primera publicación `066cb4c2` confirmada en backend: healthy a03:48:19UTC del3de diciembre (22:48:19Bogotá del2), rollout03:48:26; frontend Success/healthy03:43:52/rollout03:43:58. La pregunta genérica recuperó19fuentes con Aduanas y Logística Portuaria; eso reveló que había que priorizar el título frente a menciones secundarias del cuerpo. El ajuste posterior tiene las276pruebas indicadas, pero su despliegue y comprobación nativa final están pendientes en este corte. No se generó ni envió otra respuesta al contacto durante estas revisiones.

P25 conserva 22/32 operaciones observadas y 2/8 cierres; P26 sigue 0/8, sin activar. Los grafos son procedencia offline y no entrenamiento de memoria CRM ni prueba de aceptación de producción.
