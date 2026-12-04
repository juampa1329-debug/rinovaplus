# P24 · No leídos, campañas y carga concurrente — 4 de diciembre de 2026

Estado: implementación y pruebas terminadas; publicación y comprobación nativa pendientes de este corte. Continúa el trabajo de P24 ya publicado en a33a5a57/a37a3dd8. P24 conserva aceptación global 0/6; P25 22/32 operaciones y 2/8 aceptaciones, P26 0/8. No se activa SIIE Producción.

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

Pendientes en este corte: commit/push a trabajo y deploy, backend saludable y recarga nativa de Inbox/CRM con filtros/páginas; documentar después el resultado observado. Main se conserva. No hay migración, índice, cambio global de PostgreSQL, modelos, precios ni permisos financieros.

Reversión: commit de revert de este lote sobre trabajo/deploy y redeploy; no reset/force-push ni cambios de datos. No reutilizar sesiones sintéticas en Producción. El contenedor desechable se retira tras las pruebas.

Siguen abiertos en P24: latencia HTTP/render en frío/caliente correlacionada por petición; carga del equipo real y ventanas prolongadas; costo de otras búsquedas/CRM por contacto; conexiones; cola IA/modelo/canal y descubrimiento de campañas de otros orígenes. La mejoría de esta firma no acredita que todos los 503 estén resueltos. Evidencia en artifacts/live/p24-counts-load-20261204.json; grafo offline de procedencia separado de memoria CRM.
