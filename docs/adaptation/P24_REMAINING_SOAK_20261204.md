# P24 · Frontera, origen de campaña y prueba prolongada — 4 de diciembre de 2026

Estado de este corte: pruebas terminadas y aprobadas;15minutos/9.000GET con20usuarios y cero errores entre ambas corridas. Publicación, backend saludable y aceptación nativa aún pendientes. Continúa el lote 2f9e4bde/97b06e03. P24 global0/6, P25 22/32 y2/8, P26 0/8 conservados.

## Evidencia y decisión

| Señal | Condiciones | Antes | Variante final | Igualdad |
|---|---|---:|---:|---|
| Frontera de campañas con cursor, firma60f31046efe7 | Tres parejas SQL nativas, rol configurado, READ ONLY REPEATABLE READ por pareja | Mediana1.977,996ms | Mediana83,981ms | Las mismas23filas, mismo orden en las tres parejas |
| Origen de botón comercial, firma5e53788acd1f | Tres parejas SQL nativas con el mismo mensaje y referencias | Mediana302,374ms | Mediana32,459ms | Mismo registro en las tres parejas |
| Desactivar JIT en frontera antigua | Tres parejas nativas, sin compilación JIT efectiva | 2.027,871–2.111,242ms | 2.018,440–2.092,201ms | Mismas23filas; no resuelve el coste |

Frontera, pares finales1974,499→83,373;1979,375→88,789;1977,996→83,981ms. Origen302,374→33,518;307,815→32,160;301,122→32,459ms. Son SQL controlados y no percentiles HTTP/render. La consulta de origen había aparecido como la más costosa de transacciones completas de1094–1230ms; ese dato no significa que la consulta o COMMIT consumieran toda esa duración. No se promete que la transacción completa baje exactamente en la misma proporción.

Los diagnósticos usan conexiones explícitamente de lectura, timeout8s intacto y consultas construidas fuera del servidor API; sólo se imprimieron tiempos, cantidades y planes sin parámetros ni valores de filas. No se invocó un worker real para generar señales, campañas, mensajes o trámites. Tampoco se cambiaron configuración global, índices o tamaño del servidor.

## Cambio acotado y controles conservados

backend/app/institutional/campaign_inactivity.py materializa únicamente el rango de trabajos de las páginas con cursor de PostgreSQL antes de cruzarlo con identidades, programas y consentimiento. El plan anterior repetía esa búsqueda por miles de identidades. La primera página conserva exactamente su consulta anterior. La selección previa no lleva TOP: siguen siendo candidatos todos los que corresponden al rango; el límite24 se aplica después de todas las condiciones. Mantiene fechas empatadas, UUID de desempate, orden, reinicio del cursor, programa canónico y alias declarados, exclusiones, cuenta/institución, estado de entrega, conversación IA/abierta, consentimiento vigente más reciente y origen de campaña real. La revalidación bajo el escritor continúa sin cambios antes de crear cualquier señal.

backend/app/institutional/broadcast_conversation.py selecciona primero el mensaje entrante exacto y luego cruza sus referencias. Se conservan la institución, cuenta, conversación, identidad del destinatario, CurrentQueueId, mensaje de origen anterior, recibo procesado, externalId/context.id, estado aceptado y orden del original. El título nativo sigue cotejándose con el texto de entrada. Esa procedencia aporta contexto comercial; no confirma identidad académica ni precios. Las selecciones previas sólo transportan columnas necesarias, sin copiar cargas grandes. La rama SQL Server mantiene su forma anterior.

## Regresión y prueba prolongada reproducible

63 casos de equivalencia sobre PostgreSQL aislado:52 variantes de frontera con/sin cursor y distinto origen (consentimiento vencido, baja más reciente, Humano, cierre, campaña sintética, destinatario/cuenta diferentes, fusión canónica, programa y alias, estados y exclusiones);11 variantes de origen, incluidas referencia a un mensaje anterior y referencias inválidas. Comparan las consultas anteriores y nuevas ejecutadas por PostgreSQL, no sólo cadenas SQL. Otras4 pruebas verifican que la primera página no materialice, que la selección previa no limite filas y que se mantengan condiciones y parámetros. Regresión final:463pruebas focalizadas pasan en una corrida; Ruff E9/F y diff check pasan. No se afirma suite global verde. No hay cambios de frontend; se comprobará la interfaz nativa tras el despliegue.

Herramienta backend/tools/p24_soak_rehearsal.py, usando el fixture de backend/tools/p24_load_rehearsal.py:155tablas versionadas,4.500contactos/conversaciones,54.000mensajes,21sesiones distintas y900conversaciones en Humano/sinleer. Sólo acepta la base desechable127.0.0.1:55425/rinovaplus_rehearsal y su rol runtime restringido. No copia datos de Producción. Cada sesión ejecuta hasta30GET por minuto, conservando los límites reales de API; alterna Inbox, búsqueda, Instagram/Humano, CRM y mensajes. Un escritor sintético actualiza una nota del fixture bajo el bloqueo institucional durante la carga.

Esta vez se usa HTTP/TCP local contra Uvicorn, con puerto efímero para dejar intacto un servicio local que ya ocupa4178. Host de ensayo conservado como en un proxy local; no se relajan sus controles. lifespan apagado y OutboundEnabled=0: no se inician workers de canales, IA o finanzas. Permisos, CSRF, origen y sesión se validan normalmente. La herramienta comprueba rechazos antes y después, contador900 en cada lectura Inbox,900Humanos conservados, cero trabajos de salida y ninguna conexión runtime abierta al finalizar. Credenciales/sesiones sintéticas permanecen en .local fuera de Git.

Línea base:20usuarios durante300,15s,3.000GET, cero errores; se verificaron nuevamente los rechazos esperados y las invariantes. Corrida posterior:20usuarios durante600,24s y6.000GET, cero errores. En cada uno de los diez minutos completó600GET sin errores; p95global por minuto500,78–539,72ms. p95por ruta:Inbox396,07ms, búsqueda403,79ms, filtroHumano393,44ms, CRM558,96ms y mensajes442,17ms. La base de cinco minutos registró, respectivamente,403,23/414,28/400,06/563,40/451,03ms. Se conservaron900Humanos/900sinleer/ceroSendJob; el muestreo de conexiones runtime osciló0–20 y terminó en0 en ambas corridas. No se observa degradación sostenida en esta ventana; no prueba ausencia de fugas de memoria o estabilidad a largo plazo. Hubo ejecución de regresiones durante ambas ventanas locales; no es una comparación de rendimiento bajo recursos de servidor exclusivos. No se comparan tiempos absolutos con el ensayo ASGI en proceso del lote anterior. La carga HTTP verifica estabilidad de lecturas y concurrencia; no ejecuta modelos ni campañas. Las mejoras de las dos consultas de worker se acreditan por las parejas SQL y las pruebas de equivalencia, no se atribuyen al p95 de estos endpoints.

Para reproducir, preparar un contenedor desechable PostgreSQL16-alpine en el puerto exacto del fixture y usar las dependencias fijadas del backend:

```powershell
$env:PYTHONPATH = "backend"
python backend/tools/p24_load_rehearsal.py prepare
python backend/tools/p24_load_rehearsal.py seed
python backend/tools/p24_soak_rehearsal.py --seconds 300 --users 20 --label before
python backend/tools/p24_soak_rehearsal.py --seconds 600 --users 20 --label after
```

No reutilizar claves, sesiones ni datos de prueba fuera de ese entorno. El arranque inicial detectó4178ocupado; se cambió el ensayo a puerto efímero sin detener aquel servicio. Se reutilizó httpx2 de las dependencias fijadas del proyecto.

## Publicación y límites

Pendientes en este corte: commit/push y redeploy, salud y recorrido nativo posterior. Reversión: revert del commit de runtime en las ramas de trabajo/deploy y redeploy, sin reset/force-push ni cambios de datos. No hay migración o índice que revertir. Producción SIIE, Moodle, pagos, modelos y fichas comerciales quedan fuera de este lote.

La prueba local incluye TCP, API, autorización y PostgreSQL real; excluye TLS, proxy público, navegador, render y modelos externos. No es un SLA ni demuestra capacidad máxima de Producción. Siguen abiertos P24.1 de frío/caliente y correlación por petición, el resto de composición del CRM, refrescos y métricas de cola/modelo/canal. La aceptación general no se infiere de un único despliegue. Evidencia agregada en artifacts/live/p24-remaining-soak-20261204.json; grafo offline de procedencia separado de memoria CRM.
