# Anuncios, avisos de WhatsApp y continuidad — 3 de diciembre de 2026

## Alcance y resultados

Se corrigen tres situaciones distintas: referencias de anuncios descartadas al aparecer `unsupported`, avisos de mensajes eliminados y derivaciones a Humano en consultas rutinarias de un piloto financiero desactivado. Se añade el retorno configurable a IA tras una respuesta nueva desde WhatsApp Business. Los datos de programas, precios, fechas, modelos y consentimientos promocionales no se modifican.

### Anuncios y contenido no disponible

El recibo original autenticado de un caso no contiene texto ni referencia de anuncio; su diagnóstico estructural es `whatsapp_unsupported_unknown_text0_referral0_error131060`. No se reconstruye un anuncio ausente ni se atribuye ese código a una causa no documentada. Ese contacto recibió una aclaración humana del programa identificado por el titular y volvió a IA; el interés comercial quedó guardado sin asignación académica.

Un segundo caso sí conserva título, descripción y enlace del anuncio en el evento autenticado. Su tarjeta ya se observa dentro del chat. Antes, el borrador todavía pedía reenviar el contenido. La resolución comercial recupera la referencia del evento exacto con recibo verificado cuando falta en la proyección ExternalMessage: se observó nativamente el cambio del orientador al especialista de Electrónica, sin guardar interés ni asignar programa. El worker automático y el endpoint real de borradores institucionales tienen recorridos distintos; ambos reciben ahora la orientación sobre el aviso. El borrador utiliza una instrucción enlazada al contexto resuelto en el servidor, sin fabricar un mensaje del aspirante. El texto publicitario identifica el programa; precios y condiciones proceden del catálogo revisado.

La tarjeta muestra «Anuncio», título, descripción, enlace y miniatura sólo cuando existe una URL HTTPS de un CDN de Meta permitido. No consulta servidores arbitrarios, no inventa imágenes y no expone el identificador de clic al modelo ni al usuario. Una parte no disponible no invalida el texto legible ni la referencia auténtica. Si no existe ningún contexto, la IA pregunta brevemente por el programa en lugar de afirmar que recibió un archivo defectuoso.

La recuperación inicial de historial no está habilitada actualmente para la cuenta consultada: la UI exige un alta de coexistencia completada en Rinova durante las últimas 24 horas. No se desconectó ni reinscribió el número. Reintentar un webhook no garantiza obtener contenido que no venía en el recibo original.

### Mensajes eliminados

`revoke` se presenta como «Mensaje eliminado por el contacto» en entradas y «Mensaje eliminado» en salidas importadas. La vista previa usa el rótulo neutral. Es una presentación del evento: no borra mensajes históricos ni identifica por inferencia un mensaje original que el proveedor no haya relacionado. Las eliminaciones no generan un turno automático. Se observó nativamente una salida importada todavía con el marcador antiguo y se amplió la corrección para cubrirla.

### Soporte y consultas financieras con el piloto pausado

Los diagnósticos muestran derivaciones solicitadas por el modelo con texto vacío ante consultas de pago y siguiente cuota. No se atribuyen esos tres episodios a un cambio automático causado por una entrada de WhatsApp. La expresión «primera cuota» también podía recuperar Primera Infancia: se excluye ese falso referente sin impedir preguntas explícitas sobre ese programa.

Un contexto cerrado y acotado del mismo trámite permite explicar que el piloto Test está pausado, sin revelar sus datos financieros ni conceder herramientas. Se conserva la derivación cuando la persona pide un asesor o plantea una excepción. La recuperación administrativa sólo prepara una entrada auténtica reciente, del mismo hilo/cuenta/época, ya en IA, con una derivación sin texto y sin efecto financiero anterior; firma la revisión y usa una operación única. No reproduce envíos históricos ni habilita SIIE.

La recuperación de Soporte produjo una respuesta **Entregada a las 18:04 Bogotá** explicando que el piloto estaba pausado, sin confirmar pago ni generar otro volante. La cita visible apunta a un saludo anterior; esa presentación no demuestra que el mensaje financiero no se haya leído y queda separada del resultado de entrega. No se reenvió otro texto para corregir sólo esa cita.

### Retorno a IA tras respuesta desde el teléfono

En Ajustes → Inteligencia artificial quedó guardada y recargada la opción de pausar por una salida nativa nueva y volver a IA después de **2 horas desde la última respuesta**. El plazo es editable entre 1 y 168 horas. La opción conserva el valor por defecto desactivado para otras instalaciones; en esta institución quedó activada, revisión 43.

El temporizador cifrado usa el almacenamiento existente, sin DDL. Sólo una salida nueva de la app, ya proyectada y sin correspondencia con la propia cola de Rinova, puede armarlo. Un eco histórico, duplicado o anterior no lo renueva. Las pausas manuales, cierres, No contactar, una petición de atención humana o un cambio posterior de control impiden la reanudación. Al vencer, sólo prepara una consulta auténtica reciente que todavía no tenga operación; no envía una bienvenida sin petición pendiente. No concede permisos financieros ni reactiva campañas.

El plazo de dos horas está verificado en UI y en pruebas con reloj controlado. **No se ha observado aún un vencimiento nativo de dos horas**; no se presenta como aceptación real de ese recorrido. Una salida nativa puede provenir de una automatización configurada en WhatsApp Business; el evento no acredita por sí solo quién escribió físicamente.

### Cuota pendiente: devolver el volante existente

La herramienta de siguiente cuota consulta primero PagoEstado. Con `pending`, `paymentConfirmed=false`, orderId coincidente e importe confirmado cero o ausente, devuelve el PDF de la orden actual, verificando su descriptor. No realiza POST de Volante ni de Plan. Con `partial`, `requires_review`, contrato inconsistente o error de consulta, no avanza de cuota ni afirma un pago. Sólo `paid` confirmado permite intentar la cuota inmediata bajo las guardas vigentes.

La regresión verifica GET PagoEstado → GET VolantePdf y el mismo orderId/PDF, sin ninguna escritura financiera nueva. Una petición repetida de siguiente cuota no salta la cuota recién emitida que sigue pendiente.

En el piloto histórico de Soporte, la orden activa conservada era el abono pagado. El PDF de la primera cuota se recuperó aparte por orderId después del rechazo `assignment_changed`, sin adoptar aquella orden ni conciliar el requestId original. Dos lecturas nativas del resultado original devolvieron HTTP403 / `recipient_binding_required` (23:20:42.553 y 23:24:59.190 UTC). Con aprobación puntual del titular se renovó sólo el vínculo por un POST confirmado y se apagaron de nuevo las escrituras. El mismo GET original pasó a HTTP404 / `operation_not_found`; no acredita una orden ni permite repetir el POST.

Se incorpora una recuperación administrativa explícita por orderId para el volante ya existente. Requiere permiso `settings.webhooks.write`, autenticación reciente, revisión, versión vigente, el mismo entorno/remitente y ausencia de efecto incierto. Reconsulta la orden exacta y PagoEstado del predecesor; sólo admite la cuota inmediata de la misma asignación e importe. Conserva intacto el diario original y registra la revisión externa por separado. El caso incierto, sin pago confirmado, con remitente cambiado, cuota saltada o revisión obsoleta no modifica la ficha. No es una herramienta libre del modelo ni cambia el resultado histórico rechazado de SIIE.

La recuperación nativa confirmó GET de la orden y GET PagoEstado de su predecesor, ambos HTTP200; el servicio completó a las 23:42:15.823 UTC según el backend. La primera cuota existente quedó como orden actual y el diario original se conservó. Se habilitó temporalmente la gestión por IA sólo para ese piloto, con escrituras apagadas, a la espera de una petición nueva desde Soporte. Todavía no se acredita consulta automática del pago de la primera cuota ni devolución nueva del PDF. Referencias nominales y de órdenes permanecen en el anexo local; las pruebas aisladas no se toman como entrega.

## Validación y publicación

- 701 pruebas focalizadas de backend pasan; incluyen contratos HTTP, idempotencia, guardas de Humano, recuperación de órdenes, pagos y continuidad.
- 78 pruebas de frontend pasan; tipos, lint de archivos modificados y build Workspace completados. Build institucional anterior conservado. Node local 22 frente a 24 declarado y usado por Coolify; advertencia histórica del tamaño de bundle.
- Ruff E9/F63/F7/F82 y diff sin errores de espacios. La traducción de la nueva consulta SQL se valida con el parser PostgreSQL; no se ejecutó una base PostgreSQL aislada.
- No se declara suite global verde: sigue documentada la comparación extensa que devuelve contexto 413.
- Commits publicados: `fab3aac3`, `8a71ac2f`, `48b98ec2`, `ef24c921` y `0a5d72be`, ramas de trabajo y deploy, main intacta. Ver el artefacto para los cortes nativos de despliegue y verificaciones finales.

## Pendientes y guardas conservadas

Falta una petición nueva de Soporte para verificar nativamente PagoEstado de su primera cuota y devolución del mismo PDF por IA; también falta observar un vencimiento nativo del temporizador. La recuperación administrativa por consultas ya se observó en UI y logs. La renovación puntual del vínculo usó escrituras Test temporalmente y se volvieron a apagar; no se habilitaron política general, pasarela, Moodle ni Producción. Se conserva P25 en **22/32 operaciones con algún caso nativo y 2/8 cierres**, P26 en **0/8**. Ni este informe ni el grafo actualizan la memoria privada del CRM o acreditan aceptación productiva de SIIE.

Persisten avisos de consultas de base de datos lentas en rutas listing/anchor/eligible_job. No se modificaron límites, índices ni infraestructura dentro de esta corrección. La investigación de rendimiento conserva su fase y requiere medición específica. No se enviaron correos ni se programaron apagados históricos.
