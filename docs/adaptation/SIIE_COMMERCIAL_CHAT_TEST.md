# Piloto de volantes comerciales por chat

Una ruta permite probar Inglés y los demás programas del flujo comercial en el mismo Inbox. El piloto usa inscripciones ficticias existentes. Si se prueban dos programas con el mismo documento, SIIE devuelve los planes por inscripción y la persona elige un código de plan para cada una. Cada inscripción tiene su propia orden y PDF.

## Configuración en el backend

En Coolify, guarda `SIIE_COMMERCIAL_TEST_API_TOKEN` como variable privada de Runtime. Es la clave de SIIE Test. La ruta usa `https://siieplus.online/SIIEWebPlusTest/` y el contrato comercial de catálogos, consulta por documento, planes, asignación, emisión y descarga. La base general `SIIE_BASE_URL` sigue apuntando a Producción. La automatización comercial debe estar habilitada.

Rinova consulta `Commercial/ConsultarPlan.aspx` con `idEstudiante` e `idProgramaOfrecido` antes de asignar o emitir un volante. Usa la asignación cuyo programa y período coinciden. Si la cuota inicial tiene un volante único, lo recupera con `Commercial/VolantePdf.aspx`. El catálogo sólo se ofrece si SIIE confirma que el estudiante puede elegir un plan. La presencia de un volante confirma su emisión. El endpoint de consulta actual de Test no confirma pagos.

El flujo de Test delega la selección de la cuota pendiente a `Commercial/GenerarVolante.aspx` cuando el contacto pide la siguiente cuota. Envía los identificadores verificados del estudiante y la asignación. SIIE puede devolver el PDF de la misma cuota si sigue pendiente o seleccionar la siguiente. Rinova conserva el recibo y consulta el estado si una emisión queda sin confirmar. Si SIIE responde `plan_pagado`, informa que no encontró otra cuota pendiente. Cuando el plan viene sin detalle de cuotas, Rinova no acredita el pago de un volante concreto.

Se comprobó por HTTPS que la asignación Test `43882` devuelve `plan_pagado` y `detalles: null`. Las pruebas automatizadas cubren el reenvío de la misma cuota, el PDF de la siguiente y la recuperación tras una respuesta incierta. La comprobación de una cuota siguiente con datos completos de SIIE Test sigue pendiente.

El 16 de diciembre de 2026 se verificó la ruta en Test y se recibió un 404 HTML en SIIE Producción. La consulta se activa en Producción con `SIIE_COMMERCIAL_PLAN_LOOKUP_PRODUCTION=true` cuando SIIE publique la misma ruta y se confirme su contrato por HTTPS.

Configura `SIIE_COMMERCIAL_TEST_CHATS` como JSON de Runtime. Agrega una entrada por conversación. El identificador del contacto y el número de teléfono no sustituyen el ID de la conversación, de su integración de WhatsApp ni de su identidad verificada.

```json
{
  "<conversation-uuid>": {
    "integration": "<integration-uuid>",
    "identity": "<identity-uuid>",
    "expires_at": "<fecha-y-hora-ISO-8601-UTC>",
    "registration_ids": [101, 102],
    "document_sha256": "<sha256-del-tipo-y-documento-ficticios>"
  }
}
```

Las referencias del ejemplo son ilustrativas. Usa las de las inscripciones ficticias de Test, con un plazo de hasta 24 horas. Calcula SHA-256 sobre el texto `TIPO:NÚMERO`, con el tipo normalizado por el sistema y el número en mayúsculas. Para cédula de ciudadanía, el tipo es `CC`. El identificador privado del documento ficticio se verifica antes de consultar SIIE. El flujo conserva la verificación del remitente de WhatsApp.

Para un ensayo con una inscripción ficticia que carece de celular, el administrador puede añadir `"allow_test_document": true`. La autorización queda limitada a la inscripción nativa y al documento ficticio incluidos en la configuración, con la conversación, integración e identidad de WhatsApp verificadas por Rinova. La opción sólo se aplica en SIIE Test y no guarda teléfonos en la inscripción.

## Activación desde WhatsApp

El administrador habilita una sola vez los comandos para el hilo autorizado. Agrega a `SIIE_COMMERCIAL_TEST_CHATS` una entrada con estos campos y redespliega el backend. Conserva las demás entradas existentes.

```json
{
  "<conversation-uuid>": {
    "integration": "<integration-uuid>",
    "identity": "<identity-uuid>",
    "allow_test_document": true,
    "search_test_catalog": true,
    "chat_commands": true
  }
}
```

Para probar desde el 44, deja ese hilo abierto en modo IA en el Inbox. Envía **Activar modo Test** desde el WhatsApp del 44 a la línea institucional. Espera el mensaje **🧪 Modo Test activo** y luego envía el tipo y número usados en el formulario de SIIE Test. Rinova consulta las ofertas comerciales vigentes de Test. La misma cédula puede devolver varios programas, cada uno con sus propios planes. Cada nuevo documento invalida los códigos del documento anterior. Esta entrada admite ensayos con inscripciones de Test sin lista precargada.

Envía **Salir de modo Test** o **Test finalizado** para volver a Producción. La sesión también termina automáticamente a las dos horas. Las operaciones pendientes conservan el entorno y la generación con la que se encolaron. Cambiar de modo invalida una operación pendiente anterior. Quita la entrada y redespliega para retirar el permiso de usar los comandos.

## Ensayo con una autorización fija

1. Pide el volante desde el WhatsApp autorizado e indica el programa o los programas. Usa el documento ficticio con el que se llenó el formulario de Test.
2. Confirma un código de plan por programa después de que WhatsApp entregue las opciones. Rinova asigna el plan cuando corresponde y solicita o recupera el volante en Test.
3. Comprueba el nombre del programa, el valor que devuelve SIIE, el adjunto rotulado como prueba y el recibo de entrega. Si el volante ya existe, comprueba que se recupere la misma orden.
4. Al cerrar el piloto, elimina su entrada y redespliega. Una entrada vencida mantiene el chat fuera de la automatización mientras quede configurada. Los trabajos que nacieron en Test conservan su entorno y se bloquean si cambia el permiso.

## Contado de Aduanas en Test

Para Aduanas, oferta 1191 y período 129, CBN confirmó el vencimiento del 17 de diciembre de 2026. Si el catálogo de Test devuelve únicamente el plan 749 financiado, Rinova ofrece además un pago de contado por `valorOrdinario` cuando el abono inicial trae esa fecha. Para contado envía el mismo `idPlan` con un solo detalle, `MATRICULA`. Para financiado conserva los conceptos del catálogo `ABONO INICIAL`, `1/3 CUOTA`, `2/3 CUOTA` y `3/3 CUOTA`. Si SIIE publica un cronograma propio para contado, Rinova usa el catálogo.

Las pruebas con respuestas simuladas verifican la asignación, la descarga del PDF cuando coincide el importe y la detención ante un rechazo del concepto. La emisión real de esta variante depende de que SIIE confirme el detalle en una inscripción ficticia de la oferta 1191 sin plan asignado. En Producción la opción de contado conserva el importe del catálogo y espera un cronograma de pago único de SIIE.
