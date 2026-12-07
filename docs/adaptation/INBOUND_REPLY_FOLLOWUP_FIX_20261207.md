# Respuestas entrantes, clasificación y límites — 7 diciembre 2026

## Diagnóstico comprobado

El titular pidió revisar consultas sin respuesta, actualizar las fichas según la conversación y preparar los seguimientos que correspondan, sin bajas, avances, intervención humana indebida ni mensajes repetidos. También preguntó por facturación de los remitentes 4060/0202 y por un supuesto límite de 10.000 en el remitente habitual de campañas.

Son incidencias distintas. En Admisiones CBN 2 (4060), un intento de respuesta recibió `whatsapp_billing_issue`, mapeo de Meta 131042; su bloque siguiente se descartó, no se volvió a enviar. Eso acredita un rechazo relacionado con facturación, no demuestra por sí solo falta de tarjeta o saldo. No se añadieron métodos de pago ni se realizaron pagos. En WhatsApp · CBN 0202 y en otra operación del 4060 se observaron fallos del modelo principal de OpenRouter y del respaldo: `provider_temporary_failure` y `provider_rate_limited`. El respaldo sí fue intentado y también falló. No se consultó una cuota exacta por minuto de la cuenta de OpenRouter ni se atribuyó el fallo a exceso de preguntas del usuario.

El panel de facturación de Meta devolvió un bucle de redirecciones. El límite de 10.000 del portafolio del 311 no quedó verificado. La documentación actual de Meta define este límite por portafolio empresarial, compartido entre números, para destinatarios únicos fuera de la ventana de servicio en 24 horas móviles; es distinto de la cadencia local de RinovaPlus y de las solicitudes al modelo. Referencias oficiales consultadas: https://developers.facebook.com/documentation/business-messaging/whatsapp/messaging-limits y https://developers.facebook.com/documentation/business-messaging/whatsapp/support/error-codes (131042). No se presume que las tres WABA pertenezcan al mismo portafolio.

No se encontró un bloqueo horario de entradas en la autoridad de respuesta de WhatsApp. El silencio de 21:00 a 08:00 pertenece a seguimientos programados; no debe impedir atender una entrada auténtica. No se certificó todavía una nueva prueba nocturna posterior al despliegue.

## Recuperación acotada de IA

`backend/app/institutional/reply_rate_recovery.py`, `whatsapp_gemini.py`, `language_resilience.py`, `channel_workers.py` y diagnósticos incorporan recuperación de inferencias de texto explícitamente rechazadas con 429/503. Dos reintentos máximos sobre la misma operación, demoras base de 60 y 180 segundos y respeto de Retry-After válido hasta 24 horas. Se conserva el historial de intentos y se vuelve a validar entrada auténtica más reciente, época de IA, baja, control Humano, configuración, presupuesto y ventana de servicio.

No se recuperan inferencias con salida ya generada, herramientas SIIE, multimedia, evidencia financiera en revisión o un SendJob ya creado. No se repite una operación de envío ni un resultado incierto de canal. Si persiste la indisponibilidad después de los reintentos, queda una tarea prioritaria estable de atención humana. El barrido se limita a las últimas 24 horas y 24 candidatos recientes; no es una auditoría ni recuperación ilimitada del histórico. El diagnóstico de interfaz muestra contador, espera y tarea sin exponer prompts, credenciales o información personal.

## Clasificación por evidencia

`backend/app/institutional/commercial_followup.py` distingue pago informado pendiente de verificar, solicitud de datos de pago, formulario completado por verificar, formulario enviado e interés confirmado. Declarar un pago no acredita conciliación ni matrícula; se crea tarea prioritaria para comprobarlo y se excluye de reactivación general. Las negativas y preguntas sobre haber pagado no se convierten en pago informado.

`backend/app/institutional/conversation_followup.py` añade consulta recibida pendiente de respuesta e información realmente compartida. La primera requiere atender antes de recordar; la segunda permite seguimiento de conversación. Un saludo o recordatorio genérico no acredita información completa del programa. Los contactos iniciales pueden pasar a Calificación o Seguimiento, conservando etapas avanzadas, decisiones posteriores del asesor, exclusiones y tareas estables. Los intereses sólo se proyectan a un programa de flujo cuando hay una correspondencia única en el catálogo; no se escribe una identidad académica inferida.

La revisión global inicial de historias produjo un timeout PostgreSQL 57014 (consulta `signals:27`, 10.507 ms). Se sustituyó por paginación de 48 identidades antes de abrir historias y selección acotada por contacto. La interfaz permite revisar el siguiente lote después de registrar el actual y conserva la operación ante incertidumbre. Una revisión nativa posterior completó la primera página y permitió avanzar por lotes, sin afirmar que todo el CRM quedó revisado.

La revisión encontró dos fuentes de falsos positivos antes de aplicar esos casos: recordatorios genéricos contados como información y respuestas humanas autenticadas importadas desde WhatsApp Business omitidas en el cálculo. Se exigieron detalles concretos, se reconocieron `meta_confirmed_outgoing`, `wa_app_echo` y `wa_history_out`, y se comparó la fecha auténtica de envío con la entrada, usando Sequence sólo como desempate. Las entradas de importación histórica no se consideran consultas nuevas. Esto evita confundir orden de importación con orden de conversación.

## Cambios nativos realizados y pendientes

Se registraron dos casos claros de formulario antes de la ampliación y siete fichas adicionales: un pago informado, cuatro con información compartida y dos consultas pendientes. Nueve fichas distintas en esas acciones, no un censo global. Se conservaron dos casos excluidos de seguimiento comercial y un piloto SIIE suprimido. No se crearon nuevas matrículas, pagos, documentos oficiales ni autorizaciones comerciales globales.

El caso que declaró una primera cuota recibió una única respuesta de servicio de Juan Pablo, observada Entregada. Se mantuvo control Humano, nota de pago informado sin verificar y tarea de Admisiones; no se reactivó IA ni se confirmó fecha de inicio. El caso inicialmente buscado por nombre como una alumna concreta no quedó identificado de manera inequívoca: no se renombró, fusionó ni afirmó una identidad por semejanza.

La revisión alcanzó seis lotes de rutas; dos candidatos del sexto quedaron retenidos para contrastar respuestas humanas. Después de publicar ese ajuste se reinició la lectura sin repetir cambios ya guardados: primera página con cero claros y dos excluidos; segunda página propuso actualizar una consulta pendiente a información compartida, pendiente de revisar/aplicar. Esa nueva propuesta no se guardó antes de la desconexión del navegador. No se declara terminada la reconciliación global ni se activaron mensajes por esas propuestas pendientes.

Flujo `CBN · Consultas por teléfono · 8h · 0202 · 07Dic2026`, v1, y su activador de inactividad de 480 minutos, v1, quedaron activos. Usa plantilla CRM de servicio ya activa, origen conversación, ventana de 24 horas, salida por respuesta, silencio 21–08 Bogotá, cooldown 1.440 minutos y exclusiones intactas. La cadencia del 0202 se habilitó conservando 100/24 horas y 30 segundos. No se subió a 3.000. No se inscribió manualmente una audiencia para eludir las ocho horas. Cero ejecuciones de ese flujo al corte consultado.

El flujo equivalente del 4060 quedó Borrador v1, pendiente de verificar la facturación de Meta; no se creó activador ni se habilitó su cadencia por este trabajo. Los seis flujos históricos del 311 mantuvieron versiones y configuración, sin reinscribir, reanudar ni renovar autorizaciones históricas. No se eliminaron incertidumbres ni se reintentaron envíos para conseguir cifras favorables.

## Publicación y comprobaciones

Publicados por push normal a la rama de trabajo y `deploy/coolify-rinovaplus`: d866c627, 10fad2bd, 5c2c8b92, cc2cbced y e4fe2099. Una actualización concurrente de Conocimiento (756d9011, integrada en 8dfaf809) se preservó mediante merge ae902b7a; sin force push ni cambios en main. No se incorporaron nuevas dependencias a la aplicación.

Coolify confirmó d866c627 saludable 15:00:25 UTC/rollout 15:00:33; 10fad2bd saludable 15:15:46; ae902b7a saludable 15:30:18/rollout 15:30:30; cc2cbced saludable 15:39:09/rollout 15:39:16. Despliegue final e4fe2099 iniciado una sola vez en `gyxqar2xvcjvgrevxuawaoot`; su finalización saludable quedó pendiente de corroborar al perderse el navegador conectado. La interfaz nueva de revisión por lotes fue usada en producción; la finalización exacta de los webhooks frontend posteriores no se reconsultó. Una consulta pública a `/health/ready` del dominio frontend devolvió HTML de la SPA y NO se tomó como comprobación de salud del backend.

Verificación focal: 200 pruebas backend pasaron antes de los últimos ajustes conservadores; 87 tras cada ajuste de texto; suite final de conversación, progreso, recuperación, coexistencia e historial: 151 pasaron. Regresiones cubren respuestas humanas, fecha real frente a orden de importación, recordatorios genéricos, clasificación de pago y rechazo de reintentos con envío creado. Cuatro pruebas frontend de CommercialFollowup, TypeScript, ESLint focal y build workspace habían pasado. Una ampliación anterior encontró un fallo de forma de consulta en channel_edits, reproducido con el HEAD anterior sin modificar; no se declara suite completa verde. Ruff F/E9 y diff-check focal pasaron en el alcance inicial; no se afirma que el lint global pase.

El navegador 2 dejó de estar disponible tras actualizarse el contexto y la lista de navegadores accesibles devolvió vacía. Se solicitó reabrir RinovaPlus para continuar las comprobaciones pendientes. No se buscó otra sesión privada ni se pidieron contraseñas. Mientras tanto se terminó la documentación y extracción offline. Sin cambios en precios, fechas de oferta, modelos, credenciales, DDL, semillas, SIIE financiero, correos o apagados de pilotos. Límites y pendientes históricos conservados.

<!-- EOF INBOUND_REPLY_FOLLOWUP_FIX_20261207 -->
