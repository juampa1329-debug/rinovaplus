# P24 · Transacciones y carga fría/caliente — 4 de diciembre de 2026

Estado: instrumentación comprobada; línea base y optimización final pendientes. Continúa f52a5a2c/416f0821. No cierra la aceptación global de P24 ni cambia P25/P26.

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

Pendientes: línea base de navegador repetida, equivalencia PostgreSQL de casos positivos/negativos, optimizaciones justificadas, comparación posterior, despliegue saludable y actualización final de roadmap/grafos. Sin DDL, índices, infraestructura, modelos, precios, SIIE writes, Moodle o pagos.
