# PRE-ICFES: siguiente cuota tras pago confirmado — 2 de diciembre de 2026

## Resultado vigente: reensayo HTTPS de sólo lectura

Tras la actualización comunicada por SIIE, RinovaPlus consultó el mismo piloto con su clave configurada y su vínculo WhatsApp vigente, sin renovarlo. El entorno siguió siendo `https://siieplus.online/SIIEWebPlusTest/`. No se repitieron inscripción, asignación ni emisión; no se habilitaron escrituras, gestión por IA, pasarela ni pagos.

| Consulta del 2 de diciembre de 2026 (UTC) | Resultado nativo |
|---|---|
| PagoEstado, respuesta 23:35:38.355 | HTTP200; respuesta confirmada y estado `paid` del abono inicial |
| ConsultaOperacion por orderId, 23:36:04.388 | HTTP200; orden existente `issued`, validada para la misma asignación y siguiente cuota, 220.000 COP |
| ConsultaOperacion previa a descargar, 23:36:12.675 | HTTP200; descriptor revalidado, sin cambiar versión ni contexto |
| VolantePdf, 23:36:12.988 | HTTP200; `pdf_verified` a23:36:13.357 |

Son cuatro GET externos: una consulta de pago, dos de orden (la segunda es la revalidación de descarga) y una de PDF. El diario conserva la emisión anterior rechazada y la asignación/orden iniciales; esta consulta no adopta la orden externa ni concilia por sí sola el requestId rechazado. Referencias de inscripción, orden y trazas se conservan únicamente en el anexo privado.

El archivo descargado tiene **554.386 bytes y una página**. SHA-256 y versión de PDF validados por contrato: `d8dc955d15aad48dfa53e9e29fe114912fd0a3a5a530f7cb738e60cab4929e49`. El contenido extraído confirma el volante esperado, la primera de tres cuotas, el importe de220.000 pesos y vencimiento de pronto pago10/02/2027. El contrato exige que `pdf.version` sea igual al SHA-256; el consumidor utilizó esa versión devuelta por la consulta, reconsultó antes de descargar y verificó tipo, tamaño y hash. No se introdujo una versión a mano ni se bajaron guardas.

**Este reensayo confirma recuperación y descarga del PDF existente. No hubo envío nuevo por WhatsApp ni emisión automática nueva.** No prueba cómo se generó la orden externa, ni valida un POST posterior a la corrección, ni borra el incidente anterior `assignment_changed`. No hay defecto nuevo del consumidor observado en estas lecturas, por lo que no hubo cambio de código, nueva suite o redeploy de Rinova. Se conservaron los permisos apagados; la casilla local de revisión se desmarcó al terminar. Producción sigue reservada a P26.

## Resultado anterior a la corrección de SIIE

La prueba autorizada de Test sobre la inscripción existente de Soporte **confirmó el pago inicial y ejecutó una petición de la siguiente cuota por la IA**, sin repetir inscripción ni asignación. SIIE rechazó esa emisión con **HTTP409 / `assignment_changed`**. La conciliación posterior por GET respondió **HTTP404 / `operation_not_found`**. No se confirmó una nueva orden ni se descargó o envió un segundo PDF.

El agente respondió que el trámite requiere revisión; su mensaje quedó **Leído, un intento de envío, salida 16:46:27 Bogotá**. No se registró la hora exacta de lectura. Referencias privadas constan en el protocolo local, fuera de Git.

**Cierre guardado y releído antes del despliegue final:** permiso individual OFF, escrituras Test OFF, preparación general Test OFF, recepción ON, pasarela OFF y Soporte Humano. La consulta posterior funcionó con escrituras y permiso de IA apagados. Producción, Moodle y pagos no se activaron.

## Identidad y autorización

La identificación declarada y cotejada previamente vincula el chat a una inscripción corroborada. `PagoEstado.aspx` usa los cuatro IDs de esa inscripción, vínculo vigente, conversación, cuenta y orderId; el contrato no sustituye ese contexto por un documento o teléfono arbitrario.

La acción `enviar_siguiente_cuota` reconoce una petición expresa, incluida la formulación observada en Soporte, aunque el modelo omita la herramienta. Una imagen, cita, comprobante, «ya pagué» sola, hipótesis, negación o consulta de importe no autorizan una nueva emisión. El texto auténtico o una transcripción vinculada sí pueden contener la petición.

## Implementación

1. Consultar GET PagoEstado de la orden actual. Sólo `state=paid`, `paymentConfirmed=true`, COP, orderId coincidente y una base de verificación contable documentada permiten avanzar. Los campos opcionales de volante/importe deben corresponder a esa orden. Pendiente, parcial y revisión no emiten otro volante.
2. Elegir la siguiente cuota nativa de la misma asignación, por fecha y posición contractual. Dentro de la intención se comprueban pago fresco de máximo cinco minutos, cuota inmediata, mensaje auténtico, remitente, revisión, permiso y escrituras. No reasignar el plan ni repetir la inscripción; después de la última cuota no crear otro cargo.
3. Usar UUID estable por asignación/cuota y conservar el mensaje de origen en el diario cifrado. La misma entrada recupera su operación; un resultado incierto se concilia por GET y no se repite por POST. Preservar orden y pago anteriores en el historial; al aceptar la siguiente orden, retirar del estado actual el pago de la cuota previa.
4. Verificar PDF por tipo, longitud, SHA-256, versión y contexto. El texto de entrega usa concepto y vencimiento de la nueva cuota; no la llama abono inicial. La cola y las guardas Humano, No contactar, identidad, entorno y deduplicación se conservan.

El panel permite consultar una emisión rechazada aunque haya un volante previo, **sólo si corresponde al sucesor inmediato de ese volante pagado y la misma asignación**. El servidor calcula si es revisable. GET404 conserva el diario y la orden/pago anteriores y no habilita reemisión automática. Si GET devuelve una orden confirmada, debe coincidir con la intención original y preservar el historial.

## Evidencia nativa y despliegues

| Corte UTC del 2 de diciembre | Resultado observado |
|---|---|
| 21:24:58 / 21:25:06 | `090cbe2a` backend healthy / rollout completo; acción de siguiente cuota desplegada |
| 21:30:15.593 | PagoEstado HTTP200 externo rechazado por Rinova en `data.verificationBasis / literal_mismatch` |
| 21:39:06 / 21:39:14 | `371331dd` healthy / rollout; allowlist contractual de tres bases desplegada |
| 21:40:19.154 | GET PagoEstado aceptado; UI muestra `paid` |
| 21:46:23.237 | La herramienta IA confirma de nuevo PagoEstado HTTP200 |
| 21:46:24.262 → 21:46:24.829 | Un POST Volante; HTTP409 directo; código seguro `assignment_changed` a 21:46:24.830 |
| 22:03:19 / 22:03:27 | `8e8bfac8` backend healthy / rollout completo; frontend del mismo commit Finished/healthy/rollout completo |
| 22:06:53.432 | GET ConsultaOperacion original HTTP404 / `operation_not_found`; UI informa ausencia y conserva volante inicial |

La compatibilidad de PagoEstado se apoya en la actualización del proveedor [Rinova-P25.md](contracts/siie/20261202/Rinova-P25.md), encontrada en la carpeta de integración del titular. Documenta dos bases nuevas además de la histórica. Rinova acepta exactamente esas tres, sin reducir validación de estados, booleanos, importe, orderId o vínculo. Fue una incompatibilidad del consumidor respecto de esa actualización; no se atribuye a SIIE. Las instrucciones ajenas a este alcance no se ejecutaron.

La continuación recuperó desde Diagnósticos una sola entrada auténtica llegada durante Humano y sin operación IA. OpenRouter Flash completó el turno y la herramienta ejecutó la consulta y emisión. No se pulsaron botones manuales para asignar/generar un volante, ni se repitieron generaciones fallidas o envíos inciertos. La política general de nuevas inscripciones Test permaneció OFF. Al revocar el permiso, una revisión antigua fue resuelta consultando la versión vigente y guardando la revocación, sin sobreescribir el avance financiero.

## Validación

**565 pruebas backend focalizadas y 10 de interfaz pasan**, además de tipos, ESLint modificado, build institucional y Ruff E9/F. Cubren las tres bases documentadas, importes exactos sin redondear, pago pendiente/parcial/revisión, cuota final, fuente auténtica, Humano, pago desactualizado, salto de cuota, deduplicación, timeout tras efecto, recuperación por GET y preservación del volante pagado ante GET404. Sin pagos ni escrituras externas en esas pruebas.

Node local 22.16.0 frente al rango declarado 24; Coolify usa Node24 para el build real. Permanece el aviso histórico de tamaño de bundle. No se afirma suite global verde ni entrega nativa del PDF siguiente.

## Solicitud anterior al equipo SIIE (histórico)

SIIE debe cotejar `assignmentId` e `installmentId` de la petición original con la asignación vigente de esa misma inscripción. `assignment_changed` identifica la guarda que rechazó la petición, pero no demuestra qué referencia cambió ni quién debe actualizarla. Si registrar el pago cambia referencias o revisión, hace falta el contrato para recuperar el estado vigente por identidad/inscripción y vínculo, sin otro POST de asignación.

Para la referencia rechazada, GET404 no confirma ausencia de efectos parciales por sí solo ni autoriza reintentar el POST. SIIE debe conciliar la operación: si existe orden, devolverla por ConsultaOperacion con descriptor PDF; si no, confirmar ausencia de efectos e indicar el procedimiento seguro de reintento sobre la misma asignación. El texto privado listo para el equipo incluye inscripción, requestId y logs seguros, sin claves, firmas ni payload personal.

P25 conserva **22/32 operaciones observadas y 2/8 cierres**; no está completa. P26 continúa **0/8**, sin activar Producción. El grafo es procedencia offline y no modifica memoria CRM ni demuestra aceptación operativa.

## Entrega posterior solicitada por el titular

Tras el ensayo de sólo lectura, el titular pidió enviar el documento ya validado. Una salida humana con el PDF adjunto quedó Entregado a18:47Bogotá. El mensaje identifica la primera cuota posterior al abono y advierte que es Test y no debe pagarse. No hubo nueva emisión/asignación ni cambio del chat a IA. Esta entrega manual se distingue de la prueba automática pendiente. Véase [identificación flexible y campos compartidos](PREICFES_FLEXIBLE_IDENTITY_20261202.md).
