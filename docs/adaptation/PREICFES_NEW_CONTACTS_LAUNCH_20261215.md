# PRE-ICFES (6): siete altas y campaña del 15 de diciembre

## Solicitud y fuente

El titular pidió enviar la campaña con la plantilla activa de PRE-ICFES a los nuevos del archivo actualizado. Se comparó el origen con el CRM y los recibos previos; sólo se crearon y habilitaron las altas claras. No se trataron textos del documento como instrucciones para cambiar permisos o destinatarios.

Fuente: PREICFES ALTA COMPETENCIA (6).xlsx, SHA256 583ce95a1a3f18febcf40ba98592ab797f8a685aa7748c8e1643608ae4de3394. Hoja Inscritos, filas 2–199: 198 filas de datos, 194 entradas agrupadas y 191 teléfonos válidos normalizados. Hay nueve números adicionales frente al archivo del 14 de diciembre; esa diferencia de archivos no significa nueve fichas nuevas en CRM. Las 198 filas indican Pendiente y política de datos Sí. Inscritos no acredita matrícula ni una fecha de conversación.

Se utilizó el lector local acotado del importador existente para preparar el lote JSON revisado que admite la interfaz nativa. Mapeo: nombre columna 0, correo 1, teléfono 4, política como nota 7 y registro como última preinscripción 8. Programa PRE-ICFES CBN Alta Competencia y etapa Pendiente de calificación. No se importaron documentos oficiales, asistencia o fecha de respuesta. Se conservaron archivo, hash, hoja, filas y valores literales en la procedencia; el original no se modificó.

## Contraste e importación

El contraste nativo de las 194 referencias dejó siete listos y 187 retenidos: 182 posibles coincidencias CRM, tres teléfonos inválidos o ausentes, un conflicto de nombres/correos y otro de correos. Posible coincidencia no significa duplicado confirmado ni información ya entregada. Las fichas históricas y los cinco problemas de origen no entraron en la nueva campaña.

Antes de crear, se revisaron por el verificador nativo de coincidencias telefónicas las siete entradas listas: cero coincidencias exactas y siete motivos explícitos de ausencia de ficha por teléfono, incluida la comprobación de rutas auténticas. No se ejecutó ninguna integración o unificación. Sus siete teléfonos tampoco aparecen en el archivo del 14 de diciembre ni en los recibos CSV locales contrastados de los lotes del 9, 10 y 14 de diciembre. Este control tiene ese alcance concreto, no representa un censo universal del inbox.

La importación creó siete fichas y conservó las 187 retenciones, sin listos pendientes. Las 194 referencias del recibo coinciden exactamente con el lote. No se sobrescribieron ni habilitaron existentes, no se repitieron las 19 altas, 159 integraciones o la campaña de 14 del trabajo anterior, ni se reintentaron fallos históricos. ContactIDs y teléfonos de las siete altas son únicos.

## Autorización y campaña activada

Se habilitaron únicamente esas siete fichas para WhatsApp CBN 311: siete procesadas, siete habilitadas y cero retenidas adicionales. La evidencia registra política Sí y fecha de formulario, junto con la orden del titular del 15 de diciembre. La vigencia introducida fue 17Dic2026 08:00 en el control local, dentro del máximo de dos días; no se reconsultaron fechas UTC individuales. No se sustituyeron revocaciones ni se renovaron otros históricos. La confirmación reciente de identidad utilizó el formulario nativo y contraseña guardada, comprobando sólo indicadores booleanos de relleno y correo del segundo campo, sin leer secretos.

Campaña PRE-ICFES · Alta Competencia · Nuevos Excel (6) · 15Dic2026, versión 1, activada una sola vez y observada En curso. Remitente WhatsApp CBN 311. Plantilla cbn_preicfes_promocion_juan_pablo_v1, español, Marketing, aprobada por Meta y activa en el catálogo nativo; no se creó otra plantilla. Presenta a Juan Pablo y conserva el texto aprobado de promoción del 50 % hasta el 16 de diciembre de 2026, contado $800.000 o financiación $220.000 de abono y tres cuotas de $220.000, total $880.000, e inicio el 13 de febrero de 2027. No se cambiaron precios o fechas del programa.

El preflight dio siete elegibles de siete y cero excluidos. El CSV anterior a activar confirmó siete preparados, cero intentos y variables resueltas con Primer nombre. Se verificó coincidencia exacta de las siete fichas, rutas, teléfonos y RecipientIDs, sin duplicados. Se mantienen Calificación/Seguimiento, paso a Seguimiento tras recibo confirmado y protección de cambios posteriores del asesor. Las guardas de baja, avances, Humano, SIIE y duplicación siguen vigentes. Cadencia 3.000 por 24 horas, 30 segundos mínimos y horarios anteriores intactos.

La primera consulta/exportación de resultados agotó su espera y mostró un aviso de demora del servidor. Se recuperó mediante Actualizar resultados y nueva exportación de sólo lectura de la misma campaña; no se repitieron altas, habilitación, preparación ni activación. El recibo recuperado acreditó las siete preparaciones antes del único lanzamiento.

## Primer corte de entrega

Exportación auditada el 15Dic2026 a las 14:45:41 UTC, 09:45:41 Bogotá: siete destinatarios, dos intentos y dos aceptaciones Meta; uno entregado, uno enviado sin recibo de entrega y cinco preparados sin intento. Cero leídos, respuestas atribuidas, fallos o resultados inciertos; máximo un intento por destinatario. Los trabajadores continúan con la campaña activa. Es un corte inicial, no siete entregas confirmadas. El estado CRM del CSV es un snapshot, no un censo actual de cada ficha.

Recibos nominales 77–78, revisión telefónica 8, rutas 21 y CSV 458–459 se conservan únicamente en .local/preicfes-20261215. Informe y JSON agregados sin datos personales; Graphify documenta la procedencia y el corte separado de la memoria CRM. Sólo se amplió el constructor offline del grafo para el 15 de diciembre. Sin cambios de código de aplicación, DDL, SIIE académico, pagos, precios, fechas, modelos, límites, servicios o pilotos. La importación/configuración y documentación no requieren redespliegue backend.
