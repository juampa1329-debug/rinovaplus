# Fichas y respuesta inicial desde formularios SIIE

El titular autorizó activar el proceso completo el 9 de diciembre de 2026 y declaró que los formularios obtienen el permiso de contacto al aceptar las políticas. Esta declaración se registra como evidencia del titular, sin inventar un campo de consentimiento en el webhook nativo.

## Comportamiento

- El receptor conserva su token, URL, contrato, aceptación de apellidos vacíos y confirmación de recepción. Los cinco recibos productivos existentes se recuperan desde su almacenamiento cifrado.
- Un consumidor del trabajador existente revisa hasta cinco pendientes cada 30 segundos. Consulta únicamente la ficha nativa de SIIE, fuera de las transacciones CRM, para corroborar oferta/período/programa. No crea ni modifica aspirantes en SIIE.
- Crea la ficha Preinscrito y una conversación vacía; nunca inventa un mensaje entrante, ventana de WhatsApp, matrícula ni pago. El vínculo de persona se separa por institución, ambiente y tipo/documento mediante huella autenticada. Los documentos permanecen cifrados.
- Reutiliza el vínculo durable en posteriores solicitudes de la misma persona. No sobrescribe el nombre revisado por un humano. Los programas adicionales se conservan como intereses; las coincidencias de teléfono sin vínculo quedan para revisión y no producen una segunda ficha.
- Una política productiva aprobada recientemente por un usuario con permisos de webhooks, CRM, Inbox y campañas vincula plantillas y variables existentes. La autoridad durable se revisa antes de cada envío; una pausa o sustitución de política bloquea sus flujos anteriores.
- La plantilla aprobada de recepción puede usar el programa del formulario cuando no exista un programa CRM inequívoco. No se asigna una masterclass a una carrera distinta ni se adivina una jornada ante dos coincidencias.
- La respuesta inicial se inscribe en la cola y el despachador existentes. La clave por persona/programa evita repetirla por otro event_id, aspirante o formulario. Se conservan horarios, cadencia, límites, control humano, bajas, matrículas conocidas y efectos inciertos.
- El permiso operativo nuevo dura 48 horas. No se renuevan automáticamente permisos vencidos ni se revocan bajas anteriores. El receptor solo admite el ambiente de la base actual; Test no crea contactos productivos.

## Verificación local

191 pruebas backend focalizadas aprobadas: recepción previa, proyección con SQL traducido y analizado para PostgreSQL, recuperación de cinco, reinicio, persona con varios programas, teléfono coincidente, ficha retirada, revocación, control humano, ambiente, activación con versiones reales, revisión explícita de coincidencias y destino igual al teléfono del formulario. Incluyen el contrato real de auditoría, equivalencias nativas de programas y una sola bienvenida conjunta para Barismo/Bartender. Los despachos externos se simulan en estas pruebas; no acreditan entrega real.

17 pruebas frontend aprobadas, incluidas la revisión de identidad y la cuenta de envío guardada; TypeScript, ESLint focal, compilación general y compilación institucional aprobados. Avisos conservados: adaptador datetime de SQLite, serialización de un UUID en un caso de prueba y tamaño del paquete JavaScript. No se declara suite global ni una nueva aceptación institucional.

## Publicación y operación

Publicados 805c0ca, d978e54 y bb1c6dd. Sus despliegues backend y frontend terminaron correctamente. La política productiva se activó desde la sesión real del titular, con confirmación reciente mediante su acceso guardado: revisión 1, una regla general para todos los formularios y cuenta principal CBN. La plantilla aprobada de orientación recibe dinámicamente el programa del formulario; no se usan la cuenta ni la plantilla de pruebas para estos destinatarios.

El corte productivo del backend, 9 de diciembre a las 17:07:26 UTC, acredita cuatro fichas nuevas Preinscrito y cuatro ejecuciones completadas, cada una con un intento y estado delivered. Cocina nocturna conserva su programa CRM correspondiente; Enfermería, Repostería y Salud Oral conservan sus programas. La quinta recepción es una masterclass con un único teléfono coincidente y primer nombre igual, pero nombre completo distinto y sin documento CRM para corroborar. Quedó en revisión sin duplicar ni vincular silenciosamente la ficha. Se solicitó confirmación de identidad al titular; aún pendiente en ese corte.

La revisión explícita permite reutilizar una ficha desde el panel, con CAS, auditoría y comprobación de teléfono/documento vigente. No cambia su nombre ni elimina su historial. Tampoco levanta Humano, bajas, matrícula conocida o permisos vencidos. La deduplicación de la respuesta abarca la persona canónica y sus identidades fusionadas, además del evento y el aspirante.

40b7d33 añade la comprobación de que el destino continúa siendo el teléfono del formulario; su despliegue posterior terminó correctamente, corroborado antes del cierre. Las cuatro respuestas previas ya entregadas no se reenvían por el reinicio. El módulo productivo bb1c6dd coincidió con su SHA-256 local normalizado. Los relojes de las herramientas y del servidor se registran separados, sin ajustar fechas de eventos.

No hay DDL, migraciones, semillas, nuevas credenciales, creación de aspirantes ni cambios en las once correcciones históricas de seguimiento SIIE.

## Cierre de configuración por programa

El titular confirmó la identidad coincidente. Se conservó y vinculó su ficha existente; el resultado es cinco fichas afectadas: cuatro nuevas y una reutilizada, sin crear otra persona ni aspirante SIIE. La quinta conserva una consulta previa clasificada como `information_requested`, sin una ejecución de campaña previa; la guarda comercial impidió una bienvenida genérica y mantuvo ese envío para atención específica. No se afirma que recibió un quinto mensaje ni que tenga un seguimiento programado.

Durante esa vinculación hubo dos errores de almacenamiento y se verificó ausencia de efectos parciales. La revisión encontró el campo de auditoría `policy_revision` fuera del contrato permitido; se sustituyó por `revision` y se añadió una prueba con el contrato real, antes de repetir el vínculo con éxito. No era un problema de identificación ni una escritura SIIE.

Tras la precisión del titular sobre las campañas, se guardó la revisión 2 de la política: 24 opciones activas del catálogo CRM vinculadas a sus plantillas aprobadas específicas de la cuenta CBN y una regla general para ofertas todavía no vinculadas. Se usan las variables de campañas existentes; no se modifican precios, fechas ni contenidos de Meta. Los cuatro mensajes previos entregados fueron de orientación general y no se repiten al cambiar la política.

El código 637d05c contempla los nombres nativos separados de PRE-ICFES por grupo, Barismo/Bartender y la variante de puntuación de Aduanas. Conserva el programa e interés originales; no confunde masterclasses con carreras. La bienvenida combinada de Barismo/Bartender se deduplica por el programa CRM común, manteniendo las dos referencias de aspirante separadas en SIIE. Este catálogo acotado no acredita un mapeo completo de DBSIIE.

El despliegue final y la comprobación de la política guardada se consignan en el recibo de cierre del mismo alcance. Las recepciones futuras se procesan sin presencia de Codex, con un lote máximo de cinco cada 30 segundos y la cadencia compartida del despachador. Los casos con coincidencias, bajas, Humano o consultas que requieren una respuesta específica conservan revisión; nunca se fuerza una bienvenida para elevar un contador.

Avance histórico sin cambios: general 93,62%; P0–P3 100% cada una; P4 82,29%; P5–P6 100% cada una; P7 82,29%; P8 95%; P9 93,75%; P10 95%; P11 72,50%; P12 auxiliar 0% fuera del denominador.

## Recibo final de producción

A las 17:49:45 UTC del 9 de diciembre, Coolify muestra Success para 637d05c (bfqkwzybofeqqkvvcre7j0fw). El contenedor nuevo devuelve readiness PostgreSQL ready; su módulo coincide con SHA-256 LF local 6cfc00a95fa48a434b77a685de8179d960782d341f383cce2d2824fa1caf7091. La lectura productiva con transacción de solo lectura confirma política activa, revisión 2 y 25 flujos: 24 opciones específicas y una orientación general. Los cinco vínculos permanecen: cuatro fichas nuevas, cuatro entregas con un intento cada una y una ficha existente vinculada en revisión de respuesta. No hubo nuevas altas SIIE. El sondeo final tuvo un error de formato print sin escritura; se corrigió y repitió con resultado íntegro. Recibo agregado sin datos personales en artifacts/siie-applicant-crm-intake-20261209/validation.json.
