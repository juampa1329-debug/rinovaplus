# PRE-ICFES: herramientas del agente y entrega del volante

El panel de RinovaPlus permitió verificar un evento real de una inscripción ficticia ya existente, su vínculo WhatsApp, una asignación financiada y una emisión por el abono inicial. Las tres operaciones financieras quedaron confirmadas con HTTP 200. Se descargó un PDF de una página, con el documento ficticio y el importe esperado. Las escrituras se desactivaron al terminar; no se hicieron pagos. Las referencias nominales y el SHA del PDF permanecen en el protocolo privado del piloto.

Ese recorrido desde el panel no prueba automatización. El titular aclaró que el agente de RinovaPlus debe resolverlo sin que Codex escriba o adjunte manualmente en su chat. No se envió el PDF manualmente. Este cambio conecta las herramientas al worker real de respuestas.

## Alcance y autoridad

Un administrador puede habilitar la gestión por IA de un trámite ya corroborado y con vínculo WhatsApp confirmado. Se exige permiso settings.webhooks.write, confirmación reciente, revisión del trabajo y su versión. La autorización se guarda cifrada, ligada a inscripción, entorno y remitente exactos. No se pueden habilitar dos trámites para el mismo chat. Los demás trámites y canales siguen sin herramientas financieras. Esta versión no crea inscripciones ni resuelve automáticamente vínculos de identidad ambiguos.

El agente recibe hechos financieros acotados de SIIE y las acciones disponibles, sin documento, teléfono ni identificadores internos. Conserva el modelo activo, las skills, la memoria y el resto del contexto. La respuesta estructurada puede solicitar consultar planes, elegir contado, elegir financiado o enviar el volante. La etiqueta del modelo no concede autoridad: el backend vuelve a validar la entrada auténtica, su identidad, la cuenta, el control IA, el epoch, la ventana vigente, las bajas y el lease de generación.

La elección financiera necesita una manifestación expresa en el texto actual. No se asigna un plan porque el modelo lo infiera de una pregunta, un mensaje citado o una imagen. Una asignación existente no cambia automáticamente. Las escrituras conservan el interruptor independiente de SIIE; descargar un PDF ya emitido no necesita reactivarlas. La renovación automática de un vínculo vencido fue rechazada por revisión automática y se excluyó: ese caso pasa a revisión.

## Ejecución y entrega

Se reutiliza el servicio financiero y su diario cifrado. Las intenciones se guardan antes de cualquier POST, con referencias estables. Un resultado incierto se consulta por GET; nunca se repite a ciegas ni se borra por un 404. Para el volante se utiliza la primera cuota del plan confirmado, sin importes o fechas propuestos por el modelo. Un volante existente se descarga, sin emitir otro.

El adaptador conserva las verificaciones de entorno, cuatro referencias, vínculo, asignación, cuota, importe, MIME, longitud, cabecera PDF, SHA-256 y versión. Después se inspecciona y registra como adjunto privado del mismo chat. El worker sustituye la promesa del modelo por el resultado real de la herramienta y pone un solo mensaje con PDF en la cola habitual. El origen queda como IA, no como envío humano de Codex. No se convierte el documento en una nota de voz.

El despacho conserva sus verificaciones de control, cuenta, identidad, historial y contexto. Si el usuario pasa a Humano antes del envío, éste se detiene. El mismo documento ya asociado a una salida no se vuelve a encolar; se deja una tarea de revisión. Una falla financiera también deja una respuesta explicativa y una tarea, conservando la operación pendiente.

## Verificación y pendientes

Las pruebas aisladas ejercitan el servicio y adaptador reales con HTTP simulado para contado y financiado, asignación única, emisión única, recuperación de inciertos, rechazo sin replay, PDF alterado, interruptor de escrituras, cambios de plan y vínculo vencido. El worker real se comprueba con una salida estructurada: ejecuta la herramienta, conserva su resultado, adjunta el PDF, crea una única salida bot y rechaza el despacho tras pasar a Humano. El panel sólo guarda una autorización revisada, sin emitir o enviar por ese botón.

Pasaron inicialmente 422 pruebas focalizadas de backend, incluidas 31 del agente, y 18 de frontend. La corrección de confirmación natural pasó 449; al incorporar también «sí, claro» y «sí, por supuesto», ese alcance pasa a 452 de backend, incluidas 61 del agente y 30 regresiones nuevas. Ruff E9/F pasa. Tipos, ESLint modificado y compilación institucional pasaron para la interfaz publicada, sin cambios nuevos de frontend en esta corrección. La compilación mantiene el aviso anterior de tamaño de bundle. No se declara la suite completa verde.

La versión 96549fe quedó publicada en la rama de trabajo y en deploy/coolify-rinovaplus, conservando la integración concurrente de coexistencia. Coolify confirmó ambos despliegues terminados, contenedores saludables y actualización gradual completada. No se modificó main ni se hizo force push.

Tras autorización puntual del titular y confirmación de identidad, el panel guardó la gestión automática habilitada solamente para el trámite ficticio del participante. Los envíos finales de SIIE permanecieron desactivados y la pasarela apagada. Se activó la IA únicamente en ese chat; la interfaz mostró el supervisor de PRE-ICFES. No se generaron otra asignación u orden por esa activación y no se adjuntó manualmente el PDF.

El ensayo productivo automático quedó confirmado con una entrada auténtica nueva a las 20:51:37 UTC. El motor activo OpenRouter / google/gemini-3.8-flash completó el turno. El backend registró la descarga HTTP200 y la verificación del PDF del volante existente. A las 20:53:02 UTC se creó una única salida IA con el documento, aproximadamente 85 segundos después de la entrada. El Inbox mostró el prefijo IA y el recibo de lectura del proveedor con un solo intento. Las referencias privadas coinciden con la asignación y la emisión anteriores; la automatización no creó otras.

No se escribió una respuesta manual ni se subió el PDF desde el navegador. El mensaje anterior recibido en Humano se conservó sin replay. Tras verificar la lectura se restauró Humano en el chat de prueba. El permiso por trámite permanece habilitado, pero Humano impide su ejecución. Las escrituras finales y la pasarela siguen apagadas; pagos cero.

El primer piloto recuperó un volante ya emitido y no acredita por sí mismo asignación o emisión automáticas. Tampoco se acredita una nueva prueba negativa con entrada auténtica posterior a restaurar Humano. Esta medición puntual no demuestra un SLA universal. La activación global para otros trámites y la resolución de vínculos ambiguos permanecen fuera de esta aceptación.

## Segundo piloto: asignación automática y confirmación natural

Por solicitud del titular se creó otra inscripción ficticia en SIIE Test con su teléfono autorizado. El recibo y su webhook se observaron sin repetir el formulario después de obtener el número. Se revisó el vínculo CRM, se corroboraron las referencias con SIIE y se confirmó un vínculo financiero propio HTTP200. El permiso del piloto anterior se desactivó, conservando sus operaciones. Tras autorización puntual se habilitaron sólo el nuevo trámite y temporalmente las escrituras Test; la pasarela siguió apagada.

Una entrada breve sobre nueva inscripción recibió el formulario y no inició operaciones financieras. Tras aclarar que ya estaba inscrito, la IA consultó SIIE y envió las dos opciones: contado 800.000 y financiado 880.000 con abono y tres cuotas de 220.000, según las fechas devueltas por Test. El proveedor confirmó lectura. El aspirante escribió «Financiado»; el agente asignó ese plan y el diario del trámite confirmó HTTP200, sin pulsar el botón manual de asignación.

La respuesta del aspirante «Sí, por favor» a la pregunta del volante reveló una confirmación repetida: el backend exigía la palabra volante/PDF en la entrada actual. La corrección permite una afirmación breve únicamente ante la pregunta exacta generada por la herramienta, aceptada por el canal y perteneciente al mismo snapshot financiero, revisión y epoch. La consulta considera el mensaje inmediatamente anterior; no salta mensajes humanos, entradas nuevas ni salidas no aceptadas. Una cita debe apuntar a esa misma salida y la pregunta debe tener menos de quince minutos. Cambios de trámite, plan, revisión, control, pregunta, identidad, cuenta o cita impiden usar ese sí como autorización. Se conservan las guardas de fuente, lease, baja, escritura e idempotencia. No se renuevan vínculos ni se habilitan pagos.

Las 30 regresiones nuevas cubren la continuación real del servicio con una afirmación vinculada, ausencia de POST ante preguntas ajenas, emisión única, citas divergentes, cambios de contexto/epoch, control humano, antigüedad y SQL portable. La corrección inicial de28469 quedó saludable a las 21:31:18 UTC y completó la actualización gradual a las 21:31:25. La variante combinada «sí, claro», observada en otra entrada anterior, también se incluyó en las comprobaciones. La versión final 881c3ea quedó saludable a las 21:40:39 UTC y completó su actualización a las 21:40:46; no hubo cambios nuevos de frontend.

En el corte anterior se esperaba una entrada posterior al despliegue; el apartado siguiente registra su resultado real. No se reejecutaron las entradas antiguas ni se emitió manualmente desde el panel. Las referencias permanecen en el protocolo privado.

## Segundo piloto completado: emisión y entrega automáticas

El participante volvió a escribir a las 22:27:16 UTC. La pregunta anterior tenía más de quince minutos, por lo que el agente renovó una vez la confirmación a las 22:28:42. La siguiente entrada auténtica, a las 22:29:28, afirmó «Sí, por favor» ante esa pregunta reciente. Esta vez el backend vinculó la afirmación al contexto financiero aceptado y el agente emitió el volante de la primera cuota. El diario nativo confirmó HTTP200 y conserva una sola operación de asignación y una de emisión para este trámite. No hubo otro formulario ni intervención manual para asignar, generar o adjuntar.

La salida IA con el PDF del abono de 220.000 pesos se creó a las 22:31:05 UTC; aproximadamente 97 segundos después de la afirmación válida. WhatsApp registró un solo intento y lectura a las 22:31:25. El titular también confirmó aquí que recibió el PDF. El motor observado fue OpenRouter / google/gemini-3.8-flash. Este resultado acredita, en ese piloto autorizado de Test, consulta de planes, elección expresa, asignación, emisión y entrega por la IA; no demuestra un SLA universal ni una habilitación general.

Al cerrar, la sesión activa solicitó autenticación reciente para guardar el apagado de escrituras. El titular la completó y el panel confirmó «Configuración guardada / Envíos finales desactivados». El chat de prueba quedó en Humano, verificado por su estado guardado. La recepción del webhook se conserva habilitada, el permiso del trámite nuevo permanece acotado y el del anterior sigue desactivado. La pasarela continúa apagada y no se realizaron pagos. No se acredita una nueva entrada de prueba negativa posterior al cambio a Humano.

Se reutilizó el backend 881c3ea ya desplegado; este cierre sólo actualiza documentación, evidencia agregada y grafo offline. Las 452 pruebas focalizadas anteriores no se presentan como una nueva ejecución. Las inscripciones y órdenes de otros pilotos permanecen separadas, con sus incidencias originales conservadas.

Fuentes: `backend/app/institutional/siie_agent.py`, `backend/app/institutional/siie_preicfes.py`, `backend/app/institutional/whatsapp_gemini.py`, `backend/app/institutional/grounded_replies.py` y `frontend/src/institution/SiiePreicfes.tsx`. Pruebas: `backend/tests/test_siie_agent.py` y `frontend/src/institution/SiiePreicfes.test.tsx`.

P23 conserva su aceptación pendiente; no se declara 100 % por una emisión desde el panel o por pruebas unitarias. Las aceptaciones anteriores de P13/P19/P21, P22 técnico 3/5 y comercial 0/5 y P24 0/6 se conservan. La evidencia agregada está en `artifacts/live/siie-agent-automation-20261201.json`. El grafo offline de este alcance conserva los snapshots históricos y no sustituye la memoria CRM.
