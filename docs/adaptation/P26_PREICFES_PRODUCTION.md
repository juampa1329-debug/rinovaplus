# P26 · Automatización institucional de PRE-ICFES y paso a Producción

Estado: **implementación de preparación automática en revisión; Producción sin activar**. **0/8 criterios aceptados.** Por petición posterior del titular se implementa una política por entorno y una cola de preparación; su publicación no habilita el uso general. Véase [informe del 2 de diciembre](PREICFES_AUTOMATIC_PREPARATION_20261202.md). P25 y sus bloqueos conservan aceptación independiente.

## Resultado esperado

Al guardarse una inscripción real de PRE-ICFES en SIIE, Rinova recibe su evento, corrobora el registro, verifica a qué persona y conversación pertenece y prepara el trámite financiero. La IA consulta las opciones vigentes, recoge la elección expresa, asigna el plan, genera el volante de la cuota solicitada y entrega su PDF una sola vez al chat verificado. La emisión no acredita pago ni matrícula académica. La pasarela permanece fuera del alcance.

## Qué ya existe y qué requiere implementación

Ya existen receptor y clasificación CRM, cliente financiero con entorno ligado al trabajo, diario duradero de intenciones, consulta de operaciones, verificación del PDF y herramientas del worker. El piloto propio acreditó asignación/emisión/entrega financiadas por IA en Test. Los permisos siguen acotados por trámite y su preparación fue revisada desde el panel.

La política institucional tiene implementación, pruebas aisladas y controles de identidad. El 2 de diciembre se acreditó el recorrido nativo financiado completo en Test, sin pausa Humano ni reanudación administrativa durante el flujo; la preparación y aceptación productivas siguen pendientes. No basta con cambiar SIIE_BASE_URL o quitar el límite del teléfono de prueba. La verificación desde otro WhatsApp requiere un contrato adicional de destinatario; no se habilita con una cédula declarada.

La [orientación financiera común del 2 de diciembre](FINANCIAL_ORIENTATION_20261202.md) distingue preguntas sobre banco/volante de confirmar pagos y conserva los controles del trámite. Incorpora Davivienda y el uso de los datos del volante oficial, sin ampliar permisos. No completa por sí sola ningún criterio de activación de P26 ni acredita continuidad real para todos los inscritos.

## Ocho entregables y criterios de aceptación

- [ ] **P26.1 · Preparación del productor y entorno.** SIIE confirma endpoints, permisos de la clave y configuración financiera de Producción. Configurar una sola base `https://siieplus.online/SIIEWEBPLUS/`, con barra final; recargar períodos, ofertas, planes y revisiones. Mantener trabajos Test en su origen y no copiar IDs/cotizaciones/vínculos.
- [ ] **P26.2 · Eventos de origen inequívoco.** Acordar con SIIE cómo distinguir y verificar Test/Producción antes de preparar finanzas. Comprobar emisor, URL, credencial, evento después de commit, ACK duradero y dedupe. El receptor admite más tipos de los que el emisor actual declara producir; no prometer preinscritos/otras altas sin una fuente real.
- [ ] **P26.3 · Preparación automática del trámite.** Crear una cola duradera desde el evento a la corroboración, al vínculo y a las herramientas autorizadas, con relectura de estado, idempotencia y diagnóstico. Sólo PRE-ICFES y referencias corroboradas; sin usar al LLM para decidir identidad, IDs, precios o permisos.
- [ ] **P26.4 · Identidad y múltiples inscritos.** Diseñar la confirmación segura del inscrito con el participante; teléfono o nombre coincidentes no bastan. Resolver acudiente con varios estudiantes, varios trámites del mismo chat y ausencia de conversación verificable. Las ambigüedades pasan a revisión, sin enviar un PDF a otro destinatario.
- [ ] **P26.5 · Política de habilitación y control.** Reemplazar la preparación individual del piloto por una regla administrativa revisada, auditada y reversible para el ámbito autorizado. Conservar Humano, No contactar, vigencia del vínculo, cuenta/remitente y límites de escritura. No ampliar el permiso del piloto ni quitar guardas por defecto.
- [ ] **P26.6 · Aviso inicial y continuidad.** Conectar la inscripción recibida al aviso y elección contado/financiado. Elegir el mecanismo de WhatsApp según la ventana del canal y las plantillas aprobadas cuando correspondan. Los inscritos anteriores requieren conciliación y una política separada de incorporación; no lanzar mensajes o reemitir PDFs en bloque por activar la fase.
- [ ] **P26.7 · Operación y excepciones.** Definir revalidación de vínculos vencidos, alertas/revisión, recuperación tras reinicios y conciliación de resultados inciertos. No renovación automática ni replay de POST mientras no exista diseño autorizado y probado. Mostrar estados para que un trámite bloqueado no quede silencioso ni parezca entregado.
- [ ] **P26.8 · Piloto productivo y ampliación.** Tras P25 y cierre de bloqueos, ejecutar un recorrido productivo acotado y autorizado con la clave/vínculo de Rinova, comprobar ambas modalidades, PDF al destinatario correcto y cero pagos. Registrar monitorización, reversión y aceptación del titular antes de ampliar a los demás inscritos.

## Dependencias y límites

P25 aporta la matriz reproducible, sus resultados y los ajustes de SIIE/Rinova pendientes. El equipo SIIE prepara su entorno/configuración y corrige fallos propios corroborados; Rinova implementa orquestación, identidad, política, interfaz y operación. Los cambios de contrato requieren acuerdo de ambos.

El paso general tendrá criterios propios: no cambia retrospectivamente las aceptaciones de P23/P16 ni resuelve por sí solo sus documentos, retención, otras familias o casos pendientes. Moodle y pagos reales están excluidos. Una lectura de estado contable no permite cobrar.

## Estado actual que debe conservarse hasta esta fase

Último cierre comprobado del piloto: SIIE Test, recepción habilitada, escrituras finales desactivadas, pasarela apagada y chat del participante en Humano. El permiso restante sigue limitado a su trámite; no se aplica a todos los inscritos. Ninguna acción de planificación activa Producción.

## Ensayo recuperado del 2 de diciembre de 2026

Se acreditó un chat nuevo tras papelera, recepción de su webhook y desafío de identidad automático. La interrupción posterior por Humano requirió revisión administrativa explícita del mismo evento. Tras el nuevo desafío, el documento auténtico coincidente produjo vínculo y opciones; la elección de contado produjo asignación/emisión/PDF por IA con un intento y Leído, confirmado por el titular. No se repitió la inscripción ni se usaron los botones financieros manuales. Escrituras y política Test OFF, recepción ON, pasarela OFF y piloto Humano al cierre. Véase [informe de recuperación y límites](PREICFES_NEW_SUPPORT_RECOVERY_20261202.md).

Este positivo no es una aceptación productiva ni una corrida completa sin operador: P26 permanece 0/8. Antes del paso productivo sigue pendiente conciliar las fechas del catálogo Test (15 de diciembre) con la campaña institucional (16), además de corregir la selección de cita de la respuesta y completar los demás criterios anteriores. El nuevo dato no modifica precios o fechas de fichas locales.

## Test financiado desde formulario nuevo

Una nueva corrida después de retirar de manera recuperable el contacto acreditó formulario público Test, webhook propio, verificación documental, elección auténtica posterior a opciones, vínculo/asignación/emisión por IA HTTP 200 y PDF de ABONO INICIAL por 220.000 pesos con un intento y Leído. No hubo pausa Humano ni incorporación/reanudación administrativa durante este flujo. El entorno y el formulario sí fueron preparados por el operador con aprobación del titular. Cierre verificado: política y escrituras Test OFF, recepción ON, pasarela OFF y piloto Humano. [Evidencia y límites de la corrida financiada](PREICFES_FINANCED_RESTART_20261202.md). P26 continúa 0/8 productivo; el catálogo y la selección visual de cita conservan sus pendientes.
