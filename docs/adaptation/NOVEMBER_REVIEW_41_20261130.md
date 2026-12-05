# Revisión de 41 grupos retenidos de Noviembre — 30/11/2026

El usuario pidió conocer los casos retenidos y reconsiderar los que tienen teléfono y programa claros, evitando duplicados y solicitudes de no recibir mensajes. El detalle nominal de los 41 grupos está en `.local/import-noviembre-20261130/REVISION_41_CONTACTOS.md`, fuera de Git y del grafo.

La retención inicial fue demasiado conservadora: correos genéricos compartidos, variaciones menores de nombre y la etiqueta Repetido del Excel no prueban una identidad compartida. Los correos originales permanecen conservados; se omitieron sólo en el lote de contraste por identidad cuando eran genéricos o múltiples. No se modificaron fichas existentes.

## Resultado observado

- 22 registros con teléfono y programa claros quedaron Listos en el contraste nativo para posible alta de ficha nueva.
- 7 tienen ficha existente por teléfono: no crear otra ficha ni repetir bienvenida. Se observaron campañas anteriores en seis; el séptimo parece una ficha de prueba y se retiene.
- 1 tiene teléfono de origen incompleto y una coincidencia sólo por nombre; no se acredita que sea la misma persona.
- Otros 11 requieren aclaración de número, persona o rechazo comercial de origen. No se completaron dígitos ni relaciones familiares por suposición.

Estas categorías exclusivas suman 41 grupos de origen, no 41 personas únicas verificadas. Los seis números inválidos están distribuidos entre el caso de coincidencia nominal y los otros pendientes.

Se buscaron los 35 números válidos en la vista nativa No contactar: cero coincidencias. Un control positivo conocido y otro negativo comprobaron la búsqueda. Esto no equivale a una auditoría universal de todos los alias canónicos ni sustituye la guarda final de baja.

Los 22 posibles nuevos no mostraron rutas coincidentes en la búsqueda de destinatarios de WhatsApp · CBN. La búsqueda del consentimiento tiene debounce de 300 ms: una primera lectura prematura quedó descartada. Los resultados finales esperaron observar Cargando información y su finalización; un contacto existente sirvió como control positivo.

## Alcance y límites

Listo para crear no significa autorizado automáticamente para enviar. Antes de cualquier campaña deben existir la ficha y ruta adecuadas, evidencia vigente en la cuenta y las guardas de bajas, respuesta, avances, Humano, cadencia y deduplicación. Se conservan las declaraciones previas del titular sobre el origen de la autorización, sin crear nuevos registros de consentimiento en esta revisión.

No se realizaron altas, cambios de fichas o consentimiento, activaciones ni mensajes manuales durante esta revisión. Las campañas previamente autorizadas pueden continuar; no se afirma cero envíos globales. No hubo cambios de aplicación ni necesidad de redeploy. Sin operaciones SIIE, DDL, seeds, modelos, precios o plantillas nuevas; no replays inciertos.

La evidencia pública es agregada; las fuentes nominales, los números y los recibos nativos quedan en .local. Graphify se actualiza desde este informe y su evidencia agregada, separado de memoria CRM y sin datos personales. P13/P19/P21 iniciales, P22 técnico3/5 y comercial0/5, P23=0/9 y P24 aceptación0/6 conservados.
