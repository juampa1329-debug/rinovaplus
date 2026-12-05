# PRE-ICFES: chat activo, identidad natural y mensajes de pago

Estado: **flujo financiado automático observado en Test; formato de dos bloques publicado y backend saludable**. No activa SIIE Producción ni acredita un pago. Los pilotos anteriores siguen abiertos hasta «test finalizado».

## Ensayo con chat antes del formulario

Se retiraron recuperablemente las cinco fichas del teléfono de prueba en otras cuentas, con revisión individual y contraseña; la búsqueda quedó en cero. No se borraron órdenes o inscripciones SIIE. Una entrada auténtica posterior creó un hilo nuevo, en IA y sin identificación anterior. El agente compartió el enlace comercial de Producción; no se cambió ese enlace global por un ensayo.

Tras confirmar ese chat y con aprobación puntual del acuerdo, se envió una sola inscripción ficticia G1 en el formulario Test. Se cotejaron recibo, teléfono, documento y los cuatro identificadores nativos del webhook. Referencias en el protocolo privado, no en memoria comercial.

El webhook se recibió el **4 de diciembre a las 19:29:16 Bogotá**. El mismo chat recibió el desafío automático con **Leído, un intento, 19:29:26**. No hubo otra entrada del usuario tras enviar el formulario ni botones manuales de corroboración, vínculo, asignación o emisión. Relectura del diario: vínculo, asignación y emisión confirmados con HTTP 200; no se reejecutaron.

Número solo → pregunta por tipo **Leída 19:30:50**, sin inferir CC/TI ni repetir el número. Tipo natural «Cédula» → opciones de pago **Leídas 19:31:15**. Elección auténtica «Financiado» → PDF del abono inicial por **$220.000 COP, Leído 19:33:11, un intento**. Se observó un único adjunto en el hilo nuevo. El tipo figura declarado y el número cotejado con SIIE en la ficha. La selección sigue requiriendo texto original inequívoco.

La consulta de Diagnósticos en caliente permaneció visualmente pendiente tras actualizar; una recarga mostró la finalización y el recibo reales. No se atribuye esa demora visual a falta de envío ni se reintentó. Queda por investigar esa actualización dentro de P24; no es una aceptación nueva de latencia.

Se enviaron a petición del titular tres muestras humanas de los textos del volante (todas Leídas) y una muestra de contado/financiado (Entregada). Se rotularon Test, sin pagos ni segundo PDF. El chat se devolvió a IA después de cada muestra. Son vistas de redacción, no nuevas operaciones o cotizaciones aceptadas.

## Estructura determinista y datos de SIIE

La plantilla de identidad y opciones usa **dos bloques**, emojis, importes COP y fechas legibles. A petición del titular se acortó la primera muestra: confirmación breve junto a contado; financiado con sus vencimientos y la instrucción para responder al final, sin párrafos adicionales ni repetir el total de contado. Los importes, conceptos y vencimientos proceden de la cotización vigente. Contado siempre es opción 1 y financiado opción 2, incluso si SIIE devuelve otro orden. También se entienden «opción 1», «opción 2», «plan A», «plan B» y las expresiones naturales anteriores; una pregunta, condición, negación, cita, audio transcrito o letra suelta no elige un plan.

Un número sólo se ejecuta si el backend conserva ese mensaje de opciones numeradas para la misma inscripción y modalidad, aceptado por el canal, inmediatamente anterior, dentro de treinta minutos y de la misma época de control. Los mensajes antiguos sin numeración no adquieren ese permiso. Se conservan revisión del entorno, identidad, Humano, No contactar, cotización vigente, idempotencia y conciliación. No se modifican ni reenvían las opciones antiguas ya entregadas.

Al entregar un volante real, el backend prepara un grupo ordenado:

1. Texto breve del volante con un único PDF.
2. Davivienda, efectivo en el banco, puntos de Buenavista/Las Olas e impresión láser.
3. Sede de la avenida del Libertador: únicamente tarjetas débito/crédito; efectivo sólo en el banco.

Son instrucciones confirmadas por el titular el 4 de diciembre. No se inventan horarios, datos de recaudo, enlaces de pago ni procedimiento para enviar comprobantes. Los agentes generales y especialistas heredan la misma orientación compartida. El importe no se escribe en la plantilla y la emisión no acredita pago.

Los dos textos adicionales no adjuntan otro PDF, esperan la aceptación de la parte anterior y revalidan remitente, contexto, control y autorización financiera. Las notas de voz conservan su recorrido anterior. En Test el envío automático conserva sólo PDF y advertencia de no pagar; las indicaciones bancarias reales no se añaden al ensayo.

## Comprobaciones y límites

- **835 backend focalizadas pasan, una omitida**, incluyendo guardas SIIE, identidad natural, orden de entregas y continuidad. Nuevos casos reproducidos en rojo antes del cambio; luego verdes. No servicios externos en estas pruebas.
- Opciones 1/2 y A/B, preguntas/negaciones/citas, falta de mensaje numerado, entrega pendiente, cambio de época, catálogo en orden inverso, importe/vencimiento inalterados, asignación y emisión idempotentes cubiertos.
- Worker real ejercitado con PDF y dos textos: un adjunto, tres partes; reejecución sin duplicar y modo Humano bloqueando la salida. Compatibilidad con salidas anteriores de una sola parte preservada.
- Ruff E9/F aprobado. Ocho fallos de `admissions_context_limit` de orientación se reprodujeron con ambos módulos originales de HEAD ejecutados en memoria: mismos ocho fallos y seis casos que pasan. No se declara suite global verde. Política compartida 1411 frente 1408 caracteres; política de pagos 2795 frente 2787. Sin elevar límites.
- No nueva prueba negativa de documento en el chat real. El código existente rechaza números distintos, pide corregir y deriva tras tres intentos completos fallidos; tipo declarado no equivale a cotejo del tipo en SIIE.
- P25 conserva **22/32 operaciones y 2/8 cierres**; P26 conserva **0/8**. La evidencia del ensayo respalda el recorrido, sin aceptar la habilitación general de Producción.

## Publicación y siguientes pasos

Código `9b217fd7` y ajuste compacto `6439aae6acd0e8cee6c26344d8c089dba58cf174` publicados en trabajo y despliegue; main intacta. Último despliegue Coolify `jp2298sytdimg3yby15ob0ex` Finished/Success; backend saludable **4 de diciembre a las 19:57:58 Bogotá** (`2026-12-05T00:57:58Z`) y rollout finalizado **19:58:04**. Las seis huellas de los módulos modificados se cotejaron en el contenedor activo con los archivos locales; sin leer configuración, credenciales o base de datos. Una entrada parcial al terminal dio error de sintaxis sin ejecutar Python; el comando simple de sólo lectura posterior confirmó las seis huellas. No se modificó el contenedor manualmente.

La elección por números tiene validación aislada; no se afirma aceptación nativa de ese formato nuevo con una asignación real. El PDF del ensayo anterior pertenece al código ya desplegado antes de este cambio. No repetir inscripción, asignación, emisión o envío para simular esa aceptación. Las muestras enviadas al teléfono son la versión larga anterior a la última petición de acortar; el formato final quedó comprobado en código y pruebas, sin enviar otra muestra no solicitada.

La preparación automática de Test y sus escrituras permanecen temporalmente autorizadas durante el ensayo; recepción ON, pasarela y SIIE Producción OFF. `ignore_remote_clock` de Test permanece vigente. Apagar los permisos temporales al cierre explícito del ensayo, sin alterar la excepción temporal permanente.
