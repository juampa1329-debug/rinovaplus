# Bloqueos del servidor y prioridad de seguimientos

El titular pidió corregir los bloqueos para que no frenen los seguimientos, preservando exclusiones y evitando duplicados, y autorizó commit, push y redespliegue. Fecha:28 de noviembre de2026, America/Bogota. El resultado nativo posterior está en `artifacts/live/followup-lock-contention-20261128.json`; sus cortes posteriores complementan este informe. No hay datos nominales ni mensajes privados.

## Causa y evidencia previa

El escritor PostgreSQL usa un bloqueo asesor por institución, con timeout3s y hasta tres esperas antes de entrar en el trabajo. Los55P03 registrados en `institution_lock` son competencia por ese recurso. El bloqueo, su autorización y la frontera de idempotencia no se retiran ni se amplían sus tiempos.

Se identificó en código la consulta de `channel_edits.project`: su hash para dos mensajes entrantes es a3693428fec1, coincidente con los registros nativos; para seis es2c4edd9e0806, también observado anteriormente. La consulta cruzaba ExternalMessage/rutas/mensajes con WebhookEvent y recibos antes de que el plan acotara eficazmente los identificadores del historial. Las muestras previas incluyen escrituras de~2–3s y sentencias de~0,9–1s durante episodios de55P03; otras muestras ya calientes son menores. No es una comparación pareada ni una causa única universal demostrada.

La revisión periódica de futuros seguimientos adquiría el escritor por cada una de hasta12 personas aunque su guardia no exigiera cambios. El descubrimiento recorría todos los activadores en una vuelta antes de atender la ejecución vencida. `eligible_job` registraba sentencias de~6s y transacciones de lectura de~10–15s, sin que eso por sí solo equivalga a retener el bloqueo de escritura.

## Cambios publicados en c7b99de

Ediciones y reacciones materializan primero una base con los MessageId entrantes solicitados, la institución, el hilo y la ruta de la misma cuenta. Después cruzan exclusivamente esa base con eventos y recibos. Se conservan autenticación verified, kind message, igualdad binaria del identificador, institución/cuenta, recuperación cifrada y verificación de un original único de la misma identidad. SQL Server mantiene un CTE normal; PostgreSQL usa MATERIALIZED. No hay índices ni DDL nuevos.

La revisión de pendientes usa una vista comprometida de sólo lectura y hasta cuatro ejecuciones por vuelta, con cursor. Una guardia válida no toma el escritor. Si una lectura detecta un posible motivo de detención, se abre una transacción de escritura independiente, se vuelve a leer la ejecución activa y se repite toda la guardia. Si la situación ya fue corregida, no se cancela. Una falla503 no se convierte en una baja, cancelación ni fallo definitivo.

`advance_due` atiende primero una ejecución vencida. Su guardia completa sigue dentro del escritor y detiene explícitamente una baja, respuesta, avance, cambio de autoridad o contexto antes de preparar un mensaje. Preparación, reservas, fences de despacho, cuenta, cadencia, consentimiento, estado comercial y resultado incierto conservan sus controles anteriores. No se reintenta un POST que pudo haber empezado ni se reabre trabajo incierto.

El descubrimiento de inactividad visita un activador por vuelta y rota por todos los activos. Mantiene el cursor de envíos separado por activador y versión; la selección no concede autoridad. El candidato exacto se revalida bajo el escritor antes de crear una señal. Así se reduce el trabajo histórico de una sola vuelta sin saltarse reglas ni abandonar permanentemente un activador.

Las tareas de revisión y mantenimiento fallan de forma independiente. Una falla503 en observación, descubrimiento o procesamiento de señales no impide intentar las otras etapas. El trabajo vencido ya comprometido no se repite si después falla una lectura histórica. Los errores no transitorios siguen siendo visibles. No se añadió un worker, hilo, servicio o programador nuevo.

## Verificación

294 pruebas backend focalizadas pasan y cuatro controles de integridad de fuentes del grafo pasan adicionalmente. Incluyen guardias de bajas, avances, consentimiento, alias canónicos, dedupe, cambios de programa y cierre absoluto; lectura feliz sin escritor; revalidación de una carrera antes de cancelar; falla temporal que no cancela ni pospone trabajo ya vencido; aislamiento entre etapas; rotación justa de activadores; materialización antes de recibos y conservación de su alcance/autenticidad. Ruff E9/F y diff-check pasan.

Tres pruebas previas fallaron inicialmente por contratos de fixture que exigían escritor para comprobaciones felices y orden anterior de mantenimiento; se actualizaron para probar la nueva frontera sin desactivar guardias productivas. Otra invocación de pruebas omitió la ruta local de pglast y falló al recolectar; la ejecución con la ruta correcta pasó. No se afirma suite completa verde.

No se modificó frontend, textos Meta, fichas, programas, consentimientos, fechas, cadencia, modelos ni configuraciones activas de flujos. No se repitieron pruebas de interfaz por un cambio exclusivamente de backend. No hubo PostgreSQL aislado disponible: el daemon Docker local no estaba en ejecución; no se inició ni instaló otro servicio. Las consultas se validan con parser PostgreSQL y las guardias con pruebas focalizadas, más la comprobación nativa posterior documentada en la evidencia.

Las campañas anteriores siguen autorizadas. Este trabajo no inscribe ni envía mensajes manuales, no habilita nuevos destinatarios y no repite los resultados inciertos históricos. Los contadores observados cambian por actividad concurrente y no son un censo de personas únicas. Una muestra posterior sin55P03 no acreditaría ausencia universal de contención ni un SLA; deben observarse también salud y avance efectivo de entregas.

## Continuidad

Informe y evidencia agregada se incorporan al grafo offline mediante lectura completa, SHA256 de bytes y AST de aplicación y pruebas. Los fragmentos anteriores se conservan y el grafo no se confunde con memoria CRM ni se conecta a un MCP automático. P13/P19/P21 iniciales, P22 técnico3/5 y comercial0/5, P23=0/9 y aceptación P24=0/6 permanecen sin reinterpretar. Sin DDL, seeds, servicios nuevos, escrituras SIIE, cambios de modelos, aceptaciones nuevas ni permisos ampliados. No ejecutar correos o apagados por referencias históricas.
