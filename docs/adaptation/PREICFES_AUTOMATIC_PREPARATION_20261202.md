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

## Pendientes de integración que SIIE debe acordar

- **WhatsApp distinto al del formulario:** el contrato actual exige `trusted_crm_sender_attestation_and_siie_phone_match`. Tipo y número permiten localizar un registro, pero no autorizan a entregar su PDF a otro número. Hace falta una operación de verificación del nuevo destinatario —por ejemplo código al contacto de origen o revisión acreditada— y un vínculo SIIE que confirme ese método. Rinova no eliminará la igualdad del teléfono ni fusionará fichas por un número de documento declarado. Este recorrido alternativo permanece pendiente; no está automatizado por el cambio actual.
- Corroborar el tipo de documento en la lectura de inscripción, si debe considerarse verificado; hoy sólo el número se coteja.
- Identificar inequívocamente Test/Producción en los eventos. Se conserva el entorno de recepción y se revalida remotamente, pero eso no reemplaza el acuerdo de procedencia del emisor requerido para P26.
- Mantener recuperación GET por `requestId`/`orderId`, sin repetir inscripción/asignación/emisión. Si aparece un fallo externo nuevo, compartir UTC, referencia de operación, HTTP y código seguro, sin datos personales, claves o firmas.

## Validación

Pruebas sintéticas sobre journal real y transporte HTTP simulado cubren las dos modalidades, PDF, idempotencia, política por entorno, revocación, desafíos de identidad, cambios de cuenta/historial, Humano/baja y rutas administrativas. Sin servicios externos ni pagos desde pytest. Validación final y despliegue se registran en `artifacts/live/preicfes-automatic-preparation-20261202.json`.

El build institucional conserva el aviso histórico de chunks grandes; no implica una suite global verde ni una garantía universal de entrega. La prueba real nueva de emisión/entrega y la activación general requieren su propia evidencia. No Moodle, DDL, seeds, cambio de modelos, precios, fechas ni apagados/correos históricos.
