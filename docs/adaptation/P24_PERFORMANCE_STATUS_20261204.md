# P24 · Velocidad, consultas y estabilidad de RinovaPlus

Estado al 4 de diciembre de 2026: **implementación parcial; aceptación global 0/6**. La fase sigue abierta. Las reparaciones puntuales del Inbox no equivalen a una mejora general de velocidad ni a capacidad multiusuario demostrada.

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

Faltan la comparación representativa de tiempos y carga, planes SQL, agrupación completa del riesgo, revisión del contador de acceso y conexiones, carga paralela del historial y división del frontend por rutas. No se han cambiado infraestructura, índices o tamaño del servidor en el último arreglo. Cambiar de modelo de IA no acelera por sí mismo las consultas que construyen las listas del CRM.

Prioridad propuesta: medir la ruta real, corregir el mayor coste SQL, desacoplar historial de paneles accesorios y después ajustar refrescos/concurrencia. No aumentar límites ni recursos a ciegas.

## Fuentes

- [Plan original y seis aceptaciones](P24_LOAD_PERFORMANCE_ANALYSIS_20261125.md).
- [Diagnóstico detallado de listas e historial](P24_INBOX_LIST_DIAGNOSIS_20261125.md).
- [Página acotada y recuperación de errores](INBOX_PAGE_TIMEOUT_20261128.md).
- [Comprobaciones del 4 de diciembre y límites](PRICES_AGENT_ATTENTION_20261204.md).
