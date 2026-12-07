# Recuperación de identidad y respuesta de campaña — 7 de diciembre de 2026

## Caso C: entrada real retenida

El titular aportó una captura del botón «Conocer el programa», recibido el 7 de diciembre a las 11:50. La actividad nativa confirmó un evento firmado de Meta a las 11:50:53 de Bogotá, retenido con `provider_whatsapp_identity_conflict`. Los alias apuntaban a dos fichas: un hilo previo de masterclass y el hilo de una campaña de Logística entregada a las 10:34. No se trataba de un clic de enlace ni de una ausencia de webhook.

La captura del titular, la correspondencia del historial del 3 de diciembre y los identificadores del evento permitieron verificar que ambas fichas eran de la misma persona. Una homónima de otra cuenta fue descartada sin escrituras ni mensajes. Se comprobaron ambos hilos abiertos en IA, sin baja registrada ni matrícula CBN acreditada. Estudiar una tecnología en otra institución no se convirtió en una matrícula CBN.

La vinculación nativa fue reversible y conservó originales, conversaciones y rutas. Dos intentos de vinculación rechazados por revisión global obsoleta no se dieron por aplicados. Después de consultar la versión vigente, se confirmó una sola vinculación persistida de dos registros, con la ficha importada como principal. No se debilitaron las comprobaciones de versión.

Se recuperó una sola vez el evento recibido, sin repetir la campaña original ni reproducir salidas inciertas. La entrada de las 11:50 apareció en el hilo de la campaña y generó una respuesta de IA a las 14:23. Sus cuatro bloques constaban como **Entregados**, cada uno con un intento: orientación sobre Logística, duración, beca opcional y pregunta de acompañamiento. El caso dejó de aparecer en la búsqueda de conflictos pendientes. Los identificadores y datos nominales permanecen fuera de este informe y del grafo público.

Se guardaron y reconsultaron ambos intereses: Logística y la masterclass sobre actores del proceso de exportación. No se copió el historial a otro hilo ni se inventaron datos de identidad académica.

## Prevención y revisión CRM

El backend puede vincular de forma reversible dos contextos de alias autenticados de WhatsApp cuando ambos teléfonos y nombres completos coinciden exactamente tras normalizar mayúsculas y espacios. No hace una unión global por semejanza de nombres. Exige número autenticado en el evento, hilos abiertos en IA, ausencia de grupos previos, bajas, revocaciones, matrícula, avances y registros retirados. Un nombre parcial, un teléfono compartido con nombres distintos o un usuario sin número siguen en revisión.

La pestaña **CRM → Revisión de identidades** muestra mensajes retenidos, cuenta, fecha y fichas involucradas, con búsqueda y paginación. Requiere lectura de CRM y del inbox. Recuperar una entrada exige además el permiso existente del canal, confirmación de identidad y revisar el mensaje concreto; no autoriza reenvíos de campañas. Los historiales y sus exclusiones se conservan.

La primera búsqueda encontró un error PostgreSQL `0A000`: los operandos compuestos de `LIKE` no recibían la conversión de colación del dialecto existente. Se corrigió utilizando columnas de una CTE admitida y se verificó en producción una búsqueda vacía y la ausencia del caso C ya recuperado. No se modificaron credenciales, permisos SQL ni controles de seguridad para resolverlo.

La observación automática del botón «Conocer el programa» no debe reemplazar el programa de interés. Las etiquetas de botones se excluyeron de esa proyección y los nuevos intereses declarados se agregan conservando los anteriores, respetando ediciones manuales y límites del campo. Las rutas sin nombre humano usan un saludo genérico; no se envía un número o «NO TIENE NOMBRE» como primer nombre.

## Publicación y comprobaciones

La corrección principal se publicó en `ca170309` y el ajuste de consulta y saludo en `a533e014`, mediante push normal a trabajo y despliegue, sin tocar main. La publicación principal quedó saludable a las 19:36:23 UTC y completó el rollout a las 19:36:31. La corrección de consulta quedó saludable a las **19:58:20 UTC** y completó el rollout a las **19:58:27 UTC**. El inicio saludable no sustituye a la prueba funcional nativa de búsqueda y recuperación.

Se comprobaron, en ejecuciones separadas, 225 pruebas enfocadas de recepción/identidad/seguimientos y 135 de consulta, personalización y plantillas, además de TypeScript, ESLint enfocado y build del espacio institucional. No se afirma que esos números sean pruebas únicas ni que haya pasado toda la suite del repositorio.

Graphify documenta fuentes agregadas y el AST del checkout; no sustituye a la memoria comercial del CRM ni acredita nuevas entregas. Esta recuperación no renovó consentimientos, no envió mensajes masivos nuevos y no resolvió automáticamente otros conflictos.
