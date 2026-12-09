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

181 pruebas backend focalizadas aprobadas: recepción previa, proyección con SQL traducido y analizado para PostgreSQL, recuperación de cinco, reinicio, persona con varios programas, teléfono coincidente, ficha retirada, revocación, control humano, ambiente, activación con versiones reales e idempotencia. Los despachos externos se simulan en estas pruebas; no acreditan entrega real.

15 pruebas frontend aprobadas, TypeScript, ESLint focal y compilación. Avisos conservados: adaptador datetime de SQLite, serialización de un UUID en un caso de prueba y tamaño del paquete JavaScript. No se declara suite global ni una nueva aceptación institucional.

## Publicación y operación

Pendientes al preparar este documento: publicar el código, comprobar ambos despliegues, activar la política desde la sesión humana de Rinova y contrastar las cinco fichas y sus recibos de campaña. No confundir inscripción en cola con aceptación o entrega de Meta.

No hay DDL, migraciones, semillas, nuevas credenciales, creación de aspirantes ni cambios en las once correcciones históricas de seguimiento SIIE.

Avance histórico sin cambios: general 93,62%; P0–P3 100% cada una; P4 82,29%; P5–P6 100% cada una; P7 82,29%; P8 95%; P9 93,75%; P10 95%; P11 72,50%; P12 auxiliar 0% fuera del denominador.
