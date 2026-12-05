# Seguimiento WP desde la franja roja — 05 diciembre 2026

El titular autorizó importar y contactar a las personas de PREICFES (2).xlsx que aparecen desde la franja roja de SEGUIMIENTO WP, según su programa. Aclaró que la ausencia de nombre no debe excluir a quien tenga teléfono válido. La hoja PRE-ICFES y las filas anteriores a la franja no forman parte de esta operación.

## Fuente y clasificación

- SHA256 del archivo: `b38710d8951d3635ddbf8a5adc7e0fc32583d3c08c9d05d7777165c05b4abe30`.
- La fila 202 es un encabezado rojo repetido, no una persona. Se seleccionaron únicamente las filas 203–502: 300 registros, agrupados en 297 entradas mediante el teléfono; tres consolidaciones de intereses.
- Contraste inicial nativo: 172 listos y 125 para revisión. El alta revalida cada entrada: resultado final 168 importados, 129 para revisión y cero listos. Cuatro coincidencias adicionales se detectaron antes de crear, sin forzar altas.
- De los 129 retenidos, 76 no tienen una ruta de teléfono válida y 53 son posibles coincidencias con CRM. No se afirma que sean 53 duplicados confirmados ni se sobrescribieron sus fichas.
- Hay 71 registros con @usuario de WhatsApp. El texto del usuario no equivale a un BSUID auténtico; no se fabricó número ni identificador de Meta. Los otros cinco problemas de ruta se conservan sin inventar dígitos.
- De las 168 fichas nuevas, 32 carecen de nombre humano. Conservan una etiqueta técnica interna y reciben el saludo fijo «Hola, ¿cómo estás?». Nunca se usa «WhatsApp +número» ni «NO TIENE NOMBRE» como saludo al destinatario.
- Se conservaron los programas literales y las filas de procedencia. Los tres grupos con dos intereses reciben un mensaje conjunto por persona. Una preinscripción no acredita conversación reciente, matrícula académica ni pago; no se importaron documentos oficiales.

## Autorización y destinos

Sólo los 168 IDs recién importados se habilitaron en WhatsApp · CBN, cuenta verificada utilizada en las campañas anteriores. Recibo nativo: 168 procesados / 168 habilitados / cero retenidos. Exportación de destinos: 168 fichas, 168 identidades principales únicas y 168 teléfonos únicos, conjuntos exactos frente al recibo de alta.

La evidencia registrada distingue la declaración del titular sobre las políticas de contacto, formularios y medios CBN de una columna individual de consentimiento, ausente en este Excel. Se añadió la orden actual del titular para este seguimiento. Vigencia introducida en el control local: 07 diciembre 2026 a las 10:00, dentro del máximo de dos días. No se reconsultó la conversión UTC individual. No se renovaron históricos ni se sustituyeron revocaciones.

## Campañas

Se crearon, prepararon y activaron 29 campañas «Excel 05Dic · WP franja roja», separadas por programa y por saludo cuando falta nombre. Las 29 utilizan plantillas retoma_* o la conjunta de varios intereses aprobadas por Meta, español, categoría Marketing y presentación de Juan Pablo. Las plantillas no se modificaron.

| Información solicitada | Personas |
|---|---:|
| Electrónica y Energías Renovables | 47 |
| Repostería y Pastelería | 42 |
| Oferta académica general | 23 |
| Barismo y Bartender | 12 |
| Servicios Farmacéuticos | 11 |
| Enfermería | 9 |
| Cocina | 7 |
| Logística | 3 |
| Primera Infancia | 2 |
| Administrativo en Salud | 2 |
| Contabilidad | 2 |
| Inglés | 2 |
| Asistente Administrativo | 1 |
| Curso Marketing Digital y Creación de Contenido con IA | 1 |
| Turismo | 1 |
| Mensaje conjunto: Enfermería y Logística | 2 |
| Mensaje conjunto: Administrativo en Salud y Electrónica | 1 |
| **Total: un mensaje por persona** | **168** |

La selección fija tanto fichas como destinos principales. Se aplicó explícitamente antes de guardar. Las 29 vistas previas dieron el número esperado: 168 elegibles y cero exclusiones adicionales en conjunto. Filtros Calificación/Seguimiento y etapa tras recibo Seguimiento; cambios posteriores del asesor protegidos. Bajas, avances, control Humano, autorización y deduplicación permanecen activos. Cadencia existente: 3.000 por 24 horas, mínimo 30 segundos entre mensajes. No se cambiaron los flujos históricos de 8/36/60 horas ni se reinscribieron sus destinatarios.

Los 29 CSV anteriores a activar verificaron exactamente 168 destinatarios y teléfonos únicos, cero intentos, cero variables sin resolver, 32 saludos generales y cero etiquetas técnicas en el saludo. El borrador conjunto inicial tenía body.1 fijo vacío: la validación HTML impidió guardarlo y se corrigió a primer nombre antes de preparar o activar; no hubo una campaña ni envío adicional.

## Recibos y límites del corte

Primer corte secuencial de los 29 CSV posteriores a activar, auditado a las 17:42:38 UTC: 168 destinatarios únicos; un intento, una aceptación por Meta, una entrega, cero lecturas, cero respuestas atribuidas y cero errores registrados; 167 preparados. Máximo un intento por destinatario. Turismo ya figuraba Completada; 25 campañas del lote seguían En curso y otras tres habían concluido según el listado. No es un censo simultáneo ni acredita 100% de entrega. Los workers autorizados continúan a la cadencia existente. No se hicieron reintentos manuales.

Los CSV, nombres, teléfonos, IDs y recibos nominales se mantienen únicamente en `.local/wpp-followup-20261205/`; este informe y el grafo contienen datos agregados. Las cifras anteriores son un corte histórico, no un estado en tiempo real.

## Importador Excel solicitado

Se implementó lectura nativa .xls/.xlsx, selección de hoja y filas, identificación de franjas rojas y mapeo de columnas a los campos de la ficha. Usa el mismo contraste y alta revisada del importador existente; no concede autorización ni envía mensajes al importar. Conserva las referencias de origen, retiene conflictos de identidad y permite nombres ausentes con teléfono válido.

Después de crear fichas, ofrece preparar campañas por programa y tipo de saludo. El traspaso mantiene sólo los IDs nuevos claros de esa operación, en memoria de la navegación, sin exponerlos en URL o almacenamiento persistente. No incluye etapas de origen avanzadas ni casos retenidos. El operador elige cuenta y plantilla y revisa el envío por separado. Elegir remitente conserva la audiencia importada exacta; para nombres ausentes selecciona texto fijo y para los demás primer nombre.

Validación: 28 pruebas backend; 30 pruebas de importador/campañas frontend, ampliadas a 88 al integrar los cambios concurrentes de Workspace; TypeScript, ESLint focalizado, Ruff del lector y sus pruebas, diff-check, build general y build workspace usado por Docker pasan. Existe un aviso de tamaño de bundles en Vite, no un fallo de compilación. No se declara verde la suite completa ni una calificación universal de producción.

Commit funcional `364ab750`, integrado con producción en `745a0afb`; push sin force a codex/preinscritos-segmentacion y deploy/coolify-rinovaplus. Main intacto. La actualización conserva los cambios concurrentes de producción. La documentación de despliegue y la comprobación nativa final se registran por separado al terminar.

Los resultados comerciales anteriores, límites de aceptación P13/P19/P21/P22/P23/P24 y pendientes SIIE no se convierten en aceptaciones nuevas. Esta tarea no cambió precios, programas, modelos, matrícula, pagos, DDL, semillas, correo ni credenciales.
