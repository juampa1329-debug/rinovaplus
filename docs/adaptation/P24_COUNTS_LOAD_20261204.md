# P24 · No leídos, campañas y carga concurrente — 4 de diciembre de 2026

Estado: publicado y desplegado saludable, con comprobación nativa posterior. Runtime 2f9e4bde; backend Finished/healthy17:56:41UTC y rollout completo17:57:00UTC (12:57Bogotá). Continúa el trabajo de P24 ya publicado en a33a5a57/a37a3dd8. P24 conserva aceptación global 0/6; P25 22/32 operaciones y 2/8 aceptaciones, P26 0/8. No se activa SIIE Producción.

## Cambios y causa

El contador global de no leídos hacía búsquedas escalares de identidades por conversación. Ahora PostgreSQL selecciona una sola vez las conversaciones sin leer y clasifica sus identidades con ROW_NUMBER. Conserva la prioridad de la primera identidad moderna válida, luego la primera identidad antigua y finalmente local. Las identidades repetidas no multiplican el conteo. Se conserva el alcance global anterior, independiente de búsqueda, agente, modo o página; no se añade caché ni se ocultan conversaciones cerradas. La rama SQL Server conserva su consulta anterior.

La consulta de elegibilidad de campañas repetía comprobaciones correlacionadas después de combinar los recibos de entrega. PostgreSQL materializa primero el mínimo recibo auténtico de cada uno de los 24 trabajos candidatos y después aplica los mismos controles. Se conservan cuenta/institución, estados procesados/entregados, última respuesta, identidades hermanas y unificadas, envío posterior, origen de campaña real, exclusión de campañas sintéticas, señales previas, orden y límite. La comprobación bajo el escritor sigue vigente antes de crear una señal; no se reproducen operaciones ni se aumentan timeouts.

## Medición nativa de SQL

Terminal administrativa del backend con su rol configurado, conexiones explícitamente READ ONLY y consultas construidas fuera del servidor API. Sin imprimir parámetros ni datos de filas, sin cambiar el proceso de los workers ni generar señales. Son tiempos SQL controlados, no HTTP/render ni SLA.

| Consulta | Antes | Después | Igualdad comprobada |
|---|---:|---:|---|
| No leídos, mediana de tres parejas | 422,004 ms | 7,474 ms | Sí, las tres parejas en instantáneas consistentes |
| Campañas entregadas, mismo lote de candidatos | timeout habitual de 8 s; 11.412,346 ms en diagnóstico de lectura con 30 s | 180,539 / 176,394 / 178,709 ms | Sí, una comparación consistente; cero elegibles en ese lote |

No leídos: parejas 408,737→7,752; 441,273→7,474; 422,004→7,366 ms. Ambas variantes usan jit=off, coherente con listing actual. En campañas desactivar JIT por sí solo siguió agotando 8 s: no se extendió aquel arreglo a ciegas. Los 30 s sólo se aplicaron al diagnóstico de lectura de una conexión; el límite de producción continúa intacto.

## Carga aislada con usuarios distintos

Herramienta reproducible backend/tools/p24_load_rehearsal.py: prepare, seed y run. Sólo permite PostgreSQL desechable en 127.0.0.1:55425/rinovaplus_rehearsal. Crea el catálogo versionado completo de 155 tablas y utiliza un rol runtime restringido, sesiones y autorización reales. Datos ficticios: 4.500 contactos/conversaciones, 54.000 mensajes, 900 conversaciones sin leer y 21 usuarios (propietarios, lectores y usuario sin Inbox). Salidas desactivadas; no se inicia lifespan de workers ni se llaman proveedores. Claves y sesiones sintéticas se quedan en .local, fuera de Git.

Se ejecutaron 360 GET en recorridos de 1, 5, 10 y 20 usuarios simultáneos: Inbox, búsqueda, filtro de Instagram/Humano, CRM y mensajes. Todos devolvieron 200, no-store y la forma de datos esperada; los filtros conservaron el total global de 900 no leídos. No se incluyen aquí las respuestas de rechazo esperadas por permisos.

En el último ensayo con 20 usuarios, p95: Inbox 533,77 ms; CRM 1.045,65 ms; mensajes 371,84 ms. Otros 20 GET de Inbox terminaron con el bloqueo del escritor CRM todavía retenido, cero errores y p95 449,60 ms. Se conservaron las 900 conversaciones en Humano y cero trabajos de salida. La comparación sintética del conteo pasó de mediana 123,15 a 4,52 ms, siempre 900; no se mezcla con el resultado nativo.

Es HTTP ASGI en proceso con PostgreSQL real: incluye middleware, sesiones, roles, consultas y serialización. Excluye TCP, proxy, navegador y render. No demuestra capacidad general de Producción ni sustituye pruebas frías/calientes del equipo de Admisiones.

## Controles y regresión

334 pruebas backend focalizadas pasan en una corrida, incluidas 22 de equivalencia SQL sobre PostgreSQL real aislado. Cubren prioridad de canales, identidades huérfanas/repetidas, ausencia de no leídos, cambios frescos sin caché, campañas elegibles, recibos repetidos/no procesados, respuesta reciente o por identidad hermana, envío posterior y señales ya registradas. También conservan las regresiones de frontera, revalidación bajo escritor, cierre, baja, asignación de agente, Humano, ciclo de vida y paginación. Ruff E9/F y diff check pasan. No se afirma suite global verde; no hubo cambios frontend que exigieran repetir las 95 pruebas UI de la entrega anterior.

La carga comprobó además los rechazos reales: sin permiso de Inbox, escritura de lector, ausencia de CSRF, origen ajeno y sesión revocada. Un intento inicial del ensayo usó control, ruta no habilitada en el perfil de ensayo, y obtuvo 404; se corrigió el ensayo para usar read, ruta habilitada, manteniendo las aserciones 403. Otra ejecución preparatoria del benchmark usó execute para SET LOCAL y fue rechazada por el adaptador; se corrigió a native sin cambiar el adaptador. Ninguna de ellas fue un fallo de producción ni se rebajaron controles para aprobar.

## Publicación, reversión y límites

Commit/push a trabajo y deploy completados; backend saludable y rollout final observados. Main se conserva. El cierre documental y los grafos se publican después del runtime; no requieren redesplegar un backend idéntico. No hay migración, índice, cambio global de PostgreSQL, modelos, precios ni permisos financieros.

Reversión: commit de revert de este lote sobre trabajo/deploy y redeploy; no reset/force-push ni cambios de datos. No reutilizar sesiones sintéticas en Producción. El contenedor desechable se retira tras las pruebas.

Siguen abiertos en P24: latencia HTTP/render en frío/caliente correlacionada por petición; carga del equipo real y ventanas prolongadas; costo de otras búsquedas/CRM por contacto; conexiones; cola IA/modelo/canal y descubrimiento de campañas de otros orígenes. La mejoría de esta firma no acredita que todos los 503 estén resueltos. Evidencia en artifacts/live/p24-counts-load-20261204.json; grafo offline de procedencia separado de memoria CRM.

## Comprobación del código instalado y del tráfico real

En el nuevo contenedor se repitió la medición usando las funciones realmente instaladas: no leídos26,376/23,500/30,398ms; elegibilidad de campañas214,153/186,814/202,805ms con JIT por defecto activado, sin compilación efectiva y cero filas elegibles. Frontera del mismo flujo162,410/152,546/160,346ms. No mezclar estas muestras posteriores con las parejas previas de la misma instantánea: hay carga activa y calentamiento diferentes.

Después del rollout, Inbox1217conversaciones/901sinleer (WhatsApp872,Messenger12,Instagram17), segunda página25filas y regreso correcto. Búsqueda8resultados y PRE-ICFES+Humano1/PRE-ICFES+IA0 conservaron los901sinleer globales. Filtros y búsqueda restaurados, sin abrir/modificar chats. CRM4547fichas; búsquedaPatry1 sin reproducir el503. Consola de la pestaña sin errores capturados durante este recorrido; no demuestra ausencia global de errores.

Los logs reales del nuevo runtime muestran la firma elegiblea567caadb636 a17:57:03UTC: SQL682ms/transacción1337ms bajo tráfico, sin timeout en esa muestra. Persisten otras firmas lentas: frontier60f31046efe7 a17:56:54UTC SQL2104ms/transacción2368ms, y origin:58 con transacciones de1094–1230ms. Quedan identificadas para el siguiente lote; este cambio no acredita resolver todas las fuentes de latencia o todos los503. El ensayo de carga fue aislado y no creó usuarios reales ni envíos a clientes. Contenedores locales desechables retirados al cierre.
