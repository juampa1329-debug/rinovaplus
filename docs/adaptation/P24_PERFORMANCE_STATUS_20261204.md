# P24 · Velocidad, consultas y estabilidad de RinovaPlus

Estado al 4 de diciembre de 2026: **implementación parcial; aceptación global 0/6**. La fase sigue abierta. Lotes P24 a33a5a57/a37a3dd8 publicados y desplegados saludables; segunda salud16:43:33UTC/rollout16:43:39. Listas, búsqueda, filtros, páginas, historial Humano y Dashboard comprobados. Riesgo por lote, contador API atómico, adjuntos por página, historial/detalle en paralelo y carga diferida de 13 módulos. Detalle, evidencia y límites en [informe P24](P24_INBOX_PERFORMANCE_20261204.md). No equivale a capacidad multiusuario general demostrada. Continuación 2f9e4bde publicada: conteo global por lotes, recibos de campañas preagrupados y carga aislada con 21 sesiones/hasta 20 usuarios; backend Finished/healthy17:56:41UTC/rollout17:57:00UTC; Inbox/búsqueda/filtros/paginación/CRM verificados. [Informe de esta continuación](P24_COUNTS_LOAD_20261204.md).

## Objetivo y criterios de cierre

| Criterio | Trabajo que falta acreditar |
|---|---|
| P24.1 · Línea base | Medir inicio de sesión, lista, búsqueda, apertura del chat y regreso, en frío y caliente. Separar HTTP, espera de conexión/bloqueo, SQL y render; registrar errores y p50/p95 con condiciones comparables. |
| P24.2 · Consultas y base de datos | Obtener planes de las consultas lentas reales; reducir lecturas repetidas, recuentos y cálculo de riesgo por fila. Revisar la reconciliación y descubrimiento de trabajo. Proponer índices sólo con evidencia. |
| P24.3 · Carga inicial | Diferir módulos y paneles secundarios; mostrar historial sin esperar todos los datos laterales, conservando autorización, borradores y control Humano. |
| P24.4 · Refrescos | Evitar reconstrucciones completas innecesarias; coordinar revisiones y solicitudes por recurso, sesión y filtro. Conservar recuperación limitada de GET y evitar respuestas obsoletas o reintentos de escrituras. |
| P24.5 · Cola de atención | Medir por separado espera configurada, elegibilidad, modelo y canal; evaluar concurrencia acotada conservando orden por conversación, idempotencia y comprobaciones antes de enviar. |
| P24.6 · Carga y despliegue | Ensayar concurrencia representativa de Admisiones, comparar antes/después, verificar errores y documentar reversión antes de cerrar la fase. |

## Mejoras puntuales ya publicadas

- Selección de los 25 IDs de la página antes de enriquecer la vista del Inbox, con filtros antes de paginar.
- Recuperación limitada de lecturas 502/503/504 y espera creciente entre reintentos; no se repiten POST para ocultar fallos.
- Lecturas de agentes por lote. El 4 de diciembre el filtro dejó de analizar repetidamente metadatos de todo el historial para cada candidato: se selecciona la última generación aceptada antes de extraer su agente. Se comprobaron 66 conversaciones PRE-ICFES, dos páginas y combinación con IA/Humano.

## Qué sigue abierto y por qué puede aparecer el aviso

Se han observado consultas de varios segundos, cancelación por tiempo de consulta (`57014`) y espera por el bloqueo de escritor (`55P03`). Esas señales no permiten atribuir todos los 503 a la misma causa: cada incidente necesita correlación entre petición, backend y proxy. El último despliegue saludable tampoco prueba estabilidad bajo la carga de todo el equipo.

Riesgo del Inbox por lote, contador API independiente del escritor CRM, carga paralela de historial/detalle y módulos diferidos ya están implementados y probados localmente. Se obtuvo el plan SQL real: JIT6.189,535ms de6.463,873ms totales. Tres comparaciones de la misma página READ ONLY devolvieron filas/orden idénticos y medianas5.399,184→278,680ms con JIT local desactivado. Faltan tiempos HTTP/render y carga representativa, conexiones, riesgo por contacto del CRM y mostrar historial sin esperar la ficha. No se han cambiado infraestructura, índices o tamaño del servidor en el último arreglo. Cambiar de modelo de IA no acelera por sí mismo las consultas que construyen las listas del CRM.

La prueba PostgreSQL sintética compara 213 consultas con 4, devuelve los mismos riesgos y pasa 20 lecturas con 10 conexiones. El contador acepta exactamente 7/40 solicitudes para límite 7 incluso con escritor CRM ocupado. El plan de Producción permitió corregir JIT por transacción. La continuación mide y optimiza el conteo global sin caché: tres pares SQL consistentes, mediana422,004→7,474ms e igualdad exacta. La elegibilidad de campañas conserva el mismo resultado y pasa de11.412,346ms a mediana178,709ms en lectura controlada. Carga ASGI con PostgreSQL real:360GET/hasta20usuarios y20GET con escritor ocupado, sin errores; permisos/CSRF/origen/revocación/Humano comprobados. Falta aún aceptación HTTP/render de campo; los tiempos SQL y la carga en proceso no son un SLA de Producción. No aumentar límites ni recursos a ciegas.

## Fuentes

- [Plan original y seis aceptaciones](P24_LOAD_PERFORMANCE_ANALYSIS_20261125.md).
- [Diagnóstico detallado de listas e historial](P24_INBOX_LIST_DIAGNOSIS_20261125.md).
- [Página acotada y recuperación de errores](INBOX_PAGE_TIMEOUT_20261128.md).
- [Comprobaciones del 4 de diciembre y límites](PRICES_AGENT_ATTENTION_20261204.md).

## Continuación: consultas restantes y carga HTTP prolongada

Segundo lote aprobado localmente; publicación y aceptación nativa pendientes. 2988d091 saludable19:41:38UTC/rollout19:41:46; Inbox, filtros, páginas yCRM nativos comprobados. Frontera1978→84ms, origen302→32ms, CRMsin búsqueda2219→101ms en parejas SQL nativas iguales. Preparación pura843→674ms/fingerprintigual; no es tiempo HTTP ni envío.

628pruebas focalizadas pasan; no suiteglobal.20sesiones durante5+10+10minutos, 15000GET porHTTP/TCP local/Uvicorn/PGreal, ceroerrores,900Humanos/900sinleer/0SendJob yconexionesruntime0 conservados. La última ventana incluye CRMsin filtros. Sin cambios de límites, autenticación o idempotencia. [Informe y condiciones](P24_REMAINING_SOAK_20261204.md).

P24 global0/6 sigue abierta por mediciones frías/calientes de campo y correlación por petición, composición/refrescos y métricas de cola/modelo/canal. Estas consultas y carga aislada prolongada ya tienen evidencia; no se extrapola a TLS/proxy/render o capacidad máxima de Producción. Main/P25/P26 conservados.
## Continuación: consultas restantes y carga HTTP prolongada

Runtime f52a5a2c87286f4ccc7f94e854122d9d092b54b7 publicado en trabajo/deploy; backend saludable 2026-12-04T20:40:29Z, rollout 2026-12-04T20:40:35Z. 2988d091 saludable19:41:38UTC/rollout19:41:46; Inbox, filtros, páginas yCRM nativos comprobados. Frontera1978→84ms, origen302→32ms, CRMsin búsqueda2219→101ms en parejas SQL nativas iguales. Preparación pura843→674ms/fingerprintigual; no es tiempo HTTP ni envío.

628pruebas focalizadas pasan; no suiteglobal.20sesiones durante5+10+10minutos, 15000GET porHTTP/TCP local/Uvicorn/PGreal, ceroerrores,900Humanos/900sinleer/0SendJob yconexionesruntime0 conservados. La última ventana incluye CRMsin filtros. Sin cambios de límites, autenticación o idempotencia. [Informe y condiciones](P24_REMAINING_SOAK_20261204.md).

P24 global0/6 sigue abierta por mediciones frías/calientes de campo y correlación por petición, composición/refrescos y métricas de cola/modelo/canal. Estas consultas y carga aislada prolongada ya tienen evidencia; no se extrapola a TLS/proxy/render o capacidad máxima de Producción. Main/P25/P26 conservados.

Segundo runtime verificado: Inbox1272/951sinleer, CRM4565/búsqueda1/página2yregreso1/25filas/consola sin errores. Preparación instalada60→57consultas/fingerprintigual/mediana429→373ms en otro contexto. La ventana de arranque aún registra frontera758ms y transacción1618ms, además de un aviso upstream antes de startup complete: requiere correlación posterior, no prueba pérdida ni percentiles estables.
