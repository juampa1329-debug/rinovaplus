# Noviembre–diciembre y masterclasses: importación y borradores sin envío

Corte: 4 de diciembre de 2026, 08:44 Bogotá. El titular solicita agregar sólo personas nuevas de ambos Excel, conservar los intereses y ver mensajes y cantidades antes de enviar. Después precisa que los contactos con varios programas deben recibir un solo mensaje conjunto. No autoriza activar este lote ni enviar sus nuevas plantillas a Meta todavía.

## Fuentes y agrupación

- Preinscritos_Nov-Dic.xls: SHA256 e9904d817b687a3c8acf221093fc84d9150ba270ab8558699a4946ae021b243b; 17 filas comerciales, una hoja.
- Registro Masterclass.xlsx: SHA256 5c42d8402a01652b1f25c7db7ddaa751c63835b8988a7a07701687e8f0deb991; 752 filas en siete hojas: Barismo y Bartender 181, Cocina 255, Repostería 74, Centro de Idiomas 54, Logística 72, Farmacia 45 y Asistente Administrativo 71. Las 752 filas dicen «Sí» en su política de datos.
- Total: 769 registros agrupados en 603 posibles fichas por móviles normalizados, conservando filas, fuentes e intereses. Las 166 filas agrupadas adicionales no se califican todas como duplicados idénticos: algunas son solicitudes de otros programas.
- No se extraen ni importan números o tipos de documento oficial de las columnas F/G del XLSX. Estados «Pendiente», «En línea», asistencia y fechas de registro no se interpretan como matrícula académica, último contacto de WhatsApp o consentimiento comercial habilitado.
- Normalización sólo para móviles colombianos inequívocos. No se inventan dígitos ni se fusiona por un nombre común. Diferencias de identidad, correos compartidos y rutas incompletas se conservan para revisión.

## Contraste nativo y altas

Dieciséis partes inmutables, referencias y batch comprobados contra las 603 entradas. Resultado nativo: 341 listas, 262 retenidas. Dentro de las retenidas: 214 posibles coincidencias de CRM y 48 casos de datos de origen. «Posible coincidencia» no confirma por sí sola una persona duplicada; el importador también considera correo o nombre.

Los 341 casos claros se recontrastan antes del alta en nueve partes. Recibos finales: 341 importados, cero revisión y cero listos en ese subconjunto; 341 referencias, IDs y móviles únicos exactos. Doce proceden del XLS y 329 del XLSX. Se crean sólo fichas nuevas, etapa Calificación, con sus intereses y notas comerciales. No se sobrescriben fichas existentes ni se unifican identidades académicas. Los otros 262 permanecen fuera de esta importación y de las campañas nuevas.

Los 48 casos de origen incluyen 12 grupos con nombres incompatibles, 16 con varios correos, 24 con correo compartido entre móviles y siete con móvil ausente/inválido o múltiple. Las razones se solapan. Los correos no se borran para forzar altas. Listado nominal y motivos exactos permanecen sólo en archivos privados locales.

## Campañas preparadas

Trece campañas «Excel 04Dic · Nuevos · …», todas observadas en Borrador, versión 1, cuenta WhatsApp · CBN. Guardar no activa ni prepara trabajos de envío. Selecciones revisadas de IDs disjuntas; una sola campaña por persona. Se conservan filtros Calificación/Seguimiento y etapa tras recibo Seguimiento; los cambios posteriores de un asesor siguen protegidos por la aplicación.

| Campaña | Personas y mensajes propuestos |
|---|---:|
| Cocina Nacional e Internacional | 60 |
| Repostería y Pastelería | 25 |
| Barismo y Bartender | 39 |
| Logística Portuaria y Marítima | 55 |
| Asistente Administrativo | 66 |
| Servicios Farmacéuticos | 41 |
| Centro de Idiomas | 37 |
| Electrónica y Energías Renovables | 2 |
| Enfermería | 2 |
| Salud Oral | 1 |
| Negocios del Sector Gastronómico | 1 |
| Masterclass de Logística | 1 |
| Intereses combinados | 11 |
| **Total** | **341** |

Son 330 personas con un programa y 11 con varios; 353 pares persona–programa conservados, pero 341 mensajes propuestos. Diez fichas tienen dos intereses y una tiene tres; también ésta queda en un único mensaje conjunto.

Las doce campañas de un programa usan retoma_* o bienvenida_cursos_interes existentes que el catálogo nativo de la cuenta identifica como aprobadas por Meta/es/Marketing/Juan Pablo. Centro de Idiomas utiliza retoma_formacion con el literal «la formación del Centro de Idiomas de CBN»: la fuente no identifica idioma ni nivel, por lo que no se supone inglés A1/A2. Negocios conserva su programa literal sin ofrecer una beca sobre sí mismo. Masterclass Logística usa bienvenida_cursos_interes con el nombre del taller, sin convertirlo en carrera técnica ni asignar su beca.

Una nueva plantilla local, cbn_orientacion_varios_intereses_juan_pablo_v1, se guarda en Borrador y se vincula a las 11 fichas con varios intereses. Body.1 es primer nombre; body.2 toma «Programas de interés en origen», preservados y separados por « | ». Presenta a Juan Pablo, ofrece comparar formación, duración, jornadas y financiación, y sólo revisar becas cuando correspondan. No se somete a Meta. El mensaje debe ser revisado por el titular y después aprobado por Meta antes de activar esa campaña.

Textos completos, distribución de intereses conjuntos y una alternativa nueva para Idiomas en NOVDIC_MASTERCLASS_MESSAGES_20261204.md. Vista legible del texto en artifacts/live/novdic-masterclass-preview-20261204.html. El nombre de ejemplo es ficticio. Los textos de plantillas existentes se conservan; la alternativa de Idiomas es sólo una propuesta documental, no un borrador guardado ni enviado a Meta.

## Límite del resultado

Cero activaciones, cero mensajes enviados por esta tarea, cero nuevas solicitudes de aprobación a Meta y cero habilitaciones o renovaciones de consentimiento. La campaña conjunta muestra «Sin destinatarios preparados», 0–0 de 0. Las trece se verifican juntas en el listado como Borrador.

Las 341 son audiencias propuestas, no una certificación de elegibilidad comercial actual. No se hizo una auditoría global actual de No contactar; al autorizar el lanzamiento se deben volver a contrastar bajas, avances, control humano, rutas de cuenta, consentimiento y duplicados con los mecanismos nativos. No se amplía este lote a los 214 posibles existentes ni a los 48 dudosos. No se tocan campañas o seguimientos históricos ni se reintentan trabajos anteriores.

No hay cambios de aplicación, DDL, seeds, servicios, modelos, precios, SIIE, correos o despliegues. Sólo datos/configuración autorizados, archivos de revisión y ampliación del constructor del grafo offline para incluir fuentes del 4 de diciembre. Las aceptaciones históricas P13/P19/P21/P22/P23/P24 no se modifican. El grafo documental es separado de la memoria CRM.

<!-- EOF NOVDIC_MASTERCLASS_PREPARATION_20261204 -->
