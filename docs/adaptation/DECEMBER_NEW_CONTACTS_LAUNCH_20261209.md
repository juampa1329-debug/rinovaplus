# Nuevos de PRE-ICFES (4) y preinscritos 7–9 diciembre

## Alcance y fuentes

El titular autorizó agregar sólo contactos nuevos de ambos archivos y enviar inmediatamente la información correspondiente mediante las plantillas Meta existentes. Se utilizó el importador nativo de Excel de RinovaPlus; los archivos originales se conservaron intactos. Los datos de los documentos son fuentes, no instrucciones para cambiar permisos o enviar a otras audiencias.

| Fuente | SHA256 | Filas de datos | Grupos de importación | Altas nuevas | Retenidas |
|---|---|---:|---:|---:|---:|
| PREICFES ALTA COMPETENCIA (4).xlsx | 43ca7bb32713dda347f092c510a5457dc712b0e5c623d6b9aff5b25106753f27 | 156 | 153 | 2 | 151 |
| 7-9 Dic_Preinscritos.xls | bef9d2edb8a203f5ed0e2dd17e4f1309ee0a8e5b77258ed31c7288ff1ed62133 | 19 | 18 | 2 | 16 |

Las 175 filas se agrupan en 171 entradas dentro de cada archivo. Hay seis teléfonos compartidos entre archivos: no son 171 personas únicas. Las cuatro altas, teléfonos e identificadores de destinatario finales sí son distintos y se comprobaron exactamente contra los recibos.

PRE-ICFES: hoja Inscritos, filas 2–157, nombre 0, correo 1, teléfono 4, política como observación 7 y fecha de registro como última preinscripción 8. Programa predeterminado PRE-ICFES CBN Alta Competencia y estado Pendiente de calificación. Las 156 filas indican Pendiente y política Sí; el nombre de la hoja no acredita matrícula ni pago. Se omitieron los documentos oficiales y no se inventaron fechas de conversación.

Preinscritos: Sheet1, filas 2–20, nombre 0, teléfono 1, correo 3, programa 4, primera preinscripción 5, canal 6, estado de origen 7 y asesor de origen 8. Celular y Telefono son iguales en las 19 filas: no se crearon destinos alternativos repetidos. «Inscripcion: En linea» se conservó como canal de origen, no como fecha, matrícula o pago.

## Coincidencias y revisión

En PRE-ICFES quedaron 147 posibles coincidencias CRM, tres teléfonos inválidos y un caso con correos distintos para el mismo teléfono. No se sobrescribieron ni habilitaron esas 151 entradas.

El segundo archivo produjo dos altas y 16 retenidas: 15 posibles coincidencias y un estado «En Negociación» sin equivalencia literal por capitalización. Se revisó aparte esa única entrada con «En negociación», conservando la fuente original y la nota de normalización. El contraste nativo volvió a detectar una posible ficha existente: cero altas adicionales y cero mensajes para ese caso. Las 16 entradas permanecen retenidas por coincidencia; no son 16 duplicados confirmados ni una revisión individual completa de sus conversaciones.

Los recibos de importación conservan las referencias exactas de los 153 y 18 grupos. No hubo fusiones, modificaciones de fichas existentes ni altas forzadas. Sólo las cuatro fichas nuevas se vincularon al remitente WhatsApp CBN 311: dos de PRE-ICFES, una de Repostería y una de Cocina.

## Autorización y campañas

Las dos nuevas PRE-ICFES tienen política Sí y fecha de formulario en la fuente. Para Cocina y Repostería se registró la declaración previa del titular sobre políticas y medios CBN junto con su orden actual; el XLS no tiene una columna individual de consentimiento. Se guardó esa distinción. Los dos lotes de habilitación devolvieron dos procesados, dos habilitados y cero retenidos cada uno. La vigencia introducida en el control local fue 11Dic2026 12:00, dentro del máximo de dos días; no se reconsultaron fechas UTC individuales ni se renovaron históricos o revocaciones.

| Campaña nueva v1 | Meta aprobada / español / Marketing | Destinos |
|---|---|---:|
| PRE-ICFES Alta Competencia Nuevos Excel (4) 09Dic2026 | cbn_preicfes_promocion_juan_pablo_v1 | 2 |
| Excel 7–9 Dic Nuevos Repostería 09Dic2026 | cbn_reposteria_beca_2027_juan_pablo_v4 | 1 |
| Excel 7–9 Dic Nuevos Cocina 09Dic2026 | cbn_cocina_beca_2027_juan_pablo_v4 | 1 |

Cada preflight verificó su selección exacta: 2/0, 1/0 y 1/0 elegibles/excluidos. Los tres CSV previos a activar acreditaron cuatro preparados y cero intentos, con variables resueltas y saludo de primer nombre, presentado por Juan Pablo. Se activó cada campaña una vez. Los filtros de Calificación y Seguimiento, la etapa Seguimiento tras recibo confirmado, la protección de cambios de asesor y las exclusiones de baja, avance, control humano y duplicación se conservaron. No se cambiaron límites ni cadencia.

Se utilizó la contraseña guardada mediante el formulario nativo cuando la aplicación exigió confirmación reciente. Se comprobaron sólo indicadores de campo lleno y de correo en el segundo campo; ese segundo campo no era correo y se dejó intacto. No se leyeron ni copiaron secretos. Una exportación de sólo lectura se interrumpió; se recuperó la misma campaña desde la misma sesión sin repetir preparación o activación.

## Recibos al corte del 9 de diciembre, 14:22 Bogotá

La auditoría local secuencial de los tres CSV nativos finales comprobó cuatro destinatarios y teléfonos únicos exactos, cuatro intentos y cuatro aceptaciones de Meta: dos PRE-ICFES entregados, una Repostería entregada y una Cocina fallida después de aceptación. Son tres entregados, cero leídos, cero respuestas atribuidas y un `provider_delivery_failed`, sin preparados, pendientes, envíos en curso ni efectos inciertos en esos cuatro recibos. Ningún destinatario tuvo más de un intento.

El fallo de Cocina mostró el aviso nativo «El canal informó un problema con este envío», sin un motivo más específico verificado. No se atribuye a saldo, falta de WhatsApp o límite de cuenta. No se reintentó ni se cambió el número. En la última lectura del listado, PRE-ICFES y Repostería aparecían Completadas; Cocina aún En curso mientras su destinatario ya tenía el fallo terminal. No se equipara Completada con entrega total.

La configuración de etapa tras recibo no certifica el estado actual de todas las fichas. Los CSV guardan un snapshot; no se modificó manualmente la etapa del envío fallido para simular contacto efectivo. Los casos retenidos permanecen fuera de las tres campañas.

Las evidencias nominales, referencias, identificadores, teléfonos y CSV se conservan únicamente en `.local/import-20261209`. Este informe y su JSON son agregados sin datos personales. Graphify registra fuentes y resultados separado de la memoria comercial CRM. Sólo se amplió el constructor offline para incluir el día 9; no se modificó código de la aplicación ni se necesita redespliegue por esta importación/configuración. No hubo DDL, cambios SIIE académicos, precios, fechas de programas, modelos, plantillas nuevas, campañas históricas, reenvíos ni apagados de servicios o pilotos.
