# Entregas de las 431 recuperaciones — 7 de diciembre de 2026

## Corte comprobado

Consulta nativa de RinovaPlus del **7 de diciembre de 2026 a las 19:21:22 Bogotá** (8Dic2026 00:21:22 UTC), limitada a los dos lotes registrados de 414 y 17 recuperaciones desde WhatsApp CBN 311. Las 431 ya fueron revalidadas: 430 cierres y un seguimiento de 36 horas, sin retenidas al recuperar ni pendientes de revalidación.

| Resultado | Cantidad |
|---|---:|
| Mensajes nuevos aceptados por Meta | 240 |
| Entregados, incluyendo los leídos | 216 |
| Leídos | 30 |
| Respuestas con referencia explícita al mensaje nuevo | 0 |
| Conversaciones detenidas por respuesta posterior | 3 |
| Contactos con nuevo envío aceptado | 240 |
| Contactos sin aceptación nueva, en cola de despacho | 175 |
| Contactos sin aceptación nueva, esperando fecha u horario | 16 |
| Trabajos de envío materializados en cola | 156 |
| Fallos de envío o entrega | 12 |
| Envíos inciertos | 0 |

Los 240 contactos con aceptación, los 175 en cola y los 16 en espera suman 431. Los 156 trabajos en cola son una unidad distinta y no se suman nuevamente. Los 12 fallos están incluidos entre los envíos aceptados, no son otros 12 contactos pendientes. Entregado incluye leído; una ausencia de respuesta no demuestra lectura. La aceptación no certifica entrega.

Las tres conversaciones con `campaign_response_received` se excluyeron al responder, pero no tienen una referencia autenticada directa al mensaje de cierre: no se afirman tres respuestas atribuibles al cierre. También consta una ejecución excluida por `no_contact`. Estas exclusiones pueden pertenecer a personas que ya recibieron un envío; no son categorías disjuntas para sumar a 431.

Las alertas del lote son 156 esperas `broadcast_cadence_wait`, 11 `provider_delivery_failed`, un `whatsapp_recipient_unreachable`, tres `campaign_response_received` y un `no_contact`. La espera de cadencia conserva los 30 segundos configurados; no es una caída del servicio. Los fallos del proveedor no se reintentaron manualmente.

## Informe de solo lectura

Se añadió `workspace/followup-recovery/delivery` y el botón «Consultar entregas de estos lotes» en el historial de recuperaciones del CRM. Requiere `crm.read` y `campaigns.manage`, limita institución, cuenta y lotes existentes, y no registra habilitaciones, modifica fichas ni crea mensajes.

El informe usa los ítems congelados y los resultados de recuperación para seleccionar sólo el paso pendiente revisado: paso interno 4 para cierres; pasos 2 y 4 para la recuperación de 36 horas y su cierre posterior. Las ejecuciones migradas conservan sus pasos antiguos; esos recibos históricos se excluyen. Se conservan todos los intentos inmutables y se deduplican los identificadores de cola. Las respuestas directas exigen referencia de mensaje, cuenta e identidad autenticadas. Las 431 recuperaciones admiten 432 pasos posibles porque una conserva 36 horas y cierre, sujetos a exclusiones futuras.

El primer corte comprobado a las 19:04:44 Bogotá fue 233 aceptados, 209 entregados, 26 leídos, 182 contactos en cola y 16 esperando horario. Se conserva como corte histórico; las cifras posteriores muestran avance, no un nuevo lote ni una segunda activación.

## Bloqueo del cambio de día UTC

Los registros del servidor mostraban repetidamente `23503`, origen `restore:61`, y `channel_queue_worker_retry_required`. La reserva liberada se trasladaba al nuevo día UTC antes de crear el padre `QuotaBucket`, infringiendo `FK_C11_63` y frenando al despachador. Se invirtió ese orden y se fijó un único día UTC para presupuesto, cupo y reserva dentro de la transacción. Sólo se reutilizan reservas cuyo intento pendiente fue detenido antes del proveedor; las aceptaciones, efectos inciertos y bajas siguen protegidos.

La corrección concurrente `f4a32afc` se integró mediante fusión normal `db2b2384`, conservando el informe `5d94c48f` y la regresión de ambos motores. El código backend de `db2b2384` coincide exactamente con `f4a32afc`. Coolify `221fg2gtllyqig3mnvvzclom` quedó healthy el 8Dic2026 a las 00:21:03 UTC (7Dic19:21:03 Bogotá) y completó el rollout a las 00:21:13 UTC. El despliegue anterior `7epphusbxrhdnpsulr66hv3t` falló su salud y fue revertido; no se presenta como exitoso.

La muestra más reciente de 100 líneas del contenedor corregido, hasta 00:21:28 UTC, no contiene `23503`, `restore:61`, `storage_error`, `failed_statement` ni `retry_required`. No es una garantía de ausencia futura ni un censo de todos los errores históricos. Los tiempos lentos de algunas consultas siguen visibles, sin acreditar un nuevo bloqueo fatal.

Pasaron 200 pruebas backend focalizadas después de la fusión, tres frontend, TypeScript, ESLint focalizado, Ruff F/E9 y build institucional; no se afirma suite global verde. Las ramas de trabajo y despliegue se publicaron sin force push y main quedó intacta. No hubo nuevas activaciones, renovaciones, reenvíos manuales, cambios de límites, DDL, precios, modelos ni escrituras académicas en esta comprobación. Los cambios concurrentes de PRE-ICFES se conservaron sin ejecutarlos desde esta tarea. Graphify conserva este corte agregado separado de la memoria comercial del CRM, sin nombres, teléfonos ni identificadores de destinatarios.
