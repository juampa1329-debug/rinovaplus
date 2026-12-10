# Aspirantes SIIE, revisión humana y seguimiento - 10 de diciembre de 2026

## Recepciones comprobadas

Corte 09:48:58 Bogotá: 12 aspirantes recibidos en Producción, página completa sin más resultados. Frente a los cinco del corte anterior son siete nuevos: seis fichas nuevas y una coincidencia de teléfono retenida sin duplicar. Las seis nuevas respuestas tienen confirmación de entrega; cuatro también de lectura. Cada una conserva un único intento. Se verificaron dos plantillas específicas de Cocina y cuatro orientaciones generales con el programa solicitado (masterclasses y una variante nativa de Aduanas todavía no mapeada). No atribuir seis entregas a seis campañas específicas.

Las otras cuatro entregas históricas y la ficha existente pendiente del corte anterior se conservan. El total de once fichas vinculadas no equivale a las once preinscripciones antiguas que se enviaron a SIIE: son dos grupos distintos.

## Once seguimientos antiguos de SIIE

Se consultaron las once fichas y sus historiales antes de preparar correcciones PUT sobre los mismos IDs de seguimiento y revisión vigente. Se conservó En Negociación y la autoría estable de integración; se preparó el nombre de presentación RinovaPlus / Rinova, una observación breve de cada conversación y referencia histórica del próximo contacto a ocho horas del primer envío registrado, sin reiniciar el plazo. No se envió Usuario ni se inventó una asignación humana: las once conversaciones carecían de responsable humano en Rinova.

Los once PUT fueron rechazados con HTTP 409 native_followup_changed. Cero actualizaciones confirmadas, cero aspirantes nuevos y cero seguimientos nuevos. No se forzó la escritura ni se repitieron operaciones. La API detecta una modificación directa de la fila nativa respecto de su control auxiliar; SIIE debe conciliar esa modificación mediante su procedimiento autorizado antes de permitir un PUT nuevo. La ficha de Bartender conserva también una gestión nativa adicional; no se sobrescribe ni se borra. La API revisada no ofrece una asignación independiente de Asesor y Responsable; autor CRM y observación no acreditan esos dos campos. Durante estas lecturas Usuario de origen se observó como CRMRINOVAPLUS, distinto del corte anterior RinovaPlus; la causa precisa del conflicto no se atribuye sin evidencia del servidor.

## Cambio solicitado en Rinova

Nueva pestaña Coincidencias y seguimiento por revisar dentro de Admisiones → Inscripción y webhook. El filtro de revisión se aplica en servidor antes de paginar; no se ocultan casos fuera de la primera página. La acción Fusionar con ficha existente exige revisión humana de identidad, recencia, revisión CAS y mismo teléfono vigente. Une la solicitud al contacto canónico, preservando nombre e historial; no crea otro aspirante SIIE ni otra ficha CRM.

Al revisar se comprueban ejecuciones activas y campañas directas en cola de todas las identidades fusionadas. Una ejecución activa se conserva sin otra asignación. Una ejecución pausada o incierta permanece para revisión. Cuando no existe campaña y el caso es apto, se prepara la respuesta del programa con los trabajadores existentes. Un segundo tipo de flujo aprobado explícitamente responde sólo a information_requested, con evidencia real de mensaje entrante, consentimiento vigente, horarios y salida por respuesta. Otras etapas avanzadas, pagos, matrículas, bajas y control humano conservan sus exclusiones. No hay una excepción global a las guardas comerciales.

Cada aprobación de configuración genera las rutas iniciales y las rutas acotadas de consulta pendiente por programa. La política anterior sigue operando hasta guardar la nueva revisión desde una sesión real autorizada. Un SAVEPOINT separa el enlace de identidad de la preparación del mensaje: si el envío queda bloqueado, no se conserva un consentimiento o una ejecución parcial y el vínculo revisado sí queda guardado.

Se añade una equivalencia exacta de ADUANAS Y PROCESOS LOGÍSTICOS a la opción CRM con Automatización; una masterclass que menciona Aduanas sigue siendo otra oferta. No se reprocesan las seis entregas anteriores por cambiar este alias ni al volver a aprobar plantillas.

## Validación y publicación

255 pruebas backend focalizadas, 20 frontend focalizadas, TypeScript, ESLint focal, Ruff F/E9 y compilación institucional pasan. Los fallos del simulador SQL (SAVEPOINT/OFFSET/fecha de SQLite), del caso sintético de Flow sin pasos y de la limpieza del mock frontend fueron corregidos antes de publicar; se conservan los cortes de ejecución, sin presentarlos como fallos productivos. Persisten los avisos conocidos de adaptador datetime de SQLite, UUID de la prueba y paquete JavaScript grande. No se declara suite global ni nueva aceptación del roadmap.

Código de07a712162066474607422ac99cb10099a7b35d publicado en codex/siie-review-and-followups y deploy/coolify-rinovaplus mediante avance normal desde 4356057. Se conserva la guarda original de control AI del despliegue base. Backend Coolify nebgx42xqhpxjldhbrx3bgvv en curso al escribir este corte; la aceptación productiva y la nueva revisión de política se consignarán al finalizar. No se modifica el PDF, SIIE SQL, precios, secretos, límites ni otros flujos.

Roadmap sin aceptación nueva: general93,62%; P0–P3 100%; P4 82,29%; P5–P6 100%; P7 82,29%; P8 95%; P9 93,75%; P10 95%; P11 72,50%; P12 auxiliar0% fuera del denominador.

## Cierre productivo

Backend de07a71, despliegue nebgx42xqhpxjldhbrx3bgvv Success; readiness PostgreSQL ready. El módulo instalado coincide con SHA-256 LF local 848f11d7236367fd0eedec6223d81c8b4c572567ffa5647eccf4a2b8bb6d244d. Frontend 5cdf988 contiene sólo el ajuste final de textos/estados y fue comprobado visualmente en producción; los archivos backend son idénticos a de07a71 y no se redesplegaron por ese ajuste. Un fallo de carga de archivos durante la actualización frontend se recuperó mediante el botón de recarga; no se perdió una escritura pendiente ni se repitieron operaciones.

Se guardó la política revisión3 desde la sesión real del titular, con confirmación de identidad mediante sus credenciales guardadas, sin leerlas ni copiarlas. Continúa activa en WhatsApp CBN: 25 rutas iniciales (24 opciones específicas y una general) y 25 rutas de consulta pendiente. Se conservaron las mismas plantillas; tres selecciones que el catálogo mostraba pendientes se restauraron a las plantillas aprobadas Cocina/Repostería antes del guardado. No se cambiaron importes, fechas, contenido Meta ni otras campañas.

La bandeja humana filtrada mostró dos casos. En el caso nuevo se comprobó un solo candidato, nombre completo coincidente y teléfono validado por el endpoint; la acción humana autorizada vinculó la solicitud a la ficha existente sin crear otra. Su envío quedó retenido con prospect_existing_channel_review_required: ya existe una identidad en otro vínculo de canal, por lo que debe revisarse cuenta/teléfono. No se sorteó esa guarda. La consulta anterior cuya identidad había confirmado el titular se revisó mediante la acción de seguimiento; no existía otra ejecución activa, se preparó la ruta acotada de información, y el proveedor confirmó delivered con un único intento. No se repitió su bienvenida anterior porque no había recibido esa respuesta.

Corte final 10 de diciembre, 10:24:45 Bogotá / 15:24:45 UTC: doce recepciones, sin más páginas; doce fichas distintas vinculadas, diez creadas por este proceso y dos existentes reutilizadas. Once ejecuciones con once entregas confirmadas, cero intentos repetidos. Un caso permanece en la pestaña humana por vínculo de canal. Frente al corte del día anterior son siete recepciones nuevas, seis fichas creadas y una reutilizada. Los once PUT rechazados en SIIE siguen con cero correcciones confirmadas. No se confunden las once entregas de este censo con los once seguimientos antiguos que requieren conciliación SIIE.

La interfaz final muestra el motivo de canal y deja de presentar un rechazo histórico como un error activo cuando la respuesta ya se preparó; el recibo cifrado puede conservar ese código como diagnóstico histórico. La prueba correspondiente se añadió antes de publicar el frontend final. No se declara que un estado de campaña preparado sea una entrega; las once entregas se obtuvieron de SendJob con recibos reales.
