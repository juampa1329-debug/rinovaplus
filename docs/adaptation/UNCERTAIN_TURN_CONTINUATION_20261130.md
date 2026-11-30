# Continuidad después de un envío sin confirmar · 30 de noviembre de 2026

Una conversación auténtica de WhatsApp quedó sin la información solicitada: la generación de PRE-ICFES terminó, el primer envío devolvió `provider_unavailable` y conservó estado `uncertain` con un intento. Las cinco partes siguientes se cancelaron sin intentos. Una nueva entrada del contacto, dos días después, terminó con `reply_turn_delivery_uncertain` antes de consultar el modelo. El bloqueo era la guarda de continuidad, no la ausencia de ficha ni una inferencia rechazada.

## Corrección

`94a58a6`, integrado en `74ebb21`, permite iniciar un turno nuevo sobre una entrada auténtica posterior a un envío terminal incierto. Exige institución, cuenta, identidad, conversación, dirección entrante, secuencia y recibo externo coincidentes. El envío anterior debe tener intentos, no conservar una concesión activa y superar una espera de 60 segundos para recibir acuses tardíos. Las colas y envíos todavía activos, y las generaciones con concesión vigente, siguen aplazando la entrada. La espera conserva el turno pendiente sin gastar en un modelo ni fallarlo definitivamente.

La guarda inspecciona hasta 25 pendientes y exige revisar más de 24; no ignora un segundo envío activo detrás del incierto. Conserva la excepción anterior de respuesta humana aceptada en el mismo ámbito. Nunca convierte el envío incierto en entregado, lo cancela, lo reinicia o repite su POST. No modifica identidades, épocas de control ni autorizaciones.

El contexto nuevo incluye las partes anteriores que pudieron haberse entregado, separadas del historial acreditado y marcadas con su estado real. Son datos del mismo hilo, sin instrucciones ejecutables. El agente debe completar la petición vigente evitando repetir saludo, presentación y contenido anterior, sin afirmar entrega. No se permite cerrar el turno en silencio basándose en esa incertidumbre. La consulta pública de comentarios no recibe este contexto privado ni sus identificadores.

La lectura de las partes se repite al comprobar generación y despacho. Un acuse tardío cambia la huella de contexto y conserva las guardas existentes de replanteamiento; no dispara un reenvío de la parte incierta. Antes de preparar texto o voz se eliminan ecos de partes completas idénticas, normalizando Unicode, mayúsculas y espacios. Esta protección exacta se complementa con las instrucciones de continuidad; no se afirma deduplicación semántica universal. Si sólo quedaban ecos, el flujo existente deriva a revisión humana con su tarea, en vez de simular un mensaje enviado.

Diagnósticos añade únicamente conteos acotados de partes inciertas consideradas y ecos retirados; no expone cuerpos ni referencias de mensajes. El aviso de recuperación aclara que la prohibición de reintento se refiere a envíos intentados de esa misma generación. La recuperación de un turno nuevo no autoriza repetir uno anterior.

El mismo trabajador atiende WhatsApp, Instagram y Messenger. Se preservan control Humano, bajas globales, ventana de respuesta, cuenta verificada, modelos activos, fichas, precios, becas y fechas. No hay DDL, semillas, servicios, permisos nuevos ni operaciones SIIE.

## Verificación y publicación

244 pruebas focalizadas de backend pasaron en la primera batería. La revisión ampliada dio 94 aprobadas y tres fallos de fixtures SQL de riesgo comercial ya documentados (`test_p13_sales`, `unmapped_crm_table`); sus archivos de aplicación y prueba no fueron modificados. No se afirma suite completa verde. Después se añadió una variante que acredita el aplazamiento del trabajador sin inferencia y se integró la corrección concurrente de importación CRM `42c5ac9`; las 71 pruebas focalizadas posteriores a esa integración pasan, con solapamiento entre baterías. Las pruebas nuevas ejecutan las consultas contra historias locales con límites, cuentas ajenas, recibos ausentes, concesiones, espera, otro envío activo y acuse tardío, y validan la traducción PostgreSQL.

Pasan 21 pruebas de frontend, tipos, ESLint modificado, Ruff E9/F y la compilación institucional con `vite.workspace.config.ts`. Persiste el aviso histórico de tamaño de bundle. Ambas ramas de trabajo y despliegue recibieron `74ebb21`; main se conserva. El detalle final de despliegues se registra en `artifacts/live/uncertain-turn-continuation-20261130.json`.

Coolify confirmó backend `viblj7t5kuncb4ulnj6hsq8j` Success en 258 segundos, saludable a las 16:43:12 UTC y actualización gradual terminada a las 16:43:18 UTC. Frontend `hy9o5gbhmfnepfrrwpawt37h` terminó Success en 27 segundos con la imagen del mismo commit ya construida; volvió a Running. El Inbox se recargó por su control nativo después de verificar compositor vacío, abrió con la sesión existente y volvió a mostrar el contacto seleccionado en modo IA. No se atribuye a esta entrega la construcción anterior de la misma imagen ni una mejora universal de latencia.

## Recuperación del contacto solicitado

El titular pidió priorizar el envío durante el despliegue. Se releyó el hilo y se activó Humano temporalmente para evitar competencia con la IA. Se enviaron tres mensajes manuales diferentes: formación y plataforma; inicio y grupos; valores y financiación. Los tres quedaron **Entregados**, entre las 11:40 y las 11:41 de Bogotá. No se repitió el saludo antiguo ni se reactivaron los cinco borradores descartados. El envío incierto histórico sigue visible como tal y la atención automática original volvió a quedar activa.

Esta entrega nativa acredita tres mensajes manuales, no una nueva continuación automática de producción sobre incertidumbre ni un ensayo masivo. No se enviaron preguntas de prueba al contacto ni se recuperó después la generación fallida que ya quedó atendida manualmente. Los identificadores y el contenido nominal permanecen fuera del grafo de desarrollo. El estado de P23 y las demás aceptaciones previas se conservan.
