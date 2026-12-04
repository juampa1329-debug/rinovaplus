# P24 · Velocidad, consultas y estabilidad de RinovaPlus

Estado al 4 de diciembre de 2026: **implementación parcial; aceptación global 0/6**. El lote de transacciones y mediciones en frío/caliente está publicado y comprobado; P24 no se cierra por este lote. Runtime `3f09717a1ab008001d584e3d261469ecca411677`, salud `2026-12-04T22:25:01Z` y rollout `2026-12-04T22:25:07Z`. Main intacta. P25 conserva22/32 operaciones y2/8 aceptaciones; P26 conserva0/8, sin activar SIIE Producción.

## Resultado del lote actual

| Vista | Inicio autenticado antes → después | SPA antes → después |
|---|---:|---:|
| Inbox | 1.649,9 → 1.709,7 ms | 864,0 → 924,1 ms |
| CRM | 1.357,4 → 1.356,5 ms | 573,5 → 530,1 ms |

Medianas de tres muestras por vista/modalidad, hasta commit del DOM. Frío es documento nuevo autenticado; caliente es SPA. No se vació caché HTTP. El [informe detallado](P24_TRANSACTION_COLD_WARM_20261204.md) conserva muestras, condiciones, regresión intermedia, corrección, carga y límites. No son SLA ni Core Web Vitals de campo.

El CRM pasa de188a42consultas sin cambiar la respuesta completa. Riesgo por grupos175→29consultas y mediana86,76→27,40ms en lectura nativa; selección de agente80→61y220,02→156,56ms con igual contexto/configuración. Las ediciones se proyectan por conjuntos. La selección sólo se reutiliza dentro del mismo cursor/ámbito y se invalida ante cualquier escritura/savepoint/rollback; no hay caché entre peticiones.

La comparación encontró Inbox de5,7–6,2s pese al healthcheck aprobado. El plan repetía orígenes de comentarios y campañas miles de veces. Calcular pertenencia una vez por snapshot devolvió exactamente1282IDs/orden y redujo la mediana2699,22→151,46ms. No se movieron chats ni se reactivaron campañas. La comparación nativa final se repitió después de corregirlo.

Carga final:20sesiones/600.22s/6000GET/0errores por HTTP/TCP/Uvicorn/PostgreSQL local real.900Humanos/900sinleer/0SendJob y conexiones runtime finales0conservados; permisos/CSRF/origen rechazados. Las corridas anteriores de5+10+10minutos y la primera de10minutos de este lote se conservan por separado. No demuestran capacidad máxima ni sustituyen tráfico de campo.

## Criterios de cierre y trabajo restante

| Criterio | Acreditado | Pendiente |
|---|---|---|
| P24.1 · Línea base | Listas Inbox/CRM antes/después:6documentos+6SPA por serie; HTTP y Server-Timing por petición; navegador/ventana/transferencias anotados. | Búsqueda, chat/regreso y login interactivo en frío/caliente; p50/p95 representativos de campo. |
| P24.2 · Consultas | Planes reales y equivalencia de riesgo, no leídos, campañas, frontera con cursor, búsqueda CRM, ediciones y pertenencia Inbox; desglose de transacciones. | Otras transacciones naturales lentas y frontera de primera página cercana a1s; medir distribución real del escritor. |
| P24.3 · Carga inicial | Trece módulos diferidos, historial/detalle en paralelo, adjuntos por página y cliente medido en publicación real. | Completar recorridos y composición bajo tráfico representativo. |
| P24.4 · Refrescos | Recuperación acotada de GET, revisión/anchor y contexto/idempotencia preservados. | Evitar reconstrucciones y coordinar refrescos sin respuestas obsoletas bajo actividad real. |
| P24.5 · Cola | Guarda por conversación y despacho vigente; lecturas repetidas reducidas sin ejecutar workers de diagnóstico. | Medir espera configurada, elegibilidad, modelo y canal por separado; evaluar concurrencia acotada. |
| P24.6 · Carga/despliegue | Carga aislada hasta20sesiones prolongada, invariantes y despliegues saludables/navegador verificados. | Aceptación de equipo/campo y capacidad representativa; no inferir máximo del ensayo local. |

## Mejoras anteriores que se conservan

- Página de25IDs seleccionada antes de preview, cuenta, SLA y adjuntos, con filtros antes de paginar.
- JIT desactivado sólo en la transacción de listado tras medir6.189ms de compilación de un plan de6.464ms; sin cambiar valores globales de PostgreSQL.
- Riesgo del Inbox y agentes por lote; contador API atómico separado del escritor CRM y conteo no leído por conjuntos sin caché.
- Recibos de campañas preagrupados, frontera con cursor materializada y búsqueda vacía del CRM sin escanear grupos innecesarios.
- Reintentos acotados sólo de lecturas fallidas502/503/504; ninguna repetición de escrituras para ocultar fallos.

Se han observado57014y55P03en incidentes anteriores, pero un503necesita correlación de petición/backend/proxy; no todos comparten causa. No se aumentan recursos, timeouts o límites a ciegas. Cambiar de modelo no acelera las consultas de listado.

## Evidencia

- [Lote actual, condiciones y reversión](P24_TRANSACTION_COLD_WARM_20261204.md).
- [Consultas restantes y carga anterior](P24_REMAINING_SOAK_20261204.md).
- [No leídos y carga concurrente inicial](P24_COUNTS_LOAD_20261204.md).
- [JIT, listas y módulos diferidos](P24_INBOX_PERFORMANCE_20261204.md).
- [Plan y seis aceptaciones](P24_LOAD_PERFORMANCE_ANALYSIS_20261125.md).

Sin DDL/índices/infraestructura, precios, modelos, escriturasSIIE, pagos, Moodle, correos ni apagados históricos. Los grafos actualizados son de procedencia offline y no sustituyen la memoria operativa del CRM o una aceptación nativa.
