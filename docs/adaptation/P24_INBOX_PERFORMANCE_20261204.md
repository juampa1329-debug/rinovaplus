# P24 · Primer lote de rendimiento del Inbox — 4 de diciembre de 2026

Estado: a33a5a57 y a37a3dd8 publicados en trabajo/deploy, main intacta. Segundo backend Finished/Success, saludable16:43:33 UTC/rollout completado16:43:39. Frontend nuevo y recorridos nativos comprobados. La aceptación global P24 continúa 0/6: este lote no acredita todavía un SLA ni capacidad de toda Admisiones.

## Cambios y límites

- JIT desactivado mediante SET LOCAL sólo durante la lectura del listado PostgreSQL (Inbox/CRM), tras medir su coste real; no se cambia la configuración global ni las escrituras.
- Riesgo del listado por lote de 25 conversaciones, dentro de la misma transacción autorizada. Conserva etapa canónica de fusiones, evaluación más reciente, fecha/versión/secuencia, cierre, ejecución completada, identidad y pertenencia de cada mensaje de evidencia. El detalle individual y la precedencia del riesgo comercial siguen vigentes. No hay caché de datos entre usuarios.
- Adjuntos limitados a los IDs de los 51 mensajes de la página; agrupación por mensaje, sin recorrer todos los adjuntos del hilo para cada fila. Conserva paginación, transcripciones, citas, anuncios y estados de entrega.
- En PostgreSQL, el contador de acceso API utiliza UPSERT sobre su clave única existente por institución/usuario. Valida sesión, permisos, módulos y CSRF antes del contador. Mantiene presupuesto/reserva, 429, Retry-After y auditoría de denegación. Ya no espera el bloqueo del escritor general sólo para incrementar ese contador. Login/MFA/confirmación de identidad, escrituras de negocio, reautorización, CAS, idempotencia y serialización del worker conservan su recorrido. La limpieza de contadores antiguos permanece en los otros recorridos de acceso; no se borra por cada GET.
- Historial y detalle empiezan sus lecturas en paralelo. El editor permanece ausente hasta disponer del detalle autorizado. No se duplican solicitudes al montar la conversación. Todavía no se muestra el historial antes del detalle: esa parte de P24.3 permanece pendiente.
- Trece módulos secundarios se cargan por ruta, con estado de carga y recuperación de fallo de módulo; navegación y proveedores de sesión quedan fuera del límite de error. Borradores, autorización y Humano se conservan.

No se cambiaron modelos, precios, permisos SIIE, límites, tiempos de consulta, infraestructura, conexiones ni índices de Producción. No se ejecutaron pagos, Moodle ni envíos a clientes para medir una pantalla.

## Evidencia local reproducible

PostgreSQL 16 aislado en localhost, base `rinova_p24_synthetic`, sólo datos ficticios y tablas auxiliares desechables; nunca una copia de Producción. Comando: activar `RINOVA_P24_SYNTHETIC=1` y ejecutar `backend/tests/test_p24_risk_postgres.py` con el contenedor indicado en la prueba.

| Comprobación | Resultado |
|---|---|
| Equivalencia riesgo | 25 filas; sin evaluación, cerrado, fusión, fecha vencida, IDs inválidos, más de 100 evidencias, ejecución pendiente, identidad ajena, ruta ajena y etapa distinta; exactamente iguales al algoritmo previo. |
| Consultas riesgo | 213 antes / 4 después en esa mezcla de casos. El máximo depende de la evidencia: mensajes en bloques de 500, nunca consultas por cada conversación. |
| Tres repeticiones locales | Medianas 120,18 ms antes / 8,04 ms después; 50.001 mensajes ajenos adicionales. No son tiempos HTTP, p95 ni una predicción de Producción. |
| EXPLAIN ANALYZE BUFFERS local | 25 filas; acceso a Message por Index Only Scan, una fila por 25 bucles; ejecución 0,401 ms de esa consulta, no del endpoint. Índices sólo sintéticos. |
| Concurrencia riesgo | 20 lecturas, 10 conexiones concurrentes, resultados iguales y sin fallos. |
| Contador concurrente | Con escritor institucional bloqueado: 40 solicitudes sobre límite 7, exactamente 7 aceptadas y 33 denegadas; otro usuario aceptado, rechazo no renueva ventana, expiración reinicia el contador. No se quitó ni amplió el límite. |
| Regresión backend | 380 pruebas focalizadas pasan en una sola corrida; no suite global. Fixture heredado de catálogo de canales corregido, conservando las aserciones de filtros. |
| UI | 95 pruebas / 5 archivos pasan; incluyen lectura de mensajes mientras detalle sigue pendiente, editor no disponible antes de autoridad, un solo GET, borradores/Humano/filtros y fallo de ruta diferida. Selectores de nombre ajustados al indicador de agente ya existente. |
| Comprobaciones estáticas | TypeScript, ESLint de archivos modificados, Ruff E9/F y build Workspace pasan. Node 22 local frente 24 requerido/Coolify; aviso de chunks grandes todavía presente. |

Build comparable `vite.workspace.config.ts`: entrada anterior 1.288,20 KB / gzip 371,82 KB. Entrada nueva 743,17 KB / gzip 223,87 KB, más recurso compartido precargado de 58,43 KB / gzip 19,94 KB. **JavaScript inicial total: 801,60 KB / gzip 243,81 KB**, aproximadamente 38% menos bytes y 34% menos gzip. El Dashboard agrega su pequeño módulo al abrirlo; los módulos diferidos se descargan cuando se necesitan. CSS inicial pasa de 165,83 KB / gzip 31,37 a 112,54 KB / gzip 22,43. No se atribuye una mejora LCP a estos tamaños.

## Línea base nativa anterior

Inbox / Todas, búsqueda vacía, primera página, IA/Humano sin filtro; se observaron 1.184–1.186 conversaciones mientras continuaban entradas reales. Se hicieron actualizaciones manuales sin editar fichas ni enviar mensajes.

Logs del mismo SQL `d8b89d78bde5`, `listing:991`: 16:13:13 UTC SQL 4.757 ms/transacción 6.996 ms; 16:13:24 SQL 5.134/transacción 7.491; 16:13:35 SQL 5.157/transacción 7.338. Son muestras observacionales de consultas de igual firma en carga activa; no hay identificador de petición para atribuirlas inequívocamente a cada clic ni distribución HTTP. Otra firma observada no se mezcla con estas muestras.

También persiste descubrimiento de campañas `eligible_job:156`, con cancelaciones 57014 a unos 8 segundos. Este lote no cambia su algoritmo, ni demuestra que todos los 503 tengan una sola causa.

## Despliegue, revisión y reversión

Publicado en rama de trabajo y deploy; main se conserva. Backend saludable y frontend nuevo observados. Se comprobaron Todas, búsqueda, paginación, agentes/IA/Humano, apertura del hilo Test y CRM sin enviar mensajes. Ya hay plan SQL real y comparación controlada; todavía faltan trazas HTTP/render y carga representativa para cerrar los seis criterios globales.

Reversión de código: volver mediante un commit de reversión al contenido previo `b62a35c0` en las ramas de trabajo/despliegue y redesplegar frontend/backend. No hay migraciones que revertir ni índices que eliminar. No reset ni force-push de main.

## Pendientes P24

Medición HTTP/render en frío/caliente y p50/p95 con peticiones correlacionadas; optimización adicional de recuentos, cuentas/SLA y CRM por contacto;  cola de campañas y reconciliación; capacidad representativa con distintos usuarios reales; pooling de conexiones sólo si las mediciones lo justifican; presentación de historial independiente del detalle. Los ensayos locales anteriores prueban componentes específicos, no sustituyen esa aceptación de campo.

P25 conserva 22/32 operaciones con algún caso nativo y 2/8 aceptaciones; P26 0/8, SIIE Producción sin activar. Evidencia y grafo son de procedencia, separados de memoria CRM.

## Hallazgo nativo posterior: compilación JIT dominante

El primer lote no eliminó la lentitud principal: tras el cambio de tráfico se observaron SQL de 5,7–5,9 segundos. Se obtuvo el plan exacto `d8b89d78bde5` con el rol backend configurado, por terminal administrativa, usando conexión explícitamente READ ONLY y timeout8s sin cambiar. El SQL se construyó aparte del API, sin ejecutar autenticación falsa contra sus endpoints ni modificar el proceso servidor. Se ejecutó EXPLAIN ANALYZE BUFFERS; sólo se imprimieron estructura/costes/timings y conteos, sin parámetros ni valores de filas. La consulta a pg_stat_activity no permitió recuperar el SQL completo y no se usó como evidencia de plan.

- JIT por defecto: ejecución6.463,873ms, planificación50,58ms,25filas;459funciones compiladas. JIT6.189,535ms: generación34,113, inlining144,624, optimización2.732,287 y emisión3.278,511.
- El mismo SQL y argumentos con SET LOCAL jit=off: ejecución258,149ms, planificación54,395ms,25filas; sin JIT. Son dos ejecuciones controladas, todavía no p95 ni aceptación de endpoint.

Corrección: desactivar JIT sólo dentro de la transacción de listing en perfil PostgreSQL (Inbox y CRM); no cambiar la configuración global, timeouts, planes de negocio o permisos. Tres regresiones adicionales verifican la configuración anterior a count/page y su restauración al cerrar la transacción READ ONLY. La segunda corrección a37a3dd8 quedó desplegada saludable16:43:33UTC/rollout16:43:39 y esos recorridos fueron comprobados después.

Comparación nativa repetida adicional, mismo SQL/argumentos y una instantánea READ ONLY REPEATABLE READ por pareja: (4.990,539→278,680 ms), (6.606,387→395,438 ms), (5.399,184→256,530 ms). Las tres devolvieron exactamente las mismas 25 filas y el mismo orden, sin imprimir valores. Medianas5.399,184→278,680ms. Son ejecuciones SQL reales controladas, no HTTP ni render, y no se mezclan con las medianas sintéticas de riesgo. Se reitera que no hubo cambios globales del servidor ni escrituras de datos. Segunda corrección publicada y desplegada a37a3dd8; segunda página nativa comprobada otra vez después del rollout:25filas, regreso a primera página correcto.

## Aceptación nativa final y próximo coste

Después del rollout final: Inbox Todas con1.198conversaciones en carga activa; búsqueda Soporte1; agentePRE-ICFES+Humano1, mismoagente+IA0; filtros y búsqueda restaurados. HiloTest abrió historial y adjuntos existentes, switchControlhumano marcado; sin tocar permisos/grants/finanzas. Dashboard cargó su módulo diferido y métricas. CRM cargó4.539fichas. Página2=25filas y vuelta aPágina1 confirmadas después del rollout. No se generó envío, pago ni escritura SIIE. Consola de la pestaña sin errores capturados en esa comprobación; no equivale a ausencia global de errores.

La medición SQL directa demostró la mejora JIT, pero el tiempo de herramientas no se usa como tiempo de HTTP/render. Logs posteriores mantienen lecturas lentas distintas: recuento de no leídos `a44273ea2c07`, `listing:1069`, por ejemplo16:44:40UTC SQL465ms/transacción1.014ms;16:45:02SQL1.519/transacción2.198;16:46:54SQL364/transacción1.359. No mezclar esa firma con la proyección principal ni llamar a tres muestras p95. También se observó una firma de listado distinta a1.415ms/2.807ms. Estos costes, el riesgo por contacto del CRM, conexiones y la cola/reconciliación siguen abiertos enP24. No se eliminaron contadores o guardas para ocultar los errores.

El cierre documental y los grafos se publican después del commit de runtime; no requieren volver a desplegar el backend idéntico. El contenedor PostgreSQL sintético se retira al terminar.
