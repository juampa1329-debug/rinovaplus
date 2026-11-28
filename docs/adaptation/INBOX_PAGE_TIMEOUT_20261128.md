# Inbox: página acotada y recuperación de fallos de lectura — 28 de noviembre de 2026

## Evidencia y alcance

El titular volvió a observar «No se pudo actualizar la bandeja. El servidor tardó demasiado o no pudo completar la consulta» con un listado anterior de 743 conversaciones. La captura no incluye la petición, su código HTTP ni su cuerpo, por lo que no permite identificar por sí sola el error remoto exacto. Ese texto corresponde al tratamiento de respuestas temporales de servidor del cliente, no a un límite de tokens del modelo.

En los logs nativos del backend integrado `8af3679`, anteriores a este arreglo, se observaron cuatro muestras de la sentencia `ae7d8c1dcddb`, source `listing:925`: 4615 ms a las14:40:36UTC, 4944 a las14:41:25, 4842 a las14:41:45 y 4487 a las14:41:55. Mediana4728,5ms, rango4487–4944ms; las transacciones registradas de esas muestras duraron6569,7811,6743 y6487ms. Son cuatro observaciones de SQL durante navegación administrativa, no latencia HTTP, p95, prueba de carga, CrUX ni una medición del error de la captura nueva. El 57014 de inactividad observado en el mismo arranque es un proceso distinto y no se presenta como arreglado aquí.

La inspección mostró que el listado calculaba SLA, cuenta receptora, última vista previa y metadatos del adjunto en el mismo SELECT que filtraba/ordenaba/paginaba el conjunto. Los filtros de pertenencia y la decoración podían compartir el mismo plan antes del límite. También faltaba recuperación de respuestas gateway sin JSON y, tras agotar la recuperación de almacenamiento, el polling volvía a iniciar otra ronda a los tres segundos. No se atribuye la captura a falta de RAM, índices o saldo sin evidencias adicionales.

## Corrección acotada

En PostgreSQL, sólo para Inbox, `workspace.listing` materializa primero los identificadores filtrados y ordenados de la página de 25 conversaciones. Las proyecciones de SLA, cuenta, vista previa y adjunto se calculan después, sobre esa página. Los criterios de búsqueda, institución, interlocutor, origen desde comentario, importados con respuesta real, asignación, estado, temperatura, SLA y riesgo permanecen antes de la frontera cuando determinan pertenencia. Total y selección conservan exactamente el mismo predicado y valores ligados. Orden `UpdatedAt DESC, ConversationId`, paginación y `livePages` conservados; CRM y SQL Server siguen su ruta anterior.

La lectura continúa en la transacción autorizada READ ONLY/REPEATABLE READ existente. No se añade caché compartida, índice, DDL, pool, permiso o SQL sin parámetros; no se amplían ni eliminan los timeouts. No se altera ninguna escritura, CAS, consentimiento, exclusión de campañas, control Humano o recibo de envío.

El coordinador del frontend admite respuestas502/503/504 `server_temporarily_unavailable` exclusivamente para el GET exacto `workspace/inbox`, además de los casos de almacenamiento conocidos. Comparte los intentos concurrentes por clave de credencial/ruta, conserva la consulta exacta y hace como máximo dos lecturas adicionales, tras1y3segundos. No recupera así otros GET,401/403 ni ningún POST. Sigue respetando429/Retry-After.

Si esa ronda aún falla, el polling de la misma búsqueda espera5,10,20y30segundos, con máximo30, en vez de iniciar otra ráfaga cada tres segundos. Se recupera automáticamente con la ventana activa, conserva sólo el último listado de la misma ruta y limpia el aviso tras una lectura válida. Cambiar de filtros mantiene el aislamiento por ruta; una respuesta tardía no reemplaza el hilo actual ni autoriza envíos. El aviso explica el reintento automático en vez de exigir recargar toda la aplicación.

## Validación

190 pruebas backend seleccionadas pasan, incluyendo diez pruebas de la frontera/paginación/permisos, SQL PostgreSQL parseado con el mapa operacional y los filtrosSLA/riesgo antes del límite, identidad real, navegación y operaciones existentes de CRM/SIIE. Tres fixtures de riesgo de P13, ya documentados por falta de mapa `crm_broadcast7.Attempt`, fueron excluidos explícitamente; no se afirma suite completa verde. La primera invocación nombró por error un archivo de pruebas inexistente y no ejecutó nada; se corrigió la selección antes del resultado190.

26 pruebas frontend seleccionadas pasan; incluyen502/503/504sinJSON, coalescencia, consulta exacta, no recuperación de otros endpoints/mutaciones/autorización,429 y conservación del listado743 durante el fallo seguida de recuperación sin recarga. TypeScript, ESLint modificado, Ruff E9/F y compilación institucional pasan. Bundle final1235,42kB/357,40gzip mantiene aviso histórico. Comprobaciones nativas posteriores se consignan al terminar en `artifacts/live/inbox-page-timeout-20261128.json`.

Después del despliegue5190f42, logs nativos muestran tres muestras de `46b4056b915b`, source `listing:962`:6133ms a15:28:07UTC,5467ms a15:28:10 y6178ms a15:28:54. Transacciones8225,7980y9110ms. No prueban una mejora real: son consultas durante arranque y navegación, sin parear filtros, temperatura del caché o concurrencia con la muestra anterior. Persistieron55P03 al tomar el bloqueo institucional de escritura y un aviso de reintento del worker durante el rollout. La corrección acota decoración y mejora recuperación, pero el listado continúa lento; no se marca P24 completa.

No hay todavía EXPLAIN/ANALYZE ni comparación HTTP antes/después sobre un snapshot representativo. La frontera de25 es una propiedad comprobada de la consulta; el ahorro real de tiempo y la estabilidad bajo varios operadores requieren observación posterior. No se promete que el servidor nunca pueda fallar ni que los costes por fila de riesgo, autenticación, recuento y conexión hayan quedado todos optimizados.

## Publicación y continuidad

Implementación67d1c42 sobre la documentación concurrente e2b1749, con8af3679 y el arreglo previo de stickers/derivación conservados; protección de despliegue gradual dc72699 publicada. Backend final5190f42 saludable15:31:47UTC/rollout15:32:14, frontendSuccess54s. Las lecturas nativas de listado, búsqueda y tres vistas finalizan sin alerta en el corte observado; las muestras SQL lentas y el alcance real quedan registrados en la evidencia. El titular devolvió el control del navegador y se retomó la comprobación de recepción del contacto solicitado.

P24 incorpora esta optimización acotada; sus seis aceptaciones globales permanecen pendientes y las demás fases conservan sus aceptaciones. Grafo offline actualizado desde fuentes completas y hashes, separado de memoria CRM y sin datos nominales. SIIE/volante siguen su piloto independiente, sin nuevas escrituras, pagos, mensajes, modelos, servicios, correo o apagado por este arreglo.
