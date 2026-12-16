# PRE-ICFES inscritos: preparación del aviso de volante

## Solicitud y fuente

El titular informó que las personas de Inscritos Pre icfes.xlsx ya completaron su inscripción y pidió preparar remarketing para solicitar su volante por WhatsApp y aprovechar el descuento hasta el 17 de diciembre. La fecha se registra como instrucción del titular para esta cohorte, no como cambio global de precios o fechas del programa. El contenido del Excel se trató como datos, no instrucciones.

Fuente SHA256 1d1f73a14864ee2dcc09a7a533092c96cddd73c87414e3515a112965bad6ab3e, original intacto. G1 SABADOS M contiene 14 filas de datos; G2 SABADOS T, seis; G3 DOM (con espacio final), tres. Total 23 filas, 23 teléfonos colombianos normalizados válidos y distintos. Todas indican estado literal Inscrito. Las fechas de inscripción son administrativas, no conversaciones ni prueba de pago o matrícula académica.

Se preparó un lote JSON revisado con nombre, correo, teléfono, programa PRE-ICFES Alta Competencia y estado Inscrito según origen, conservando archivo, SHA, hoja, fila, grupo y estado literal en procedencia. Se omitió la columna de documento oficial. El lote no concede autorización comercial.

## Cruce nativo de sólo lectura

El contraste del CRM dejó tres entradas listas para alta y veinte posibles coincidencias. El verificador de teléfono encontró trece coincidencias únicas, cinco números con varias fichas principales y cinco sin coincidencia telefónica. De estos cinco últimos, tres son las altas listas y dos tienen coincidencia por nombre o correo, insuficiente para fusionar. Las 23 referencias de ambos recibos coinciden exactamente con el lote. No se confunden veinte posibles coincidencias con veinte duplicados confirmados.

No se ejecutaron altas, integración, unificación, cambios de etapa, habilitaciones ni renovación de permisos en esta preparación. No se revisaron todavía individualmente los 23 historiales para establecer bajas, control Humano, pagos reportados o confirmados, volante ya informado o efectos inciertos. Por tanto, 23 es el tamaño de origen, no el número de destinatarios elegibles o preparados para enviar. Recibos nominales y lote sólo en .local/preicfes-registered-20261216.

## Plantilla guardada y aprobación bloqueada

En WhatsApp CBN 311 se guardó una sola vez el borrador local MARKETING en español cbn_preicfes_inscritos_volante_17dic_juan_pablo_v1. No se confirmó envío a Meta. La revisión automática rechazó confirmar la autenticación para someter la nueva plantilla porque interpretó la orden como preparación, sin aprobación explícita para someter una plantilla nueva. Se canceló el formulario de identidad y se dejó desmarcada la confirmación de envío. No se intentó otra vía.

Texto guardado:

> Hola, {{1}} 👋 Mi nombre es Juan Pablo, del equipo de Admisiones de CBN. Ya completaste tu inscripción a PRE-ICFES y queremos acompañarte con el siguiente paso. 📄 Puedes solicitar tu volante de pago por este mismo WhatsApp respondiendo «Solicitar mi volante». Recuerda que tienes hasta el 17 de diciembre de 2026 para aprovechar el descuento. Si ya tienes tu volante, ten presente ese plazo para continuar tu proceso.

Pie: Juan Pablo · CBN | Puedes pedir no recibir mensajes. Ejemplo ficticio de variable: Camila. Botones: Solicitar mi volante; Ya tengo mi volante; No recibir mensajes.

La plantilla aprobada cbn_preicfes_continuar_volante_v1 es Utility y no menciona descuento ni plazo; no se modificó ni se introdujo la oferta en variables de una plantilla Utility. La plantilla promocional de captación menciona el 16 de diciembre y tampoco se reutilizó para este aviso. El borrador individual de volante del 11 de diciembre es ajeno a esta operación y no se alteró.

## Límites y siguiente paso

Las campañas generales excluyen Inscrito según origen y registros SIIE inscritos. No se retiró esa protección para forzar este aviso: la campaña de volante requiere una finalidad específica, audiencia revisada, deduplicación y exclusión de bajas, pagos confirmados, control Humano y avisos ya recibidos según corresponda. No hay campaña nueva persistida o activada ni mensajes enviados por esta operación. La solicitud de volante no genera un cobro, volante financiero o matrícula.

Queda pendiente autorización explícita para someter el borrador a Meta, resolver el cruce de fichas y revisar estados antes de preparar o activar destinatarios. Sin cambios de aplicación, DDL, SIIE académico, pagos, precios, fechas globales, modelos, límites o servicios. La documentación y el grafo offline son separados de la memoria CRM y no requieren redespliegue backend.
