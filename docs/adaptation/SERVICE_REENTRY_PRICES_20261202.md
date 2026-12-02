# Atención reabierta y precios en consultas cortas — 2 de diciembre de 2026

## Problemas corroborados

Una consulta «cual es el valor» completó su generación y entregó dos salidas sin el precio. La vista nativa de contexto devolvía 17 fuentes sin ficha de programa; añadir PRE-ICFES devolvía 18 con su ficha. El interés ya existía en CRM, pero los últimos mensajes entrantes no nombraban el programa y la derivación no lo recuperaba. La indicación provisional de enviar volante al día siguiente terminó sustituyendo la respuesta de precios.

Otro contacto había pedido no recibir mensajes y tenía una baja canónica y chat cerrado. Nuevas consultas auténticas llegaron después, pero el cierre y la guarda de baja detuvieron la atención. Los casos nominales y referencias permanecen sólo en el protocolo privado local.

## Cambios

- Recuperar el interés actual del contacto canónico de CRM sólo si no hay interés reciente detectado, aclaración pendiente, orientación de masterclass o reinicio deliberado del contexto. Es una pista informativa contrastada con programas y alias del catálogo revisado; no una asignación académica ni autorización financiera. Una corrección explícita del cliente conserva prioridad. En preguntas de precio, la tarifa vigente debe responderse aunque ya haya llenado el formulario; el aviso sobre cuándo llega el volante no la sustituye.
- Una nueva consulta externa atribuible, posterior a la última baja canónica y de menos de 24 horas, puede reabrir la conversación. Se conserva ControlMode: Humano no cambia a IA por esta función. El permiso de atención queda ligado a institución, cuenta, identidad, conversación y mensaje, y no se escribe ningún consentimiento promocional.
- Los mensajes de texto, botones, audio e imagen que entran por las rutas existentes pueden reanudar atención. No los ecos, reacciones, ediciones, mensajes históricos importados o contactos eliminados. Una baja nueva en cualquier identidad vinculada vuelve a invalidar el permiso y cerrar los chats por el mecanismo existente.
- La recuperación de pendientes preselecciona hasta ocho chats cerrados recientes y revisa la baja y la procedencia de cada candidato por separado; recupera como máximo una consulta sin operación IA previa por barrido, dentro del ciclo existente de mantenimiento de bajas, con pausa de un minuto. No reintenta generaciones fallidas ni salidas inciertas y no toca mensajes antiguos. Respeta Humano y el interruptor de IA/canal.
- Completar cierres viejos ya no crea otra baja global que invalide un chat hermano reabierto. Sólo cierra las conversaciones sin solicitud válida y cancela trabajos aún en cola de esas conversaciones. Los envíos inciertos o iniciados quedan intactos.
- La ficha distingue atención reabierta de exclusión de campañas y seguimientos. La baja canónica, la audiencia promocional, la revocación del consentimiento y los flujos detenidos se conservan.

## Atención urgente y pruebas

Se envió una sola respuesta revisada de precios al caso PRE-ICFES: contado 800.000 pesos hasta el 16 de diciembre de 2026; financiado 880.000, abono 220.000 y tres cuotas de 220.000. La salida nativa quedó Entregado a las 17:40 Bogotá y el control original IA fue restaurado. No se repitió formulario ni se generó volante.

494 pruebas backend focalizadas y 7 de interfaz pasan; también tipos, ESLint modificado y build institucional. Incluyen bajas, reapertura, recuperación de una entrada sin operación, exclusión de seguimiento, SQL traducido y validado con parser PostgreSQL, medios de entrada, reinicio de contexto, cambio explícito de programa, Humano y eliminación recuperable. La primera ejecución detectó una traducción inválida de NOT LIKE: se reemplazó por comparación de prefijo, sin cambiar el traductor global. Se ajustaron dos fixtures de consultas existentes (estado de conversación y mapa de tablas operativo); no reglas productivas ajenas. Node local22 frente24 declarado; build real Coolify pendiente en este corte. Aviso histórico de tamaño de bundle permanece. No es suite global verde ni una prueba de integración sobre PostgreSQL aislado.

Pendiente publicar y verificar nativamente: contexto de consulta corta incluye ficha vigente; atención del caso con baja queda Abierta/IA sin autorización promocional y recibe respuesta una sola vez. No afirmar esa aceptación antes de observarla. No DDL, seeds, claves, modelos, tarifas, pagos o SIIE writes modificados. P25/P26 y demás aceptaciones conservadas. Grafo offline separado de memoria CRM. Sin correos ni apagados históricos.

## Ajuste de la recuperación observado durante despliegue

El primer backend `e7732fb5` registró SQLSTATE57014 en `resume_pending:140`, agotando aproximadamente8segundos en una consulta global que combinaba selección y supresión canónica. No se contó como reapertura aceptada. Se acotó la preselección a8candidatos recientes, sin unir allí el historial de bajas ni los eventos nativos; cada origen se coteja por MessageId/identidad antes de escribir. Se preservan Humano, baja posterior real, eliminación y ausencia de operación previa. La marca histórica `recorded_no_contact_recovery` con autoridad `existing_persisted_no_contact` no se considera una baja nueva del cliente durante coexistencia de versiones; la solicitud original y las bajas nuevas siguen vigentes. No se modifica la exclusión promocional. 494regresiones vuelven a pasar; publicación del ajuste y prueba nativa pendientes en este corte.

## Referente publicitario genérico

El primer turno nativo reabierto fue entregado en3partes, pero mezcló Primera Infancia con Gastronomía. Se reprodujo localmente que «primer paso» se parecía difusamente a «primera» y activaba ese programa; no era evidencia de un interés declarado. Se agregó «primer» a palabras genéricas de enrutamiento, manteniendo «primera infancia» y «preescolar» explícitos. El contacto respondió que sólo quería Gastronomía y recibió una aclaración manual distinta con las tres opciones de su ficha, Entregado; después se restauró IA. 495pruebas backend focalizadas pasan con esta regresión. No se afirma otro turno automático posterior al arreglo de la frase.
