# P25 · Informe de pruebas y pendientes para el equipo SIIE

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
