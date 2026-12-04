# P24 · Transacciones y carga en frío y caliente — 4 de diciembre de 2026

La corrección está publicada y el backend quedó saludable a las **2026-12-04T22:25:01Z**, con rollout terminado a las **2026-12-04T22:25:07Z**. Runtime `3f09717a1ab008001d584e3d261469ecca411677`. Se midieron las mismas vistas antes y después; el lote pedido queda comprobado. **P24 global sigue abierta (0/6)**: esto no acredita todos los recorridos, refrescos ni los tiempos de modelo/canal. P25 conserva 22/32 operaciones y 2/8 aceptaciones; P26 conserva 0/8, sin activar SIIE Producción.

## Comparación del navegador

Cada serie contiene seis documentos nuevos autenticados y seis navegaciones SPA: tres muestras por vista y modalidad. Chromium 158, ventana visible de 1280 × 720 y la misma compilación del cliente 1796419655779. Se usó el dominio público con su autenticación y proxy normales. La medición opcional no aplicó throttling ni vació la caché HTTP. «Frío» significa inicio de documento/aplicación autenticada; «caliente», navegación SPA. No se midió la introducción de contraseña.

Medianas hasta commit del DOM de la lista:

| Vista | Inicio autenticado antes → después | SPA antes → después |
|---|---:|---:|
| Inbox | 1.649,9 → 1.709,7 ms | 864,0 → 924,1 ms |
| CRM | 1.357,4 → 1.356,5 ms | 573,5 → 530,1 ms |

Las dos siguientes oportunidades de frame, TTFB, transferencias de assets y tiempos HTTP/SQL están en el [artefacto numérico](../../artifacts/live/p24-transaction-cold-warm-20261204.json). Commit y frame no equivalen a pintura física ni Core Web Vitals. Con tres muestras por condición se informa mediana y valores individuales, sin extrapolar un p95 de campo. No se abrió ningún chat ni se enviaron mensajes para medir la página. La consola final no registró errores.

La navegación final se continuó al observar commit: algunos callbacks de frame quedaron supersedidos (`null`) y otros se retrasaron bajo automatización. **No se compara el rendimiento de frames entre series.** El Inbox no mejora frente a la línea base inicial estable: su mediana sube unos60ms en frío y caliente; CRM en frío queda prácticamente igual y en SPA mejora unos43ms. El valor comprobado de este lote es reducir consultas y corregir el plan intermedio de seis segundos, sin presentar una mejora universal de carga. HTTP final: Inbox697–735ms/24consultas, CRM319–387ms/42consultas.

## Qué explicaba las transacciones de 1,6 segundos

Tres escritores naturales duraban 1.375 / 1.549 / 2.027 ms, con 236 / 230 / 249 consultas. SQL acumulaba 1.226 / 1.397 / 1.857 ms; el bloqueo sólo 0,5 ms y el cierre 1,6–2,1 ms. El mayor statement aislado y la etiqueta final `commit` no explicaban el total. No se ejecutó un worker diagnóstico en Producción.

Se redujeron tres lecturas repetidas:

- **Selección del agente:** se reutiliza sólo dentro del mismo cursor y ámbito explícito de preparación, con copias defensivas y máximo ocho entradas. Cualquier intento de escritura, savepoint o rollback cambia la generación y obliga a resolver de nuevo. No se comparte selección entre transacciones, contactos o canales. Fuente, Humano, baja, lease, huella y autorización de despacho se siguen comprobando.
- **Ediciones entrantes:** PostgreSQL selecciona mensajes/rutas y eventos por conjuntos antes del cotejo final. Se conservan institución, cuenta, conversación, identidad, referencia binaria y recibo autenticado. Dieciséis casos positivos/negativos comparan la proyección anterior y nueva. SQLServer mantiene su consulta anterior.
- **Riesgo del CRM:** se agrupan las lecturas de la página conservando todos los alias y conversaciones, evidencia, orden de desempate y estados. La respuesta API completa es idéntica en los casos comparados: **188 → 42 consultas**. No hay caché entre peticiones ni se limita el historial de cada grupo para acelerar el cálculo.

Con el código instalado, tres pares de sólo lectura dieron igual riesgo de 25 grupos: mediana 86,76 → 27,40 ms y 175 → 29 consultas para esa función. Otro contexto mantuvo huella y configuración del agente iguales: mediana 220,02 → 156,56 ms y 80 → 61 consultas. Son costes de esas funciones, no de una transacción escritora completa. Una consulta de frontera de primera página seguía cerca de un segundo; su resolución no se acredita con estos ensayos. Tampoco se infiere que todos los escritores naturales queden bajo un segundo por la ausencia de un aviso.

Los logs posteriores sí registraron otro escritor de **1.814ms/210consultas**, SQL1.604ms, bloqueo0,5ms, cierre2,1ms y mayor statement166ms en `origin:92`; queda expresamente pendiente. También se observaron lecturas de frontera1.239ms/13consultas y origen1.123ms/97consultas. Son otros contextos naturales y no permiten comparar directamente230con210consultas ni declarar solucionadas todas las transacciones de1,6s.

## Regresión encontrada durante la comparación, conservada y corregida

El runtime intermedio `5407bc81` pasó salud, pero la comparación nativa detectó Inbox de 5.659–6.247 ms. Esas muestras permanecen en el artefacto: no se sustituyeron por recargas favorables. El SQL del listado no había cambiado y JIT estaba desactivado; no se pudo atribuir exclusivamente a ese commit el nuevo plan. El plan real repetía la lectura de mensajes externos 1.318 veces y la búsqueda de trabajos salientes 4.157 veces.

La corrección calcula pertenencia a comentarios y campañas una vez por el mismo snapshot autorizado y la reutiliza en conteo y página. Mantiene las condiciones anteriores de origen, cuenta/canal y respuesta entrante; no abre conversaciones, no reactiva campañas y no mueve contactos. SQLServer y las vistas de remarketing conservan sus rutas anteriores. Tres pares nativos devolvieron exactamente las mismas 1.282 conversaciones y el mismo orden: **2.839,67 → 151,46; 2.699,22 → 161,22; 2.579,96 → 135,86 ms**, incluidas las dos consultas de pertenencia.

Se comprobaron 51 casos de equivalencia PostgreSQL, incluidos orígenes válidos e inválidos, duplicados, cuenta/canal, transición tras una entrada y respuestas API completas. Un paréntesis extra en la variante local produjo fallo rojo, se corrigió antes de publicar y la carga fallida se detuvo; no fue un error nuevo en el servidor de Producción. La instrumentación permitió descubrir el otro plan durante la aceptación nativa y repetir la comparación después de corregirlo.

## Validación y carga

- 669 pruebas focalizadas del primer lote y 218 comprobaciones de SIIE simulado/continuidad/riesgo (tres solapadas) aprobadas.
- 292 pruebas del filtro final y regresión de listas aprobadas, incluidas las 51 nuevas; 203 comprobaciones finales de selección, instrumentación y SIIE simulado aprobadas. Estas corridas se solapan: no se suman como pruebas únicas ni se presentan como suite global verde.
- Módulo del observador: cuatro pruebas; primera corrida de UI 62 casos, tipos, ESLint y build Workspace aprobados. Node 22 local frente a 24 declarado/Coolify; advertencia histórica de chunks grandes conservada. El punto de entrada publicado se corrigió a `workspace-main.tsx`, y la sonda se comprobó realmente en la página.
- Ruff E9/F, diffcheck y grafos offline comprobados. Las pruebas financieras usaron dobles, sin llamadas a SIIE.
- Carga final: **20 sesiones distintas, 600.22 segundos, 6000 GET, 0 errores**, sobre HTTP/TCP loopback, Uvicorn y PostgreSQL real desechable. Seis rutas, mil consultas por ruta. Se conservaron 900 conversaciones en Humano, 900 sin leer, cero SendJobs y cero conexiones runtime al terminar. Permisos, CSRF y origen rechazados antes y después. La primera carga aprobada de diez minutos del lote anterior se conserva aparte.

El servidor local no inició workers de canal, IA o finanzas. Parte de la regresión compartió CPU con el comienzo de la carga: no es un benchmark de CPU exclusiva. La prueba concurrente no atraviesa TLS/proxy ni dibuja el navegador; la comparación nativa sí usa el dominio público, pero desde una sola pestaña. Ninguna de las dos demuestra capacidad máxima de Producción.

## Instrumentación y privacidad

La sonda se activa sólo con `?p24=1` antes del fragmento de ruta y se retira con «Terminar medición» o al cerrar la pestaña. Guarda en memoria local un máximo de 80 solicitudes y 12 vistas. Usa familias fijas de recursos y números, sin IDs, parámetros, payloads, mensajes ni almacenamiento local o transmisión de muestras. Fallar al medir no puede bloquear la petición.

`Server-Timing` se añade únicamente a GET exitosos del Workspace que piden `X-CRM-Performance: 1`, tras las mismas guardas. El ámbito por petición está acotado a ocho transacciones. Se separan conexión, preparación, bloqueo, autorización, cuerpo, salida (commit/rollback/cierre), SQL, compilación y número de consultas. El conteo no se publica como duración. No se registran SQL ni parámetros.

## Publicación, reversión y pendientes

Código y evidencia están en las ramas de trabajo y deploy; main conserva `7aca30e1`. El frontend se publicó por webhook y el backend por redeploy revisado. No hubo DDL, índices, cambios de infraestructura/timeouts/límites, precios, modelos, SIIE writes, Moodle, pagos o envíos de diagnóstico. Los contenedores locales de prueba se retiran al finalizar; la sonda de la pestaña se detiene.

La reversión consiste en revertir los commits de optimización en la rama de despliegue y volver a publicar, sin migraciones ni restauración de datos. Se conservarían los recibos y operaciones existentes. Un estado saludable no sustituye las comprobaciones nativas.

Siguen pendientes de P24: frío/caliente de búsqueda, apertura/regreso de chat y login interactivo; percentiles de campo representativos; composición/refrescos bajo actividad real; correlación de otras transacciones y frontera de primera página; y separación de espera, modelo y canal de la cola. Roadmap y grafos distinguen esta evidencia de las aceptaciones globales y de la memoria operativa del CRM.
