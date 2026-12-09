# P25 · Validación de las APIs SIIE en Test, sin Moodle

> Reensayo del 4 de diciembre de 2026: [resultado vigente](SIIE_API_RECHECK_20261204.md). Requisitos/condiciones de G1 y valores 10°/11°/UNIÓN LIBRE ya están presentes y legibles; G2 es de tarde. Persisten una etiqueta de Beca mal codificada y generated_at casi tres horas adelantado. PagoEstado del volante actual y descarga del PDF existente funcionaron. No hubo nuevas escrituras ni cobertura adicional de negativos; se conservan 22/32 y 2/8, P26 sin activar. Los apartados anteriores se conservan como historia cuando contradigan este reensayo.


**Estado vigente: P25 en curso, corte 1 de diciembre de 2026 a las 20:04 Bogotá. 22/32 operaciones con algún caso nativo; ninguna fila completamente aceptada; 2/8 criterios de cierre.** Formulario público/webhook, nueva corroboración/vínculo/planes y alta de aspirante observados. Corrección multipart 20e0bdd desplegada y reensayada; 408 pruebas backend focalizadas pasan. Corrida parcial cerrada con escrituras OFF, pasarela OFF y 44 Humano. [Informe vigente y pendientes](P25_SIIE_TEAM_HANDOFF.md). P26 0/8, sin activar.

## Fuente y decisiones del titular

Guía: `GUIA-PRUEBAS-API-SIIE-RINOVA.md`, aportada el 1 de diciembre de 2026. SHA-256: `d77c89013c4133d1d89fe01dfd86de184a9357e5e5e49cd3c16e4f9c08fe23dd`. El original aportado se conserva sin modificar.

La guía enumera 29 rutas y 32 operaciones de negocio, con numeración 1–14 y 22–39. No enumera una ruta denominada Inscripción Moodle. Por instrucción expresa del titular, se excluye cualquier inscripción en Moodle, aunque aparezca posteriormente en otra colección, anexo o versión. No se resta una operación inexistente del inventario ni se inventa su URL. La inscripción normal `Api/CRM/v1/Inscripcion.aspx` y la corroboración `PreIcfes/Inscripcion.aspx` sí permanecen dentro del alcance.

El paso a Producción y la automatización para todos los inscritos se reservan a [P26](P26_PREICFES_PRODUCTION.md). P23 y P16 conservan sus aceptaciones anteriores; esta matriz amplía y ordena la validación, sin declararlas completadas.

## Qué ya funcionó y qué sigue sin acreditar

| Evidencia | Resultado conocido | Límite |
|---|---|---|
| Piloto propio de PRE-ICFES financiado | Formulario, webhook, vínculo revisado, consulta de planes, elección expresa, asignación y emisión por IA, PDF privado enviado una vez y leído; cero pagos | Caso dirigido en Test. Preparación del vínculo y permiso aún revisadas. No habilita a todos los inscritos |
| Confirmación natural | La afirmación reciente ante la pregunta financiera aceptada continuó hasta el PDF | Una pregunta mayor de quince minutos se renueva; no autoriza usar indefinidamente un sí antiguo |
| Pruebas focalizadas del agente/adaptador | Servicio, worker, idempotencia, guardas y PDF con transporte simulado comprobados previamente | No se convierten en evidencia nativa de todos los endpoints |
| Resto de la guía | Lecturas y casos nativos registrados en la matriz estructurada y el informe vigente | La cobertura parcial no acredita todos los positivos y negativos de las 32 operaciones |

El piloto propio vigente está documentado en [el informe del agente](SIIE_AGENT_AUTOMATION_20261201.md) y su [evidencia agregada](../../artifacts/live/siie-agent-automation-20261201.json). Las referencias nominales permanecen privadas. Los antecedentes externos de la guía no se atribuyen a Rinova sin corroboración propia.

## Diferencias entre la guía y el consumidor actual

- La guía todavía describe la emisión/entrega automática como pendiente. El piloto financiado propio ya la acreditó; faltan su generalización y los demás casos.
- Las variables `SIIE_PREICFES_AUTOMATION_TEST_*` y los archivos `siie_preicfes_automation.py` / `siie_preicfes_delivery.py` citados por la guía no existen en esta revisión de Rinova. No crearlos ni configurarlos por copia. La implementación vigente usa `siie_agent.py`, `siie_preicfes.py`, el worker de respuestas y una autorización revisada por trámite/entorno/remitente.
- La guía declara que el emisor actual sólo publica `registration.created` del formulario público PRE-ICFES. Se verificará ese alcance; no se supondrá que las altas CRM, documentos o seguimientos emiten el mismo webhook.
- Un 422 comercial por fuente incompleta requiere clasificar qué falta en SIIE. No completar precios o condiciones en Rinova para forzar una oferta cotizable.
- Los POST de pago 35/36 sólo verifican el circuito cerrado si se acredita antes que la pasarela está apagada. El 503 contractual esperado cuenta como protección aprobada, no como un cobro fallido.

## Entorno, datos y orden de ejecución

Sólo `https://siieplus.online/SIIEWebPlusTest/`, con barra final, la clave actual guardada en backend y catálogos del propio entorno. No se cambia la URL base productiva ni se migran trabajos pendientes. Mantener originales los IDs y referencias de pruebas ya conciliadas; no repetir la inscripción ni emisión de los pilotos anteriores.

Ejecutar desde RinovaPlus. Si falta un consumidor o control para una operación, registrar **Bloqueado por configuración / pendiente Rinova**, en vez de saltar el backend mediante llamadas ocultas del navegador. Los contratos Postman sirven de referencia; no se lanza una colección entera con escrituras abiertas.

1. Preparar fixtures ficticios, dos chats controlados y un período ofrecido e histórico. Primero lecturas y catálogos.
2. Admisiones y estudiantes: filtros, ficha, historial y paginación.
3. Seguimientos: POST y PUT sólo sobre la fila ficticia de la integración; ninguna corrección sobre un seguimiento nativo ajeno.
4. Inscripción CRM y documentos: cuerpo revisado, adjuntos sintéticos y cotejo del recibo nativo. La aceptación de políticas corresponde al participante cuando aplique.
5. Formulario PRE-ICFES y webhook: correlación del evento y proyección CRM, sin confundir un ACK con un envío WhatsApp.
6. Finanzas: probar financiado y contado sobre fixtures distintos; cada asignación y emisión conserva su intención y referencia. No usar otro registro para encubrir una operación incierta.
7. Negativos de seguridad, concurrencia, fallos, aislamiento y control IA/Humano. Los fallos destructivos o de proveedor se simulan en fixtures aislados; no se provocan caídas de servicios compartidos.
8. Cierre: conciliar conteos, conservar pendientes, gateway/escrituras OFF y chat del piloto en Humano. Deshabilitar el permiso temporal, o documentar expresamente una excepción revisada; una configuración de prueba no se generaliza por omisión.

## Matriz por operación

Cada fila exige positivo y negativos pertinentes, además de releer el resultado nativo. Cuando haya paginación, comprobar segunda página y cierre. Los códigos siguientes provienen de la guía y deben cotejarse con el contrato efectivo.

| Nº original | Método y ruta relativa | Esperado | Caso positivo | Negativos / límite | Estado de nueva corrida |
|---|---|---|---|---|---|
| 1 | GET `Api/CRM/v1/Periodos.aspx` | 200 | Período ofrecido/activo e históricos coherentes | incluirHistoricos=2; filtros duplicados | Pendiente |
| 2 | GET `Api/CRM/v1/EstadosSeguimiento.aspx` | 200 | Estados con ID y tipo válidos | Clave inválida; estado ajeno al catálogo | Pendiente |
| 3 | GET `Api/CRM/v1/FiltrosAdmisiones.aspx` | 200 | Filtros corresponden al período efectivo | Período inválido; filtros residuales | Pendiente |
| 4 | GET `Api/CRM/v1/Aspirantes.aspx` | 200 | Filtros y primera/segunda/última página consistentes | offset fuera de rango; q excesivo; conjunto vacío | Pendiente |
| 5 | GET `Api/CRM/v1/Aspirante.aspx` | 200 | Ficha coincide con ID y contexto del listado | ID cero, inexistente o ajeno | Pendiente |
| 6 | GET `Api/CRM/v1/HistorialSeguimiento.aspx` | 200 | Historial ordenado y paginado; nativos identificados | Contexto ajeno; fila nativa protegida | Pendiente |
| 7 | POST `Api/CRM/v1/Seguimientos.aspx` | 201 | Una observación ficticia y recibo persistidos | UUID/cuerpo repetidos o divergentes; revisión y estado inválidos | Bloqueado por configuración |
| 8 | PUT `Api/CRM/v1/Seguimientos.aspx` | 200 | Corrección de la fila creada por la integración | Revisión obsoleta; fila ajena; actualización concurrente | Bloqueado por configuración |
| 9 | GET `Api/CRM/v1/Commercial/Programs.aspx` | 200 | Programa, período, revisión y cursor coherentes | Cursor de otro período o filtro | Pendiente |
| 10 | GET `Api/CRM/v1/Commercial/ProgramOffers.aspx` | 200 | Ofertas por programa; offer_id compuesto conservado | Confundir programa/oferta; cursor ajeno | Pendiente |
| 11 | GET `Api/CRM/v1/Commercial/Offer.aspx` | 200 completa / 422 parcial | Oferta completa utilizable; parcial bloqueada | Datos incompletos; ID sin sufijo; 503 simulado | Bloqueado por configuración |
| 12 | GET `Api/CRM/v1/Estudiantes.aspx` | 200 | Estado 0 y otros estados; dos páginas verificadas | Filtro inválido; confundir listado con corroboración financiera | Pendiente |
| 13 | GET `Api/CRM/v1/Estudiante.aspx` | 200 | Matrículas, períodos, ofertas y nulos fieles | Estudiante ajeno o inexistente | Pendiente |
| 14 | GET `Api/CRM/v1/FiltrosEstudiantes.aspx` | 200 | Filtros por período; preservar estado 0 | Período inválido y cambio de contexto | Pendiente |
| 22 | POST `Api/CRM/v1/AspiranteRegistro.aspx` | 201 | Alta ficticia única; sin matrícula inferida | Duplicado; contexto cruzado; timeout sin repetir a ciegas | Pendiente · positivo nativo tras corrección Rinova; negativos abiertos |
| 23 | GET `Api/CRM/v1/DocumentosRequeridos.aspx` | 200 | Iniciales/posteriores y reglas de menor verificadas | Estudiante ajeno; marca SQL no equivale a archivo | Pendiente |
| 24 | POST `Api/CRM/v1/Inscripcion.aspx` | 201 | Once secciones y adjuntos; una inscripción corroborada | Campos/archivo inválidos; contexto cruzado; timeout | Bloqueado por configuración |
| 25 | POST `Api/CRM/v1/Documentos.aspx` | 201 | Documento posterior asignado y releído | MIME/tamaño/requisito ajeno; archivo distinto en conflicto | Bloqueado por configuración |
| 26 | GET `Api/CRM/v1/CatalogosInscripcion.aspx` | 200 | Campos y tipos; cascadas y paginación municipal | Padres incompatibles; q excesivo; catalog_limit | Pendiente |
| 27 | GET `Api/CRM/v1/PreIcfes/Inscripcion.aspx` | 200 | Cuatro IDs y documento corresponden al evento | Uno de los IDs cruzado | Pendiente |
| 28 | POST `Api/CRM/v1/PreIcfes/Conversacion.aspx` | 200 | Vínculo con evento, remitente y chat auténticos | Evento/remitente ajenos; revocación; celular compartido | Pendiente |
| 29 | GET `Api/CRM/v1/PreIcfes/Plan.aspx` | 200 | Opciones y revisiones vigentes por modalidad | Vínculo vencido; canAssign=false; requiresConfiguration=true | Pendiente |
| 30 | POST `Api/CRM/v1/PreIcfes/Plan.aspx` | 200 | Modalidad elegida; una asignación y cuotas nativas | Cotización vencida/cambiada; otro plan; UUID repetido | Pendiente |
| 31 | POST `Api/CRM/v1/PreIcfes/Volante.aspx` | 200 | Una orden por cuota asignada; descriptor PDF válido | Cuota ajena/liquidada; orden existente; timeout con conciliación | Pendiente |
| 32 | GET `Api/CRM/v1/PreIcfes/ConsultaOperacion.aspx` | 200 / 404 contractual | Variantes requestId y orderId con propiedad exacta | Combinación incompatible; chat ajeno; 404 no autoriza otro POST | Pendiente |
| 33 | GET `Api/CRM/v1/PreIcfes/VolantePdf.aspx` | 200 | MIME, tamaño, cabecera, versión y SHA-256 válidos | Orden/chat/versión ajenos; PDF truncado o adulterado simulado | Pendiente |
| 34 | GET `Api/CRM/v1/PreIcfes/PagoEstado.aspx` | 200 | Estado real de orden sin efectuar pagos | Otros estados con fixtures; recibo anulado; contexto ajeno | Fallido |
| 35 | POST `Api/CRM/v1/PreIcfes/PagoIniciar.aspx` | 503 esperado | Rechazo contractual antes de llamar a pasarela | Ejecutar sólo tras comprobar gateway desactivado; nunca cobrar | Bloqueado por configuración |
| 36 | POST `Api/CRM/v1/PreIcfes/PagoNotificacion.aspx` | 503 esperado | Callback sintético rechazado sin movimiento contable | Sin credencial de proveedor; gateway apagado verificado | Bloqueado por configuración |
| 37 | GET `PreIcfes/Api/Inscripcion.ashx` | 200 | Catálogo/grupos/requisitos; sesión y CSRF correctos | Otra sesión o ambiente; ready no significa cupo | Fallido |
| 38 | POST `PreIcfes/Api/Inscripcion.ashx` | 200 | Una inscripción ficticia y su evento correlacionados | CSRF ausente; menor sin acudiente; archivo/grupo inválidos; duplicado exacto | Pendiente |
| 39 | GET `PreIcfes/Api/Documento.ashx` | 200 | Adjunto correcto con sesión y permiso | API key sin sesión; IDs ajenos; archivo ausente | Bloqueado por configuración |

Webhook entrante de Rinova `POST /hooks/siie/v1` y entrega WhatsApp se registran aparte: no aumentan artificialmente las 32 operaciones de negocio SIIE. OPTIONS tampoco se cuenta como negocio.

## Casos transversales obligatorios

- Autenticación del webhook en el modo configurado, encabezados/esquema válidos, duplicados, contenido divergente, secuencia anterior, ACK sólo después del commit y recuperación con el mismo evento.
- Dos chats/cuentas, otra inscripción, teléfono compartido, vínculo vencido o revocado y documento de otra persona. Sin envío cruzado.
- Confirmación de plan y PDF desde entrada auténtica; no desde citas, imágenes, inferencia del modelo o permisos del navegador.
- Humano y No contactar antes de generación y antes de despacho. La recuperación no revive mensajes cancelados ni concede consentimiento.
- UUID repetido con cuerpo igual/diferente, revisiones caducadas y concurrencia. Un timeout de escritura conserva intención y se concilia por consulta; un 404 no demuestra ausencia de efectos.
- PDF incorrecto por MIME, longitud, cabecera, hash o versión; nunca se entrega un parcial ni un enlace público con credencial.
- Estado contable leído sin pagar. Estados pagado/parcial requieren fixtures autorizados o mocks; no generar cobros para conseguir cobertura.
- Sin inscripción Moodle, credenciales Moodle, cursos Moodle ni pruebas de enrolamiento Moodle.

## Registro de resultados e incidencias

La [matriz estructurada](../../artifacts/live/siie-api-validation-plan-20261201.json) conserva las 32 filas y el corte de ejecución por caso; ninguna fila completamente aceptada en este corte. Por caso se conservarán: fecha UTC/Bogotá, entorno y build, operación, estímulo saneado, esperado, observado, HTTP/código seguro, tipo de evidencia (contrato, simulación, sitio publicado), recibo/efecto nativo y clasificación. Los identificadores necesarios para diagnóstico irán en anexo privado; no publicar cuerpos personales, firmas, claves, cookies ni PDFs.

Estados: **Pendiente**, **Aprobado**, **Fallido**, **Bloqueado por configuración**. No probado no significa fallido. HTTP200 sin resultado de negocio no significa aprobado. Un negativo esperado se aprueba si rechazó correctamente y no produjo efectos indebidos.

Cada fallo se asigna con evidencia a **SIIE**, **Rinova**, **configuración/entorno** o **pendiente de atribución**. No trasladar automáticamente a SIIE un fallo del consumidor. El informe final debe explicar qué funcionó, qué falló, qué se corrigió, qué requiere reensayo y qué sigue bloqueado. El [handoff al equipo SIIE](P25_SIIE_TEAM_HANDOFF.md) se actualiza sólo con problemas corroborados.

## Aspirantes y seguimientos de admisiones

En **Admisiones → Aspirantes y seguimiento**, abre el aspirante del período correcto y selecciona **Gestionar seguimientos**. El alta del aspirante se prepara en **Inscripción y webhook**. Las escrituras de seguimiento requieren permisos de edición del CRM, revisión explícita y envíos revisados activos para SIIE Test.

- SIIE registra `CRMRINOVAPLUS` como usuario nativo de `ACSeguimiento` en las ramas de alta y actualización de `dbo.CRMAdmisionesSUDI`. RinovaPlus envía el ID y nombre del asesor autenticado en `autorCrmId` y `autorCrmNombre`. El historial permite verificar ambos orígenes por separado.
- RinovaPlus conserva un comprobante por operación. Un reintento usa el mismo método, destino y cuerpo. La edición conserva el ID del seguimiento, usa la revisión consultada y crea una nueva operación. Ante un conflicto se vuelve a consultar el historial y se resuelve la diferencia antes de editar.
- El alta manual y los seguimientos usan las rutas de admisiones de la API de SIIE. RinovaPlus conserva en el comprobante del alta manual `data.idAspirante`, `data.idOferta` y `data.idPeriodo` cuando SIIE confirma la operación.

El 5 de diciembre se comprobó por HTTPS desde RinovaPlus (`369cc09c`) un alta ficticia en PRE-ICFES G1, período 2027-A. La búsqueda de SIIE devolvió la misma ficha con historial vacío. El seguimiento `54499` obtuvo HTTP 201 y revisión 1. La actualización cambió la observación y la fecha de contacto sobre el mismo ID con HTTP 200 y revisión 2. Al volver a consultar el historial figuraba una sola fila, con `CRMRINOVAPLUS` y el asesor por separado. El reintento byte a byte, el plazo de espera, el conflicto con una operación pendiente y el bloqueo fuera de Test se comprobaron con un simulador local. No se ejercitaron todos los negativos de la guía contra el proveedor. La prueba no creó una matrícula, un volante ni un pago.

### Webhook de aspirantes en Test y producción

El [contrato de producción del 9 de diciembre](SIIE_APPLICANT_PRODUCTION_20261209.md) amplía este receptor con `environment: "production"`, aislamiento de eventos/aspirantes y consulta por ambiente. La ruta y el token dedicado se conservan. Las notas siguientes describen el ensayo original de Test; no usar `environment: "test"` para recuperar aspirantes de producción. La habilitación de recepción no corrige el asesor/estado de altas legacy ni autoriza recrearlas.

**Destino** `POST https://app.rinovaplus.com/hooks/siie/aspirantes/v1` con `Content-Type: application/json` y `Authorization: Bearer <token dedicado>`. En Coolify, la aplicación del **backend** de RinovaPlus lee `SIIE_APPLICANTS_WEBHOOK_TOKEN` en Runtime. Guarda únicamente el valor, con Build time desactivado, y vuelve a desplegar el backend. Este receptor acepta de 29 a 512 caracteres de letras ASCII, números, guion o guion bajo y compara el secreto exacto. SIIE guarda el mismo valor como secreto del emisor de aspirantes de Test. El receptor exige que `SIIE_BASE_URL` esté en `https://siieplus.online/SIIEWebPlusTest/` y el evento en `test`.

SIIE debe encolar el evento después de confirmar el alta y copiar a `data.Id_Aspirante` el mismo ID que devuelve `AspiranteRegistro.aspx` como `data.idAspirante`, o el ID de la fila insertada cuando el alta entra por el formulario. `FechaRegistro` la asigna SIIE y se omite del cuerpo. `occurred_at` marca el momento del evento y lleva una zona horaria explícita. El documento y los teléfonos viajan como texto para conservar ceros iniciales. Los 13 campos permanecen en el objeto. `PrimerApellido`, `SegundoApellido`, `Telefono`, `Celular`, `Mail`, `Cnfrmdo` e `Interna` aceptan `null` o `""` cuando falte el dato. RinovaPlus conserva ambas formas como dato ausente, y conserva el tipo JSON de los demás valores.

```json
{
  "schema_version": "siie-aspirantes-v1",
  "event_type": "applicant.created",
  "environment": "test",
  "event_id": "b6fc55d5-5a5b-47cb-b42c-2864e4083678",
  "occurred_at": "2026-12-05T15:00:00Z",
  "data": {
    "Id_Aspirante": 451,
    "Id_DocAspirante": "0000000451",
    "TipoId": 1,
    "NombreAspirante": "PRUEBA RINOVA",
    "PrimerApellido": "",
    "SegundoApellido": "NO MATRICULAR",
    "Telefono": null,
    "Celular": null,
    "Mail": "aspirante@example.invalid",
    "Id_PrgOfrecido": 123,
    "Cnfrmdo": 0,
    "Id_Periodo": 129,
    "Interna": 0
  }
}
```

Cambia los datos del ejemplo por los del alta ficticia de Test. Tras confirmar la transacción, RinovaPlus devuelve HTTP 200 con `received`, `event_id`, `idAspirante` y `duplicate`. Un reintento conserva cuerpo y `event_id` y devuelve `duplicate: true`. Un evento modificado con el mismo ID, o un alta con datos distintos sobre el mismo aspirante, devuelve 409. Ante timeout, 429 o 5xx reintenta con espera progresiva y respeta `Retry-After`. Comparte únicamente el `event_id`, el ID del aspirante, la hora y el código HTTP para conciliar el ensayo.

En **CRM → Preinscritos SIIE → Aspirantes recibidos · SIIE Test**, o desde **Admisiones → Inscripción y webhook**, busca por ID nativo para verificar el vínculo, el período y la oferta. Los recibos de este webhook de Test se conservan en una bandeja aislada de las campañas. El ID `2095225967` del emisor SIIE quedó recibido en Test con período `128` y oferta `1234`.

La subpestaña del CRM también filtra las fichas vinculadas con clasificación **Preinscrito de SIIE**. Cada 30 minutos el backend concilia la entrega o lectura de una campaña revisada de Mensajería masiva recibida en la etapa de entrada. Un recibo válido de Meta permite mover la ficha a **Seguimiento** con la operación CRM idempotente que ya usa Mensajería masiva. Se respeta la etapa guardada por el asesor, los contactos con exclusión de mensajes y la clasificación de inscritos. La conciliación no crea envíos ni convierte el recibo de Test en contacto de campaña.

### Alta desde RinovaPlus y asesor de origen

El alta revisada en Test usa `AspiranteRegistro.aspx` y conserva el ID de SIIE. Para automatizar el alta desde una ficha del CRM, la persona debe haber pedido iniciar el trámite y tener documento y tipo, nombres, primer apellido, celular, correo, oferta y período válidos del mismo entorno. Una ficha incompleta queda pendiente de completar. La relación de sincronización debe conservar el contacto de RinovaPlus, el entorno y el `idAspirante` que confirme SIIE. Frente a `applicant_exists` o a un resultado incierto, se concilia el mismo documento y oferta antes de iniciar otro POST. Una ficha recibida desde SIIE ya tiene su ID de origen.

SIIE debe indicar cómo asignar **Rinova** en el campo de asesor al crear el aspirante y cómo comprobarlo en la ficha devuelta. `AspiranteRegistro.aspx` acepta un cuerpo cerrado sin campo de asesor. La opción a confirmar es que SIIE resuelva el asesor desde la credencial de integración o documente un campo oficial, su catálogo y la respuesta que lo acredita. El usuario de sistema de seguimientos `CRMRINOVAPLUS` acredita el origen de esa escritura y se valida por separado del asesor del aspirante. El alta automática de contactos reales y su atribución quedan pendientes de este contrato y de la habilitación del flujo productivo.

## Criterios de cierre de P25

- [x] 1. Inventario y contratos cotejados, Moodle excluido y discrepancias documentadas.
- [ ] 2. Lecturas de admisiones/estudiantes/comercial con filtros, paginación, nulos y parciales verificadas.
- [ ] 3. POST/PUT de seguimiento conciliados, incluida revisión/idempotencia y protección de filas ajenas.
- [ ] 4. Inscripción CRM, requisitos y documentos comprobados con recibos y límites.
- [ ] 5. Formulario público, adjunto administrativo y webhook verificados dentro del alcance real del emisor.
- [ ] 6. Planes, asignación, orden, consulta y PDF comprobados; contado/financiado y estado sin pagos.
- [ ] 7. Negativos, aislamiento, control humano/baja, concurrencia y recuperación sin duplicados acreditados.
- [x] 8. Informe final y handoff por responsable entregados; cierre de permisos y pendientes verificado.

La cobertura se informa por caso y familia, sin sumar el piloto histórico como una nueva corrida ni ocultar bloqueos dentro de un porcentaje. Concluir P25 no activa P26.
