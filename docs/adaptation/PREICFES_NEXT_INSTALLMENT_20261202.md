# PRE-ICFES: siguiente cuota tras pago confirmado — 2 de diciembre de 2026

## Alcance

El titular solicita continuar el piloto de Soporte desde su petición auténtica del volante de la siguiente cuota. Indica que SIIE ya registra el pago. La consulta nativa inicial en Rinova devolvió `siie_finance_invalid_response`: todavía no se acredita pago confirmado ni un volante posterior. El chat permanece en Humano y las escrituras y la preparación Test siguen OFF; recepción ON y pasarela OFF. No se repitió formulario, asignación o emisión.

La identificación declarada y cotejada previamente vincula el chat a una inscripción corroborada. `PagoEstado.aspx` usa los cuatro IDs de esa inscripción, el vínculo vigente, la conversación, la cuenta y el orderId; su contrato no admite sustituirlos por un documento o un teléfono arbitrario. No se busca otro inscrito sólo por nombre o por una cédula escrita en un mensaje sin verificar.

## Implementación

La acción `enviar_siguiente_cuota` reconoce una petición expresa, incluida la formulación observada en Soporte, aunque el modelo omita la herramienta. Un comprobante, la frase «ya pagué» sola, una pregunta hipotética, una negación o una consulta de importe no autorizan una nueva emisión.

El backend consulta **GET PagoEstado** para la orden actual. Sólo `state=paid`, `paymentConfirmed=true`, COP, orderId coincidente y la base de verificación de recaudos nativos permiten avanzar. Un idVolante o importe confirmado que SIIE incluya deben ser coherentes con la orden. Pendiente, parcial y revisión dan una respuesta explícita sin generar otro volante. La confirmación no se infiere de OCR, del PDF, de texto del contacto ni de importes atribuidos sólo al plan.

Se elige únicamente la siguiente cuota nativa de la asignación existente, ordenada por fecha y posición contractual. Dentro de la transacción de intención se vuelven a comprobar el pago ligado a la orden, antigüedad máxima de cinco minutos, cuota inmediata, remitente, revisión, permiso y escrituras. No se reasigna el plan ni se repite la inscripción. Después de la última cuota no se crea otro cargo.

La emisión tiene UUID estable por asignación/cuota y se liga al mensaje auténtico de origen en el diario cifrado. Repetir esa entrada recupera su orden; una emisión incierta se concilia por GET y no se repite por POST. Se conserva el volante anterior y su evidencia de pago en el historial cifrado, además del diario de operaciones existente. El pago anterior se retira del estado de la nueva cuota para no mostrarla como pagada.

El PDF siguiente conserva la verificación de tipo, longitud, SHA-256, versión y contexto, y sale por la misma cola IA. Su texto identifica el concepto y vencimiento reales de la cuota, sin llamarla «abono inicial». Las guardas Humano, No contactar, identidad, entorno y deduplicación se conservan. No se registra ni ejecuta un pago y no se habilita la pasarela.

## Validación y pendiente nativo

**559 pruebas backend focalizadas pasan.** Incluyen transporte HTTP y diario real con estados contables sintéticos: pago confirmado, pendiente, parcial, revisión, última cuota, reenvío de la misma entrada, nuevo pedido con cuota aún impagada, timeout después de emisión, consulta de operación desconocida, interruptor OFF, pago desactualizado, salto de cuota y worker con modelo que omite la acción. No se usaron pagos ni escrituras externas para esas pruebas. No es una suite global ni acredita la entrega de un segundo PDF real.

Se preparó diagnóstico de `PagoEstado` por ruta fija de campo y código. No expone valores, datos personales, payload, claves o firmas. Las cantidades monetarias opcionales de esa respuesta se leen como pesos enteros exactos, incluidas serializaciones decimales matemáticamente enteras; no se redondean ni se admiten cadenas, booleanos o fracciones.

Falta desplegar este avance, repetir sólo GET PagoEstado sobre el mismo piloto y resolver el campo incompatible. Si SIIE confirma el pago válido, la prueba siguiente requiere reabrir temporalmente el alcance autorizado de Test y recibir una petición auténtica bajo IA; al terminar se apagarán de nuevo los permisos. No se marcará un pago manualmente para forzar el positivo. Producción sigue reservada a P26, 0/8; P25 conserva 22/32 operaciones observadas y 2/8 cierres.


## Corte nativo y actualización contractual

La implementación base `090cbe2a` quedó Finished/healthy a las **21:24:58 UTC**, rollout a las **21:25:06 UTC**. Una consulta posterior del piloto devolvió **HTTP 200 externo**, versión `20261127-catalogo-dinamico-v2`, y Rinova rechazó **`data.verificationBasis / literal_mismatch`** a las **21:30:15.593 UTC**. No se guardaron valores recibidos, payloads o secretos. Los logs estaban virtualizados: se leyó el final con Follow Logs; no era ausencia del evento. El archivo opcional de ejemplo no estaba configurado en ese contenedor.

En la carpeta de integración entregada por el titular se encontró **Rinova-P25.md**, que documenta dos bases nuevas y la histórica. Se conserva copia de esa fuente en `docs/adaptation/contracts/siie/20261202/Rinova-P25.md`. El consumidor ahora acepta exactamente las tres cadenas documentadas, manteniendo orderId, COP, estados admitidos, booleano de confirmación, vínculo y todas las demás guardas. No se aceptan bases arbitrarias. Las instrucciones de ese archivo sobre otros módulos no se ejecutaron por esta corrección puntual.

**562 pruebas backend focalizadas pasan**, incluidas las tres bases con emisión de la siguiente cuota mediante transporte HTTP sintético. Ruff E9/F pasa. La compatibilidad nueva queda preparada para publicar/reensayar; todavía no hay pago nativo aceptado ni segundo volante/PDF acreditados. No se atribuye el rechazo a SIIE: Rinova conservaba sólo la cadena histórica frente a la actualización documentada.


## Compatibilidad desplegada: pago nativo aceptado

`371331dd` quedó **Finished/healthy 21:39:06 UTC**, rollout **21:39:14 UTC**. Tras ese despliegue, el botón nativo Consultar estado de pago del mismo trámite devolvió **Estado informado por SIIE: paid**, sin modal de rechazo. El consumidor aceptó la respuesta con su contrato actualizado; no se registró ni alteró un pago desde Rinova. No se acredita un segundo volante todavía.

Escrituras y preparación Test permanecen OFF y Soporte sigue en Humano. Se solicitó confirmación puntual para renovar exclusivamente el permiso de ese trámite, activar temporalmente las escrituras y dejar que la IA continúe desde la petición auténtica pendiente. La política general de nuevas inscripciones no necesita habilitarse para ese permiso revisado individual. Producción y pasarela siguen OFF. Al terminar o detener el ensayo se apagarán permiso y escrituras y se restaurará Humano.


## Ensayo de continuación autorizado: rechazo de asignación en SIIE

El titular aprobó reabrir exclusivamente el trámite de Soporte. Se renovó su permiso individual revisado, se guardaron/releyeron las escrituras Test ON y se activó IA en ese único chat. La política general de nuevas inscripciones quedó OFF. Se recuperó una sola entrada auténtica de las 15:59:06 que había llegado durante Humano, mediante el control nativo de Diagnósticos. No se repitió una generación fallida ni un envío incierto.

OpenRouter Flash completó el turno. La herramienta consultó **PagoEstado HTTP200 confirmado a las 21:46:23.237 UTC**, preparó una intención durable y realizó **un POST Volante**. SIIE respondió **HTTP409 a las 21:46:24.829 UTC**, con código seguro **`assignment_changed`** a las 21:46:24.830 UTC. El diario guardó Rechazada/HTTP409. Esto identifica el rechazo; no demuestra qué referencia cambió ni quién debe actualizarla. La asignación y el volante iniciales se conservaron, y no se confirmó otra orden ni se obtuvo un PDF nuevo.

El agente informó al contacto que el trámite requiere revisión, citando su petición de la siguiente cuota. Esa salida quedó **Leído, un intento de envío, 16:46:27 Bogotá**. La hora corresponde al registro de salida; no se registró la hora exacta de lectura. No hubo silencio ni afirmación falsa de emisión. Referencias y números del piloto constan sólo en el protocolo privado local.

**Cierre nativo guardado y releído:** permiso individual OFF, escrituras Test OFF, política general Test OFF, recepción ON, pasarela OFF y Soporte Humano. La primera revocación detectó revisión antigua porque el agente había actualizado el trámite; se consultó la versión vigente y la revocación se guardó. No se sobreescribieron cambios financieros ni se repitió el POST. Producción, Moodle y pagos permanecieron sin activar.

El panel original impedía consultar el resultado de una emisión rechazada si había un volante previo. Se preparó una corrección de lectura: el backend habilita sólo el sucesor inmediato del volante pagado, con asignación/envío/entorno comprobados. GET de conciliación no repite POST. Si SIIE confirma la orden original se preservan volante/evidencia anteriores y se limpia el pago del estado de la nueva cuota; si no la encuentra se conserva todo sin autorizar reemisión. No se permite adoptar una cuota arbitraria ni sustituir otra orden de la misma cuota.

**565 backend focalizadas / 10 frontend / tipos / ESLint modificado / build institucional / Ruff E9F pasan.** Node local 22.16.0 frente a rango declarado 24; el build real usa Node24 en Coolify. El aviso de tamaño de bundle histórico permanece. No se presenta suite global verde. Falta publicar esta corrección de consulta y consultar la referencia original; no se habilitarán escrituras para hacerlo.

### Pendiente conjunto sobre la asignación

SIIE debe cotejar el `assignmentId` y el `installmentId` de la petición original con la asignación vigente de la misma inscripción. Si el registro del pago modifica esas referencias, aclarar el contrato para recuperar la asignación vigente por identidad/inscripción y vínculo, sin ejecutar otra asignación por POST. No basta con que PagoEstado indique paid para ignorar `assignment_changed`. Si ya existe una orden, recuperarla por la operación original; si no existe, confirmar la ausencia de efectos parciales y el procedimiento seguro de reintento. La continuidad hasta un segundo PDF real sigue pendiente.
