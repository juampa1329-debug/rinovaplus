# PRE-ICFES: siguiente cuota tras pago confirmado — 2 de diciembre de 2026

## Resultado vigente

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

## Pendiente conjunto con SIIE

SIIE debe cotejar `assignmentId` e `installmentId` de la petición original con la asignación vigente de esa misma inscripción. `assignment_changed` identifica la guarda que rechazó la petición, pero no demuestra qué referencia cambió ni quién debe actualizarla. Si registrar el pago cambia referencias o revisión, hace falta el contrato para recuperar el estado vigente por identidad/inscripción y vínculo, sin otro POST de asignación.

Para la referencia rechazada, GET404 no confirma ausencia de efectos parciales por sí solo ni autoriza reintentar el POST. SIIE debe conciliar la operación: si existe orden, devolverla por ConsultaOperacion con descriptor PDF; si no, confirmar ausencia de efectos e indicar el procedimiento seguro de reintento sobre la misma asignación. El texto privado listo para el equipo incluye inscripción, requestId y logs seguros, sin claves, firmas ni payload personal.

P25 conserva **22/32 operaciones observadas y 2/8 cierres**; no está completa. P26 continúa **0/8**, sin activar Producción. El grafo es procedencia offline y no modifica memoria CRM ni demuestra aceptación operativa.
