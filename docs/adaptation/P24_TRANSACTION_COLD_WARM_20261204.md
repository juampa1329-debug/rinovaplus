# P24 · Transacciones y carga fría/caliente — 4 de diciembre de 2026

Estado: línea base nativa recogida, corrección y carga local aprobadas; publicación y comparación posterior pendientes. Continúa f52a5a2c/416f0821. No cierra la aceptación global de P24 ni cambia P25/P26.

## Qué se está midiendo

Los avisos anteriores muestran el mayor statement, no el desglose de la transacción. Ahora se separan conexión, comprobaciones iniciales, espera del escritor, autorización, cuerpo y salida de la transacción (commit/rollback/cierre, no sólo COMMIT). El cursor suma cantidad de consultas, tiempo de ejecución y traducción SQL. No registra SQL, parámetros, identidades o mensajes.

`Server-Timing` sólo se entrega en GET exitosos del Workspace que soliciten `X-CRM-Performance: 1`, después de las mismas comprobaciones de acceso. Es una colección local a la petición, acotada a ocho transacciones. No modifica permisos, límites, consultas, reintentos o escrituras. El conteo se representa como descripción numérica, no como una duración.

La medición opcional del cliente se activa con `?p24=1` antes del fragmento de ruta. Reúne como máximo 80 solicitudes y 12 vistas, únicamente en memoria de la pestaña. La muestra conserva familias fijas de recursos y tiempos; descarta rutas dinámicas, IDs, parámetros, cuerpos y textos del DOM. Se retira con «Terminar medición» o cerrando la pestaña. No hay almacenamiento local ni envío de las muestras.

Se distinguen documento nuevo (inicio de la aplicación autenticada) y navegación SPA. Un documento nuevo puede reutilizar archivos de la caché del navegador: se anotan transferencias y no se presenta como vaciado completo de caché HTTP. El tiempo hasta commit y las dos siguientes oportunidades de frame son observaciones de laboratorio, no pintura física ni RUM. Se registra visibilidad y tamaño de ventana. No se atribuye la duración de las herramientas de automatización a la aplicación.

## Diagnóstico previo sin cambios en el servidor

- Plan de ediciones: se observan recorridos por cuenta de unos 31.354 eventos repetidos para cada uno de seis mensajes; también se repite la búsqueda en mensajes externos. Materializar sólo los eventos seleccionados ofrecía una mejora pequeña/inestable y se descartó.
- Una variante por conjuntos, con todas las comprobaciones actuales, devolvió las mismas filas: ejecución SQL165,466→73,852;165,395→73,589;165,923→73,521 ms. Tiempos de SELECT completo170,83→74,51;163,54→74,07;167,14→74,64 ms. Siete IDs en esta muestra, ningún evento de edición encontrado. Faltan casos positivos y de rechazo antes de aplicar el cambio.
- Reutilizar la selección del agente sólo durante una preparación produjo417,18→190,15;261,06→185,85;271,87→195,71 ms, con contexto y configuración idénticos. Es otro contexto distinto al ensayo anterior, y no acredita el tiempo completo de un worker escritor.

Todas esas pruebas usaron el rol configurado, transacciones de lectura y bloqueo de conexiones de proveedores dentro del proceso diagnóstico independiente. No ejecutaron inferencia, envíos, campañas ni herramientas financieras. Una variante inicial no cumplía la gramática acotada del traductor SQL y se corrigió en el proceso diagnóstico; no se cambió la gramática ni el proceso del servidor.

## Pruebas y límites

Instrumentación:92pruebas focalizadas de backend aprobadas;62UI en la primera corrida más la prueba nueva de aislamiento de fallo del observador (4casos del módulo al final). Tipos, ESLint modificado, RuffE9/F y build Workspace aprobados. No es la suite global. Node22local frente24declarado y de Coolify; advertencia histórica por chunks grandes conservada.

## Línea base nativa

Seis documentos nuevos autenticados y seis navegaciones SPA, tres por vista y modalidad: Chromium158, ventana1280×720 visible, misma compilación1796419655779. Se transfirieron343.335bytes de assets en las primeras muestras,347.644en la última; no hubo transferencias cero observadas. No se forzó vaciado de caché ni se simularon dispositivos o redes lentos. Consola sin errores. Medianas hasta commit de la lista: Inbox frío1649,9ms/caliente864,0ms; CRM frío1357,4ms/caliente573,5ms. Respuestas completas: Inbox22consultas/669–696ms; CRM188consultas/361–428ms. Las muestras numéricas están en el artefacto adjunto.

Tres escritores reales de1375/1549/2027ms empleaban1226/1397/1857ms en SQL con236/230/249consultas; el bloqueo era0,5ms y la salida de la transacción1,6–2,1ms. El mayor statement y la etiqueta final commit no representan el coste completo. Se identificaron lecturas repetidas en preparación/validación del agente y proyección de ediciones. No se ha ejecutado un worker de diagnóstico ni creado mensajes para medirlo.

## Corrección acotada y validación

- Selección de agente reutilizada sólo en un ámbito explícito del mismo cursor/transacción, con copia defensiva y generación invalidada ante cualquier intento de escritura, savepoint o rollback. Las comprobaciones de fuente, consentimiento, Humano, lease y despacho siguen activas; no hay caché entre transacciones.
- Proyección PostgreSQL de ediciones por conjuntos con todos los cotejos de institución, cuenta, conversación, identidad y recibo autenticado. Dieciséis casos positivos y negativos comparan la consulta anterior con la nueva. SQLServer conserva su ruta anterior.
- Riesgo del CRM agrupado por página, conservando todos los miembros y conversaciones, el orden de desempate anterior, estados y evidencia. La respuesta completa del API es idéntica en los casos comparados:42consultas frente188. No hay caché ni recorte de conversaciones.

669pruebas focalizadas aprobadas, más218comprobaciones de SIIE simulado/continuidad y riesgo (tres se solapan). RuffE9/F y diffcheck aprobados. No es suite global verde. Carga HTTP/TCP local con Uvicorn/PostgreSQL real,20sesiones/600,15s/6000GET/0errores. Por ruta1000GET, p95 entre416,28y502,23ms.900Humanos/900sinleer/0SendJob antes/después, permisos/CSRF/origen rechazados y conexiones runtime finales0. Parte de la regresión compartió CPU al principio: no es capacidad máxima ni latencia de Producción.

Pendientes en este corte: comparación posterior del navegador, despliegue saludable y actualización final de roadmap/grafos. La frontera de primera página todavía registró una lectura cercana a1s y no forma parte de este cambio; no se promete que todas las transacciones queden por debajo de1s. Sin DDL, índices, infraestructura, modelos, precios, SIIE writes, Moodle o pagos.

## Comprobación posterior y segunda corrección

5407bc81 quedó saludable22:08:11UTC/rollout22:08:18. Las lecturas instaladas dieron igual riesgo de25grupos (175→29consultas, mediana86,76→27,40ms) e igual contexto/configuración del agente (80→61consultas, mediana220,02→156,56ms). La transacción diagnóstica suma muchas repeticiones y no representa un worker real.

La medición nativa posterior NO se aceptó como cierre: CRM42consultas/320–332ms, pero Inbox5659–6247ms. Se conservan esas muestras en el artefacto. El mismo digest del listado y JIT desactivado mostraron otro plan costoso: origen de comentarios recorrido1318veces y trabajos salientes4157veces. El SQL del listado no había cambiado en5407; no se atribuye el nuevo plan exclusivamente a ese commit ni se oculta el resultado con otra recarga.

Se preparó la pertenencia a esas vistas una sola vez en el mismo snapshot autorizado, compartida por conteo y página; no hay caché entre peticiones ni cambios de bandeja, campañas o envíos. Tres comparaciones nativas de todas las1282conversaciones devolvieron los mismos IDs y orden:2839,67→151,46;2699,22→161,22;2579,96→135,86ms incluyendo las dos consultas nuevas. SQLServer y las vistas de remarketing conservan sus rutas anteriores.292pruebas de regresión aprobadas, incluidas51equivalencias PostgreSQL de origen, recibos duplicados, cuenta/canal, mensajes entrantes y respuesta API completa. Una variante con un paréntesis extra falló localmente y se corrigió antes de publicar; su carga se detuvo y se reinició con la variante aprobada. No fue un error del servidor de Producción.

Esta segunda corrección aún requiere despliegue, nueva comparación nativa y cierre de la carga prolongada final. Las muestras de una primera carga de diez minutos ya aprobada permanecen separadas.
