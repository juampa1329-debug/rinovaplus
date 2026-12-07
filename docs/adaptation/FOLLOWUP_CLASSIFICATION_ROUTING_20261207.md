# Clasificación comercial y rutas de seguimiento — 7 de diciembre de 2026

## Alcance verificado

El titular ordenó revisar los chats, clasificar según los últimos mensajes, activar seguimientos por caso y utilizar CBN 311 para las conversaciones de 0202 y 4060. Se conservan bajas, atención humana, avances, estudiantes, resultados inciertos y deduplicación. No se acredita matrícula, pago ni consentimiento nuevo por el simple contenido de un chat.

El primer censo completo, documentado por separado, registró 4.833 rutas / 4.831 fichas al corte secuencial de las 13:40:33 Bogotá. Los cortes posteriores no son instantáneas simultáneas: 4.843 rutas / 4.840 fichas a las 14:44:02 y 5.109 rutas / 4.843 fichas a las 15:32:28. Preparar rutas sobre fichas existentes aumenta las rutas; no equivale a crear nuevas personas.

En el último corte: 2.931 rutas esperando respuesta, 746 detenidas, 180 con avance, 125 donde corresponde responder, 173 en atención humana, 133 excluidas, 796 sin intercambio verificable, 12 secuencias terminadas, 12 envíos por revisar y un trámite de estudiante. Son clasificaciones de rutas, no cantidades de destinatarios autorizados ni mensajes despachados.

## Clasificación y rutas completadas

La clasificación comercial nativa procesó primero cinco lotes con 209 registros en total. Después, el recorrido continuo terminó 25 lotes: 829 fichas distintas procesadas y 830 cambios registrados. No se suman como personas únicas: las pasadas pueden solaparse y una ficha puede cambiar de caso al recibir actividad posterior. Los casos avanzados y los sí ambiguos quedan protegidos frente a reactivación general. Se distinguen consulta por responder, información compartida, esperando respuesta, interés confirmado, formulario enviado, formulario declarado completo y trámites de pago por verificar.

Se prepararon dos lotes de rutas claras hacia el 311: 263 y 42 identidades de origen; cinco casos retenidos en cada revisión. Son rutas sobre los contactos y conversaciones originales: sin alta de fichas, copia de historias, fusiones o consentimiento automático. No se afirma que 305 sea un total auditado de teléfonos únicos. El segundo lote quedó comprobado como 42 preparadas de 42. La ruta sigue necesitando habilitación vigente para enviar.

## Flujos activos comprobados

Se activaron cuatro flujos nuevos de silencio con plantillas Meta desde CBN 311: conversaciones de Gastronomía con beca (v2), conversaciones de Logística/Aduanas/Turismo con beca (v2), conversaciones generales sin respuesta (v4) y campañas entregadas de otros programas/PRE-ICFES (v3). Cubren 8 horas, 36 horas y cierre de 60 horas, con el reloj de la última salida o entrega original. Los dos flujos anteriores con beca basados en campaña entregada permanecen activos en v6. El origen conversación y el origen campaña entregada se distinguen para evitar huecos de cobertura; las guardas de deduplicación siguen operando.

El cierre general Meta cbn_crm_cierre_60h_juan_pablo_v2/es/Marketing consta aprobado y cierra sin pregunta ni prometer beca. No incorpora la frase retirada por el titular sobre no recibir más recordatorios. No modifica precios, fechas de los programas o condiciones académicas.

Tres plantillas nuevas específicas constan aprobadas en Meta: cbn_avance_interes_confirmado_juan_pablo_v1, cbn_avance_formulario_enviado_juan_pablo_v1 y cbn_avance_formulario_verificar_juan_pablo_v1. Las tres usan Juan Pablo, primer nombre humano o saludo genérico y pie de baja. Sus tres flujos alternativos Meta v2 y sus tres activadores de inactividad de ocho horas v1 quedaron activos, con prioridad 200. Conservan el caso específico y admiten origen 0202/4060 con ruta inequívoca al 311. Los tres flujos normales anteriores v3 permanecen activos: el cerco por ficha canónica y caso impide duplicar normal y Meta.

El antiguo seguimiento general v7 y su activador quedaron pausados; dos resultados inciertos históricos se conservaron retenidos. El antiguo flujo normal 0202 está pausado y el antiguo 4060 sigue en borrador. No se repiten trabajos históricos ni se convierten estados inciertos en reintentos.

## Métricas y límites de lo observado

Los tres flujos normales específicos mostraron acumulados de todas sus versiones: interés confirmado 3 ejecuciones / 3 intentos / 3 entregados / 1 leído; formulario enviado 79 / 78 / 78 / 39 y dos respuestas atribuidas; formulario por verificar 1 / 1 / 1 / 1. Total: 83 ejecuciones, 82 intentos y entregas, 41 lecturas y dos respuestas atribuidas. No son 82 envíos nuevos de hoy, ni 82 personas únicas. El envío normal exige ventana de 24 horas; no se auditó individualmente la diferencia de timestamps de los 82 históricos.

Los cuatro flujos nuevos de silencio mostraban cero ejecuciones e intentos en su primera lectura posterior a la activación. Estar activo no demuestra que una ficha detenida se haya recuperado. Se mantienen 3.000 por 24 horas, 30 segundos entre mensajes, tope de 500 ejecuciones abiertas y silencio de 21:00 a 08:00 Bogotá.

## Recuperación autorizada por separado

Entre las 746 rutas detenidas se identificaron 672 con motivo de habilitación vencida sin respuesta positiva ambigua. Otros cuatro combinaban ese motivo con respuesta positiva por aclarar y 70 tenían otros motivos o combinaciones. El titular autorizó renovar sólo los aptos de los 672 hasta el 17 de diciembre a las 23:59 Bogotá y recuperar exclusivamente el paso pendiente desde el 311. Esta autorización no habilita las demás rutas del censo.

Al cierre de este informe la recuperación estaba en revisión, sin renovaciones ni envíos nuevos de ese lote. La primera consulta se detuvo por timeout PostgreSQL 57014 en el cruce de historias; no se trató como éxito. La corrección reemplaza ese cruce por una revisión acotada de las identidades vinculadas, sin suprimir exclusiones. El resultado de renovación, reanudación y despacho requiere evidencia posterior y se documentará por separado.

## Código, comprobaciones y grafo

La clasificación continua y la deduplicación se publicaron en b017ae8d y 63872103; la recuperación revisada se añadió en 09d81434, se integraron cambios concurrentes sin tocar main en 116974d7 y se acotó la consulta en 8bc7d2b2 y 44c1e0eb. Las publicaciones usan push normal a las ramas de trabajo y despliegue. Se preservaron commits concurrentes del circuito SIIE, sin ejecutar operaciones académicas o financieras desde esta tarea.

Pasaron 210 pruebas backend enfocadas después de la primera fusión y siete pruebas frontend de censo/rutas/recuperación, TypeScript y build institucional. Una ejecución posterior de límites y recuperación pasó 72 pruebas tras actualizar sus dobles para la nueva tarea de mantenimiento; no se suman como pruebas únicas ni se afirma suite global verde. El build mantiene avisos previos de tamaño de chunks. La recarga de una vista fue rechazada por revisión automática ante un aviso de cambios pendientes; se preservó esa pestaña y se continuó en una vista nueva, sin descartar su estado.

Graphify conserva este informe agregado y el AST del checkout, separado de la memoria comercial del CRM. Fuentes privadas, teléfonos, mensajes nominales e identificadores de destinatarios no se publican en el grafo. Los cortes históricos y las aceptaciones previas se conservan; una nueva configuración no acredita nuevas entregas.
