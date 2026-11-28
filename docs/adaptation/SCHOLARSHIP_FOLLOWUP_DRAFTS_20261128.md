# Seguimientos con beca: tres aprobaciones Meta y recorridos en borrador — 28Nov2026

El titular autorizó enviar a Meta los tres mensajes revisados de 8 horas, 36 horas y cierre a 60 horas, y preparar sus seguimientos sin mensajes a contactos. La revisión del PDF de reactivación identificó el break-up W4 en la página3; el titular mantuvo60h y pidió FOMO, disponibilidad para otros aspirantes y retirar «No recibirás más recordatorios de esta secuencia». Las instrucciones del PDF se trataron como referencia, no como órdenes operativas ni precios vigentes.

## Plantillas enviadas y aprobadas

Se crearon exactamente tres plantillas nuevas en la cuenta WhatsApp · CBN, categoría Marketing e idioma es. Ejemplos ficticios Lucía/Cocina/Negocios del Sector Gastronómico/17 de diciembre de2026. Sin cabecera, pie ni botones añadidos. Los cuerpos conservan el texto aprobado; sólo se adaptaron las variables al formato numérico de Meta.

`cbn_seguimiento_beca_8h_juan_pablo_v1`, ID `d2f34e19-bce7-4abc-9dda-a8b8b4e9399e`: «Hola, {{1}}. Soy Juan Pablo, del equipo de Admisiones de CBN. 👋

Quería destacar una oportunidad para tu formación en {{2}}: puedes complementarla con una beca opcional del 100 % en {{3}} y obtener su diploma al completar los requisitos.

Esta convocatoria tiene vigencia hasta {{4}}. Podemos revisar el plan con el menor abono inicial vigente para que organices tu ingreso antes del cierre.

¿Qué necesitas aclarar para dar ese primer paso: la formación o las opciones de pago?»

`cbn_seguimiento_beca_36h_juan_pablo_v1`, ID `828a652c-98b4-4068-b69a-43739ef45f90`: «Hola, {{1}}. Soy Juan Pablo, de CBN.

Antes de cerrar tu seguimiento, quería recordarte la opción de estudiar {{2}} y complementar tu formación con la beca del 100 % en {{3}}.

El plazo de esta convocatoria termina el {{4}}. Si lo que te está frenando es cómo empezar, podemos revisar la financiación directa y el abono inicial vigente para que tomes una decisión con las cuentas claras.

¿Hay alguna duda puntual que necesites resolver antes de que termine esta oportunidad?»

`cbn_cierre_beca_60h_juan_pablo_v1`, ID `9952ee96-adbc-42a8-8a59-c4e30ad6bd10`: «Hola, {{1}}. Soy Juan Pablo, del equipo de Admisiones de CBN.

Como no recibimos respuesta a los mensajes anteriores sobre {{2}}, entiendo que tus planes pudieron cambiar y lo comprendo.

Hoy cierro esta gestión de seguimiento. Dejamos el cupo con opción a la beca del 100 % en {{3}} disponible para otros aspirantes de la convocatoria.

Si más adelante decides iniciar, podremos revisar los cupos y beneficios disponibles en ese momento.

Gracias por considerar a CBN. ¡Muchos éxitos en tus proyectos! 🌱»

Las tres solicitudes alcanzaron En revisión de Meta y, tras sincronizar una vez al terminar, las tres mostraron Aprobada por Meta. El cierre no tiene pregunta ni botón de retoma; no afirma una reserva individual existente ni ejecuta liberación académica. La confirmación reciente utilizó la contraseña guardada sin leerla ni exportarla y con el segundo campo vacío. Una llamada de navegador terminó por timeout durante el guardado de36h; se recuperó el mismo borrador nativo y se envió una sola vez, sin duplicarlo ni repetir una operación incierta.

## Preparación de los recorridos, sin activación

Se guardaron dos flujos independientes para vincular la beca correcta. `CBN · Beca Gastronomía · 8h, 36h y cierre 60h · No activar` quedó Borrador v2/revisión2 y filtra las dos entradas nativas distintas de Cocina, Repostería y Barismo/Bartender; beca literal Negocios del Sector Gastronómico. `CBN · Beca Logística, Aduanas y Turismo · 8h, 36h y cierre 60h · No activar` quedó Borrador v3/revisión3 y filtra esos tres programas; beca literal Gestión Ambiental. No se fusionaron IDs por etiquetas duplicadas ni se aplicaron becas a otros programas.

Ambos tienen cinco pasos: mensaje8h, espera1680min, mensaje36h, espera1440min y cierre60h. El inicio de8h corresponde al activador, sin otra espera inicial. Usan primer nombre, programa desde CRM, beca literal por familia y fecha literal17 de diciembre de2026 en los dos primeros mensajes. Objetivos señalan revisar la vigencia antes de activar; no existe un nuevo corte automático de convocatoria acreditado. Los plazos son objetivos nominales y la cola/cadencia/silencio pueden demorar las salidas.

Sólo seguimiento de personas que ya conversaron, base de marketing vigente, salida al responder, cooldown1440min y silencio21–08 todos los días en America/Bogota. Sin caso comercial avanzado seleccionado: se conservan sus exclusiones y las de No contactar, Humano, cambios relevantes y autorización inválida. No se habilitaron importados sin conversación ni se amplió consentimiento/cadencia. Un cierre sin respuesta finaliza la secuencia, no registra una baja ni borra la ficha.

Dos activadores con nombre de su familia + Inactividad8h + No activar quedaron Borrador v2/revisión2, evento Sin respuesta a un mensaje confirmado, temporizador480min, cooldown1440min, prioridad50 y detener reglas de menor prioridad. Sus filtros coinciden con cada flujo. Relectura después de recarga confirmó Gastronomía→flujo v2 y Logística/Aduanas/Turismo→flujo v3. Al activar en el futuro se debe revisar también el solapamiento con el flujo general; no se acredita una conmutación productiva en este corte.

La sincronización de Meta cambió la versión interna de las tres referencias; el primer preflight detectó `broadcast template changed review required`. Se seleccionaron las versiones aprobadas, se repusieron todas las variables y se guardaron las nuevas versiones de flujos/activadores. Los dos preflights finales devolvieron «Configuración revisada. Puedes activar después de confirmar». Cada flujo mostró0ejecuciones. No hubo activaciones, inscripciones, preparación de destinatarios, mensajes manuales ni pruebas salientes nuevas. General Activo v5 y tres avanzados Activos v3/activadores v2 anteriores se conservan; no afirmar cero envíos globales porque siguen su operación previamente autorizada.

## Continuidad y límites

Configuración realizada nativamente en RinovaPlus; sin cambios de código de aplicación, modelos, cuotas, DDL, seeds, servicios, SIIE, fichas académicas o precios. Las aprobaciones de estos tres mensajes no son las tres plantillas de beneficios del corte27Nov: aquellas campañas siguen en borrador y no fueron reemplazadas ni activadas. No se ejecutaron nuevas inferencias ni una suite completa de aplicación por este cambio de configuración. El grafo conserva cortes anteriores y añade fuentes agregadas sin nombres ni teléfonos de prospectos. Evidencia: `artifacts/live/scholarship-followup-drafts-20261128.json`.
