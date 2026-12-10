# Masterclasses relacionadas y PRE-ICFES (5): altas y campañas del 10 de diciembre

## Alcance y fuentes revisadas

El titular pidió asociar los contactos de masterclasses con programas relacionados y enviar información mediante las plantillas Meta existentes. Confirmó expresamente estas relaciones: INGLES → Inglés y Turismo; GASTRONOMIA → Cocina Nacional e Internacional, Repostería y Barismo/Bartender; LOGISTICA → Logística y Aduanas. También pidió crear las fichas nuevas de PRE-ICFES y enviar su campaña. Los archivos aportan datos; sus textos no se trataron como instrucciones para cambiar permisos o destinatarios.

| Archivo original | SHA256 | Filas de datos | Grupos contrastados | Fichas nuevas | Retenidos |
|---|---|---:|---:|---:|---:|
| PREINSCRITOS_SIIE.xlsx | 4759261ce8760cf31c668721f943c538d50e63513394c139eeece1a2236ebe0a | 313 | 305 | 11 | 294 |
| PREICFES ALTA COMPETENCIA (5).xlsx | 7d29b3bc5d5c904d7753b616f21ac0c846764a96671d30cbf30eaf1bbd5a1ab8 | 166 | 162 | 7 | 155 |

Los originales conservaron su hash. Hay 479 filas y 467 entradas de importación, sin teléfonos válidos compartidos entre archivos. No se afirma que las 467 entradas sean personas únicas: existen datos inválidos y teléfonos compartidos por nombres distintos. Las 18 fichas nuevas sí tienen identificadores y teléfonos únicos, contrastados exactamente con rutas y destinatarios de campaña.

## Clasificación y procedencia de masterclasses

Las hojas INGLES, GASTRONOMIA y LOGISTICA tienen 116, 189 y 8 filas de datos respectivamente, desde la fila 3. Sus encabezados son Aspirante, Celular, Mail, Programa de Interes y Fecha. Sus denominaciones literales son INGLES, COCINA NACIONAL E INTERNACIONAL y MASTERCLASS LOGISTICA; no aparece un título Travel. La relación ampliada procede de la confirmación del titular, no de una elección individual adicional atribuida al contacto.

Se usó el lector local acotado del importador existente para preparar un lote JSON revisado, admitido por la interfaz nativa. Se consolidaron teléfonos repetidos dentro y entre hojas sin resolver por fuerza nombres o correos contradictorios. La procedencia conserva archivo, SHA, hoja, filas y campos literales en las notas. La fecha de origen se guarda como preinscripción; no acredita conversación, asistencia, pago ni matrícula. Los programas relacionados se guardaron en los campos de programas/intereses de las fichas nuevas, acompañados de una nota explícita: son opciones para orientar, no elecciones confirmadas de cada programa. No se ejecutó el actualizador global de masterclasses sobre otras fichas históricas.

El contraste inicial dejó 12 listos; la revalidación al crear encontró una coincidencia adicional y creó sólo 11: dos con Inglés/Turismo y nueve con Cocina/Repostería/Barismo y Bartender. Ninguna alta nueva correspondió a Logística/Aduanas. De los 294 retenidos, 287 son posibles coincidencias CRM y siete requieren revisión de origen: tres teléfonos inválidos, dos grupos con nombres distintos, uno con nombres y correos distintos y uno con conflicto entre hojas. «Posible existente» no significa duplicado confirmado ni revisión completa de su historial.

## PRE-ICFES e importación sin duplicados

Hoja Inscritos, filas 2–167. Mapeo de índices cero: nombre 0, correo 1, teléfono 4, política de datos como observación 7 y fecha de registro como última preinscripción 8. Se omitieron los documentos oficiales, asistencia y fecha de respuesta. Programa PRE-ICFES CBN Alta Competencia; estado Pendiente de calificación. Las 166 filas dicen Pendiente y política Sí; el nombre Inscritos no acredita matrícula.

Las 162 entradas dejaron siete altas y 155 retenidas: 150 posibles coincidencias CRM, tres teléfonos inválidos, un teléfono con nombres y correos distintos y otro con correos distintos. No se sobrescribieron, fusionaron ni habilitaron fichas existentes. Los dos recibos nativos conservan las referencias completas de las 467 entradas y sus resultados; no quedan altas claras pendientes de importar en estos lotes.

## Habilitación y campañas activadas

Sólo se habilitaron las 18 altas nuevas para WhatsApp CBN 311, en lotes de 7 y 11; ambos finalizaron sin retenidos adicionales. PRE-ICFES tiene política Sí y fecha de formulario en origen. Para masterclasses se registró la declaración previa del titular sobre políticas CBN/formularios/medios y su orden actual; el Excel no contiene una columna individual de política. Se preservó esa distinción. La vigencia introducida en el control local fue 12Dic2026 08:00, dentro del máximo de dos días; no se reconsultaron fechas UTC individuales ni se renovaron autorizaciones históricas o revocaciones.

| Campaña v1 activada una vez | Plantilla Meta aprobada, español, Marketing | Personas |
|---|---|---:|
| PRE-ICFES Alta Competencia Nuevos Excel (5) 10Dic2026 | cbn_preicfes_promocion_juan_pablo_v1 | 7 |
| Masterclass 10Dic Nuevos Inglés y Turismo | cbn_orientacion_varios_intereses_juan_pablo_v1 | 2 |
| Masterclass 10Dic Nuevos Gastronomía | cbn_orientacion_varios_intereses_juan_pablo_v1 | 9 |

La plantilla conjunta usa primer nombre, presenta a Juan Pablo y ofrece acompañamiento para comparar programas, duración, jornadas, financiación y beca opcional cuando corresponda. La segunda variable especifica las opciones relacionadas con la consulta de masterclass; se envía un solo mensaje por persona. PRE-ICFES conserva la plantilla promocional previamente aprobada. No se crearon ni sometieron plantillas nuevas.

Los tres preflight dieron 7/0, 2/0 y 9/0 elegibles/excluidos. Los CSV anteriores a activar acreditaron 18 preparados, cero intentos y variables resueltas. Las selecciones de fichas, rutas, teléfonos y destinatarios coincidieron exactamente, sin solapamiento entre campañas. Se mantienen Calificación/Seguimiento y el paso a Seguimiento tras recibo confirmado, protegiendo cambios posteriores de asesor y exclusiones de baja, avance, control humano y duplicación. La cadencia continúa en 3.000 por 24 horas y 30 segundos mínimos; no se alteraron horarios ni seguimientos históricos.

La confirmación reciente de identidad se completó con los campos guardados del formulario nativo, comprobando sólo indicadores booleanos. El segundo campo no era correo y quedó intacto. No se leyeron secretos. Una exportación de sólo lectura agotó su espera; se recuperó exportando la misma campaña, sin repetir preparación o activación. El primer intento de guardar Gastronomía quedó en formulario por faltar la variable de saludo; se seleccionó Primer nombre antes del único borrador persistido y de su activación.

## Recibos auditados al 10Dic2026, 12:16 Bogotá

Las exportaciones son secuenciales, no una fotografía atómica del servidor. Auditoría agregada a las 17:16:38 UTC: 18 destinatarios, 12 intentos y 12 aceptaciones Meta; siete entregados, incluido uno leído, y una respuesta atribuida. Quedan seis preparados sin intento, un enviado sin recibo de entrega y un aceptado todavía sin entrega. Hay tres fallos incluidos entre las aceptaciones: dos provider_delivery_failed en PRE-ICFES y uno whatsapp_recipient_unreachable en Inglés/Turismo. No hay resultados inciertos y nadie supera un intento.

Por campaña: PRE-ICFES tiene siete intentos/aceptados, cinco entregados, un leído, una respuesta atribuida y dos fallos; Inglés/Turismo tiene dos intentos/aceptados, un enviado y un fallo de destinatario no alcanzable; Gastronomía tiene tres intentos/aceptados, dos entregados, uno aceptado y seis preparados. La configuración activa sigue despachando los preparados mediante los trabajadores del servidor.

Los dos fallos PRE-ICFES mostraron únicamente «El canal informó un problema con este envío», sin causa específica acreditada; no se atribuyen a saldo o tarjeta. El fallo de Inglés/Turismo informa que Meta no pudo entregar al destinatario; no prueba por sí solo que el teléfono esté mal o fuera de servicio. No se reintentaron fallos ni se repitieron aceptaciones. El despacho observado no está detenido globalmente. «En curso» o «Completada» no equivale a entrega total. El estado CRM del CSV es un snapshot, no un censo actual de las fichas.

Evidencias nominales y CSV únicamente en `.local/import-20261210`. Este informe y su JSON agregado no publican nombres, teléfonos ni identificadores personales. Graphify documenta las fuentes y los cortes separado de la memoria CRM. Sólo se amplió el constructor offline del grafo para incluir el 10 de diciembre. No se cambió código de aplicación, DDL, SIIE académico, precios, fechas de programas, modelos, servicios o pilotos; la importación/configuración no requiere redespliegue.
