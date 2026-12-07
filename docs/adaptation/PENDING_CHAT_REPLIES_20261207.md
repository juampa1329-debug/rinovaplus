# Atención de dos chats y ampliación de seguimientos — 7 de diciembre de 2026

## Alcance y evidencia

Consulta y acciones nativas en RinovaPlus, mismo navegador institucional. El titular ordenó responder primero los dos chats señalados y después revisar todos los intercambios de WhatsApp, actualizar sus estados y usar plantillas desde la cuenta 311 para seguimientos que no puedan cursarse por 0202/4060. Esta ampliación está pendiente de implementación y censo completo; no se presenta como ejecutada.

Los nombres, teléfonos, referencias de contacto/conversación, datos declarados y archivos de audio se conservan fuera de este documento público. La evidencia agregada distingue mensajes entregados, leídos y respuestas posteriores; no atribuye lectura a la simple ausencia de respuesta.

## Caso A: consulta sobre café para emprender

El perfil nativo confirmó la terminación solicitada por el titular. La IA había respondido dos partes el 4 de diciembre a las 21:20, ambas leídas. La persona volvió a escribir a las 21:22 sobre café para emprender y quedó esperando respuesta. El diagnóstico de la siguiente operación de las 21:22:20 mostró `whatsapp_gemini_intro` con `operation_lease_expired`, estado sin confirmar. El fallo de las 21:18 por cambio de conversación no explica este silencio: después de ese fallo sí hubo una respuesta leída a las 21:20.

Se priorizó la conversación como urgente. La habilitación comercial de esa cuenta había vencido el 6 de diciembre a las 13:00 UTC. La revisión automática rechazó el primer intento de renovación porque la orden de responder no acreditaba autorización específica para modificar el consentimiento; ese intento no se ejecutó y se descartó su formulario. El titular autorizó después renovar **sólo este contacto**, con las políticas CBN previamente confirmadas, hasta el 9 de diciembre a las 10:00 de Bogotá. Se registró una sola renovación y se reconsultó la vigencia nativa: 2026-12-09T15:00:00Z. No se renovaron listas ni otros contactos.

Se creó y activó una única campaña individual, con una persona seleccionada explícitamente, estado Seguimiento, cuenta CBN 311, plantilla `cbn_barismo_bartender_2027_juan_pablo_v4` aprobada por Meta, idioma español y primer nombre. La plantilla añade la información de formación y financiación que no figuraba en su primera reactivación. Vista previa 1 elegible/0 excluidos; preparación 1 destinatario/0 intentos antes de activar. Corte nativo posterior: **1 entregado, 1 intento, 0 lecturas y 0 respuestas atribuidas**. No se reintentó ni se reprodujo la operación incierta anterior. La etapa se conserva.

## Caso B: audio sobre formato oficial de costos

El titular confirmó el perfil por captura. Coincidieron el saludo del 7 de diciembre a las 11:23, el audio a las 11:28 y la insistencia posterior. Dos hilos con el mismo teléfono mantienen sus cuentas y fichas separadas; no se fusionaron. El contexto previo en 4060 declara que ya estudia Asistente Administrativo y solicita un formato oficial de costos 2027 para presentar a una empresa.

El audio sí tenía transcripción. El diagnóstico del 311 mostró a las 11:29:00 **derivación a Humano**, con una tarea creada, sin respuesta enviada por ese turno. No se atribuye a un fallo de transcripción, saldo, límite de Meta ni rate limit de IA. El titular informó que había cambiado el chat de Humano a IA. Para la respuesta manual se tomó Humano temporalmente y se observó después el cambio a IA. Tras una respuesta entrante posterior se observó de nuevo Humano; no se reconsultó la causa exacta de ese último cambio ni se forzó otra vez la IA contra el estado más reciente.

Por orden expresa de enviar audio se utilizó la skill de ElevenLabs Text-to-Speech y el conector instalado. Se generó **una toma de 26,4 segundos**, voz conversacional masculina de biblioteca, sin clonar voces ni modificar la configuración de voz de RinovaPlus. El texto pide nombre completo y semestre para tramitar correctamente el formato; no contiene identificación oficial, datos de beca de empresa ni una tarifa inventada. El archivo se descargó privadamente, se adjuntó mediante el selector nativo y RinovaPlus lo convirtió a Ogg. **Una sola acción de envío a las 12:38:57; el diagnóstico acredita 1 intento y leído.**

La persona respondió a las 12:40 y confirmó segundo semestre de Asistente Administrativo. No se copió su documento de identidad a este informe ni se creó un vínculo académico. Se envió una confirmación textual, leída a las 12:43, indicando que corresponde validar la tarifa de su semestre antes de expedir la cotización. Aparecieron después salidas importadas de Meta del equipo humano; no se repitieron.

La ficha comercial quedó identificable con el nombre informado por el titular, tipo estudiante actual **declarado**, interés Asistente Administrativo y notas del trámite. No se afirmó matrícula oficial ni precio de renovación. Conversación urgente. Se creó una tarea documental pendiente, asignada al titular para hoy a las 14:00; la tarea automática de responder se completó después del recibo de lectura. Dos títulos demasiado largos fueron rechazados antes de crear tarea; al corregirlo hubo un conflicto de versión, se reconsultó la ficha y se creó una sola tarea válida. No se repitió el audio. **El documento oficial aún no fue expedido.**

## Hallazgo de cobertura y trabajo pendiente

Los flujos con beca observados tienen origen `delivered_campaign`; exigen una campaña realmente entregada y ausencia de respuesta posterior. El flujo general excluye esos programas. Una conversación posterior con una salida nueva de la IA puede, por tanto, no estar cubierta por ninguno de los dos recorridos. Esto es distinto de los 17 cierres cancelados por vencimiento de habilitación, documentados por separado.

La nueva orden exige revisar los últimos mensajes auténticos, actualizar estados por caso, mantener bajas/avances/Humano y evitar doble seguimiento entre cuentas. El traslado a 311 debe conservar la fuente del intercambio, revalidar sus respuestas posteriores y preferencias en todas las rutas involucradas, usar el catálogo propio del 311 y no inventar números desde @usuarios. No se ha ejecutado aún un traslado masivo, censo total, reinscripción histórica ni renovación general.

## Límites del corte

Cambios de esta unidad: respuesta individual y fichas/tareas mediante UI; documentación y grafo local. Sin DDL, escrituras académicas, cambios de precios, métodos de pago, modelos, servicios ni despliegue nuevo. El despliegue e4fe2099 previamente comprobado saludable se conserva. El grafo es evidencia offline de continuidad y no memoria de contactos ni prueba de entrega adicional.
