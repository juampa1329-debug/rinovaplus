# Diecisiete cierres cancelados por autorización técnica vencida — 7 diciembre 2026

El titular pidió explicar por qué no había pendientes y si RinovaPlus estaba ejecutando los seguimientos por horas. Se restableció acceso al mismo navegador 2; pestañas actuales 1 CRM, 2 Mensajería y 3 Coolify. Esta consulta fue de diagnóstico: no renovó consentimientos, reinscribió personas, reanudó ejecuciones ni envió mensajes.

## Hallazgo nativo que resuelve la diferencia entre cortes

Los siete activadores siguen Activos: dos de beca, general consultivo, tres de avance y consultas 0202. La configuración del activador de Gastronomía pasó la comprobación nativa. Un activador activo no acredita que tenga pendientes elegibles ni que haya enviado un mensaje nuevo.

En Logística/Aduanas/Turismo v6, la consulta de todas las listas y versiones mostró los dos cierres del 8 de diciembre a la 01:07:29 y 01:38:09, ambos Cancelados por **Sin consentimiento vigente**. Coinciden con las dos fechas del primer corte documentado del 7 de diciembre. La vista En espera devolvió cero ejecuciones. En una traza, los pasos de mensajes 1 y 3 estaban Completados y la ejecución se detuvo el **7 de diciembre a las 10:01:40 Bogotá**, mientras esperaba el cierre.

En Gastronomía v6, se leyeron las quince filas con cierre el **8 de diciembre entre las 00:51:41 y las 02:14:33**, mismo número y rango documentados en el primer corte. Las quince están Canceladas por **Sin consentimiento vigente**. Una traza muestra mensajes anteriores completados y detención el **7 de diciembre a las 10:00:52 Bogotá**. No se extendió la causa a otras ejecuciones, fallos de entrega, bajas o avances.

La consulta de consentimiento de uno de los casos en WhatsApp · CBN confirmó **Estado Autorizado** y **vigencia 2026-12-07T15:00:00Z**, equivalente al 7 de diciembre a las 10:00 Bogotá. La etiqueta Autorizado conserva el estado del registro, pero su fecha ya pasó: no acredita autorización efectiva actual. No se verificó esa fecha exacta individualmente en las otras dieciséis fichas; su motivo nativo de detención sí se leyó.

Así se explica el cambio de diecisiete cierres abiertos a cero pendientes: las dos ejecuciones de Logística y las quince de Gastronomía con aquellas fechas quedaron canceladas por la protección de consentimiento. No significa que no existan prospectos que necesiten seguimiento. El historial de pasos confirma mensajes anteriores enviados; esos cierres cancelados no se enviarán con su estado actual.

## Incompatibilidad de configuración

`backend/app/institutional/broadcast_prospects.py`, ProspectSetup.bounded_setup, limita la habilitación de lotes a dos días. La interfaz BroadcastProspectSetup informa el mismo máximo. La secuencia autorizada tiene mensajes a las 8 y 36 horas y cierre a las 60 horas desde su origen, además de horario de silencio y cola. Dos días son 48 horas: una habilitación otorgada antes del envío puede vencer incluso antes del cierre de 60 horas. La protección está operando, pero las duraciones configuradas no cubren la secuencia prevista.

Esto no es una revocación nueva del destinatario ni prueba de un error de facturación, del límite de 10.000 de Meta o del modelo de IA. No se confunde la duración técnica introducida al importar con una comprobación legal de la duración real del consentimiento: se conserva su evidencia y no se inventa una nueva aceptación.

Propuesta de reparación, **sin ejecutar**: ajustar la vigencia operativa de las altas que participen en estas secuencias para que cubra el envío inicial, la cola, el horario permitido y el cierre de 60 horas. Para los diecisiete casos cancelados, revalidar fuente, autorización, bajas, avances, respuestas, control Humano y recibos; recuperar sólo los todavía aptos en el paso pendiente que corresponda, sin repetir los mensajes de 8/36 horas ni reintentar resultados inciertos. No renovar indiscriminadamente todos los contactos. La consulta actual pide explicación y la regla guardada conserva el máximo de dos días; no se alteró esa vigencia durante el diagnóstico.

## Servidor y despliegue

Coolify confirmó el despliegue `gyxqar2xvcjvgrevxuawaoot`, commit e4fe2099, **Finished**, contenedor saludable **2026-12-07 15:52:02 UTC** y rolling update completado **15:52:09 UTC** (10:52:02/10:52:09 Bogotá). Esta comprobación resuelve la confirmación de salud pendiente en INBOUND_REPLY_FOLLOWUP_FIX_20261207.md; no se lanzó otro redespliegue.

Los logs también mostraron transacciones lentas y contención PostgreSQL 55P03 en institution_lock. Esa observación no se presentó como causa de los diecisiete cierres: sus eventos nativos atribuyen la cancelación al consentimiento vencido. No se cambiaron locks, límites, servicios o configuración para ocultar el problema. La revisión de mensajes entrantes y clasificación global descrita anteriormente sigue pendiente por separado.

El informe y el grafo contienen sólo agregados y fechas. No se publican nombres, teléfonos, IDs de contactos o ejecuciones. La lectura no cambia los cortes históricos, autorizaciones, campañas anteriores, precios, modelos, DDL, SIIE ni pilotos.

<!-- EOF FOLLOWUP_EXPIRED_17_DIAGNOSIS_20261207 -->
