# Recuperación del piloto nuevo y auditoría — 2 de diciembre de 2026

El nuevo mensaje de Soporte creó un hilo distinto al archivado. La vista de memoria está vacía y no tiene identificación SIIE corroborada. La nota de voz posterior se interpretó como «Bright Faces»; la IA pidió aclaración. No acredita aceptación del flujo de PRE-ICFES.

Antes de enviar el formulario ficticio se intentó habilitar la preparación automática de Test. El guardado produjo un error de almacenamiento y la relectura confirmó la política desactivada. No se envió el formulario ni se crearon inscripciones, asignaciones, órdenes o pagos nuevos.

Se reprodujeron dos defectos con pruebas inicialmente rojas:

- Guardar la política invocaba la auditoría con `enabled`, campo no permitido por su contrato. Se usa el motivo fijo `enabled`/`disabled`, sin ampliar la lista de metadatos ni las autorizaciones. Dos casos HTTP ejecutan la auditoría real.
- La sincronización histórica de archivos de WhatsApp consultaba `MessageRoute.ConversationId`, columna inexistente. Se obtiene la conversación del mensaje unido. Tres casos ejecutan el SQL en un esquema mínimo e incluyen aislamiento por institución y cuenta.

Validación local: 320 pruebas focalizadas pasan; Ruff E9/F pasa. No es una suite global ni una confirmación de recuperación en producción. Los logs nativos mostraron reintentos repetidos de `attach_media` con SQLSTATE 42703 y un ValueError de almacenamiento; no demuestra por sí solo que ambos expliquen todas las respuestas detenidas.

Estado al preparar este cambio: pendiente publicar/desplegar y verificar cola real. Formulario Test preparado sin política aceptada ni envío; escrituras y política general OFF en la última lectura. La aprobación puntual del titular para este piloto se conserva. Producción SIIE, Moodle y pagos no activados. P25 y P26 conservan sus aceptaciones anteriores.
