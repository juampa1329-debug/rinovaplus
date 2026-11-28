# Inbox: remarketing e identidad de WhatsApp — 28 de noviembre de 2026

## Caso y diagnóstico

El titular informa una campaña de PRE-ICFES y una respuesta posterior que no aparece en Inbox. Las dos coincidencias históricas por nombre no muestran esa secuencia; no se usaron para enviar a un destinatario sin verificar. El titular aporta un usuario social y después indica nuevos mensajes desde el teléfono.

En el diagnóstico nativo se localizó un evento de mensaje de WhatsApp institucional a las10:01:39Bogotá del28Nov, con `provider_whatsapp_identity_conflict`; Canales → Actividad y recuperación muestra el texto «Hola». El titular confirma que es el contacto solicitado. El mensaje está retenido antes de su proyección en `crm.Message`: para ese evento, su ausencia no se explica por Gemini, tokens o por el filtro de remarketing. La cuenta sigue verificada y con recepción habilitada; otros recibos de WhatsApp fueron Procesados. No se afirma que cada intento nuevo del teléfono tenga ya un recibo identificado.

La comprobación anterior rechazaba cualquier conjunto de más de una ExternalIdentity asociada al par teléfono/identificador de usuario de WhatsApp. La primera corrección67d1c42 admite alias del mismo ContactId y ConversationId. La inspección nativa posterior confirmó que este caso concreto sí tenía dos fichas e hilos distintos: el historial antiguo y una ficha importada con la campaña de PRE-ICFES del25Nov16:00. El titular confirmó expresamente que ambas eran la misma persona. No se atribuye este caso al falso positivo de alias dentro de un único hilo.

## Resolución conservando identidad e historial

Se usó «Identidad y unificación reversible» del CRM: selección de la ficha principal, confirmación explícita, autenticación reciente y guardado nativo. Un primer intento con una revisión global antigua se rechazó sin guardar; tras consultar de nuevo se vinculó correctamente. La lectura final muestra dos registros vinculados y ofrece separarlos. No se trasladaron mensajes, documentos, IDs de SIIE, permisos, autorizaciones promocionales ni rutas de ExternalIdentity.

5190f42 extiende la resolución sólo a personas ya vinculadas con un Merge activo del CRM. La consulta sigue limitada a la misma institución/cuenta y un máximo de100alias; no oculta otro contexto detrás de TOP2. Todas las fichas candidatas deben resolver al mismo principal, y todos sus hilos deben seguir abiertos y en IA. Humano, espera o cierre en un hermano impiden esta selección. Una unión revertida o una tercera ficha no vinculada vuelve a exigir revisión. Se conserva el remitente exacto y su ConversationId; no se reescriben identidades ni historiales. La exclusión No contactar continúa evaluándose sobre la persona canónica por las guardas normales de respuesta y envío.

La recuperación nativa conserva firma, recibo cifrado, digest, normalizador, cuenta/ruta, revisión y deduplicación originales. La revisión en Canales sólo entrega nombres/enlaces a quien tenga settings.channels.read, inbox.read y el módulo activo. Muestra si se trata del mismo hilo, de fichas explícitamente vinculadas o de un conflicto aún sin resolver. Ver el nombre o un teléfono coincidente no es autorización para fusionar.

Se reprocesó una sola entrada auténtica: el «Hola» del28Nov10:01:39 pasó al hilo original de la campaña y apareció en el Inbox principal. No se creó otra conversación ni se repitió la campaña. La cola existente generó una respuesta automática OpenRouter/anthropic/claude-sonnet-4.6: un saludo con nombre, referencia a PRE-ICFES y ofrecimiento de ayuda con la inscripción. El Inbox y el diagnóstico nativos acreditan Entregado a las10:30:58Bogotá con un intento. Esa cita de respuesta es evidencia de la prueba, no una plantilla nueva. No hubo respuesta manual adicional y el hilo sigue en IA.

La bitácora permitió además identificar el saludo original del27Nov20:15:47 con el mismo conflicto. Se conserva sin reprocesar, porque el saludo nuevo ya recibió respuesta y no corresponde provocar otra generación tardía. No se afirma una incorporación exhaustiva de mensajes históricos retenidos.

## Bandeja de Remarketing

Nueva vista rápida «Remarketing» y filtros «Remarketing · sin respuesta» / «Remarketing · todas». Se basan en mensajes salientes con enlaces durables de campaña: Attempt del broadcast o Event `native_chat` de seguimiento CRM; esta segunda fuente sólo se consulta si existe en el mapa del perfil. No basta que un texto mencione un programa o que llegue un recibo/eco.

La vista sin respuesta conserva los hilos con una salida de campaña posterior a su última entrada. Al llegar una entrada real posterior, el mismo ConversationId deja esa vista pendiente y aparece en el Inbox principal; «todas» permite auditar el origen histórico. Una conversación que ya tenía entradas del contacto nunca se retira del Inbox principal sólo por recibir otra campaña. No se crean contactos ni hilos adicionales al cambiar de vista. La etiqueta pequeña «Remarketing» acompaña el origen y conserva la vista previa original y el actor de salida.

Esta bandeja permite consultar también destinatarios importados con un mensaje real de campaña, sin mezclar todos los preinscritos con la atención principal. Mantiene búsquedas, canal, estado, asignación y paginación; no activa IA, consentimientos, seguimientos ni envíos. Los recibos individuales siguen distinguiendo cola, intento, aceptación y entrega. La capacidad `remarketingViews` del backend habilita las opciones nuevas en el frontend sólo cuando el servidor las soporta, para no ofrecerlas antes durante un despliegue gradual. Esta capacidad no es un permiso nuevo.

## Pruebas y publicación

263 pruebas backend focalizadas de la primera entrega pasan: alias del mismo contexto, rechazo de otra persona/hilo/tercer contexto, límite, alcance de institución/cuenta, permisos de diagnóstico, promoción por respuesta real, no promoción por eco, conservación de conversaciones previas, lectura de campañas CRM y SQL PostgreSQL. La selección se solapa con las190pruebas de la mejora de carga. Las pruebas finales del frontend, tipos, lint y build se detallan en la evidencia; los dos fallos heredados de `institutionWorkspace.test.tsx` sobre mensajes de error siguen explícitos y no se cuenta la suite completa como verde.

La ampliación5190f42 pasa189regresiones focalizadas, incluidas seis nuevas sobre unión explícita, rutas, Humano, cierre y revisión. Las selecciones se solapan y no se suman como pruebas únicas. La última ejecución conjunta del frontend pasa27pruebas de lecturas, vistas y diagnóstico; tipos, ESLint modificado y Ruff pasan.

Implementación67d1c42, protección de despliegue dc72699 y vínculo revisado5190f42, publicadas en `deploy/coolify-rinovaplus`; main intacto. Backend67d1 `olz4lbnma3pzamfvm8tkityv` Success4m52s; dc72699 `lpntlhozdmporuxdmu4rqyvf` Success4m50s. Final5190f42 `fnyxqjl3lrlmllorsczjxzxc` saludable15:31:47UTC, rolloutcompleto15:32:14UTC,4m42s; readiness tuvo503transitorios y conservó su comprobación. Frontend5190f42 Success54s en el historial nativo. Detalle en `artifacts/live/inbox-remarketing-identities-20261128.json`.

Comprobación nativa final: Inbox principal749conversaciones en ese corte; búsqueda del contacto recuperado da una conversación, «Remarketing · sin respuesta» da cero y «Remarketing · todas» da una, con la etiqueta pequeña y vista previa de la respuesta automática. No son totales históricos de personas únicas ni entrega total de campañas. La lectura cambiante de actividad explica que los recuentos posteriores puedan variar.

Grafo offline de fuentes actualizado sin datos nominales, separado de la memoria CRM. No se cambia el motor, la voz, las fichas, los precios ni las aceptaciones de fase. Sin DDL/seeds/servicios/SIIEwrites/pagos/consentimientos nuevos. Supervisor30min no activado y sin correo/apagado por referencias históricas.
