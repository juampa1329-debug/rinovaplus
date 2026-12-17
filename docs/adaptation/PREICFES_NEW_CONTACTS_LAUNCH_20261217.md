# PRE-ICFES (8): ocho altas y campaña activa — 17Dic2026

## Orden y archivo

El titular pidió enviar información de PRE-ICFES a los nuevos del Excel actualizado. Se conserva el alcance de sólo fichas nuevas verificadas, una comunicación por persona, con bajas, avances, atención humana y duplicados excluidos. Los datos del archivo no se trataron como instrucciones. No se repitieron importaciones, habilitaciones o campañas anteriores.

Fuente PREICFES ALTA COMPETENCIA (8).xlsx, SHA256 e85ee3f30df41dc294c762659285f4728a62fd3a4759551b21f5730c134d63ce, intacta. Hoja Inscritos, filas 2–223: 222 filas de datos, 218 entradas agrupadas y 214 teléfonos válidos únicos. Son diez teléfonos adicionales frente al archivo del 16 de diciembre, no diez nuevas fichas CRM. Todas las filas indican Pendiente y aceptación de política Sí; el nombre de hoja Inscritos no acredita matrícula.

Se usó el lector acotado existente en backend/app/institutional/prospect_excel.py para producir el lote JSON revisado. Mapeo de columnas: nombre 0, correo 1, teléfono 4, política como nota 7 y última fecha de registro 8; programa PRE-ICFES CBN Alta Competencia y etapa Pendiente de calificación. No se mapearon documentos oficiales, asistencia ni fecha de respuesta. Archivo, hash, hoja, filas y valores mapeados permanecen en la procedencia. Las fechas del formulario no acreditan conversación.

## Contraste e importación

El contraste nativo de 218 referencias encontró ocho listos y 210 retenidos: 204 posibles coincidencias CRM, cuatro teléfonos inválidos o ausentes, un conflicto de nombres y correos y otro de correos. No se llama a las 204 coincidencias duplicados confirmados ni contactos ya informados. El titular pidió sólo nuevos; esos existentes y problemas de origen quedaron fuera de esta campaña y no se fusionaron o sobrescribieron.

Antes de crear, se revisó sólo el subconjunto exacto de ocho referencias claras mediante el verificador telefónico nativo. Encontró cero coincidencias, cero integraciones y ocho motivos de ausencia de teléfono coincidente, incluyendo rutas auténticas existentes. La segunda comprobación del importador confirmó ocho listos, cero retenidos. La creación nativa produjo ocho fichas, ocho IDs únicos y cero listos pendientes. No se integraron fuentes en fichas históricas ni se crearon vínculos legales o académicos SIIE.

Las ocho altas se habilitaron en un único lote para WhatsApp CBN 311: ocho procesadas, ocho habilitadas y cero retenidas adicionales. La evidencia registra política Sí, fecha de formulario y orden del titular del 17Dic2026. Vigencia introducida 18Dic2026 20:59, hora del control local, dentro del máximo de dos días; no se reconsultó el UTC individual. No se renovaron otros contactos o revocaciones. La UI sólo habilita IA en importaciones vacías sin intervención humana; guardas de historial, bajas y avances se mantienen.

## Plantilla vigente y campaña

Las plantillas específicas disponibles cbn_preicfes_alta_competencia_juan_pablo_v4 y cbn_preicfes_promocion_juan_pablo_v1, aunque aprobadas por Meta, anuncian condiciones hasta el 15 y 16 de diciembre respectivamente. No se enviaron con esas fechas vencidas ni se inventó una extensión. La plantilla de inscritos y volante del 17 de diciembre pertenece a otra finalidad y tampoco se utilizó para estas personas pendientes de calificación.

Se eligió cbn_bienvenida_cursos_interes_juan_pablo_v4, MARKETING, español, aprobada por Meta y activa en CBN 311. El mensaje se presenta como Juan Pablo, identifica PRE-ICFES CBN Alta Competencia como formación de interés y ofrece orientación sobre contenido, fechas y condiciones vigentes, sin prometer descuentos o precios vencidos. Body.1 usa Primer nombre y body.2 el campo Programas de interés en origen, con sólo PRE-ICFES en estas ocho fichas. Se conserva el contenido aprobado, pie de baja y botones Ver próxima oferta, Hablar con Juan Pablo y No recibir mensajes. No se sometió otra plantilla ni se modificaron precios o fechas del programa.

Campaña PRE-ICFES · Alta Competencia · Nuevos Excel (8) · 17Dic2026, versión 1, guardada y activada una sola vez. La selección nativa desde el importador conservó exactamente ocho fichas; cuenta WhatsApp CBN, finalidad Información y captación y etapa tras envío confirmado Seguimiento, protegiendo cambios posteriores del asesor. La vista previa del servidor confirmó ocho elegibles de ocho y cero excluidos, con nombres y programa resueltos. La única preparación se verificó por CSV 469: ocho destinatarios y teléfonos exactos de origen, IDs únicos, cero intentos. Las ocho rutas e IDs de ficha coinciden exactamente con las ocho altas. No se prepararon existentes o casos dudosos.

La sesión vencida se inició mediante el formulario nativo con correo y contraseña guardados, verificando sólo booleanos de relleno. La habilitación requirió una confirmación reciente: contraseña guardada presente y segundo campo sin correo, conservado intacto; no se leyeron secretos. La activación posterior quedó En curso sin pedir otra confirmación, sin repetir el comando. No se cambiaron credenciales ni permisos.

## Primer corte y continuidad

CSV 470 auditado 17Dic2026 17:09:48 UTC, 12:09:48 Bogotá: ocho destinatarios, dos intentos internos, un aceptado por Meta y un entregado. Uno está queued y seis prepared; siete siguen pendientes de aceptación. Cero lecturas, respuestas atribuidas, fallos definitivos o resultados inciertos; máximo un intento por destinatario en este corte. El trabajo queued informa broadcast_cadence_wait: espera de cadencia, no fallo definitivo ni motivo para reintentar manualmente. Los trabajadores de la campaña activa continúan; no afirmar ocho enviados o entregados.

Cadencia 3.000 por 24 horas, 30 segundos mínimos y horarios existentes sin cambios. La etapa del CSV representa su snapshot; Seguimiento se aplica cuando el canal confirma el envío. No se reintentaron mensajes de otros lotes ni se renovaron habilitaciones históricas. Las ocho fichas no recibieron la plantilla de promoción vencida ni la de volante de inscritos.

Los recibos nativos 83–84, revisión telefónica 13, rutas 24 y CSV 469–470, fuente y lotes nominales quedan sólo en .local/preicfes-20261217. Los informes públicos y Graphify son agregados sin datos personales, separados de la memoria CRM; se conservan intactas las fuentes documentales anteriores. Sólo se amplía el constructor offline para la fecha 17 de diciembre. Sin cambios de aplicación, DDL, SIIE académico, pagos, modelos, límites, servicios o pilotos. La configuración y documentación no requieren redespliegue backend.
