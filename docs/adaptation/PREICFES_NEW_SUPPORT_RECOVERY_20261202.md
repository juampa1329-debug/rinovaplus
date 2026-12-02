# Recuperación del piloto nuevo y auditoría — 2 de diciembre de 2026

El nuevo mensaje de Soporte creó un hilo distinto al archivado. La vista de memoria está vacía y no tiene identificación SIIE corroborada. La nota de voz posterior se interpretó como «Bright Faces»; la IA pidió aclaración. No acredita aceptación del flujo de PRE-ICFES.

Antes de enviar el formulario ficticio se intentó habilitar la preparación automática de Test. El guardado produjo un error de almacenamiento y la relectura confirmó la política desactivada. No se envió el formulario ni se crearon inscripciones, asignaciones, órdenes o pagos nuevos.

Se reprodujeron dos defectos con pruebas inicialmente rojas:

- Guardar la política invocaba la auditoría con `enabled`, campo no permitido por su contrato. Se usa el motivo fijo `enabled`/`disabled`, sin ampliar la lista de metadatos ni las autorizaciones. Dos casos HTTP ejecutan la auditoría real.
- La sincronización histórica de archivos de WhatsApp consultaba `MessageRoute.ConversationId`, columna inexistente. Se obtiene la conversación del mensaje unido. Tres casos ejecutan el SQL en un esquema mínimo e incluyen aislamiento por institución y cuenta.

Validación local: 320 pruebas focalizadas pasan; Ruff E9/F pasa. No es una suite global ni una confirmación de recuperación en producción. Los logs nativos mostraron reintentos repetidos de `attach_media` con SQLSTATE 42703 y un ValueError de almacenamiento; no demuestra por sí solo que ambos expliquen todas las respuestas detenidas.

Estado al preparar este cambio: pendiente publicar/desplegar y verificar cola real. Formulario Test preparado sin política aceptada ni envío; escrituras y política general OFF en la última lectura. La aprobación puntual del titular para este piloto se conserva. Producción SIIE, Moodle y pagos no activados. P25 y P26 conservan sus aceptaciones anteriores.

## Reensayo nativo y recuperación observados

El commit `2e28fc468b7e781d5fe7d22931f765480c906fc9` quedó publicado en trabajo y despliegue. El backend terminó en Coolify: healthy **19:42:53 UTC**, rollout completo **19:43:13 UTC**. La puesta en marcha permitió volver a proyectar entradas pendientes y se observaron varias generaciones confirmadas con OpenRouter Flash, seguidas de salidas automáticas. Una nota de voz real de las 14:29 Bogotá recibió audio de 16 segundos a las 14:42 y figuró **Entregado**. No hubo reenvío manual de esa respuesta. Esto acredita recuperación de casos observados, no una auditoría universal de toda la bandeja.

El guardado nativo corregido confirmó la política de preparación de **Test habilitada**, tras autenticación reciente. Se habilitaron temporalmente las escrituras según autorización puntual del titular; recepción ON, pasarela OFF. No se modificó la base productiva de SIIE.

Se preparó un registro ficticio G1 con un documento adjunto que dice «NO ES DOCUMENTO DE IDENTIDAD / NO MATRICULAR / NO PAGAR». La fecha escrita por automatización no se conservaba entre pasos: dos confirmaciones terminaron en validación local, sin estado Registrando ni recibo. Se corrigió con interacción nativa de fecha y se comprobó su persistencia al volver al primer paso. El siguiente envío mostró Registrando y un solo recibo nuevo de inscripción. No se volvió a enviar después del recibo.

El evento propio llegó a Rinova a las **14:47:52 Bogotá**. Sin usar Corroborar, Vincular ni Incorporar recibo del panel, el worker envió al chat nuevo el desafío que exige **tipo y número de documento**, con advertencia de Test/no pagar. El desafío figura **Leído**. El nuevo chat no tiene la identificación ni el trámite del archivado.

**Corte activo:** la verificación está esperando una respuesta auténtica de documento desde el WhatsApp del participante. Todavía no se acreditan elección, asignación, emisión ni PDF de este nuevo registro. Las referencias nominales se conservan en el protocolo privado. Escrituras y política de Test temporales ON mientras continúa el ensayo; es obligatorio apagarlas al terminar, cancelar o bloquearse. No inferir cierre final de este corte. P25/P26 conservan sus aceptaciones anteriores; pagos y Moodle permanecen en cero.

## Interrupción de control humano y reanudación revisada

Después del desafío entregado, el chat pasó a Humano y se observaron salidas nativas importadas de Meta. El worker pasó a revisión: no aceptó las entradas de documento en ese modo. El titular pidió devolverlo a IA y continuar. La UI confirmó IA; se solicitó apagar las escrituras mientras se revisa la continuación. Los números escritos por el participante no coinciden con el documento ficticio registrado: no se los debe asociar por inferencia.

Se reproduce un defecto de la reanudación administrativa explícita anterior a cualquier vínculo financiero: conservaba la clave del desafío emitido bajo el control anterior. Se corrige sólo cuando el motivo es Humano/cambio de historial, ya hay un desafío y no existe prueba aceptada ni flujo financiero. La revisión explícita avanza a un desafío distinto, máximo tres reanudaciones, y conserva las salidas previas. Repetir el webhook no reanuda nada. La identidad sigue exigiendo entrada auténtica posterior al desafío vigente; Humano, cuenta, destinatario, política y leases siguen comprobándose. No se cambian pruebas ni operaciones de un flujo financiero existente.

Tres regresiones de reanudación inicialmente rojas pasan; dos recorren el worker hasta su nueva solicitud de identidad. El conjunto focalizado previo al último ajuste del arnés dio 323 pruebas verdes; Ruff E9/F pasó. No equivale a continuidad nativa ni PDF de este nuevo registro. Falta publicar esta segunda corrección y reanudar el evento existente; no se repite la inscripción.

## Cierre nativo: identidad, contado y PDF por IA

La nueva versión `c31cfbca2f886d1dad82f78ef3f1ff47c83c2e2d` terminó saludable a las **20:02:20 UTC** y completó rollout a las **20:02:39 UTC**. La reanudación administrativa explícita del mismo evento fue necesaria después de Humano; no se repitió el formulario ni se modificaron las salidas anteriores. Por ello este ensayo **no se presenta como una corrida completa sin intervención del operador**. Sí acredita la preparación inicial desde webhook y la continuación automática posterior a la revisión.

El desafío nuevo se entregó a las 15:03 Bogotá. La entrada de ejemplo «CC 123456789» se rechazó por no coincidir con la inscripción, sin revelar el documento esperado. La entrada auténtica correcta de las **15:05** permitió corroborar identidad y guardar la identificación; las opciones quedaron entregadas a las **15:06:08** según el diario. El tipo documental continúa declarado; no se afirma que SIIE lo haya devuelto o verificado.

Aunque se propuso ensayar financiado, llegó la elección auténtica **«Quiero de contado»** a las 15:06. Se respetó esa elección. El diario nativo del trámite nuevo conserva **un vínculo WhatsApp, una asignación y una emisión, cada uno Confirmado / HTTP 200**. La cuota asignada es **MATRICULA por 800.000 pesos**. No se usaron los botones manuales de vínculo, asignación ni emisión.

La IA adjuntó automáticamente un PDF al chat nuevo a las **15:08:43 Bogotá**, con texto de contado y advertencia de Test/no pagar. Se observó un adjunto, **un intento** y estado **Leído** en diagnóstico e Inbox; el titular confirmó recepción. La fecha del registro no se presenta como hora exacta de lectura. Las referencias del evento, trabajo, operaciones y volante se conservan sólo en el protocolo privado. No se volvió a enviar, emitir, asignar ni inscribir después de la confirmación.

Cierre guardado y releído: **escrituras Test OFF, política automática Test OFF, recepción ON, pasarela OFF y chat de prueba Humano**. El permiso específico del trabajo queda conservado pero condicionado por la política revocada. SIIE Producción, pagos y Moodle no se activaron.

## Pendientes separados del resultado

- El catálogo financiero de Test devolvió vencimiento inicial **15 de diciembre de 2026**, mientras la información institucional entregada por el titular fija el 16. SIIE debe revisar su parametrización antes de Producción. Rinova conserva la cotización de su fuente y no cambia localmente sus fechas ni sus importes.
- El PDF correcto citó una reacción anterior en vez de la elección de contado. Se conserva como incidencia de selección visual de cita; no afecta la elección original verificada, la orden o el importe. Falta su corrección y reensayo específico.
- La transcripción inicial «Bright Faces» no fue corregida por estos commits. Requiere revisión de interpretación/nombres de programas; no confundirla con el fallo SQL que frenaba la proyección.
- P25 conserva su campaña **22/32 operaciones observadas y 2/8 cierres**; P26 conserva **0/8 aceptaciones productivas**. Esta prueba recuperada no sustituye las validaciones pendientes ni acredita todos los casos de la bandeja.
