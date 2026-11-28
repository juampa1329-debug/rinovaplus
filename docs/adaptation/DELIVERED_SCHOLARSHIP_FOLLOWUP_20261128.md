# Seguimientos con beca desde campañas entregadas

Fecha: 28 de noviembre de 2026, America/Bogota. Esta intervención responde a la autorización expresa del titular para incluir a quienes recibieron una campaña y no respondieron aunque nunca hayan conversado. La evidencia agregada está en `artifacts/live/delivered-scholarship-followup-20261128.json`. No contiene nombres, teléfonos ni conversaciones privadas.

## Comportamiento y alcance

Se incorpora `followup_origin=delivered_campaign`. El comportamiento anterior `conversation` sigue siendo el predeterminado; los recorridos generales y por avance conservan sus requisitos. La nueva modalidad requiere WhatsApp, seguimiento de marketing, consentimiento vigente, programas explícitos, vencimiento, salida por respuesta, silencio activo y exactamente los tres mensajes Meta aprobados de 8, 36 y cierre de 60 horas. No habilita la ventana gratuita de atención ni crea una entrada del contacto.

La entrega debe estar en un SendJob real en estado delivered/read, con WebhookEvent de estado autenticado, procesado y de la misma cuenta e identificador del proveedor. Attempt, Recipient y Campaign deben corresponder a la misma identidad y cuenta. Las campañas sintéticas de pasos de flujo quedan excluidas como origen. El contacto canónico y sus alias verificados no pueden tener una respuesta posterior al mensaje original.

La importación conservó los programas como intereses declarados, sin ProgramId ni Program académico. Por eso filtrar exclusivamente por ProgramId devolvía una audiencia vacía. Se permite una proyección temporal de enrutamiento desde un interés único que coincida exactamente con un nombre o alias vigente del catálogo. Se comprueba la ausencia de ambigüedad contra todo el catálogo activo. Los nombres duplicados por jornada son compatibles; un alias compartido por programas diferentes no lo es. No se escribe esta proyección en la ficha ni en SIIE.

El programa ofrecido se contrasta con el snapshot inmutable del destinatario. Si éste carece de programa académico, el cuerpo realmente enviado debe mencionar un nombre o alias del programa declarado resuelto, con límites de palabra y normalización de mayúsculas y acentos. La coincidencia no es difusa. Barismo y Bartender se reconocen por los alias ya guardados de su oferta conjunta. Intereses múltiples sin resolución única, programas diferentes y fuentes dudosas quedan excluidos.

Cada inscripción congela el envío original y la fecha de entrega observada; ambos se revalidan antes de cada mensaje. Bajas globales, revocaciones, vencimientos, avances comerciales, inscripción/matrícula declarada o verificada, intervención humana y conversación cerrada conservan sus guardas. No se amplían consentimientos ni se cambia automáticamente el control de una conversación.

Las horas se calculan desde la entrega original: 8, 36 y 60. Un contacto tardío entra en la etapa vigente; los hitos ya vencidos se omiten y no se envían juntos. Las esperas posteriores mantienen el mismo ancla. Los pasos que ya empezaron y los resultados inciertos nunca se repiten. La secuencia conserva el vencimiento del 17 de diciembre a las 23:59 Bogotá, silencio 21–08 y cadencia autorizada de 3.000 por 24 horas, con 30 segundos entre mensajes.

## Concurrencia, consultas y duplicados

La exploración usa lotes de 24 envíos y cursor por fecha/identificador. La consulta exacta materializa los identificadores antes de cruzar recibos y condiciones. El cursor vive en el worker reutilizado, se adelanta incluso ante candidatos descartados y vuelve al inicio para recoger recibos tardíos. Cada candidato se revalida bajo el escritor antes de registrar una señal.

773aa39 adelanta a esa exploración las exclusiones de conversación cerrada/Humano y la exigencia del último consentimiento de la identidad en estado granted, vigente y de la misma cuenta. Reduce vueltas gastadas en históricos vencidos. No sustituye la proyección de correcciones administrativas ni la validación completa de consentimiento, baja, avance y control bajo el escritor.

La revisión de pendientes usa 12 ejecuciones por vuelta y libera el escritor entre personas. Se descubren hasta ocho señales en lectura y se procesan por separado, con autoridad, contexto y versiones vigentes. El límite existente de 500 ejecuciones abiertas se conserva: falta de capacidad aplaza la señal, no la marca como rechazo definitivo. Una falla 503 de descubrimiento revierte su transacción; los trabajos ya vencidos pueden pasar por su propia validación completa.

Los programas con beca siguen excluidos del recorrido general. Las guardas por persona canónica/cuenta, ejecución abierta, enfriamiento, señal consumida y campaña nativa impiden duplicar el seguimiento general y el especial. No se reintentan los dos resultados inciertos históricos.

La audiencia nativa ahora devuelve páginas de cinco personas con una de anticipación. La interfaz muestra que sus conteos corresponden a la página y permite avanzar y retroceder usando el tamaño informado. Esto evita evaluar de una vez toda la base; no acredita un censo global de elegibles ni una latencia garantizada.

## Aplicación nativa

La acción protegida `enable_delivered_campaign_followup` exige versión activa sin historial de ejecuciones, preflight reciente, revisión del titular, autenticación reciente, activador único y exclusión general existente. Versiona atómicamente flujo y activador sin usar un guardado ordinario que retire ejecuciones.

Se aplicó en Gastronomía y en Logística/Aduanas/Turismo: ambos flujos quedaron Activos v6/revisión6, origen Campaña entregada sin respuesta; ambos activadores Activos v4/revisión4 enlazados a flujo6, 480 minutos, enfriamiento1440, prioridad50. La recarga conservó sus versiones. General Activo v7 conserva siete opciones de programa excluidas; los tres recorridos por avance v3 y activadores v2 continúan intactos.

Los tres textos Meta aprobados no se modificaron ni se sincronizaron de nuevo: `cbn_seguimiento_beca_8h_juan_pablo_v1`, `cbn_seguimiento_beca_36h_juan_pablo_v1`, `cbn_cierre_beca_60h_juan_pablo_v1`. No se enviaron pruebas o mensajes manuales ni se inscribieron personas manualmente. Los envíos automáticos de este alcance están autorizados por el titular.

## Incidencias y publicación

Se integraron los avances remotos 5190f42 y 441957d preservando el trabajo de Inbox, alias y documentación. La colisión del fragmento semántico03 se resolvió conservando03/04/05 remotos y renombrando la auditoría propia a06. Los derivados del grafo se reconstruyen desde todas las fuentes combinadas.

El primer despliegue20334e9 produjo PostgreSQL42703, hash0fd8cfdbdf8c: CONVERT(int,value) no era traducido y PostgreSQL interpretaba int como columna. 17889d6 usa TRY_CONVERT existente y añade una regresión sobre la traducción, sin ampliar los tipos admitidos. Su contenedor quedó healthy16:01:15UTC y completó rollout16:01:33. No se aplicó la acción de cambio de origen mientras20334e9 estaba activo.

2b31dc1 corrigió los intereses importados. Backend tuvb5p0vhehnglgvmozwgibq quedó healthy16:22:10UTC y completó rollout16:22:20. 6ebbb41 incorpora alias revisados y páginas pequeñas. La consulta anterior de26 candidatos agotó el tiempo; no se informa ese intento como audiencia comprobada.

Backend6ebbb41 jxwzhaiuqezmwlmu84gjjffh quedó healthy16:26:46UTC y completó rollout16:27:00. Frontend ss2i1rai39g5puse08vqwhkx Success49s. Se comprobaron páginas reales: Gastronomía primera1elegible/4excluidos/5evaluados y segunda4/1/5; Logística/Aduanas/Turismo primera2/3/5. Los motivos visibles incluyen falta de consentimiento vigente o de entrega válida sin respuesta. Se comprobó avanzar y retroceder. Son páginas secuenciales, no censo global; los dos acumulados especiales seguían en0 al corte intermedio, sin atribuirles todavía entrega nueva. El cierre del despliegue773aa39 y el corte operativo posterior se registran en la evidencia JSON enlazada, que constituye la fuente del resultado final.

Una recarga de RinovaPlus fue inicialmente rechazada por la revisión automática ante el aviso global de posible borrador. Se comprobó que Ver audiencia y Comprobar configuración estaban habilitados, lo que corresponde a un editor limpio. La misma recarga nativa fue aceptada posteriormente; no se abrió otra superficie para eludir el rechazo ni se descartó un borrador ajeno.

## Validación y límites

258 pruebas backend focalizadas pasan, incluidas las cuatro de procedencia del grafo. Cubren recibos reales, alias canónicos, bajas, consentimiento, declaración de programa, alias compartidos, ausencia de coincidencia difusa, hitos absolutos, migraciones, capacidad y escritura acotada. 19 pruebas frontend focalizadas pasan; tipos, ESLint modificado, Ruff E9/F y build institucional pasan. El bundle conserva el aviso de tamaño:1133,28kB/326,55gzip; Node22 local frente al rango24 declarado sigue siendo una limitación histórica.

Las pruebas SQL combinan parseo de traducción y relaciones reales en SQLite; no se ejecutó un PostgreSQL aislado. El error42703 nativo demuestra el límite del parseo sintáctico y queda registrado. No se afirma suite completa verde, contención universal resuelta ni entrega futura exacta. Persistieron55P03 y consultas lentas durante la observación; se deben distinguir de una falla individual del destinatario.

P13/P19/P21 iniciales, P22 técnico3/5 y comercial0/5, P23=0/9 y aceptación P24=0/6 se conservan. Sin DDL, seeds, nuevos servicios, escrituras SIIE, cambios de modelos, aceptaciones nuevas, permisos nuevos o replays inciertos. El grafo es un artefacto offline con procedencia, separado de la memoria CRM; no se instaló MCP ni actualización automática.
