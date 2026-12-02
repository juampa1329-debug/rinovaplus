# Preparación automática de PRE-ICFES y revisión de contado

## Alcance y estado

Implementación de Rinova para preparar inscripciones nuevas desde el webhook, con una política independiente por entorno. Inicialmente desactivada. No se activa SIIE Producción ni se amplía un permiso anterior al publicar el código. P26 conserva **0/8 aceptaciones**: ahora hay implementación en revisión, todavía sin recorrido automático completo de esta preparación ni aceptación institucional. P25 conserva su matriz 22/32 operaciones observadas y 2/8 cierres; no se convierte en 100 % por este cambio.

## Recorrido implementado

1. Recibir y guardar un evento auténtico `registration.created` de PRE-ICFES. El webhook sólo crea una intención local; no espera HTTP financiero ni envía mensajes dentro de su transacción.
2. El worker independiente consulta SIIE y coteja inscripción, estudiante, oferta, período, documento y teléfono. El trabajo queda ligado al entorno de origen.
3. Sólo con un contacto y remitente WhatsApp inequívocos, chat en IA, cuenta verificada, sin baja y ventana abierta, pregunta tipo y número de documento. Exige una respuesta auténtica posterior al desafío aceptado por el canal; no extrae identidad de imágenes, citas o decisiones del modelo.
4. Verifica el número contra SIIE y guarda la identificación cifrada junto a la clasificación CRM. El tipo queda expresamente **declarado**, porque el contrato financiero actual no lo corrobora. La ficha permite consultarlo bajo `crm.read`; no se añade a prompts, metadatos de diagnóstico o grafos.
5. Prepara vínculo, consulta planes y concede herramientas a ese trámite/remitente, ligadas a la versión de la política. Envía las opciones por la cola normal.
6. La elección expresa tras opciones aceptadas permite asignar y emitir: financiado → abono inicial; contado/contando/todo de una → cuota única completa. El PDF se valida y entrega por el outbox existente. Los permisos individuales anteriores conservan su confirmación de PDF; la política nueva usa emisión tras elección.

No se confirman pagos ni se realiza matrícula académica. Se conservan Humano, No contactar, cuenta/remitente, lease, revisión, idempotencia, resultados inciertos, integridad del PDF e interruptor independiente de escrituras. El worker no usa un modelo para decidir identidad, precios, IDs o permisos. Los mensajes antiguos no se reactivan.

## Panel

Admisiones → Inscripción y webhook → Preparación automática de PRE-ICFES. Se consulta el estado antes de habilitar. Guardar requiere permiso administrativo, revisión del entorno y autenticación reciente. Incorporar un recibo anterior es una acción aparte y explícita sobre un evento; no incorpora el histórico en bloque. Cambiar o revocar la política invalida sus trabajos y herramientas anteriores. Test no habilita Producción.

La identificación se consulta desde la ficha CRM, bajo demanda, con procedencia y distinción entre número cotejado y tipo declarado. Se conserva cifrada; otro documento en una ficha ya vinculada exige revisión.

## Piloto existente observado el 2 de diciembre

Las referencias nominales se conservan exclusivamente en el protocolo privado local. El webhook del nuevo piloto llegó y su vínculo fue autorizado expresamente por el titular. GET de corroboración, POST de vínculo y GET de planes devolvieron HTTP 200. La entrada auténtica **«De contado»** terminó en **una asignación confirmada HTTP 200**; la cuota asignada visible es **MATRICULA, 800.000 pesos**. No se repitió el formulario ni se asignó manualmente.

La pregunta del backend decía erróneamente «primera cuota» para contado. Tras un «si», el backend produjo un aviso genérico de revisión. Al consultar el diario nativo se observaron vínculo y asignación, sin orden de emisión; los logs consultados tampoco acreditan un POST de Volante. **No se acredita PDF ni rechazo externo de SIIE para ese intento.** El código anterior absorbía el error sin registrar su categoría, por lo que su causa exacta histórica no puede reconstruirse con esa evidencia. No atribuirlo a vencimiento, saldo o rechazo SIIE sin un código corroborado.

Se corrigió el texto a «cuota única de contado» / «abono inicial», conservando reconocimiento seguro de preguntas antiguas ya aceptadas. Los fallos nuevos conservan sólo un código permitido en diagnóstico y log; se distinguen vínculo vencido, escrituras desactivadas, tiempo agotado y conciliación pendiente. Los errores desconocidos no filtran cuerpos ni se atribuyen al productor. El diario existente se consulta antes de cualquier continuación; nunca se repite un POST incierto.

Las escrituras temporales del piloto se apagaron y se verificó «Configuración guardada / Envíos finales desactivados». Recepción continúa habilitada; pasarela apagada. El permiso individual del piloto se conserva sin activar la política general.

## Reensayo por voz y selección de herramienta

`42722cf6` se publicó en ambas ramas: backend Finished/Success, healthy 17:21:15 UTC y rollout 17:21:50; frontend Finished/Success en su corrida de 60 segundos. Se conservó la pestaña original del Inbox cuando la revisión automática rechazó recargar por su aviso genérico de borradores. Una pestaña nueva verificó la interfaz sin descartar estado.

Se retomó exclusivamente el mismo piloto autorizado, con escrituras Test temporales. Llegó una nota de voz real a las 12:26:31 Bogotá; la generación terminó con OpenRouter Flash y la salida de las 12:28 volvió a describir emisión manual. No se acreditó una orden financiera ni PDF. Ese texto no es una respuesta de SIIE ni demuestra rechazo del productor. Las escrituras se volvieron a apagar, guardar y releer.

La inspección del consumidor identificó dos problemas reproducibles: dependía de que el modelo seleccionara la herramienta incluso ante una petición inequívoca, y el invocador usaba el cuerpo original del audio en lugar de su transcripción atribuible. La corrección prioriza una solicitud clara de PDF sólo con trámite autorizado y fuera de preguntas de orientación. La transcripción debe proceder del mensaje auténtico actual y del audio cuyo ID/hash ya valida el consumidor. No acepta OCR, citas, otro estudiante, negaciones ni instrucciones embebidas. Las elecciones de plan continúan requiriendo texto original explícito; una transcripción no asigna un plan por sí sola. El worker real se prueba con omisión del modelo en texto y audio, entrega de documento y freno posterior Humano.

588 pruebas backend focalizadas pasan tras este ajuste; se conservan 22 UI, tipos, ESLint y build institucional anteriores porque esta segunda corrección no cambia frontend. Su publicación y reensayo nativo se registran por separado: no dar el PDF por entregado a partir de pytest.

### Corte de publicación y cierre temporal

`9ce1bd1c159a55284ad68e9cc08b2ee6e7230b78` publicado en trabajo/despliegue, main intacta. Backend `wayhousftbqyd3nzi8pxw7qu` Finished/Success, healthy **17:40:12 UTC** y rollout **17:40:25 UTC**. Frontend `uus6lhjusrotu1v7m0uhrlka` Success en 82 segundos. La política general se consultó desde la interfaz nueva: **Desactivada**, sin trabajos adoptados ni nuevos permisos generales.

El titular reiteró la autorización del mismo piloto. Se habilitaron temporalmente las escrituras para su continuación, pero al corte no había entrada nueva por texto posterior a la nota de voz de las 12:26. Se solicitó una sola petición auténtica para el reensayo; no se reprodujo la anterior ni se emitió manualmente. Se cerraron otra vez las escrituras y se acreditó **Configuración guardada / Envíos finales desactivados**. Recepción ON, pasarela OFF, permiso individual conservado, conversación en IA. **PDF pendiente de comprobación real; no se declara entrega ni aceptación institucional.**

### Reensayo de contado confirmado — 2 de diciembre, 12:48 Bogotá

Este corte posterior sustituye únicamente la espera de entrada y entrega anterior. El cliente envió auténticamente **«Envíame el PDF» a las 12:47:16** en el mismo chat autorizado. Se reabrieron sólo las escrituras temporales del piloto. La operación de IA quedó **completed / OpenRouter Flash** y el diario nativo incorporó **una emisión confirmada HTTP 200**, conservando la única asignación de contado anterior y su vínculo. No hubo otro formulario, asignación ni emisión manual.

La salida IA de **12:48:52** adjunta el PDF del **pago completo de contado, 800.000 pesos**, con advertencia de Test. Inbox y Diagnósticos muestran **Leído / 1 intento de envío**; se observó un único adjunto de volante en el hilo. Aproximadamente 96 segundos desde esa entrada hasta crear la salida; no es una garantía universal ni la hora exacta del recibo de lectura. La entrega pasó por la cola normal del agente; no se usó el botón manual de emitir o de enviar archivo. Referencias de inscripción, operación, volante y chat sólo en el protocolo privado local.

Al terminar se apagaron las escrituras y se releyó **Configuración guardada / Envíos finales desactivados**. Recepción ON, pasarela OFF, chat en IA y permiso individual original conservado. Política general OFF; ninguna adopción en bloque ni activación productiva. Pagos y Moodle: cero. El recorrido acredita emisión y entrega de contado sobre el piloto preparado individualmente; **no acredita todavía la preparación automática general desde un webhook ni completa P26**. Los criterios previos de P25/P26 y otras fases se mantienen.

## Pendientes de integración que SIIE debe acordar

- **WhatsApp distinto al del formulario:** el contrato actual exige `trusted_crm_sender_attestation_and_siie_phone_match`. Tipo y número permiten localizar un registro, pero no autorizan a entregar su PDF a otro número. Hace falta una operación de verificación del nuevo destinatario —por ejemplo código al contacto de origen o revisión acreditada— y un vínculo SIIE que confirme ese método. Rinova no eliminará la igualdad del teléfono ni fusionará fichas por un número de documento declarado. Este recorrido alternativo permanece pendiente; no está automatizado por el cambio actual.
- Corroborar el tipo de documento en la lectura de inscripción, si debe considerarse verificado; hoy sólo el número se coteja.
- Identificar inequívocamente Test/Producción en los eventos. Se conserva el entorno de recepción y se revalida remotamente, pero eso no reemplaza el acuerdo de procedencia del emisor requerido para P26.
- Mantener recuperación GET por `requestId`/`orderId`, sin repetir inscripción/asignación/emisión. Si aparece un fallo externo nuevo, compartir UTC, referencia de operación, HTTP y código seguro, sin datos personales, claves o firmas.

## Validación

Pruebas sintéticas sobre journal real y transporte HTTP simulado cubren las dos modalidades, PDF, idempotencia, política por entorno, revocación, desafíos de identidad, cambios de cuenta/historial, Humano/baja y rutas administrativas. Sin servicios externos ni pagos desde pytest. Validación final y despliegue se registran en `artifacts/live/preicfes-automatic-preparation-20261202.json`.

El build institucional conserva el aviso histórico de chunks grandes; no implica una suite global verde ni una garantía universal de entrega. La prueba real nueva de emisión/entrega y la activación general requieren su propia evidencia. No Moodle, DDL, seeds, cambio de modelos, precios, fechas ni apagados/correos históricos.
