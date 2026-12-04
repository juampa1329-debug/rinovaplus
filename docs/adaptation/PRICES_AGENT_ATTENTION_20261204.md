# Precios, comparación de programas y agentes en Inbox — 4 de diciembre de 2026

## Resultado comercial

Se revisaron seis páginas de entradas recientes: 142 entradas en una ventana de 24 horas que incluía el intervalo solicitado desde las 16:00 Bogotá del día anterior. El diagnóstico devolvió 50 entradas con señales financieras; se cotejaron los mensajes y sus recibos antes de enviar. La selección es una ayuda de revisión, no una certificación automática de respuesta completa: lee hasta 40 mensajes por conversación y ahora señala también historiales que alcanzan ese límite aunque no detecte una pregunta financiera.

La relectura final quedó acotada exactamente del 3 de diciembre a las 16:00 al 4 de diciembre a las 09:30 Bogotá: tres páginas, 72 entradas examinadas y 27 para revisar. Se llegó al final; las preguntas financieras reconocidas tenían respuesta con importes, incluidas las aclaraciones enviadas hoy. Un texto religioso era un falso positivo por mencionar plata; no recibió una cotización comercial ajena. Los conteos son entradas de revisión, no un censo de conversaciones únicas ni una afirmación de que toda consulta no financiera esté resuelta.

Ocho contactos recibieron una aclaración humana de precios o comparación, una salida por contacto, con estado Entregado observado. Se respetó Humano cuando ya atendía un asesor y se restauró IA en los casos tomados temporalmente. El contacto indicado por el titular había cambiado de Turismo a Inglés por sus turnos de trabajo; «las dos cosas» respondía a una oferta de costos y requisitos. No se presenta ese caso como prueba de una petición simultánea ignorada. Se completó de todos modos la comparación solicitada.

El titular confirmó que Turismo incluye Inglés hasta B1. La introducción y el plan de estudios de esa ficha quedaron guardados y recargados en revisión 10, conservando precios, cuotas, fechas y beca. Una aclaración distinta sobre ese beneficio fue Entregada al mismo contacto a las 09:11 Bogotá. Esta confirmación no se extiende a los demás programas.

Se añadieron alias comerciales para Gestión Aduanera y Puertos/Portuaria. La asociación comercial no confirma matrícula ni modifica por sí sola el programa académico.

## Causas reproducidas y correcciones

- La búsqueda conservaba sólo la coincidencia de mayor puntuación: Inglés podía desplazar a Turismo cuando ambos eran explícitos. Se conservan todos los nombres y alias literales de la consulta.
- Las preguntas consecutivas del mismo bloque entrante podían perder el primer programa. Se reconstruye el bloque hasta una respuesta, reinicio o cambio explícito posterior; una preferencia nueva sigue teniendo prioridad.
- Dos jornadas de Inglés más Turismo duplicaban orientación financiera dentro del contexto limitado. Se compacta esa orientación derivada, conservando los importes de las tres fichas y el límite original.
- La instrucción comercial exige responder los precios conocidos de ambos programas antes de obligar a elegir uno. Un «sí» al ofrecimiento de precios conserva la intención financiera.

Una simulación real desde Rinova, con la configuración guardada de Admisiones CBN y OpenRouter Flash, devolvió contado y financiación de Inglés y Turismo en una respuesta, sin derivar a Humano. La vista previa tenía las dos jornadas de Inglés y Turismo; la ejecución usó 18.578 tokens de entrada, 2.069 de salida y tardó 18,396 segundos. No envió mensajes ni cambió modelos o asignaciones. Los precios proceden del catálogo, no de un anuncio.

## Controles del Inbox

Se incorpora el acceso «Asignar agente manualmente» dentro de Agentes de admisiones. El servidor conserva la asignación protegida y exige programa/contexto compatibles, motivo y revisión. La UI puede preparar el interés correspondiente antes de asignar al especialista; guardar ese interés no asigna todavía al agente ni confirma una inscripción SIIE.

Un punto junto al nombre muestra la escuela por color y un texto descriptivo. Distingue «Agente asignado» de «Último agente que respondió» y avisa si el chat está en Humano. Una respuesta pasada no se presenta como una consulta actual al motor. Los colores siguen las familias visuales de los folletos aportados; no se cuenta con códigos hexadecimales institucionales oficiales. La vista previa del mensaje conserva su contenido y estructura.

«Agentes y atención» combina agente e IA/Humano con la bandeja, búsqueda y demás filtros. La selección se aplica antes del total y la paginación. La atribución consulta el catálogo y las conversaciones de la página en dos lecturas por lote, sin ejecutar modelos ni generar contexto por fila.

La comprobación nativa detectó incompatibilidades que las pruebas aisladas iniciales no habían acreditado: el worker de canales no usa el registro de ejecución del simulador, y la cola de envío tiene su propio identificador de operación. La lectura final sigue mensaje → ruta → cola aceptada → `automationId` de la generación, y consulta el agente del diario confiable. Evita escanear el identificador de conversación dentro del JSON completo de todas las generaciones. El filtro usa la misma procedencia que el indicador. La primera consulta correlacionada del total agotó el límite PostgreSQL de 8 segundos; el corte posterior calcula una sola relación materializada de respuestas aceptadas por lectura y pasa sus conversaciones como un único parámetro JSON al total y a la paginación. No aumenta el timeout, ni cambia índices o infraestructura. El catálogo visible del selector se conserva mientras carga o falla la consulta, evitando que el agente activo parezca «Todos».

La primera materialización todavía agotó el límite en `filter_membership`: el adaptador de `JSON_VALUE` analiza repetidamente el documento grande de resultados en el historial completo. La lectura PostgreSQL posterior selecciona primero la última generación aceptada de cada conversación, valida su referencia de envío y sólo después extrae su agente. Si esa respuesta reciente carece de un agente válido, el indicador queda sin atribución; no se sustituye por uno antiguo que podría inducir a error. La lectura de la página conserva la misma precedencia. La comprobación de tamaños superiores a 2.100 IDs asegura que el filtro conserva un único parámetro y no supera el límite de parámetros de SQL Server.

Por separado, el guardado manual contenía un `IF EXISTS` de T-SQL que PostgreSQL rechaza; se reemplazó por lectura y actualización/inserción dentro del escritor y el control de revisión existentes. Una prueba ejecuta el servicio real con su traductor PostgreSQL en ambas ramas, conservando el asesor humano. La prueba nativa del 44 guardó Admisiones manual, observó el indicador de asignación y volvió a Automática conservando Humano; no envió mensajes ni invocó SIIE. El indicador observado mide 9 px y aporta nombre y escuela en su descripción. La ventana observada era de 920 × 901; el intento de viewport de 390 px no cambió la superficie y se restableció. No se acredita por ello una aceptación móvil a 390 px.

## Piloto financiero separado

Se continúa exclusivamente el trámite ficticio existente de Soporte en SIIE Test. Una petición de siguiente cuota recibió automáticamente el PDF de la primera cuota a las 08:23 Bogotá, un intento y Leído; SIIE aún informaba pendiente y no se emitió otro volante. Una consulta administrativa posterior observó `paid`. La petición de las 08:45 había terminado como derivación sin texto a Humano.

Se corrigieron las peticiones nominales de siguiente cuota, los saludos iniciales y las peticiones contextuales después de declarar un pago. Una repetición explícita de un PDF usa una identidad de adjunto ligada a su entrada auténtica: el reintento de la misma entrada deduplica, una nueva petición permite otra copia. No se desactiva la verificación de pago, importe, remitente, asignación o cuota inmediata.

El titular autorizó temporalmente la gestión por IA y escrituras de ese piloto. La recepción y resultado final se acreditaron nativamente en el cierre descrito abajo. No se repitieron inscripción ni asignación, ni se realizaron pagos o Moodle. P26 de Producción permanece separada.

El cierre nativo acredita una recuperación revisada de la entrada auténtica de las 08:45:23 que había terminado sin texto ni herramienta. No se fabricó un mensaje nuevo del cliente ni se alteró la operación antigua. El panel preparó una sola generación a las 09:47:11; la IA continuó sobre el mismo trámite y entregó el PDF de la **cuota 2 de 3, por $220.000**, a las **09:49:13 Bogotá**, con **un intento**. No se utilizó un botón manual de emisión, asignación o adjunto. La nueva revisión se limita a las entradas elegidas antes de consultar elegibilidad, evitando recorrer otros contactos bajo el escritor. La cita visible del PDF apunta a una reacción anterior: queda como incidencia UX separada; no invalida el recibo ni acredita una entrada nueva.

Después de la entrega se guardaron escrituras de Test OFF, permiso individual de IA OFF y se observó política general Test OFF, pasarela OFF y recepción ON. Soporte volvió a Humano después de entregar el documento. No se repitieron registro ni plan, no se realizaron pagos y no se activó Producción.

## Validación y límites

La comprobación previa pasó 813 pruebas focalizadas de backend. La regresión posterior a la materialización pasó 190 de backend y encontró un fallo de fixture en `test_inbox_operations.py::test_typed_filters_are_sql_predicates_before_paging`: el cursor ficticio no proporciona la fila de `OBJECT_ID` que espera la consulta del módulo. Se reprodujo el mismo fallo en una copia aislada del commit anterior `1420ed22`, sin modificar esos archivos ni ocultar el resultado. Las 22 pruebas específicas de filtro, paginación y guardado PostgreSQL pasan; la regresión final de interfaz pasa 49 pruebas en diez archivos, incluida la conservación del catálogo. TypeScript, ESLint de archivos modificados, Ruff E9/F63/F7/F82 y build del Workspace pasan. Incluyen filtros combinados antes de paginar, precedencia de asignación manual, preparación de contexto sin asignación prematura, continuidad de precios y ramas de siguiente cuota. No constituyen una suite global verde ni una base PostgreSQL aislada; el build mantiene el aviso histórico de bundles grandes. Persisten consultas lentas documentadas; esta entrega no cambia infraestructura.

La regresión tras acotar la extracción de metadatos pasó otras 173 comprobaciones de los módulos afectados, sin repetir la prueba de fixture que ya fallaba en el commit previo. Los cambios están publicados en trabajo y despliegue hasta `ab0099e3`; main se conserva. El cierre añadirá el último despliegue saludable y la aceptación nativa del filtro. Datos nominales y referencias de mensajes/trámites quedan en el anexo privado local.

P25 conserva 22/32 comprobaciones y 2/8 aceptaciones; P26 conserva 0/8. Los grafos son procedencia offline de código y evidencia, separados de la memoria del CRM. Sin DDL, seeds, cambios de precios/modelos, correos o apagados históricos.

## Publicación y aceptación nativa final

Backend `ab0099e3` saludable a las 2026-12-04T15:27:08Z, rollout terminado a las 2026-12-04T15:27:15Z, según Coolify. Filtro PRE-ICFES: 66 conversaciones. Combinado con búsqueda Soporte: Humano 1, IA 0; el mismo chat permaneció en Humano, sin cambiar controles ni enviar mensajes. El selector conserva el agente durante la consulta. Asignación manual en el 44 guardada y liberada a Automática/Humano como se describe arriba. Trabajo y despliegue publicados, main intacta. El commit documental posterior sólo registra evidencias y grafos.
