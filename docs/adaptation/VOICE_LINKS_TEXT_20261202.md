# Notas de voz con enlaces separados en texto — 2 de diciembre de 2026

## Cambio solicitado y causa

El titular exige que todos los enlaces se puedan abrir: una nota de voz explica la información y los enlaces se envían por texto. El worker institucional convertía la respuesta completa en una nota, incluida su URL, y elegía un único mensaje de audio. Dos regresiones del worker reprodujeron el envío de la URL al generador de voz antes de la corrección.

Se separan las direcciones determinísticamente antes de ElevenLabs, sin otra inferencia ni consulta externa. La información conserva cifras y condiciones; cada dirección única conserva ruta, parámetros y fragmento en un texto acompañante. Se reconocen enlaces HTTP/HTTPS, dominios, www, direcciones con esquema y enlaces Markdown. Las etiquetas Markdown siguen siendo información hablable; los enlaces no se deletrean.

La misma operación persistida prepara una nota y después el texto de enlaces. El adjunto se vincula una sola vez a la parte de audio. El texto no reutiliza el archivo; su autorización comprueba la parte guardada y la configuración de voz del grupo. Se conserva la espera hasta la aceptación de la parte anterior, la separación temporal, el control Humano, la baja y las fronteras de historial/contexto. No se reintentan envíos inciertos ni se reenvían mensajes anteriores.

Una respuesta que sólo contenga un enlace se envía en texto sin reservar síntesis. Si la síntesis falla, el worker conserva la respuesta completa original en texto, con sus enlaces. Una guarda adicional impide reservar o llamar a ElevenLabs con una dirección que no haya sido separada. La respuesta original completa queda en `generated_text`; la ficha conversacional muestra el contenido de cada parte real. La orientación del prompt acompaña la regla; el envío no depende de que el modelo obedezca el estilo.

El cambio cubre las notas automáticas del worker institucional, compartido por los especialistas. Actualmente ese generador entrega voz por WhatsApp; Instagram y Messenger siguen enviando texto. Las muestras administrativas de voz y el simulador independiente no envían mensajes al cliente y conservan su comportamiento. El PDF financiero conserva su camino de documento y no se convierte en audio.

## Comprobación

- Dos pruebas del worker rojas por URL enviada a TTS pasaron después del cambio. Se probaron audio + enlace, fallo de síntesis + texto completo y respuesta sólo enlace.
- Se verificaron múltiples direcciones, etiquetas Markdown, paréntesis de URL, parámetros/fracciones de consulta, dominios, contactos y ubicaciones con esquema; no se confunden importes, niveles o archivos sueltos con enlaces.
- La autorización real del worker probó audio y texto, la espera de aceptación y el bloqueo de ambas partes en Humano. Se rechazó adjuntar audio al texto u omitirlo en la nota, y se comprobó compatibilidad de operaciones antiguas.
- **467 pruebas backend focalizadas pasan; 1 omitida.** Dos fixtures antiguos de recepción de medios se actualizaron para representar explícitamente una identidad viva, sin papelera; el fallo era `Cursor.description` en la dependencia añadida anteriormente, no un rechazo del proveedor. No se presenta una suite global verde.
- Ruff E9/F pasa en los archivos modificados. Sin cambios frontend, precios, modelos activos, credenciales ni operaciones SIIE nuevas.

## Publicación y límites

Publicado en las ramas de trabajo y despliegue, main intacta. Backend `ad5614e4` desplegado por Coolify: Finished, healthy a las 21:09:32 UTC y rollout completado a las 21:09:48 UTC. Sigue pendiente una prueba de audio real con enlace tras este cambio. No se consumió ElevenLabs ni se envió WhatsApp para estas pruebas locales. La observación nativa posterior debe confirmar recepción de la nota y texto pulsable; los dobles de proveedor no acreditan entrega real.

El piloto financiado previo permanece cerrado: escrituras y preparación Test OFF, recepción ON, pasarela OFF y Soporte en Humano tras su PDF leído. P25 mantiene 22/32 operaciones observadas y 2/8 cierres; P26 Producción mantiene 0/8. Ninguna aceptación histórica se amplía por esta corrección. No se ejecutan correos ni apagados históricos.
