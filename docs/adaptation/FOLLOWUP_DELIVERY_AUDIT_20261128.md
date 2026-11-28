# Entrega y listas de seguimiento — corte 28Nov2026, 10:23 Bogotá

Revisión solicitada por el titular: comprobar salidas, entrega, lectura, respuestas, personas por seguimiento y posibles errores que frenan la cola. Lectura nativa de Campañas y Runtime Logs de Coolify, sin cambiar configuración ni realizar envíos, pruebas o reintentos manuales. El corte se tomó durante una revisión con actividad concurrente; las cifras pueden seguir cambiando. La hora de cierre corresponde a15:23:16UTC/10:23:16America/Bogota.

## Métricas acumuladas observadas

| Flujo | Ejecuciones históricas | Intentos | Aceptados | Entregados | Leídos | Respuestas atribuibles | Fallidos | Inciertos |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| General consultivo | 453 | 392 | 389 | 384 | 179 | 2 | 2 | 2 |
| Beca Gastronomía | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Beca Logística, Aduanas y Turismo | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Interés confirmado | 2 | 1 | 1 | 1 | 1 | 0 | 0 | 0 |
| Formulario enviado | 31 | 25 | 25 | 25 | 7 | 1 | 0 | 0 |
| Formulario por verificar | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Son acumulados de todas las versiones de cada flujo, no personas únicas ni resultados de las55campañas del lote2026. «Aceptado» es confirmación del proveedor, distinta de entrega. Lectura está incluida en entrega, no se suma de nuevo. La atribución de respuesta requiere referencia del proveedor al mensaje de la misma persona/cuenta; no representa toda respuesta del Inbox ni una matrícula. Los estados aceptado/fallido no deben convertirse por resta en un conteo de pendientes: un intento puede registrar aceptación y luego fallo.

Suma aritmética de estas seis filas:415aceptados,410entregados,187leídos y3respuestas atribuibles. Es una suma de eventos/intentoshistóricos, no contactos únicos. Durante la revisión el general pasó de453ejecuciones/391intentos/387aceptados/383entregados/179leídos/2respuestas/1fallido/2inciertos al corte453/392/389/384/179/2/2/2. Hay progreso observado; no bloqueo total. No se atribuye a una sola operación manual ni a una recuperación técnica nueva.

## Listas actuales observadas

Con «Todos los estados» y una lista por mensaje, la interfaz muestra ejecuciones abiertas de la versión actual; «Todas las listas y versiones» incluye el histórico. Los filtros se consultaron secuencialmente, no constituyen una instantánea transaccional de personas únicas.

| Lista actual | Ejecuciones abiertas |
| --- | ---: |
| General · orientación8h | 57 |
| General · resolver duda36h | 137 |
| General · cierre60h | 0 |
| Interés confirmado · concretar siguiente paso | 1 |
| Formulario enviado · ayudar con el formulario | 6 |
| Formulario por verificar | 0 |
| Beca Gastronomía · todas las etapas | 0 |
| Beca Logística/Aduanas/Turismo · todas las etapas | 0 |

Los tres conteos generales suman194ejecuciones abiertas al consultar esas listas. Sumando los dos casos avanzados con pendientes se obtienen201ejecuciones listadas; no se acredita deduplicación de personas entre flujos con esa suma. Al inicio de la revisión las listas generales mostraron58/136/0; después57/137/0. Ambos cortes suman194, pero no se afirma que la misma persona haya causado toda la diferencia. Los195preservados por cada activación anterior eran otro corte y los mismos registros dos veces, no390personas. No se reactivaron cancelados históricos para recuperar esa cifra.

Los dos recorridos con beca siguen Activosv5 y sus activadoresActivosv3; generalActivo7 y casos avanzadosActivos3 observados en listado. Sus cero ejecuciones no demuestra inexistencia de posibles candidatos. La configuración exige una entrada real previa de la persona, consentimiento vigente y ausencia de respuesta posterior, avance, baja o Humano; no incluye automáticamente a todo importado que sólo recibió un primer broadcast. No se ampliaron estos filtros.

Se solicitó una sola vista nativa «Ver audiencia» de Gastronomía. Terminó con «El servidor tardó demasiado o no pudo completar la consulta. Tu configuración se conserva». Por tanto, el total de candidatos elegibles/no elegibles por programa no pudo verificarse en este corte. No presentar los cero inscritos como un conteo exhaustivo de audiencia elegible.

## Errores y límites de la revisión

Dos ejecuciones generales históricas con resultado incierto pertenecen av2/25Nov: se leyó un detalle con `provider unavailable` y detención posterior por `campaign version changed`,27Nov. Permanecen bloqueadas para evitar duplicados y no se reintentaron. El general mostró dos fallos definitivos: uno actualv7 por `whatsapp recipient unreachable` y otrov5/27Nov por `provider permission or request rejected`. Son casos de destinatario/proveedor, sin evidencia de que cada uno bloquee al resto.

Runtime Logs del contenedor `nwbyrdvtsfclmm6zyffjqjqp-20261128T143654` se revisó con500líneas y «Follow Logs». El componente virtualiza los registros: la primera vista de500líneas mostraba el inicio histórico; activar seguimiento permitió leer el extremo reciente. No contar sólo las filas visibles como total exhaustivo de errores.

Se observaron57014 en `source=inactivity:860` y `campaign_worker_retry_required` a15:14:47UTC/10:14:47Bogotá; la consulta se canceló cerca de8000ms. Lecturas de inactividad con transacción37,5s a15:16:04UTC y37,3s a15:17:41UTC también observadas. Hubo55P03 en `institution_lock`, escritura, a15:16:39UTC/10:16:39Bogotá (~3015ms). Consultas de listado de4,6–6,8s y transacciones mayores siguen apareciendo. Estos errores/esperas pueden cancelar o retrasar rondas del trabajador; no acreditan por sí solos ser la única causa de cero inscripciones con beca.

Coolify pasó de Running a Degraded durante la revisión y mostraba dos despliegues en actividad; no se iniciaron, cancelaron ni alteraron desde este trabajo. No atribuir ese despliegue concurrente a este diagnóstico ni declarar caída total: métricas generales avanzaron durante la misma revisión. La vista de audiencia sí falló por tiempo agotado. No se hizo un nuevo diagnóstico de facturación Meta; estos registros no prueban falta de saldo o rechazo global de plantillas.

Se conserva evidencia agregada en `artifacts/live/followup-delivery-audit-20261128.json` y fuentes del grafo offline. Sin datos nominales, teléfonos, contenido privado de conversaciones o credenciales. Sin cambios de código de aplicación, DDL/seeds/servicios, SIIEwrites, modelos, consentimientos, permisos, campañas o cadencia. No se repitió suite de aplicación por una lectura; no se acredita reparación de rendimiento ni se garantiza el horario de futuras entregas.
