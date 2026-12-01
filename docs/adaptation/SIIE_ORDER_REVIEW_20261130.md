# SIIE · Consulta del volante original después del rechazo · 30 de noviembre de 2026

El titular comunica que SIIE corrigió la emisión y autoriza repetir el ensayo sobre la inscripción ficticia existente. La referencia del evento, la inscripción y el plan financiado se conservan; no se repite el formulario ni la asignación, y la pasarela permanece sin llamadas.

## Preparación de RinovaPlus

El historial nativo conservaba el rechazo anterior de emisión HTTP 422 y confirmaciones HTTP 200 del vínculo y la asignación. El panel sólo permitía conciliar una operación pendiente, por lo que no podía consultar una ya rechazada. `e6b4865` añade la consulta explícita del resultado original, con transporte GET a ConsultaOperacion; nunca repite POST Volante ni modifica un plan en SIIE.

La operación tiene que pertenecer al mismo trabajo y entorno, ser una emisión rechazada y corresponder a la asignación y cuota actuales. Se exige vínculo vigente y no puede haber otra operación pendiente u orden ya recuperada. La respuesta se valida contra la intención original antes de conservarla localmente, con revisión concurrente y autoridad vigente. Un resultado confirmado conserva también el rechazo original cifrado. No se exponen payloads, secretos ni errores libres.

Sólo HTTP 404 con la envoltura contractual y código literal operation_not_found se distingue como no encontrado. No se convierte en éxito, no borra una operación incierta, no crea una orden ni autoriza una emisión automática. Los otros fallos mantienen las guardas existentes. El panel requiere una acción expresa de consulta y no realiza llamadas remotas al montarse.

185 pruebas focalizadas de backend pasan, incluidas ocho nuevas de recuperación, referencias ajenas, entorno, asignación, vínculo vencido y ausencia de resultado. Seis pruebas del panel pasan, incluida la nueva consulta sin emisión ni reasignación. Tipos, ESLint modificado y Ruff E9/F pasan. La compilación con `vite.workspace.config.ts`, la misma entrada que utiliza Docker, pasa; también pasó la compilación general inicial. Persiste el aviso de tamaño del bundle. No se afirma suite completa verde.

## Ensayo nativo

El mensaje nuevo del participante llegó al chat autorizado y el modo Humano seguía activo. El titular autorizó temporalmente las escrituras revisadas. SIIE confirmó una sola renovación del vínculo HTTP 200; la asignación y las cuatro cuotas anteriores se conservaron. Las operaciones posteriores y el cierre de permisos se registran en la evidencia final de este corte.

La consulta de la emisión anterior devolvió el código contractual `operation_not_found`; se conserva también su rechazo HTTP 422. Después de revisar esa respuesta y el contexto autorizado, se solicitó una única emisión nueva de la cuota nativa del abono de 220.000 pesos, con el vínculo renovado y una referencia nueva para el cuerpo actualizado. Se conservó el vencimiento del 15 de diciembre que devuelve Test; no se modificaron fechas de fichas ni se asignó otro plan.

**El POST Volante nuevo devolvió HTTP 500 de SIIE** y Rinova guardó `uncertain`/`siie_finance_unavailable`. No se repitió. Se solicitó una consulta de conciliación; no confirmó la operación y el panel mostró conflicto. El código/HTTP de origen de esa consulta no quedaron capturados en la evidencia; no se reconstruyen a partir del texto genérico. El trabajo conserva la operación pendiente para revisión. No se puede afirmar que la emisión no produjo ningún efecto.

`472dfca` incorpora un aviso específico para `siie_finance_operation_not_found` y limpia el mensaje de una consulta anterior al iniciar otra intención revisada. El frontend terminó Success en 47 s y volvió a Running. Una segunda consulta nativa, sin repetir la emisión y con escrituras OFF, confirmó ese código: el cliente sólo lo produce ante HTTP 404 con `status=error`, `schemaVersion=1` y `code=operation_not_found`. El pendiente sigue conservado. Este corte final aclara el código de la segunda consulta, sin inventar el de la primera.

El PDF no quedó confirmado, descargado ni enviado, y no hubo pagos o llamadas a la pasarela. Las escrituras volvieron a desactivarse: configuración guardada y trabajo releído con aviso de escrituras desactivadas; recepción firmada habilitada y chat Humano conservados. El backend de esta entrega terminó Success en 335 s, y el nuevo control de consulta original se comprobó nativamente en frontend. P23 sigue 0/9, sin nuevas aceptaciones de otras fases.

SIIE debe revisar la nueva referencia de emisión HTTP 500, conciliar cualquier efecto u orden ya creada y corregir su causa antes de decidir otra solicitud. Si existe una orden válida, se recuperará su resultado original y su PDF verificado; no se volverán a crear inscripción, vínculo por conveniencia, asignación ni volante a ciegas.

Los identificadores de seguimiento se mantienen en el archivo privado del piloto. La evidencia agregada se encuentra en `artifacts/live/siie-order-review-20261130.json`; el grafo de desarrollo no contiene datos nominales ni sustituye la memoria del CRM.

## Actualización posterior del equipo SIIE y nueva consulta

Se leyó íntegramente `ACTUALIZACION-PREICFES-TEST.md`, facilitado por el titular. El equipo SIIE informa dos corridas propias por HTTPS, una financiada y otra de contado, con trece respuestas HTTP 200 por corrida y comprobación de idempotencia, tamaño, SHA-256 y versión del PDF. Son otras inscripciones y usaron acceso por aplicación; sus webhooks ficticios quedaron en cola con cero envíos. Esos resultados no acreditan la recepción ni la entrega de PDF de nuestro piloto con vínculo WhatsApp. Se conserva la credencial y la base Test actuales; no se habilita el acceso alternativo por aplicación ni se crea otra inscripción siguiendo instrucciones del documento.

En RinovaPlus se volvió a abrir el trabajo existente: su evento firmado sigue recibido, el vínculo y la asignación financiada de cuatro cuotas siguen guardados y la emisión HTTP 500 continúa pendiente. Una primera consulta después de iniciar sesión en otra pestaña fue rechazada por permisos; no confirmó resultado remoto. Tras la recarga nativa de la sesión y reconsulta del trabajo, una nueva acción «Consultar operación pendiente» llegó al resultado específico `siie_finance_operation_not_found`. El código sólo corresponde a la envoltura HTTP 404 `operation_not_found` validada por el cliente, no a un PDF recuperado.

No se repitió el formulario, webhook, vínculo, plan ni emisión. No hay PDF confirmado, descarga, envío, pago o llamada a pasarela nuevos; recepción activa y escrituras OFF se observaron. Se solicitó conciliar la referencia original que devolvió HTTP 500: devolver la orden si existe o confirmar y resolver sus posibles efectos parciales antes de otra emisión. El éxito de las dos inscripciones de referencia no cierra esa conciliación. P23 se conserva en 0/9.


## Consulta de volante existente aportado por SIIE

El equipo SIIE informó la emisión externa de un volante de la inscripción del piloto mediante acceso por aplicación; el titular aportó su orderId y pidió priorizar este recorrido antes de retomar Instagram. Ese resultado no acredita la emisión con la clave y el vínculo de Rinova, ni concilia la solicitud original que devolvió HTTP 500. No se repite la inscripción ni el POST de emisión.

La guía de integración, sección ConsultaOperacion, admite dos variantes excluyentes: requestId+operation o orderId. El panel anterior sólo implementaba la primera. Se añade una consulta nativa de la orden existente y su PDF: usa exclusivamente GET hacia SIIE, con los cuatro IDs y el vínculo del trabajo guardado, entorno fijado y clave central actual. El operador revisa la cuota asignada, el UUID externo y el número de volante esperado. Se cotejan inscripción, conversación, cuenta, orden, asignación, cuota e importe; el PDF se vuelve a consultar y validar por tipo, longitud, cabecera, SHA256 y versión. La revalidación posterior impide devolverlo si cambió el remitente, el vínculo o la revisión durante las consultas. Un vínculo vencido requiere renovación explícita.

La consulta no cambia el trabajo, no importa una asignación nueva, no elimina el pendiente ni lo marca conciliado. La descarga conserva la misma revisión y versión de PDF revisadas. Funciona con escrituras SIIE apagadas; no cambia la pasarela ni confirma un pago. No acepta una orden sólo porque coincida el UUID proporcionado por una persona.

61 pruebas backend focalizadas pasan, incluidas 11 nuevas de consulta/PDF y sus guardas; siete de interfaz incluyen una nueva que acredita consulta GET con escrituras OFF y pendiente conservado. Tipos, ESLint modificado, Ruff E9/F y build workspace pasan. Una prueba inicial quedó insertada dentro de otra y falló por variable local inexistente; se separó y la batería pasó. El primer intento de npx fue bloqueado por el sandbox; se usó el Node instalado con aprobación. No se atribuyen esas fallas locales al servidor SIIE. Bundle por encima de 500 kB y Node local22 históricos; no suite completa verde ni prueba real aún acreditada.

La consulta real y entrega del PDF quedan pendientes de publicar y verificar nativamente. No hubo registros, asignaciones, emisiones, pagos ni llamadas SIIE nuevas durante la preparación local. P23 y las otras aceptaciones conservan su estado previo.


## Reanudación del piloto anterior y diagnóstico acotado

El titular pidió continuar con el piloto anterior mientras el equipo SIIE no puede reenviar el evento del segundo registro. Se conservan ambas inscripciones separadas. El backend de consulta existente terminó healthy a las 23:04:12 UTC y rollout a las 23:04:18 UTC; la nueva interfaz quedó visible. Una consulta nativa de la orden externa del piloto anterior, con escrituras OFF, cuota asignada revisada y número de volante esperado, devolvió siie_finance_invalid_response. No se descargó PDF ni se llamó POST de emisión; el pendiente original se conserva. Este error no identifica por sí solo un campo ni demuestra que el UUID externo sea correcto.

Se incorpora diagnóstico privado limitado a esa lectura: rutas fijas del contrato y códigos fijos de validación, sin valores, cuerpos, identificadores, secretos, firmas ni errores libres. Mantiene el rechazo genérico externo y todas las comprobaciones de pertenencia y PDF. No relaja el contrato para obtener un archivo sin validar. 81 pruebas focalizadas pasan, incluidas 20 nuevas de diagnóstico sin fuga; Ruff E9/F pasa. Un primer arnés nuevo duplicaba el argumento transport del fixture: se corrigió en las pruebas y no corresponde a SIIE. No se repite la suite frontend porque esta ampliación no modifica interfaz. La verificación nativa del campo sigue pendiente de publicar el diagnóstico y repetir únicamente el GET.


El diagnóstico se publicó en bb6aee5: backend ckr6k84sa1isnomp7vdryth5 saludable23:18:41UTC/rollout23:18:47UTC. La segunda consulta GET nativa del mismo volante falló y el registro privado fijo identificó data.amountCop / positive_integer_required a las23:19:08UTC. Acredita respuesta HTTP200 rechazada por ese campo, no su valor ni tipo concreto; no se descargó PDF ni se repitió POST.

Antes de atribuir ese formato a un fallo SIIE se prepara compatibilidad de números JSON enteros representados con decimales (por ejemplo 220000.00). La lectura existente conserva una segunda deserialización decimal exacta después del control de JSON duplicado/no finito. Sólo amountCop admite número matemáticamente entero en el rango previo y se normaliza a int; nunca cadenas, booleanos, fracciones, redondeo ni referencias decimales. Se mantienen cotejo con cuota asignada, contexto, PDF y pendiente. 93 pruebas focalizadas pasan, incluidas12 de representación numérica exacta y rechazo de una fracción diminuta que float redondearía. El formato recibido real y el resultado posterior siguen pendientes de la nueva publicación.


91ef62b backend gabgeq4miihvwpzq2hsjjb5u saludable23:25:50UTC/rollout23:25:56UTC. Tercer GET del mismo volante pasó el importe y el diagnóstico avanzó a data.conversationId/context_mismatch a las23:26:42UTC. Esto confirma que la compatibilidad numérica anterior era necesaria, pero la orden devuelta no coincide con el contexto WhatsApp actual. Se conserva el bloqueo de pertenencia y no se descarga PDF. El equipo SIIE debe conciliar el contexto de su orden externa con la clave y vínculo de Rinova; no editar referencias a ciegas ni repetir inscripción/asignación/emisión. Se preparó un Markdown privado único con ambos pilotos; el segundo aún necesita su evento firmado y vínculo propio. Escrituras OFF, pendiente original y cero pagos conservados.


## Nueva inscripción ficticia preparada a petición del titular

El titular propone una inscripción nueva para ensayar con el vínculo de Rinova desde el principio. Se preparó en el formulario público del entorno Test, grupoG1, con datos sintéticos rotulados NO MATRICULAR y el mismo teléfono de prueba autorizado; no se modificaron los registros previos. El PDF adjunto es sintético y dice NO ES DOCUMENTO DE IDENTIDAD, sin documento personal. Se extrajo y comprobó su texto con pypdf; reportlab no está instalado y no se instaló software adicional. La política de datos sigue sin aceptar y Confirmar inscripción no se ha pulsado. Se pidió confirmación puntual de esa aceptación conforme a la política del navegador. Todavía no existen número de inscripción, webhook, vínculo, asignación, orden, PDF de volante ni pago nuevos de este ensayo.


## Inscripción nueva enviada por el titular; desfase del encabezado detectado

El titular confirmó el envío y el formulario nativo de SIIE mostró inscripción registrada, GrupoA. No se volvió a pulsar Confirmar. Los identificadores y la referencia técnica quedan sólo en el protocolo privado. Rinova se reconsultó y siguen visibles ocho recibos anteriores, sin recepción verificada nueva atribuible a ese ensayo.

En los registros nativos del backend apareció23:47:50UTC del30Nov un intento403 con reason=clock_skew y skew_seconds=-10801. Se revisó el código desplegado: esa razón distingue HMAC coincidente de firma incorrecta; el timestamp del encabezado se adelanta unas tres horas respecto al receptor. No se capturan evento ni cuerpo antes del rechazo, por lo que el emisor debe confirmar su correlación con el nuevo registro. No se confunde occurred_at con X-SIIE-Timestamp ni se infiere el event_id de otro piloto. Las ocho regresiones existentes de firma/ventana/diagnóstico seguro pasan.

Se actualizó el único Markdown privado para SIIE: conservar el evento/inscripción, sincronizar reloj y usar UnixUTC fresco sin desplazamiento manual, recalcular HMAC sobre los bytes exactos y reenviar el mismo evento, aportando sólo acuse seguro. No se cambia secreto, ventana300s, receptor ni guardas. No hay vínculo, asignación, emisión, PDF, envío o pago nuevos; escrituras finales y pasarela siguen desactivadas. El bloqueo de conversationId del piloto anterior y el evento faltante del segundo no se borran por esta prueba. P23=0/9 y demás aceptaciones conservadas.

## Diagnóstico operativo en RinovaPlus

Los registros del backend se pueden filtrar por el evento `siie_preicfes_finance`. Cada línea registra la hora UTC, la operación y su etapa. Cuando corresponde, incluye el HTTP de origen, un código acotado de SIIE o Rinova, la versión reconocida de la API, el campo contractual rechazado y el tiempo transcurrido. `trace_id` agrupa una acción del operador y `request_id` permite contrastar la intención de escritura con el historial y el registro de SIIE. Los eventos usan un vocabulario fijo y omiten las respuestas completas, datos de aspirantes, credenciales, cabeceras y documentos.

Para conservar un archivo, se configura `SIIE_PREICFES_LOG_FILE` con una ruta absoluta terminada en `.log`, por ejemplo `/var/lib/crm-ai/siie-preicfes.log`. El directorio debe existir, ser privado y permitir la escritura por el proceso del backend. En Coolify, un volumen privado permite conservar el directorio entre despliegues. La configuración se lee al iniciar el proceso. La rotación guarda el archivo activo y hasta tres archivos previos de 1 MiB cada uno. Una falla del archivo se informa en el registro del backend.

Para diagnosticar una emisión incierta, se busca el `request_id` en `intent_saved`, los eventos de respuesta y `outcome_saved`, y se contrasta con la misma referencia en SIIE. La consulta de conciliación conserva el pendiente si la respuesta falta o difiere de la intención. Un HTTP 500 de origen se mantiene incierto aunque incluya un código de error conocido.

## Qué hacer después de cada resultado

| Resultado | Acción |
| --- | --- |
| El formulario confirma la inscripción y el webhook falla | SIIE conserva la inscripción y su evento. Se diagnostica y recupera el evento original con una firma vigente. Se continúa cuando Rinova confirma el recibo del mismo evento. |
| El webhook llegó, pero Rinova requiere revisar la identidad | Se comprueba el remitente del chat y se vincula al contacto correcto antes de corroborar la inscripción. |
| SIIE confirma vínculo y cotización | El operador revisa la elección expresa del aspirante, asigna la modalidad y utiliza la cuota que devolvió SIIE. |
| SIIE rechaza una operación financiera | Se consulta el código contractual del proveedor y se corrige la causa antes de iniciar otra operación. Un rechazo por configuración, vínculo vencido o revisión de Cartera requiere la acción correspondiente. |
| La emisión queda incierta | Se consulta en SIIE la referencia de la intención original. Un `operation_not_found` deja el trámite pendiente hasta conciliar sus posibles efectos. |
| SIIE confirma el volante | Rinova descarga el archivo y valida la versión, el tamaño y la huella SHA-256 antes de entregarlo al operador. |

## Ensayo local con BAU del 1 de diciembre de 2026

El IIS local guardó una inscripción ficticia en `DBSIIE_2026BAU`. El primer intento de webhook falló en el transporte. BAU registró un segundo intento rechazado con HTTP 403 fuera de las trazas de ambos procesos locales. El IIS local recuperó el mismo evento en el tercer intento con HTTP 200. Rinova verificó la firma, guardó el recibo y procesó la elección financiada mediante una entrada sintética local.

Para las inscripciones del entorno local, SIIE retiene el evento al guardarlo y lo entrega desde IIS. Así el trabajador general de BAU no puede reclamarlo. La recuperación local selecciona el UUID original y el número exacto de intento. Si falla, el evento sigue retenido para revisión. Al confirmar el acuse, queda entregado y se retira el selector. El certificado fijado aplica sólo al receptor HTTPS local.

La verificación de BAU confirmó una inscripción, un vínculo, un plan financiado de cuatro cuotas y un único volante para el abono inicial de $220.000 COP. Rinova descargó el PDF por HTTP 200 y verificó sus 554.327 bytes y su SHA-256 contra la orden de SIIE. El ensayo terminó con las escrituras financieras de Rinova desactivadas. No hubo pagos, matrícula académica ni llamadas a Meta.

## Aceptación local antes de Desarrollo

Se inició una corrida nueva con un corte de monitor vacío que conservó los registros anteriores. La inscripción ficticia, la primera entrega del webhook, la entrada sintética de financiación, la corroboración, el vínculo, la cotización, la asignación, la emisión y la descarga del PDF respondieron HTTP 200 en su primer intento. El corte registró 40 eventos de Rinova y 14 de SIIE, sin errores ni operaciones reutilizadas.

BAU confirmó un evento entregado con `Intentos = 1`, una operación de vínculo, una de asignación y una de emisión. El único plan financiado tiene cuatro cuotas. El volante inicial de $220.000 COP tiene un PDF de 554.530 bytes cuya huella coincide con la orden. Al terminar se comprobó que las escrituras de Rinova y la pasarela seguían desactivadas. Cero pagos y matrículas académicas. El ensayo cumple el criterio local para preparar la publicación a Desarrollo.
