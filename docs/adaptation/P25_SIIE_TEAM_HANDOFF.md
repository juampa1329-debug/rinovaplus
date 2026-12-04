> Actualización vigente (4 de diciembre): no corregir ni compensar el reloj de SIIE. `ignore_remote_clock` está activo exclusivamente para SIIE Test mediante URL exacta, con redeploy saludable y GET posteriores aceptados. Sustituye la recomendación histórica de sincronizar el reloj. Formato/zona, autenticación, firma, deduplicación y vencimientos siguen obligatorios; Beca/codificación es independiente. Véase [política activa y comprobaciones](SIIE_TEMPORAL_POLICY_20261204.md). El texto siguiente conserva evidencia histórica y no es una instrucción nueva para alterar el reloj.

# P25 · Informe de pruebas y pendientes para el equipo SIIE

> Aclaración 4 de diciembre: webhook por shared_token conservado; no se solicita sincronizar el reloj para autenticar. Los dos pendientes de origen y el texto actualizado están en SIIE_API_RECHECK_20261204.md, apartado «Aclaración del titular». generated_at es metadato comercial.


> Reensayo del 4 de diciembre de 2026: [resultado vigente](SIIE_API_RECHECK_20261204.md). Requisitos/condiciones de G1 y valores 10°/11°/UNIÓN LIBRE ya están presentes y legibles; G2 es de tarde. Persisten una etiqueta de Beca mal codificada y generated_at casi tres horas adelantado. PagoEstado del volante actual y descarga del PDF existente funcionaron. No hubo nuevas escrituras ni cobertura adicional de negativos; se conservan 22/32 y 2/8, P26 sin activar. Los apartados anteriores se conservan como historia cuando contradigan este reensayo.


> Actualización 2 de diciembre de 2026: el punto **P25-J01 / PagoEstado** ya tiene diagnóstico y positivo nativo. El rechazo se localizó en `data.verificationBasis / literal_mismatch`. La actualización del proveedor `Rinova-P25.md` documenta dos bases nuevas además de la histórica; Rinova incorporó esa lista cerrada en `371331dd`, desplegado saludable a las 21:39:06 UTC. La consulta del mismo piloto ahora muestra **paid**, sin efectuar pagos. El detalle y los pendientes de aceptación constan en [PREICFES_NEXT_INSTALLMENT_20261202.md](PREICFES_NEXT_INSTALLMENT_20261202.md). El punto 5 de abajo conserva el corte histórico del 1 de diciembre y no debe remitirse como un error de SIIE aún sin diagnosticar. Los demás puntos no se dan por reensayados por esta corrección. Producción sigue reservada a P26.

## Reensayo posterior a la corrección SIIE — 2 de diciembre, 18:36 Bogotá

Con la clave y el vínculo vigentes de Rinova contra HTTPS Test, PagoEstado confirmó el abono pagado, ConsultaOperacion validó la orden existente de la siguiente cuota por220.000 COP y VolantePdf devolvió un PDF válido. Respuestas directas HTTP200 a23:35:38.355/23:36:04.388UTC; la descarga reconsultó la orden200 a23:36:12.675 y recibió PDF200 a23:36:12.988, verificado23:36:13.357. Archivo554386bytes/1página, SHA-256/versión y contenido comprobados. Se hicieron cuatroGET (pago, orden, revalidación de orden y PDF), ceroPOST, sin nuevos registros/asignaciones/emisiones/pagos.

La recuperación del PDF existente ya pasó con Rinova. El incidente anterior y su requestId se conservan históricos: esta lectura pororderId no constituye conciliación ni adopción del POST rechazado. Tampoco acredita una nueva emisión automática ni entrega WhatsApp de la siguiente cuota. Escrituras y permisoIA permanecenOFF, pasarelaOFF; no hay cambio de código o redeploy necesario en Rinova para este positivo. Los otros puntos P25 y Producción P26 conservan sus pendientes. [Detalle y evidencia](PREICFES_NEXT_INSTALLMENT_20261202.md).

## Continuación posterior al pago — corte anterior del 2 de diciembre

PagoEstado ya confirmó `paid` con el contrato actualizado. Una petición explícita de la siguiente cuota ejecutada por IA recibió **HTTP409 / `assignment_changed`** de SIIE a las **21:46:24.829 UTC**. GET de conciliación de esa misma referencia devolvió **HTTP404 / `operation_not_found` a las 22:06:53.432 UTC**. No hubo nueva orden/PDF confirmado, reinscripción ni reasignación. Se conservaron volante inicial y prueba de pago; accesos temporales cerrados. Las referencias exactas están en el anexo privado local entregable al equipo.

Cotejar asignación y cuota de la intención original con las vigentes. Si cambian tras registrar el pago, precisar la consulta y revisión necesarias para actualizar el consumidor sin reasignar. Conciliar posibles efectos del POST original: recuperar una orden existente por GET o confirmar ausencia de efectos y procedimiento seguro. **No reintentar el POST ni repetir formulario/asignación sólo porque GET devolvió 404.** No se atribuye todavía la causa de `assignment_changed` a uno de los equipos.

La corrección de lectura de Rinova `8e8bfac8` está desplegada y permitió esa conciliación manteniendo escrituras OFF y permiso de IA OFF. El flujo hasta el PDF de la siguiente cuota continúa pendiente; Producción permanece en P26.

## Texto listo para enviar al equipo SIIE

Equipo SIIE, realizamos una corrida parcial de P25 desde RinovaPlus contra **SIIE Test**. Necesitamos resolver los puntos siguientes para completar la validación. **Esto no autoriza pasar a Producción, inscribir en Moodle ni efectuar pagos.**

**Entorno de reensayo:** `https://siieplus.online/SIIEWebPlusTest/`, con barra final, usando la clave API actual de Rinova y, para finanzas, el vínculo WhatsApp vigente de cada inscripción. Mantener los IDs, revisiones, cotizaciones y trabajos ligados a su entorno. Una prueba con acceso por aplicación no sustituye la comprobación del recorrido con el vínculo de Rinova.

### 1. Completar la oferta comercial de PRE-ICFES — P25-S01

- **Ruta:** GET `Api/CRM/v1/Commercial/Offer.aspx`, oferta G1 seleccionada del período ofrecido de Test.
- **Observado:** la oferta llega parcial y Rinova la bloquea para cotizar. La calidad de origen identifica `commercial.financial_plans[783].conditions` y `commercial.requirements` ausentes.
- **Qué revisar:** completar las condiciones y requisitos oficiales en la respuesta. La guía aportada por SIIE advierte que los indicadores `conditions_missing` y `admission_requirements_missing` se agregan por código: revisar también la composición de la respuesta, además de los datos. No basta con cambiar importes o quitar indicadores sin incorporar la información que falta.
- **Cómo confirmar:** repetir sólo el GET con la clave de Rinova; la oferta completa debe conservar IDs y revisiones coherentes y permitir su lectura como cotizable. Conservar además un caso parcial para verificar que continúe bloqueado correctamente.

### 2. Corregir la codificación de catálogos — P25-S02

- **Rutas afectadas observadas:** GET `Api/CRM/v1/CatalogosInscripcion.aspx` y textos de calidad de `Api/CRM/v1/Commercial/Offer.aspx`.
- **Ejemplos recibidos:** grados `10Â°` / `11Â°`, `UNIÃ“N LIBRE`, `admisiÃ³n` y `enseÃ±anza`.
- **Bloqueo concreto:** `estudiosSecundarios.ultimoGrado = 11Â°` tiene 4 caracteres y el campo admite un máximo de 3. El validador de Rinova reproduce HTTP422 / `siie_form_invalid_fields` antes del envío CRM.
- **Qué corregir:** revisar origen, serialización y transporte UTF-8 para devolver el valor oficial legible, por ejemplo `11°`, sin doble conversión. Conservar los IDs oficiales y la correspondencia entre el valor elegido y el aceptado por la inscripción.
- **Cómo confirmar:** consultar de nuevo el catálogo, seleccionar el grado oficial 10/11 y guardar/revisar el borrador ficticio existente. Después se ejecutará una única inscripción CRM revisada y se corroborará su recibo. No elegir otro grado ni ampliar límites para encubrir el texto defectuoso.

### 3. Corregir el horario público de G2 — P25-S03

- **Ruta y pantalla:** GET `PreIcfes/Api/Inscripcion.ashx` y `PreIcfes/Inscripcion.html` de Test.
- **Observado:** G1 y G2 aparecen ambos el sábado de 7:00 a. m. a 12:00 m.
- **Información final aprobada por CBN:**
  - G1: sábados de **7:00 a. m. a 12:00 m.**
  - G2: sábados de **1:00 p. m. a 6:00 p. m.**
  - G3: domingos de **7:00 a. m. a 12:00 m.**
- **Cómo confirmar:** corregir el dato de G2 y comprobar que catálogo, etiqueta de pantalla y grupo guardado correspondan. El reensayo de esta corrección es de lectura; no repetir una inscripción para revisar la etiqueta.

### 4. Cotejar las marcas UTC — P25-S04

- En la oferta comercial se recibió `generated_at = 2026-12-02T02:10:35.5862072Z`; el reloj de control posterior era `2026-12-01T23:14:16Z`. La marca estaba casi tres horas por delante.
- En el nuevo evento del formulario público, Rinova mostró `occurred_at` aproximadamente tres horas por delante de la recepción: recepción **1 de diciembre, 19:08:25 Bogotá / 2 de diciembre, 00:08:25 UTC**, frente a cambio de origen mostrado a las **22:08:17 Bogotá**.
- Revisar cómo se obtiene y serializa cada marca y distinguir el UTC del instante real de una fecha local de base de datos. Cotejar una respuesta nueva contra el reloj UTC de la misma consulta y conservar su semántica de vigencia.
- **Este hallazgo no demuestra un fallo del timestamp de autenticación.** El nuevo evento fue recibido correctamente en modo `shared_token`; no se pide cambiar secretos, modo de autenticación ni tolerancias para resolver estas fechas de negocio.

### 5. Conciliar PagoEstado con el contrato — P25-J01, revisión conjunta

**Ruta:** GET `Api/CRM/v1/PreIcfes/PagoEstado.aspx` sobre la orden existente del piloto, sin generar otro volante ni realizar pago.

- **Intento:** 1 de diciembre de 2026, **23:29:36 UTC / 18:29:36 Bogotá**.
- **Respuesta directa observada:** HTTP200, 412 ms; versión de origen `20261127-catalogo-dinamico-v2`.
- **Resultado en Rinova:** HTTP502 / `siie_finance_invalid_response`, etapa de validación `data`. Todavía no se identificó el campo exacto rechazado.
- **Referencia de correlación de Rinova:** `e25ee2c9-ac03-4de9-ac83-5644e16d156a`. Las referencias de inscripción, orden y vínculo se cotejarán por el canal privado del piloto; no deben publicarse ni sustituirse por las de otro registro.

Por favor, revisar la forma y los tipos reales de la respuesta frente al contrato publicado. El consumidor vigente de Rinova comprueba:

| Campo dentro de `data` | Regla que se debe cotejar |
|---|---|
| `state` | Uno de `pending`, `partial`, `paid`, `requires_review` |
| `orderId` | Corresponde exactamente a la orden consultada |
| `currency` | `COP` |
| `paymentConfirmed` | Booleano JSON; `true` sólo cuando `state` es `paid` y `false` en los demás estados admitidos |
| `verificationBasis` | `verified_non_void_receipts_with_exact_voucher_and_deposit_reference` |

No rellenar esos campos para que pase el validador: deben describir el resultado contable real. Una emisión o descarga de PDF no confirma pago. Si hay discrepancia de contrato, acordarla entre ambos equipos antes de modificar productor o consumidor.

**Pendiente de Rinova:** registrar la ruta exacta y el código seguro del campo rechazado. Hasta obtenerlos, no atribuimos este fallo a un campo concreto de SIIE. Para conciliar, compartir únicamente claves presentes/ausentes, tipos, códigos y referencias técnicas; omitir valores personales, payload completo, claves, firmas, cookies y PDFs.

### 6. Aclarar la lectura de planes ya asignados

El 1 de diciembre, **23:28:59 UTC / 18:28:59 Bogotá**, GET `Api/CRM/v1/PreIcfes/Plan.aspx` del piloto ya asignado devolvió HTTP200 con `canAssign=false` y `requiresConfiguration=false`. Rinova mostró genéricamente `siie_finance_configuration_required`. Referencia de Rinova: `30b55dc4-4266-4bf7-92ea-e7d501a87630`.

Confirmen la semántica prevista de esa combinación para un plan ya asignado. El nuevo vínculo P25 sin asignación sí devolvió opciones de contado y financiado válidas. **No pedimos cambiar `canAssign` a true ni reasignar un plan existente para conseguir un positivo.** Rinova debe mejorar el aviso para distinguir un trámite no reasignable de una configuración incompleta.

### 7. Preparar referencias de Test para las pruebas restantes

Estos son casos aún sin cobertura completa, no errores de SIIE demostrados:

- Aspirante ficticio con historial suficiente para verificar orden y segunda página. Una fila de seguimiento creada por la integración, con su revisión y procedencia, para el futuro POST/PUT de Seguimientos desde Rinova; mantener protegidas las filas nativas ajenas.
- Oferta con datos comerciales completos y otro caso parcial; referencias de paginación comercial si existe más de una página. No crear datos comerciales ficticios que pudieran confundirse con oferta vigente.
- Inscripción CRM completa y documento posterior: requisitos oficiales por oferta/estudiante, incluyendo caso de menor y separación entre marca de entrega y archivo realmente existente. Aclarar que la inscripción CRM normal no emite el webhook PRE-ICFES actual, como indica la guía.
- Adjunto de prueba para GET `PreIcfes/Api/Documento.ashx`: indicar el acceso institucional de Test y el permiso de sesión requerido. Ese endpoint no se da por comprobado mediante la API key; no envíen cookies ni credenciales dentro del informe.
- Recorrido contado sobre un fixture propio todavía sin asignación y recorrido financiado con sus referencias propias. Cada caso debe conservar su evento, vínculo, revisión, intención y orden; el nuevo trámite requiere su propia elección auténtica del participante controlado.
- Otra identidad y otro chat controlados para negativos de contexto, vínculo vencido/revocado, revisión obsoleta y documento/orden ajenos. No cruzar referencias para forzar una respuesta válida.
- Para estados contables distintos, usar fixtures autorizados ya disponibles o transporte simulado: no efectuar pagos para producir cobertura. Los POST de pasarela sólo se probarán en un arnés de circuito cerrado acordado, con pasarela apagada y cero llamadas al proveedor.
- Para 429, 503, concurrencia y timeouts, acordar casos aislados. Una escritura con resultado incierto se concilia primero; un 404 no acredita por sí solo que no hubo efectos parciales.

Entregar cada referencia de fixture por canal privado, indicando su entorno, propósito y estado actual. No crear otra inscripción para resolver un error de lectura de un piloto ya registrado, ni repetir POST de asignación/emisión inciertos.

### 8. Qué ya funcionó y qué corresponde a Rinova

Ya observamos en esta corrida el formulario público con su webhook recibido, corroboración y vínculo nuevos HTTP200, lectura válida de planes y alta de aspirante confirmada, además de la descarga validada del PDF anterior. No hay motivo demostrado para cambiar las credenciales o el vínculo correcto de esos casos. La recepción actual debe conservarse.

El error de envío del formulario por ausencia de `python-multipart` era de Rinova: quedó corregido, desplegado y reensayado sobre el mismo borrador. También corresponden a Rinova los consumidores POST/PUT de Seguimientos aún no publicados, los diagnósticos de campos y el aviso de plan no asignable. El aviso histórico del Inbox «El servidor tardó demasiado» sigue sin petición/causa exacta correlacionadas; no se está trasladando como un defecto comprobado de SIIE.

### 9. Qué necesitamos como respuesta del equipo SIIE

Por cada referencia **P25-S01 a S04** y **P25-J01**, indiquen: estado —corregido, requiere aclaración o pendiente—, versión/fecha UTC del cambio, ruta afectada, cambio realizado y resultado HTTP/código seguro del reensayo. Si un punto exige cambiar el contrato, detallen la diferencia de campo/tipo y su compatibilidad antes de aplicarla. Para el punto 6 basta confirmar la semántica; para el 7, compartir las referencias y accesos de prueba por el canal privado.

Con esa información retomaremos los mismos casos que corresponda, usando la clave y el vínculo de Rinova, sin duplicar altas, asignaciones u órdenes. Se mantendrán **SIIE Test, Moodle excluido, pagos cero y escrituras apagadas fuera de cada prueba revisada**. P25 sigue abierta; el paso a Producción pertenece a P26 y no queda autorizado por este mensaje.

**Fin del texto para enviar.** Los apartados siguientes conservan la evidencia y los cortes históricos; no deben interpretarse como instrucciones nuevas de ejecución.

## Corte vigente · 1 de diciembre de 2026, 20:04 Bogotá

**P25 sigue en curso: 22/32 operaciones con algún caso nativo observado, ninguna fila completamente aceptada y 2/8 criterios de cierre.** Se completó esta corrida parcial y se cerraron sus escrituras; no equivale a aprobar toda la guía. **SIIE permanece en Test y P26 sigue 0/8, sin activar.** Se desplegó una corrección puntual del backend de Rinova para poder continuar la prueba.

### Qué pasó en esta continuación

| Caso | Resultado corroborado | Alcance |
|---|---|---|
| Formulario público G1 y webhook | Una inscripción ficticia, un evento propio correlacionado; `token_verified`, `receipt_saved` y HTTP200 a las 00:08:25 UTC, 53 ms de servicio | Un positivo en modo `shared_token`; no acredita HMAC, duplicado remoto ni todos los negativos |
| Corroboración de la nueva inscripción | GET HTTP200 a las 00:37:42 UTC; documento y cuatro IDs coinciden con su evento | No crea otro registro |
| Vínculo WhatsApp nuevo | Un POST HTTP200 a las 00:38:21 UTC; intención y resultado guardados, chat de prueba revisado | No concede gestión automática al nuevo trámite |
| Planes del vínculo nuevo | GET HTTP200 a las 00:38:33 UTC; una opción de contado y una financiada utilizables | No hubo elección nueva atribuible, asignación ni emisión en esta corrida |
| Alta de aspirante desde Rinova | Mismo borrador ficticio confirmado tras corregir el parser; búsqueda por su documento devuelve **una ficha**, sin más páginas, con detalle G1/diurna/2027-A coherente | Alta de aspirante; no se presenta como inscripción ni matrícula. El consumidor exige HTTP201 para confirmar; la UI no expone ese HTTP del POST |
| Relectura del PDF del piloto anterior | Descarga y validación del archivo existente, HTTP200 | No otra orden ni otro envío al 44; el financiado automático anterior se conserva como antecedente |
| Cierre | Configuración guardada y releída: escrituras OFF, recepción ON, pasarela OFF; 44 en Humano | Nuevo trámite P25 sin permiso del agente; grant revisado del piloto anterior conservado sólo para su ámbito |

**Conteos de la corrida P25:** un POST del formulario público, un POST de vínculo financiero y un POST de alta de aspirante. Cero nuevas asignaciones, órdenes, envíos WhatsApp, pagos o llamadas Moodle. Los dos errores previos del alta no alcanzaron el servicio ni el transporte externo; no se reintentó ningún POST incierto. Referencias nominales/PDF permanecen en el protocolo privado.

### P25-R01 · Fallo de formulario corregido en Rinova

El backend fallaba en `siie_registration.py`, `request.form`, antes de `Registration.submit`: `AssertionError: The python-multipart library must be installed to use form parsing`. La imagen se construía desde `backend/requirements.lock`, que no incluía esa dependencia. **Este fallo era de Rinova, no de SIIE ni de la contraseña.** La autenticación reciente pudo completarse con el autocompletado del navegador, limpiando el campo opcional, sin leer ni copiar la clave.

Se añadió únicamente `python-multipart==0.0.34` a las dependencias directas y al lock. Versión cotejada en [PyPI oficial](https://pypi.org/project/python-multipart/0.0.34/). No se modificaron los controles de identidad, revisión, tamaño, duplicados o tipos de archivo, ni el contrato de envío.

Se incorporaron **11 regresiones HTTP multipart reales**: comando sin adjuntos, PDF en las dos rutas, comando/partes inválidos, PDF falso, tipo duplicado y límite de tamaño. Antes de instalar la dependencia, las 11 fallaron con el mismo AssertionError; después pasaron. La regresión focalizada completa dio **408 backend aprobadas**; Ruff E9/F y coherencia de paquetes también pasaron. Son pruebas aisladas, sin DB/proveedor real. El nuevo venv Windows inicialmente necesitó las utilidades de prueba `pglast` y `tzdata` ya usadas por el proyecto; no se agregaron por ello al lock productivo.

Commit **20e0bdd**, publicado en trabajo y despliegue; main conservada. Coolify construyó la imagen real de Python3.12.14, `healthy` a las **00:57:31 UTC**, rollout completo **00:57:38 UTC**. No se pudo ejecutar Docker local porque su daemon no estaba disponible; no se atribuye el build remoto a una compilación local. El reensayo posterior de la misma alta y su relectura nativa confirmaron el arreglo.

### Pendientes vigentes por responsable

| Responsable | Pendiente concreto | Cómo reensayar |
|---|---|---|
| SIIE · P25-S01 | Completar `commercial.financial_plans[783].conditions` y `commercial.requirements` de la oferta comercial G1 | Sólo GET de la misma oferta; verificar completa y cotizable, conservando un fixture parcial |
| SIIE · P25-S02 | Corregir doble codificación de grados `10Â°`/`11Â°` y otras etiquetas; esos grados exceden el máximo de 3 caracteres | Recuperar catálogo limpio y continuar el borrador CRM completo con su valor oficial |
| SIIE · P25-S03 | G2 público aparece de mañana; la información aprobada es sábado **1–6 p. m.** | GET de grupos y revisión de pantalla; no repetir inscripción |
| SIIE · P25-S04 | Cotejar UTC de `generated_at` comercial y `occurred_at` del nuevo evento, aproximadamente 3 h adelantados en esta prueba | Comparar marcas con reloj UTC de cada consulta; no inferir error de firma ni ampliar su tolerancia |
| Conjunto · P25-J01 | PagoEstado devuelve HTTP200 externo pero Rinova rechaza el contrato en etapa `data`; todavía no hay campo exacto atribuible | Mismo GET y una ruta/código seguro del validador, sin valores personales. No realizar pagos |
| Rinova | Implementar consumidores revisados de POST/PUT Seguimientos; diagnóstico de campos de formularios y PagoEstado; mensaje específico para plan ya no asignable | Pruebas aisladas y luego recorrido Test acotado; no relajar guardas para conseguir positivos |
| Ejecución conjunta | Inscripción CRM completa y documento posterior, adjunto administrativo con sesión, historial con filas, negativos remotos, dos chats, contado y nuevos pasos financieros | Fixtures y accesos propios; elección auténtica nueva para el trámite nuevo. No reutilizar asignaciones, órdenes ni elecciones de otros pilotos |

Los HTTP200 de planes del **nuevo vínculo sin asignación** fueron válidos. El rechazo de planes del **piloto ya asignado** debe conservarse como caso distinto: `canAssign=false` con `requiresConfiguration=false` no demuestra una configuración financiera incorrecta de SIIE. El texto genérico de Rinova requiere mejora.

### Comprobación separada · aviso «El servidor tardó demasiado»

El código de interfaz asigna ese aviso a HTTP502/503/504 sin un `detail` reconocible. **No se recuperó la petición exacta que produjo el aviso histórico ni su causa raíz.** Una lectura posterior del Inbox sí cargó listado y chat sin alerta. Se vieron lecturas DB lentas, pero no se correlacionaron con aquel fallo. No confundirlo con el AssertionError del formulario, ni afirmar que todos los tiempos de espera estén corregidos. Las 25 pruebas aisladas de recuperación de lecturas y las 33 de interfaz SIIE anteriores siguen registradas; no se declara la suite global verde.

### Cierre y siguiente paso

Quedan aceptados sólo el inventario/exclusiones y el informe con cierre de permisos de esta corrida (**criterios 1 y 8**). Los demás siguen abiertos por la cobertura indicada. No se cambió SIIE_BASE_URL a Producción, no se copiaron IDs o cotizaciones de Test a Producción y no se alteraron precios, fechas, fichas académicas, modelos o consentimiento de contactos para obtener resultados. Este corte supersede los estados pendientes de autenticación, ausencia de webhook, vínculo y alta de los cortes históricos siguientes; conserva sus observaciones y errores originales.

## Cortes anteriores conservados como histórico

## Segundo corte · formulario y webhook confirmados

**1 de diciembre de 2026, 19:14 Bogotá / 2 de diciembre, 00:14 UTC.** El titular autorizó aceptar la política del formulario ficticio y habilitar escrituras sólo durante P25 Test, con cierre obligatorio al terminar. Se aceptó la política y se envió el formulario público **una sola vez**. SIIE mostró «Tu inscripción fue registrada» para G1; Rinova recibió su evento propio y se cotejaron el fixture, documento y cuatro IDs. La proyección quedó **Inscrito en SIIE · Sin promociones / Vínculo por revisar**. Las referencias exactas quedan en el protocolo privado. No repetir esa inscripción.

La cobertura pasa a **19/32 operaciones con al menos un caso nativo**, sin aceptación completa de una fila. No hubo nueva asignación, emisión, envío WhatsApp, pago ni Moodle. El nuevo `occurred_at` se muestra unas tres horas por delante de la hora de recepción; añadirlo al cotejo UTC P25-S04, sin atribuirlo al timestamp o autenticación del encabezado.

Al guardar la habilitación temporal, Rinova pidió **autenticación reciente**. Se entregó el control al titular para completarla; falta devolverlo y releer la configuración. La última configuración observada era escrituras OFF/pasarela OFF y chat del 44 Humano. No dar por guardado el switch ni por cumplido el cierre final hasta comprobarlo tras esa autenticación.

### Consulta adicional · aviso de servidor

En el Inbox se observó «El servidor tardó demasiado o no pudo completar la consulta». El consumidor asigna ese texto a `server_temporarily_unavailable`: respuesta HTTP502/503/504 sin un `detail` reconocible. **La captura no identifica el HTTP exacto ni su causa raíz.** Falta correlación con el registro backend/proxy; no se atribuye a Gemini, saldo o SIIE. La autenticación pendiente y el aviso de lectura son condiciones distintas.

Pasaron además **25 pruebas aisladas de recuperación de lecturas** (`readCoordinator` y `outboundStorageWait`): límites de reintento, coalescencia y protección de mutaciones. No hubo llamadas externas. No usar este resultado para afirmar que la disponibilidad o latencia productiva quedó resuelta.

## Primer corte conservado · 18:35 Bogotá

Corte de ejecución: **1 de diciembre de 2026, 18:35 Bogotá / 23:35 UTC**. P25 está en curso: **18 de las 32 operaciones tienen al menos un caso observado contra Test**, sin que esto apruebe todos sus positivos y negativos. Pasaron **397 pruebas aisladas de backend y 33 de interfaz**. Quedan pruebas de escritura, negativos remotos y fixtures pendientes; no declarar la fase completa.

SIIE Test se mantuvo en `https://siieplus.online/SIIEWebPlusTest/`. No se hicieron pagos, llamadas Moodle, nuevas asignaciones, emisiones ni envíos WhatsApp. Se guardaron dos borradores locales ficticios; el formulario público nuevo quedó preparado, con la política sin aceptar y **sin pulsar Confirmar inscripción**. Las confirmaciones puntuales para aceptar esa política y habilitar temporalmente escrituras siguen pendientes. Escrituras finales OFF, recepción ON, pasarela OFF y chat de prueba en Humano comprobados.

## Resultado de esta corrida

| Familia | Qué funcionó en P25 | Qué falta o falló | Responsable |
|---|---|---|---|
| Admisiones, operaciones 1–6 | Período ofrecido e históricos; 11 estados; cambio de filtros; aspirantes en dos páginas de 25 y vuelta exacta; filtro con 2 resultados; vacío; detalle coherente; historial vacío con navegación cerrada | Historial con filas/paginación y negativos remotos no expuestos por el panel | Fixture SIIE / cobertura Rinova |
| Seguimientos, 7/8 | El consumidor mantiene las escrituras sin habilitar | El panel publicado no implementa POST/PUT de seguimiento; no hubo llamada SIIE para esas operaciones | Rinova |
| Comercial, 9–11 | 25 programas; oferta compuesta de PRE-ICFES; parcial identificada y bloqueada para cotizar, sin copiarla a la ficha académica | Faltan condiciones del plan y requisitos; hay texto mal codificado y fecha de generación adelantada para revisar | SIIE, detalle abajo |
| Estudiantes, 12–14 | Filtros por período, detalle, dos páginas, conjunto vacío y estado **0 / Inscrito** conservado | Otros negativos y fixtures adicionales | Cobertura pendiente |
| Inscripción CRM, 22–26 | Dos borradores protegidos locales; catálogos por campo; cascada país/departamento/municipio; requisitos inicial/posterior distinguidos | Catálogo de grado da `11Â°`, incompatible con el límite del campo; guardado final CRM y POSTs no acreditados. Alta de aspirante pendiente de permiso temporal | SIIE catálogo; Rinova diagnóstico; aprobación puntual |
| Público, 37/38 | Catálogo, grupos, municipio, requisito y selección de PDF ficticio; fixture nuevo de G1 listo | **G2 se anuncia sábado 7 a. m.–12 m., pero debe ser 1–6 p. m.**. POST y nuevo webhook pendientes de aceptar la política | SIIE horario / aprobación puntual |
| Adjunto administrativo, 39 | No se intentó eludir la sesión administrativa | No hay control equivalente en Rinova ni sesión administrativa SIIE acreditada para este caso | Acceso/fixture SIIE y consumidor Rinova |
| Finanzas, 29/33/34 | Relectura de recibos anteriores sin repetirlos; PDF existente descargado otra vez y verificado por servidor, HTTP200 | Plan: `canAssign=false`, `requiresConfiguration=false`; estado de pago: HTTP200 externo pero respuesta rechazada por contrato. Nueva asignación/emisión y contado automático pendientes | Conciliación conjunta, detalle abajo |
| Pagos, 35/36 | Pasarela permanece apagada; ningún pago | No se llamaron estos POSTs ni se inventa un 503 observado. No hay control publicado para el ensayo de circuito cerrado | Fuera de ejecución mientras no exista arnés seguro; cero pagos |

Los catálogos comerciales y el público de esta prueba no se copiaron a las fichas que usan los agentes. Las diferencias de horario, condiciones o vigencias no se resolvieron inventando datos en Rinova.

## Qué debe revisar SIIE

### P25-S01 · Completar la oferta comercial de PRE-ICFES

- Ruta: GET `Api/CRM/v1/Commercial/Offer.aspx`, oferta G1 del período ofrecido de Test. La selección devuelve una **oferta parcial**, que Rinova bloquea correctamente para cotizar.
- Campos identificados por la calidad de origen: `commercial.financial_plans[783].conditions` y `commercial.requirements`.
- Completar condiciones y requisitos reales, mantener coherentes las revisiones y devolver una oferta completa utilizable. No se pide cambiar importes aprobados ni llenar ausentes con textos ficticios.
- Reensayo: mismo GET con la clave de Rinova; verificar completa/cotizable y conservar un fixture parcial para el negativo. No requiere nueva inscripción ni emisión.

### P25-S02 · Corregir codificación de los catálogos

- Rutas: `Api/CRM/v1/CatalogosInscripcion.aspx` y texto de calidad de `Commercial/Offer.aspx`.
- Observado en la interfaz: `UNIÃ“N LIBRE`, grados `10Â°` / `11Â°` y palabras como `admisiÃ³n` / `enseÃ±anza`.
- El valor `estudiosSecundarios.ultimoGrado = 11Â°` tiene **4 caracteres**, frente al máximo **3** del campo. El validador aislado reproduce HTTP422 / `siie_form_invalid_fields`. El guardado CRM fue rechazado antes de cualquier POST a SIIE; retirando el grado mal formado y completando correctamente las fechas se conservó el borrador parcial. No se acredita que éste fuera el único dato inválido de cada intento de preparación.
- Revisar UTF-8 en origen, serialización y transporte; devolver etiquetas y valores correctos, por ejemplo `11°`, sin doble conversión. Rinova no normaliza silenciosamente un valor del catálogo para fingir coincidencia.
- Reensayo: recuperar catálogo limpio, elegir grado 10/11 desde su opción oficial, guardar y revisar la inscripción ficticia; después comprobar un único recibo del POST autorizado.

### P25-S03 · Corregir G2 del formulario público

- Ruta: GET `PreIcfes/Api/Inscripcion.ashx`, vista `PreIcfes/Inscripcion.html` de Test.
- Observado: G1 y G2 figuran ambos sábado 7 a. m.–12 m. La información final del titular es **G1 sábado por la mañana; G2 sábado de 1 a 6 p. m.**; G3 domingo por la mañana.
- Corregir el dato de G2 y cotejar que el valor recibido por el formulario corresponda al grupo elegido. No modificar G1/G3 ni importes para corregir la etiqueta.
- Reensayo de sólo lectura del catálogo y de la pantalla de grupos; no repetir una inscripción existente.

### P25-S04 · Cotejar `generated_at` comercial en UTC

- Oferta leída durante esta corrida: `generated_at` mostraba `2026-12-02T02:10:35.5862072Z`; reloj de control posterior `2026-12-01T23:14:16Z`. La marca estaba casi tres horas en el futuro.
- Revisar la generación UTC de esa marca. **No demuestra un desfase del encabezado del webhook**, no se atribuye a la firma y no se cambia la tolerancia de autenticación.
- Reensayo: comparar la marca nueva con hora UTC de consulta y conservar la semántica de vigencia del contrato.

### P25-J01 · Conciliar respuesta del estado de pago y planes

Con la misma inscripción/orden ya emitida del piloto anterior, sin nuevos POST financieros:

| Consulta | Hora UTC del 1/12/2026 | Resultado directo observado en log | Resultado del consumidor |
|---|---|---|---|
| GET `PreIcfes/Plan.aspx` | 23:28:59 | HTTP200; `canAssign=false`, `requiresConfiguration=false`; 1 opción financiada y 1 contado mencionadas | HTTP409 / `siie_finance_configuration_required`; sin seleccionar otra modalidad |
| GET `PreIcfes/PagoEstado.aspx` | 23:29:36 | HTTP200, 412 ms; versión `20261127-catalogo-dinamico-v2` | HTTP502 / `siie_finance_invalid_response`, etapa `data` |
| GET `PreIcfes/VolantePdf.aspx` | 23:30:19 | HTTP200, 240 ms hasta respuesta; PDF verificado a 608 ms | Descarga correcta, trámite completo 723 ms; sin reenvío al chat |

Referencias técnicas para correlación: planes `30b55dc4-4266-4bf7-92ea-e7d501a87630`; estado de pago `e25ee2c9-ac03-4de9-ac83-5644e16d156a`; PDF `0f90c267-fe1a-451d-abcc-93f51ec41996`. No son claves ni firmas. IDs de persona, inscripción, orden y archivo permanecen en el anexo privado.

**SIIE:** revisar el resultado de PagoEstado de esa orden y confirmar, sin realizar pago, si sus campos cumplen el contrato: `state`, `orderId`, `currency`, `paymentConfirmed` booleano y `verificationBasis`. Conciliar también si `canAssign=false` es lo esperado porque ya existe asignación; no volver a asignar para forzar el positivo.

**Rinova:** el log actual sólo informa etapa `data`, no identifica el campo de PagoEstado. Falta obtener una ruta/código seguro de validación o comparar una forma/tipos saneados con SIIE. **No hay evidencia suficiente para atribuir el campo rechazado a SIIE ni para adivinar su valor.** Además, el aviso de planes dice que falta configuración aunque `requiresConfiguration=false`; debe distinguir «ya asignado/no reasignable» de una configuración incompleta cuando el contrato lo permita.

Reensayo: mismas referencias y sólo GET de estado/plan/PDF. Un PDF verificado no es comprobante de pago, y un HTTP200 externo rechazado no se presenta como estado contable confirmado.

## Pendientes de Rinova y de la ejecución

1. Implementar/revisar consumidores POST/PUT de Seguimientos si se mantienen dentro del criterio de cierre; hoy no están publicados.
2. Mostrar campo/código seguro para un formulario rechazado, sin valores ni datos personales. El aviso genérico no basta para que el operador corrija el borrador.
3. Diagnosticar PagoEstado por campo y diferenciar estados no asignables de errores de configuración.
4. Continuar el formulario público nuevo sólo después de la aceptación puntual de la política. Correlacionar su evento, validar el vínculo y probar contado en un fixture nuevo, conservando intactos los anteriores.
5. Completar inscripción CRM/documentos cuando el catálogo de grados sea válido, negativos remotos, historial con filas, cursor comercial con otra página, adjunto administrativo y aislamiento entre dos chats controlados. Pruebas aisladas no sustituyen estos recorridos nativos.
6. Al habilitar temporalmente escrituras para continuar, apagarlas al terminar y revisar los permisos por trámite. En este corte nunca se encendieron.

## Pruebas aisladas de Rinova

**Backend: 397 pasaron**, en `test_siie_api`, `test_siie_catalog`, `test_siie_registration`, `test_siie_r7_catalogs`, `test_siie_environment_finance`, `test_siie_agent`, `test_siie_signature_diagnostics`, `test_siie_validation_diagnostics`, `test_siie_proxy_observability`, `test_siie_preicfes_log`, `test_siie_local` y `test_siie_local_routes`. Se usaron transportes/DB ficticios, sin llamar a SIIE. Incluyen contratos, autenticación, esquema, idempotencia, aislamiento, errores y guardas del agente. No acreditan rechazos del servidor Test.

**Interfaz: 33 pasaron**, en `siieWorkspace`, `siieEnvironment`, `SiieRegistration`, `SiiePreicfes` y `SiieGeography`, con jsdom y Node22.16.0 disponible en este equipo; el proyecto declara Node24. No se ejecutó un build nuevo ni se declara la suite global verde. El fallo inicial de arranque de npm por permisos locales fue corregido usando el ejecutor instalado; no es un fallo de SIIE.

La comprobación adicional del grado es un diagnóstico aislado del dato observado, no otra solicitud remota. Código de aplicación, secretos, fichas académicas, modelos y autorizaciones no fueron cambiados para conseguir resultados.

## Estado de P25 y P26

**P25: en curso, 1/8 criterios de cierre** (inventario y exclusiones cotejados). Hay 18 operaciones con alguna observación nativa, no 18 operaciones completamente aprobadas. El nuevo webhook y las escrituras esperan las confirmaciones puntuales solicitadas; otros bloqueos requieren ajustes/fixtures. **P26: planificada, 0/8 y sin activar**. Moodle y pagos siguen excluidos.


## Referencias de alcance

Guía original aportada `GUIA-PRUEBAS-API-SIIE-RINOVA.md`, SHA-256 `d77c89013c4133d1d89fe01dfd86de184a9357e5e5e49cd3c16e4f9c08fe23dd`; original conservado. [Matriz y criterios P25](P25_SIIE_API_VALIDATION.md), [evidencia estructurada](../../artifacts/live/siie-api-validation-plan-20261201.json) y [P26 Producción](P26_PREICFES_PRODUCTION.md). Se conservan las 32 operaciones/29 rutas de la guía. Moodle queda excluido explícitamente y no se resta del inventario, donde no figuraba. Los resultados del piloto financiado previo están en [su informe](SIIE_AGENT_AUTOMATION_20261201.md) y no se suman como nuevas escrituras de esta corrida.
