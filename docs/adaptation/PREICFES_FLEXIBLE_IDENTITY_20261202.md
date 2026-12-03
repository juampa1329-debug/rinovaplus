# PRE-ICFES: identificación flexible y campos compartidos — 2 de diciembre de 2026

## Implementación

La preparación ya no exige escribir literalmente «CC número». Acepta declaraciones directas como «mi cédula es…», «tarjeta de identidad…», abreviaturas con puntuación y números con separadores de miles. No interpreta preguntas, citas, imágenes ni una respuesta del modelo como prueba de identidad.

Si llega sólo el número en respuesta al desafío aceptado, lo conserva cifrado y pregunta el tipo. La respuesta «cédula», «es tarjeta de identidad», «TI» u otro tipo permitido se combina con el mensaje anterior del mismo remitente. Se vuelven a verificar ambas rutas, orden temporal, ventana24h y el documento del evento antes de conceder acceso. No se inventa el tipo ni se cuenta una aclaración de formato como un documento incorrecto. Las salidas nuevas conservan su propia intención y recibo; no se reintentan envíos inciertos.

Para una solicitud sin trabajo activo se intenta recuperar la inscripción del teléfono/contacto autenticado. Como alternativa se consulta el vínculo local del documento exacto de un evento recibido en el mismo entorno. No se hacen búsquedas difusas por nombre ni barridos de todos los documentos. Un WhatsApp distinto inicia otro desafío, sin trasladar la propiedad de la ficha original ni fusionar personas. Tras una prueba válida, se conserva una asociación adicional y se guarda tipo/número en la ficha actual. La autorización financiera sigue requiriendo el vínculo emitido por SIIE, bajo su contrato y con el número auténtico del remitente.

No se renuevan permisos completados o revocados del mismo chat, ni se elige una matrícula ambigua. Humano, baja, cuenta, entorno, revisión, política e idempotencia siguen controlando el recorrido. Una misma cuenta/nombre/teléfono no es por sí sola prueba documental.

## CRM e Inbox

Ambas vistas institucionales usan el mismo editor y el mismo registro cifrado por contacto canónico, ya existente. Se muestran **Tipo de identificación** y **Número de identificación** al abrir la ficha, con botón propio **Guardar identificación**. El guardado no envía el formulario exterior, no modifica matrícula ni concede acceso a SIIE. Requiere crm.write y revisión vigente; crm.read sólo permite lectura. Los contactos eliminados no exponen estos campos.

Una edición manual queda declarada. Sólo el recorrido de identidad con SIIE puede marcar el número como cotejado; el tipo permanece declarado por el contacto. Una identificación cotejada no se sustituye silenciosamente por una edición distinta. Los valores no se copian a metadata consultable, logs, grafos o prompts. No hay DDL ni columnas nuevas: se reutiliza el almacén privado existente.

## Entrega del volante existente

Por petición expresa del titular, el PDF validado de la primera cuota después del abono se adjuntó manualmente desde RinovaPlus al chat de Soporte ya vinculado. Una salida nueva a las18:47:55Bogotá quedó **Entregado, con un intento**, confirmado también en Diagnósticos. No se observó recibo de lectura de ese PDF; la marca Leído anterior pertenece a otro mensaje. Se mantuvo Humano y no se emitió otra orden ni se repitió la asignación. Es una entrega humana del documento de Test, no una aceptación de emisión/entrega automática nueva. Referencias nominales y documento permanecen en el protocolo privado.

## Verificación y límites

625 pruebas backend focalizadas y70 de interfaz pasan. Incluyen captura en dos mensajes, coincidencia exacta, teléfono distinto, preservación del dueño anterior, rechazo del vínculo remoto, permisos, revisión, estados, PDF, bajas y eliminación. Tipos, ESLint modificado, RuffE9/F y build institucional pasan; no se afirma suite global verde ni PostgreSQL aislado. Se corrigió una consulta DATEADD no soportada usando la forma de join ya traducida; no se cambió el traductor global. Dos pruebas de Workspace ya fallaban con el componente anterior: se completaron sus fixtures de endpoints existentes y se corrigió una expectativa obsoleta del aviso503, preservando las comprobaciones de borrador e idempotencia. Build localNode22 frente24 declarado; aviso histórico de bundle permanece.

Publicación y comprobación nativa terminadas: código `a6aeecf88f8b6fb756a54f016cdab60d13bcc666` en trabajo y deploy, main intacta. Backend `bvwnrderzejv0dh95xve3xe8` Finished/Success, saludable el3de diciembre a00:21:34UTC (2de diciembre19:21:34Bogotá) y rollout00:21:42UTC. El frontend publicado muestra los campos en las dos vistas. Tras Actualizar identificación, ambas habilitan los campos con revisión del backend nuevo y conservan el mismo contacto canónico, tipo y número previamente cotejados. No se guardó una identidad ficticia distinta ni se modificó la identificación vigente para probar la interfaz. No se abrió otro piloto ni se activaron escrituras, política general o permisos IA. Test y Producción conservan sus autorizaciones independientes. P25 22/32 y2/8; P26 0/8, sin activar Producción.

## Dependencia de SIIE para otro WhatsApp

El contrato actualmente conocido de Conversacion.aspx valida `trusted_crm_sender_attestation_and_siie_phone_match`. Rinova continúa exigiendo ese contrato y transmite el número real; no simula una coincidencia telefónica ni inventa otra base de verificación. La prueba aislada comprueba que un rechazo de SIIE impide consultar planes o habilitar un grant. Falta un ensayo real de otro WhatsApp y, si SIIE no lo admite, su procedimiento documentado para autorizar el nuevo vínculo o corregir el teléfono del formulario. La preparación local de ese recorrido no demuestra que el servidor SIIE ya lo acepte.

El cierre documental posterior no cambia código de producto ni requiere otro redeploy del backend. El recibo del adjunto manual se conserva separado de los pilotos automáticos. El grafo offline coteja los documentos y las33fuentes de código incluidas; no es memoria CRM ni aceptación universal de otra ruta financiera.
