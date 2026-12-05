# PRE-ICFES: inicio desde webhook y primer mensaje de WhatsApp

Estado: **código publicado y backend saludable; los dos pilotos continúan abiertos**. La aceptación nativa del primer mensaje natural sigue pendiente. Dos inscripciones ficticias nuevas recibidas en Test; no repetir formularios ni operaciones previas. El titular pidió conservar ambos chats hasta indicar **«test finalizado»**.

## Causa y comportamiento

Se retiraron recuperablemente dos contactos de prueba para liberar sus teléfonos y su contexto. En uno fue necesario separar primero una unificación reversible, con autenticación del administrador. Ambos quedaron en papelera, búsquedas del Inbox en cero, sin eliminar inscripciones, volantes, recibos o evidencia histórica de SIIE.

Después se enviaron dos formularios distintos, una única confirmación por teléfono, en `https://siieplus.online/SIIEWebPlusTest/PreIcfes/Inscripcion.html`. Datos ficticios, G1 y PDF «NO ES DOCUMENTO DE IDENTIDAD». Los dos recibos y sus webhooks se cotejaron en la UI con sus respectivos documento, teléfono y cuatro identificadores nativos; referencias en el protocolo privado. No se duplicó una inscripción para el segundo teléfono.

El webhook creó fichas CRM, pero no identidades WhatsApp activas: la eliminación anterior había retirado sus rutas. El receptor automático trataba tanto cero rutas como múltiples rutas como `siie_automation_recipient_ambiguous`; acababa en revisión. La recuperación por mensaje nuevo sólo se iniciaba con una petición de volante o una declaración de documento. Una primera entrada natural podía quedarse en el agente general. Que el formulario y el teléfono coincidan no crea por sí solo una ventana de servicio de WhatsApp.

La corrección conserva el inicio automático desde el webhook cuando ya existe una ruta única habilitada, atención IA y entrada auténtica reciente. No introduce una espera comercial adicional para ese desafío; conserva los ciclos normales del worker. Cuando no hay chat, el trámite queda **Esperando el primer mensaje de WhatsApp**; si la ventana no está abierta, **Esperando un mensaje nuevo para continuar por WhatsApp**. No se crean tareas de revisión ni se consulta repetidamente SIIE por esa espera inicial.

Al llegar una entrada auténtica, el backend busca una sola clasificación SIIE actual mediante el hash de teléfono ya existente y la ruta autenticada. Consulta acotada a dos candidatos, excluye fichas con teléfono liberado, coteja el teléfono original y el entorno. Si el formulario llegó antes que el chat, prepara el desafío sobre el mismo trabajo pendiente; no fusiona personas, transfiere la ficha académica ni entrega planes por la coincidencia de teléfono. Recupera también los rechazos anteriores de falta de ruta/ventana únicamente cuando no hubo salida, prueba de identidad, flujo financiero o cambio de política. No requiere una frase especial y no reenvía el webhook.

Si se usó otro teléfono, se conserva la ruta existente de declaración exacta de documento y vínculo aceptado por SIIE. La guía compartida al entregar el enlace indica: «Cuando termines, vuelve a este chat para confirmar tu documento y continuar». Un número solo no prueba CC o TI: se guarda como declaración pendiente, pregunta el tipo y coteja las dos entradas auténticas. Se mantiene el formato natural, sin imponer literalmente `CC número`. Ninguna imagen, cita, respuesta del modelo o dato manual del CRM se convierte en prueba de identidad.

La falta de una ventana no se resuelve fabricando mensajes entrantes o recuperando el contexto eliminado. Para iniciar contacto sin ventana hace falta una plantilla aprobada y su configuración correspondiente; este cambio no añade ni envía una plantilla nueva. Véase la [política oficial de WhatsApp, ventana y plantillas](https://business.whatsapp.com/policy).

## Guardas y alcance

Se conservan autenticación, entorno, política y su revisión, Humano, No contactar, ruta/cuenta/remitente, prueba de documento, controles antes de enviar, idempotencia, asignación expresa, reconciliación y estados financieros. Las rutas múltiples permanecen ambiguas. Una salida ya intentada o una operación financiera no se reinicia por un saludo. No hay cambio de reloj ni de `ignore_remote_clock`.

La preparación y las escrituras de Test se habilitaron con autorización puntual para este ensayo. Recepción ON, pasarela OFF y Producción sin activar. Al corte los dos trabajos nuevos requieren continuación desde sus respectivos WhatsApp; no hay nuevas asignaciones, órdenes o PDFs acreditados. El titular pidió mantener ambos chats para probar hasta «test finalizado»; no cerrarlos o retirarlos al finalizar sólo un paso. Los permisos temporales deberán apagarse al cerrar el ensayo.

## Validación

- Seis regresiones iniciales fallaron antes del cambio y pasaron después: primer mensaje natural y espera del worker, incluyendo recuperación de los rechazos de estos pilotos sin crear otro trabajo.
- **673 backend focalizadas pasan, una omitida**. Incluyen SIIE y ciclo de contactos; 126 de preparación, validación SQL mediante dialecto y AST PostgreSQL, identidad natural en dos mensajes, no asumir tipo, rutas múltiples, entorno/política, trabajos ya tocados, recibos y operaciones previas. Servicios externos simulados; no equivalen a un ensayo real del nuevo recorrido.
- **19 UI pasan**, tipos, ESLint modificado y build institucional aprobados. Node local 22 frente a 24 declarado; advertencia histórica de chunks grandes conservada.
- Ocho fallos por `admissions_context_limit` del conjunto de orientación se reprodujeron con la política original de HEAD y con la nueva; seis casos restantes pasan. No se declara suite global verde. La política nueva tiene **1331 caracteres frente a 1342 anteriores**, sin elevar límites ni reducir datos financieros.
- Sin DDL, modelos, precios, credenciales, pagos, Moodle, correos ni apagados históricos. P25 conserva 22/32 operaciones y 2/8 cierres; P26 conserva 0/8. El nuevo ensayo está abierto, no aceptado como flujo completo.

## Publicación y comprobación nativa

Código `65f7bcc34a86da39a09049f2d863b02a785385cf` publicado en las ramas de trabajo y despliegue, main conservada. Coolify `e4n7bu3jaob1y2xgc2coxsu8` Finished/Success, backend saludable el **4 de diciembre a las 19:01:44 Bogotá** (`2026-12-05T00:01:44Z`), rollout terminado19:01:50. Huella del módulo instalado cotejada con el archivo local: `87b7bebd30b0c2e3b804e0e4dbbc05f01c0a80ad34ef8b85a0e117a85151b2d7`. Interfaz recargada y política Test Habilitada, recepción y envíos revisados habilitados, pasarela desactivada, comprobados en la UI después del rollout. No se guardaron cambios adicionales de permisos. Falta la aceptación nativa del primer mensaje natural. Conservar las dos inscripciones/webhooks existentes y sus documentos ficticios, sin reinscribir para probar la corrección. Verificar desafío único, número solo seguido del tipo, opciones y elección expresa antes del PDF; no usar botones financieros manuales para acreditar automatización.


## Continuación observada y límites pendientes

Durante el despliegue, uno de los teléfonos abrió una conversación nueva, distinta de la retirada, y declaró su documento ficticio completo. El backend anterior pidió el tipo; tras su respuesta auténtica, entregó las opciones de pago con Leído. Se comprobó Abierta/IA y ausencia de las conversaciones anteriores en ese hilo. Esto acredita la continuación por documento y un vínculo preparado automáticamente, **no** el nuevo caso de primer saludo natural: se procesó antes del rollout. No se repitió la identidad ni se envió una respuesta manual para simular avance. Sigue pendiente la elección de plan y su PDF nuevo.

La pregunta de tipo fue redundante después de una declaración que ya incluía CC; conserva el desafío posterior de la implementación previa y no se afirma resuelta esa experiencia. Para una entrada de sólo número se mantienen la pregunta y el cotejo de las dos entradas. El segundo número no tenía chat nuevo en la última búsqueda; se solicitó un único «Hola» para comprobar que el código nuevo retome el evento existente sin exigir palabras específicas ni otro formulario.

La lista de preparación también mostró otra revisión del segundo evento; no se atribuye una causa sin su código. Un intento diagnóstico independiente de construir Settings con la ruta genérica fue rechazado por la guarda de destino SQL **antes de abrir una transacción o consultar datos**. No se alteró configuración ni se intentó saltar esa guarda. Se cotejó el archivo instalado con un comando puro sin Settings ni acceso a base de datos. Los recibos originales y los estados anteriores se conservan.

Los dos chats/trámites se mantienen disponibles para la prueba hasta «test finalizado». No hay en este corte un nuevo PDF, emisión, asignación o pago acreditados. La preparación y las escrituras temporales siguen autorizadas para Test durante el ensayo; Producción y pasarela permanecen desactivadas. No se amplían las aceptaciones P25/P26 por esta observación parcial.
