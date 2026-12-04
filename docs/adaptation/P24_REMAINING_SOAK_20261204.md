# P24 · Consultas restantes y carga prolongada — 4 de diciembre de 2026

Runtime f52a5a2c87286f4ccc7f94e854122d9d092b54b7 publicado en trabajo/deploy; backend saludable 2026-12-04T20:40:29Z, rollout 2026-12-04T20:40:35Z. El primer lote 2988d091 ya quedó saludable a las 19:41:38 UTC y terminó rollout a las 19:41:46 UTC. P24 sigue parcialmente implementada y con aceptación global 0/6: faltan mediciones de campo y objetivos representativos acordados con Admisiones. P25 22/32 y 2/8; P26 0/8 conservados.

## Resultado medido

| Operación | Antes | Después | Comprobación |
|---|---:|---:|---|
| Frontera de campañas con cursor | 1.978 ms | 84 ms | Tres parejas SQL nativas; mismas 23 filas y orden |
| Referencia de botón comercial | 302 ms | 32 ms | Tres parejas SQL nativas; mismo registro |
| CRM sin texto de búsqueda | 2.219 ms | 101 ms | Tres parejas SQL nativas; mismas 25 filas, campos, orden y metadatos SIIE |
| Preparación del contexto | 843 ms | 674 ms | Prototipo de lectura nativa; mismo fingerprint en tres parejas, 55→53 consultas |

Son medianas de operaciones controladas, no percentiles HTTP ni tiempos de render. Los pares y sus condiciones están en el artefacto JSON. La primera consulta con cursor se midió 1974,499→83,373;1979,375→88,789;1977,996→83,981 ms. Origen:302,374→33,518;307,815→32,160;301,122→32,459 ms. Después de instalar 2988d091 se comparó el código real: frontera 2025,987→86,349;2013,357→83,868;2012,269→83,112 ms; origen154,118→32,103;149,340→31,828;152,073→31,484 ms. Resultados y orden idénticos en cada pareja; primera página con SQL y parámetros idénticos al anterior.

El primer despliegue permitió encontrar una firma distinta del CRM:53fae63171ad. Con q vacío se recorrían contactos canónicos y sus hermanos para demostrar que existía el contacto que ya estaba unido. Omitir exclusivamente ese predicado tautológico produjo2214,096→99,615;2218,889→102,172;2222,464→100,817 ms. Con búsqueda no vacía conserva los cruces con canónico/alias/teléfono. Materializar la página del CRM antes de enriquecerla apenas reducía2286→2159 ms: se descartó esa variante. Desactivar JIT tampoco resolvía la frontera de2s; no se cambió configuración global por esas hipótesis.

Los avisos con stage=commit miden la transacción completa hasta ese punto, no sólo COMMIT. Tras el primer lote persistían transacciones de1–2s aunque su mayor sentencia fuera de140–150ms. Un perfil de preparación pura mostró55consultas y cuatro lecturas de ediciones que sumaban unos307ms. Reutilizar sólo ausencias durante esa preparación dio955,52→691,24;842,91→673,92;781,03→674,35 ms, con fingerprint igual. No se ejecutaron inferencia, reserva, envío ni trámites; se bloquearon conexiones de proveedores dentro del proceso diagnóstico, sin modificar procesos del servidor.

En el runtime f52a5a2c ya instalado se contrastó otra fuente elegible, sin proveedores ni escrituras:636,95→390,02;426,56→355,27;429,34→373,05 ms. Medianas429,34→373,05 ms;60→57 consultas y fingerprint idéntico en cada pareja. Es otro contexto: no se compara directamente su tiempo absoluto con el prototipo anterior de55consultas.

## Cambios y controles conservados

- campaign_inactivity materializa sólo el rango de candidatos de páginas con cursor en PostgreSQL. No aplica TOP antes de comprobar elegibilidad. Primera página y rama SQL Server conservadas; filtro de programa, alias canónico, institución, cuenta, consentimiento reciente, baja, Humano, cierre, entrega y campaña auténtica siguen antes del límite24. Revalidación bajo escritor intacta.
- broadcast_conversation selecciona primero el MessageId exacto y luego sus referencias. Mantiene institución, cuenta, identidad, conversación, CurrentQueueId, secuencia anterior, recibo procesado y cotejo del título. No infiere identidad académica ni precios.
- workspace elimina el EXISTS de búsqueda sólo cuando q está vacío. Etapa, etiquetas, ciudad, tipo, procedencia, SIIE, papelera, canónico, orden y paginación permanecen. No hay caché del CRM.
- channel_edits y reply_context reutilizan únicamente IDs entrantes ya comprobados sin edición, dentro de una preparación. No guardan cuerpos ni verificaciones positivas. Las ediciones encontradas o no verificables se consultan otra vez; fallos no se convierten en ausencias. Conversaciones separadas, limpieza ante excepción y ámbitos anidados probados. Cada nueva preparación y la revalidación final empiezan sin ese estado.

No se modificaron DDL, índices, recursos, límites de API, modelos, precios, permisos financieros ni datos de SIIE. Las comparaciones de Producción usaron el rol configurado y transacciones READ ONLY REPEATABLE READ por pareja; no imprimieron parámetros, datos de filas, prompts, claves o información personal.

## Pruebas focalizadas

628pruebas pasan en la corrida final:63equivalencias sobre PostgreSQL real (52fronteras y11referencias),4formas SQL,6respuestas CRM completas antiguas/nuevas por API autenticada y7casos de ámbito de ediciones, además de continuidad, voz, imágenes, Humano, bajas, campañas, permisos, concurrencia y ciclo del contacto. Las seis comparaciones CRM usan el fixture localhost y autorización real; la instrumentación que reconstruye el predicado antiguo vive sólo en el proceso de ensayo. Ruff E9/F y diff check pasan. No es la suite global ni una prueba nueva de render. No hubo cambios de frontend.

## Carga prolongada con varios usuarios

Fixture desechable PostgreSQL16:155tablas versionadas,4.500contactos/conversaciones,54.000mensajes,21sesiones,900conversaciones Humano y900sin leer. Sin copia de Producción. Herramienta p24_soak_rehearsal.py por HTTP/TCP loopback con Uvicorn y PostgreSQL real. Sólo permite127.0.0.1:55425/rinovaplus_rehearsal. Puerto HTTP efímero; el servicio local existente en4178 quedó intacto. lifespan desactivado y OutboundEnabled=0: no workers de canales, IA o finanzas.

Cada sesión hace hasta30GET/minuto, sin alterar los límites reales. Alterna Inbox, búsqueda, filtro Instagram/Humano, búsqueda CRM e historial; la corrida final agrega CRM sin filtros. Un escritor sintético modifica una nota del fixture bajo bloqueo institucional. Se comprueban permisos, CSRF y origen antes y después; cada Inbox conserva900sinleer. No se crean mensajes ni SendJob, y900Humanos permanecen iguales.

Línea base:20usuarios/300,15s/3.000GET/ceroerrores. Primera corrida posterior:20usuarios/600,24s/6.000GET/ceroerrores. Corrida final con seis rutas:20usuarios/600,17s/6000GET/ceroerrores. Las tres ventanas suman25minutos y15000GET. No son25minutos continuos; son una ventana de5y dos de10minutos.

p95final por ruta: Inbox386,88ms; búsqueda396,24; filtroHumano384,71; búsquedaCRM600,36; historial440,71; CRMsin filtros556,54. Conexiones runtime0 al finalizar y rechazos esperados conservados. El JSON incluye cada minuto y muestreos de conexiones. Hubo regresiones en paralelo durante las ventanas: no es benchmark con CPU exclusiva. No se infieren ausencia de fugas de memoria ni estabilidad a largo plazo sólo de estas muestras.

Para reproducir con el contenedor desechable exacto y dependencias fijadas del proyecto:

```powershell
$env:PYTHONPATH = "backend"
python backend/tools/p24_load_rehearsal.py prepare
python backend/tools/p24_load_rehearsal.py seed
python backend/tools/p24_soak_rehearsal.py --seconds 300 --users 20 --label before
python backend/tools/p24_soak_rehearsal.py --seconds 600 --users 20 --label after
python backend/tools/p24_soak_rehearsal.py --seconds 600 --users 20 --label final
```

Sesiones y claves sintéticas quedan ignoradas en .local, no en Git. La herramienta usa httpx2 de las dependencias fijadas. La carga incluye TCP/API/autorización/SQL; excluye TLS, proxy público, navegador, render y modelos. No es SLA ni capacidad máxima de Producción; el p95 de API no acredita la mejora SQL de los workers.

## Publicación, recorrido nativo y pendientes

Runtime f52a5a2c87286f4ccc7f94e854122d9d092b54b7 publicado en trabajo/deploy; backend saludable 2026-12-04T20:40:29Z, rollout 2026-12-04T20:40:35Z. En el primer lote se verificaron Inbox1259conversaciones/941sinleer (WhatsApp910/Messenger14/Instagram17), segunda página25filas y regreso; búsquedaSoporte8; PRE-ICFES+Humano1 y+IA0, manteniendo contador global941. CRM4557, búsquedaPatry1. Filtros restaurados; sin abrir, editar ni enviar chats; consola sin errores. Los recuentos son de ese momento, no constantes institucionales.

Después del segundo rollout se observaron Inbox1272conversaciones/951sinleer (920WhatsApp,14Messenger,17Instagram), CRM4565 y búsquedaPatry1. Paginación a2y regreso a1con25filas, búsqueda vaciada y selección de hilo vacía; consola sin errores. No se abrió, editó ni envió ningún chat para esta aceptación.

En los registros del contenedor nuevo, durante su arranque y antes de healthy, siguen visibles:20:36:56UTC frontera primera página f10df6e528d0/758ms dentro de1260ms totales;20:39:13UTC una transacción escritora de1618ms cuya mayor sentencia de origen fue152ms. No son percentiles de operación estable después del rollout. Esa composición y las primeras páginas quedan para medición posterior; no se presenta el CTE del cursor como solución de toda transacción.

También apareció un único aviso nginx de conexión al upstream rechazada a20:36:31UTC, un segundo antes de startup complete, para una petición de webhook. No se transcriben ruta sensible ni payload. La muestra no acredita pérdida de mensajes: falta correlacionar recibo/reintento y arranque/proxy, sin reenviar escrituras inciertas. El build conserva una advertencia histórica por ARG SIIE_CATALOG_API_TOKEN; no se cambiaron variables, claves o configuración de build en P24.

Reversión: revert del commit de runtime en trabajo/deploy y redeploy, sin reset/force-push ni cambios de datos. No hay migración o índice que revertir. Main permanece intacta. Grafos offline de procedencia separados de memoria CRM.

P24 sigue abierta por línea base de campo fría/caliente y correlación por petición, composición y refrescos restantes, espera de conexión/bloqueo y métricas de cola/modelo/canal. La carga aislada prolongada y estas consultas concretas ya tienen evidencia. No se afirma que desaparezcan todos los avisos ni que toda transacción quede bajo1s. Producción SIIE/P26, Moodle y pagos no se activaron.
