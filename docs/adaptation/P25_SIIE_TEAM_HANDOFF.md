# P25 · Informe de pruebas y pendientes para el equipo SIIE

Corte: 1 de diciembre de 2026. Documento para compartir y actualizar durante P25. **La nueva campaña todavía no se ha ejecutado**: no hay una lista nueva de fallos reproducidos que deba atribuirse al servidor SIIE.

## Alcance acordado

Se probarán en SIIE Test las 32 operaciones de las 29 rutas enumeradas en `GUIA-PRUEBAS-API-SIIE-RINOVA.md`, más el webhook receptor y la entrega al chat de prueba como recorridos separados. **Omitir Inscripción Moodle y cualquier enrolamiento Moodle.** Esa ruta no figura en el inventario entregado; la inscripción normal CRM y la de PRE-ICFES sí se prueban. No se ejecutarán pagos ni se habilitará Producción en P25.

La [fase P25](P25_SIIE_API_VALIDATION.md) define casos y aceptación. La [fase P26](P26_PREICFES_PRODUCTION.md) reserva la futura automatización institucional y el paso a Producción. No repetir los registros, asignaciones ni órdenes de los pilotos anteriores para preparar esta campaña.

## Resultado propio ya comprobado

El piloto financiado reciente pasó con la clave de Rinova y su vínculo WhatsApp: evento recibido, corroboración, vínculo revisado, consulta de opciones, elección expresa, una asignación, una emisión HTTP200 y un PDF enviado por IA una sola vez al chat correcto. WhatsApp registró lectura y el participante confirmó recepción; cero pagos. El bucle de confirmación corta fue un defecto del consumidor Rinova, corregido y comprobado con una nueva afirmación reciente. No se solicita a SIIE corregirlo.

Este resultado no acredita todas las familias, negativos, contado automático, preparación general de identidad ni notificaciones automáticas tras cualquier inscripción. Las referencias concretas del piloto se facilitan sólo por el canal privado ya acordado.

## Preparación solicitada a SIIE antes de la corrida

| Punto | Qué necesitamos | Estado / responsable |
|---|---|---|
| Entorno y versión | Confirmar Test, build desplegado, rutas y permisos de la clave actual de Rinova. Conservar pasarela apagada | Pendiente de confirmar · SIIE |
| Fixtures de lectura | Período ofrecido e histórico; aspirante ficticio; inscripción/estudiante autorizados; conjuntos con más de una página; oferta completa y oferta incompleta | Pendiente de preparar · SIIE con Rinova |
| Seguimientos | Una fila ficticia creada por CRM para POST/PUT, revisión y recibo; una fila nativa protegida para el rechazo controlado | Pendiente de preparar · ambos |
| Inscripción/documentos | Catálogos, jornadas y requisitos coherentes; prueba con adjuntos sintéticos; modo de releer los efectos nativos | Pendiente de confirmar · SIIE |
| Oferta comercial completa | Facilitar una oferta utilizable y detallar los campos que hacen incompleta la otra. La guía declara `partial_offer` y flags de condiciones/requisitos | Pendiente de validar; no se afirma un fallo nuevo |
| Emisor del webhook | Confirmar si sigue emitiendo sólo `registration.created` del formulario público PRE-ICFES. No asumir eventos de inscripción CRM, aspirantes o documentos | Pendiente de confirmar · SIIE |
| Evidencia del productor | Permitir correlación privada de una operación con su recibo y efecto persistido. Ante error, código/campo y hora; sin claves ni datos personales en logs | Pendiente de preparar · ambos |

Una oferta parcial prevista por contrato no es por sí sola un fallo técnico: se registra **Bloqueado por configuración** si faltan datos/configuración para la prueba positiva. Sólo se pide corrección cuando el caso reproduce una desviación del contrato o una configuración necesaria pendiente.

## Ajustes de documentación y consumidor

La guía describe la automatización como pendiente, pero el piloto propio financiado ya pasó. También cita variables `SIIE_PREICFES_AUTOMATION_TEST_*` y archivos de automatización/entrega que no están en el consumidor actual. Rinova usa herramientas del agente, autorización revisada por trámite/entorno/remitente y la cola habitual del Inbox. **Rinova actualizará el mapeo; no deben agregar variables al servidor SIIE para simular compatibilidad con esos nombres.**

Si una operación falta en el panel o en el cliente, el bloqueo corresponde inicialmente a Rinova. Si falla autenticación, CSRF, permiso, entorno o vínculo, primero se identifica la capa responsable. Los rechazos históricos de otros pilotos conservan sus referencias y no se presentan como una regresión nueva por esta campaña.

## Informe final por familia

| Familia | Qué funcionó en P25 | Qué falló o bloqueó | Pendiente y responsable | Reensayo |
|---|---|---|---|---|
| Admisiones e historial | Pendiente de corrida | Sin fallo nuevo reproducido | Completar evidencia | Pendiente |
| Seguimientos POST/PUT | Pendiente de corrida | Sin fallo nuevo reproducido | Verificar consumidor y fixture | Pendiente |
| Catálogo comercial | Pendiente de corrida | Fuente parcial declarada por la guía, no revalidada | Probar completa/parcial y asignar responsable | Pendiente |
| Estudiantes y filtros | Pendiente de corrida | Sin fallo nuevo reproducido | Completar evidencia | Pendiente |
| Inscripción CRM/documentos | Pendiente de corrida | Sin fallo nuevo reproducido | Completar evidencia | Pendiente |
| Formulario público/webhook | Antecedente propio satisfactorio; P25 pendiente | Sin fallo nuevo reproducido | Positivos y negativos del emisor real | Pendiente |
| Finanzas/PDF por IA | Antecedente financiado satisfactorio; P25 pendiente | Sin fallo nuevo reproducido | Contado y negativos / conciliación | Pendiente |
| Estado contable/circuito cerrado | Pendiente de corrida | Sin fallo nuevo reproducido | Comprobar lectura y cierre; cero pagos | Pendiente |

## Ficha obligatoria de un fallo para SIIE

Completar una ficha por incidencia corroborada:

- Referencia de incidencia y estado: abierto, corregido, reensayo pendiente o cerrado.
- Entorno, build y hora exacta con zona horaria.
- Operación de la guía, método y ruta relativa.
- Precondiciones y fixture autorizado; referencias concretas sólo en anexo privado.
- Pasos reproducibles y resultado contractual esperado.
- HTTP, código seguro y campo/código de validación observado. Si es necesario, forma/tipos saneados de la respuesta; nunca cuerpos personales, claves, firmas o cookies.
- Efectos que quedaron guardados y qué confirmó el recibo o relectura.
- Responsable corroborado o pendiente de atribución; ajuste solicitado.
- Forma de reensayo seguro: conservar la intención original y conciliar antes de otra escritura.

Para un timeout/500 posterior a un POST financiero, solicitar conciliación de la misma referencia. Un 404 de consulta no basta para repetir el POST ni crear otra inscripción. Para fallos del formulario legacy sin UUID idempotente, corroborar el alta nativa antes de reintentar.

## Entrega y cierre

El informe final deberá conservar los positivos y los negativos correctos, listar los fallos y bloqueos sin esconderlos en un porcentaje y adjuntar el resultado del reensayo. Cada tarea tendrá responsable; los casos no ejecutados quedan pendientes, no aprobados.

Al cerrar: pasarela y escrituras finales apagadas, chat piloto en Humano y permisos temporales revisados; registrar explícitamente cualquier pendiente conservado. La finalización de P25 no activa Producción, Moodle ni pagos.
