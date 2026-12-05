# PRE-ICFES: nuevos del Excel y campaña — 01/12/2026

Corte secuencial de recibos nativos auditado a **01/12/2026 09:44:09 Bogotá**. Los recibos pueden seguir cambiando. Evidencia agregada: artifacts/live/preicfes-import-launch-20261201.json.

**Campaña Completada:** terminó el despacho nativo. Los recibos de entrega/lectura pueden seguir avanzando; no equivale a entrega al100%.

## Archivo y contraste

El titular pidió agregar sólo los contactos nuevos de PREICFES ALTA COMPETENCIA (1).xlsx y enviarles la campaña PRE-ICFES existente. Archivo SHA256 9723a355bcecc7ff3a2997ec48420f114a3f113e4489455da540eca710a51850: 106 filas de datos, 104 grupos tras consolidar dos repeticiones, 102 móviles válidos distintos y 106 aceptaciones Sí de política de datos. Registro Pendiente y hoja Inscritos son valores del formulario, no matrícula académica ni fecha de última conversación. No se importaron números de documento oficial.

Contraste nativo: 21 listos, 83 retenidos. Alta real: 21 importados, 83 retenidos y cero listos; no se sobrescribieron existentes. De los 83, 80 fueron posibles coincidencias CRM y tres se retuvieron por datos de origen. Uno de estos tres tiene el mismo nombre/teléfono con dos correos: una búsqueda nativa confirmó una ficha existente en Seguimiento y se preservó. Resultado operativo: 81 coincidencias conservadas y dos números inválidos pendientes de aclaración. Son grupos de contacto, no 81 personas únicas verificadas por identidad académica. No se completaron dígitos ni se reenviaron campañas a las coincidencias.

## Habilitación y campaña

Sólo los 21 IDs creados se habilitaron en WhatsApp · CBN: 21 procesados, 21 habilitados y cero adicionales para revisión. Evidencia: aceptación Sí y fecha de formulario por fila, declaración previa del titular sobre políticas/medios CBN y su instrucción expresa de contacto. No se presenta como una verificación jurídica independiente. Vigencia introducida en control del navegador: 03/12/2026 09:00, dentro de dos días; sin renovar históricos, reemplazar revocaciones ni ampliar permisos de cuenta.

Campaña PRE-ICFES · Alta Competencia · Nuevos Excel · 01Dic2026, versión1, activada nativamente. Selección fija de los 21 nuevos IDs y etapas Calificación/Seguimiento; preview 21 elegibles de21 y cero excluidos adicionales. Plantilla cbn_preicfes_promocion_juan_pablo_v1 · es · Marketing · Aprobada por Meta, primer nombre y Juan Pablo. Se conserva etapa posterior Seguimiento sólo tras recibo confirmado, guardando cambios concurrentes del asesor, y cadencia3.000/24h30s. Bajas, avances protegidos, Humano, consentimiento vigente y deduplicación se revalidan nativamente.

Texto aprobado observado: 120horas presenciales/simulacros/materiales/más5.000preguntas/tutorIA24/7;50% hasta16Dic2026, base1.600.000→800.000contado; financiado220.000abono+3cuotas220.000=880.000; inicio13Feb2027 y grupos sábado/domingo. Sin cambios de fichas de programa, precios, calendarios o plantillas Meta. La vista previa inicial sin nombre ni audiencia se descartó antes de crear este borrador, sin mensajes.

## Resultado observado

21 destinatarios, teléfonos y RecipientIDs distintos; los conjuntos coinciden exactamente con las fichas nuevas y las21rutas nativas. Cero cruce con los CSV anteriores PRE-ICFES,45noviembre y22revisados. Variables resueltas. Al corte: 21intentos, 21aceptados por Meta, 15entregados incluyendo3leídos y3respuestas atribuidas. Máximo1intento registrado por destinatario. Estados excluyentes: {"read": 3, "delivered": 12, "failed": 3, "sent": 3}. Motivos: {"provider_delivery_failed": 3}.

Aceptación Meta no equivale a entrega. Los fallos individuales y resultados inciertos no se reintentan por esta tarea; la espera por cadencia no autoriza reducir intervalo. Respuestas sólo atribuidas si referencian el mensaje. Cortes previos preservados; no afirmar cero actividad global por esta configuración.

Una ficha nueva con entrega confirmada fue buscada nativamente y figura Seguimiento. El campo estado_crm del CSV corresponde al snapshot de audiencia y no debe confundirse con la etapa actual; no se afirma un censo de las21etapas.

## Continuidad y validación

Grafo offline ampliado al 01Dic2026 mediante el constructor documental, con fragmentos anteriores conservados y nuevas fuentes completas EOF/SHA. Cuatro pruebas de hashes pasan; el primer intento tuvo permiso denegado en Temp del host y pasó al usar un basetemp nuevo dentro del workspace. No cambios de runtime ni redeploy necesario; no suite completa verde afirmada.

Sin DDL, seeds, servicios, cambios de modelos, nuevos precios/plantillas o SIIEwrites. Sin pruebas/envíos manuales adicionales ni replays. Nombres, móviles, IDs y CSV permanecen sólo en .local. Grafo separado de memoriaCRM, sin MCP/hooks automáticos. P13/P19/P21 iniciales, P22técnico3/5comercial0/5, P23=0/9, P24=0/6 conservados; no correos/apagados históricos.
