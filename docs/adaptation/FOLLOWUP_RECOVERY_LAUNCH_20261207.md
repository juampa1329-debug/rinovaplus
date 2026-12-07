# Recuperación de seguimientos detenidos — 7 de diciembre de 2026

## Resultado confirmado

El titular autorizó renovar la habilitación operativa de los candidatos aptos del grupo de 672 detenidos por vencimiento, hasta el **17 de diciembre de 2026 a las 23:59 Bogotá**, y recuperar exclusivamente el seguimiento pendiente desde **WhatsApp CBN 311**, conservando bajas, avances, atención humana, casos dudosos y deduplicación. No se renovaron en bloque las demás rutas del censo.

La consulta acotada encontró **768 identidades históricas** con alguna ejecución cancelada por habilitación vencida antes del corte 07Dic2026 19:44:02 UTC. No son 768 personas únicas ni un reemplazo del grupo actual de 672: incluye ejecuciones históricas adicionales que debían comprobarse.

La primera revisión completa produjo **414 aptas para pasos vencidos y 354 retenidas**, sin conceder habilitación ni enviar mensajes durante la lectura. Los motivos fueron: 112 con versión original distinta, 78 sin ejecución única verificable para el último envío, 129 con contexto cambiado, 17 con plazo de cierre todavía no cumplido, 14 con avance o respuesta positiva por aclarar, dos fuera de estado/corte, una ficha retirada y una respuesta posterior.

Las 414 recuperaciones se registraron de forma durable. Otro recorrido revisó 711 identidades todavía canceladas: **17 aptas adicionales y 694 retenidas**, incluyendo las recuperaciones del primer lote ya registradas. No son 711 nuevas personas: el segundo recorrido vuelve a encontrar filas históricas y trabajos que todavía esperan revalidación. El cerco entre lotes impide registrar de nuevo la misma ejecución.

El historial persistido confirmó **dos lotes, 414 + 17 = 431 recuperaciones registradas**. No hubo que repetir las operaciones después del vencimiento de la sesión del navegador. Al corte nativo de consulta, sus estados eran:

| Lote | Registradas | En cola de revalidación | Cierres reanudados | Seguimientos de 36 h reanudados | Retenidas al revalidar |
|---|---:|---:|---:|---:|---:|
| Pasos vencidos | 414 | 144 | 270 | 0 | 0 |
| Plazos adicionales | 17 | 12 | 5 | 0 | 0 |
| Total | 431 | 156 | 275 | 0 | 0 |

**Registrado, reanudado, enviado, entregado y leído son unidades diferentes.** Los 156 pendientes permanecen en la cola del servidor y vuelven a comprobarse antes de renovar y reanudar; no dependen de mantener abierta esta conversación de Codex. No se afirma que 431 mensajes se hayan enviado o entregado. Las cifras son un corte de una consulta nativa, no un censo posterior de todos los contactos.

## Fechas y conservación del avance

Entre los 17 adicionales hay **16 cierres** cuyo plazo original cae el 8 de diciembre, entre **00:51:41 y 02:14:33 Bogotá**. El silencio de 21:00 a 08:00 desplaza su primer horario permitido previsto al **8 de diciembre desde las 08:00**, sujeto a cola, cadencia, vigencia y nuevas exclusiones. No se adelantan para enviarlos al registrar la recuperación.

El otro caso corresponde a un **seguimiento de 36 horas vencido**, con plazo original del 6 de diciembre a las 21:15:53 Bogotá. Se recupera ese paso, no el de ocho horas ya enviado. El cierre conserva su plazo original: 7 de diciembre a las 21:15:53, cuyo horario permitido es el siguiente periodo desde las 08:00. Recuperar tarde las 36 horas no suma otras 24 horas a la hora real de entrega para reiniciar el cierre.

Los **337 casos históricos restantes** de la primera revisión permanecen retenidos tras recuperar los 17 plazos. Esta diferencia describe las revisiones históricas realizadas; no certifica una resta de personas únicas respecto al grupo inicial de 672. No se forzaron versiones, cambios de ficha, identidades ambiguas, respuestas positivas, retiros o respuestas posteriores.

## Guardas y comprobación de envío

Se recupera la misma ejecución, sin crear otra ficha ni borrar su historial. La revisión firma el contexto, la identidad canónica, la etapa, el programa, el control, la entrada y salida verificadas, la habilitación previa y la versión del flujo de destino. El registro y el trabajador revalidan independientemente. Una ficha que cambió se retiene individualmente; no se usa el permiso anónimo del trabajador para conceder habilitaciones.

El trabajador conserva el actor y su aprobación real, comprueba revocaciones, baja canónica, estudiante, avances, respuestas y conversaciones vinculadas, y renueva/migra en la misma transacción. La cadencia se mantiene en **3.000 por 24 horas y 30 segundos**, con **500 ejecuciones abiertas** como máximo y silencio **21:00–08:00 Bogotá**. No se reintentan resultados inciertos ni pasos con una preparación o envío previo.

Una muestra anónima del flujo general verificó un cierre de hoy: mensaje preparado a las 16:34:11, paso cinco completado en el registro de eventos a las 16:37:49 y ejecución completada a las 16:38:14 Bogotá. Las mediciones acumuladas del flujo incluyen los pasos históricos conservados al trasladar ejecuciones: no se atribuyeron esos acumulados a mensajes nuevos de esta recuperación. No se levantó una matriz individual de todos los recibos de los 431 durante este corte.

## Recuperación ante interrupciones y consulta durable

El primer cruce de historiales agotó el tiempo PostgreSQL 57014 antes de escribir. Se sustituyó por una revisión acotada de identidades vinculadas, sin ampliar tiempos ni quitar exclusiones. Una interrupción posterior del recibo de registro se resolvió consultando la misma operación: el contador pasó de 156 a 160 sin inventar otra operación ni repetir mensajes.

La sesión del panel venció después del registro de las 414 y durante la confirmación del segundo lote. Se inició sesión con las credenciales ya guardadas, sin leer ni copiar sus valores. El historial persistido probó después que las **17 también habían quedado registradas**. Por eso no se repitieron. La confirmación reciente de identidad se realizó con el formulario nativo; el segundo campo no se borró cuando no contenía correo.

La vista **CRM → Revisión de todos los seguimientos WhatsApp → Recuperar seguimientos detenidos → Consultar recuperaciones registradas** permite volver a consultar los lotes, fechas, vencimiento y cantidades después de cerrar o perder la sesión. Es una consulta de sólo lectura. Los eventos y fechas del detalle se presentan de forma legible, conservando la diferencia entre programación y entrega.

## Publicación, pruebas y límites

Los cambios funcionales finales están publicados en **c4ecf6fc**, sobre 3b7249fb, c81f5211 y las revisiones anteriores. Se integraron cambios concurrentes de SIIE mediante fusiones normales, sin sobrescribirlos, sin force y sin tocar main. Esta tarea no ejecutó operaciones académicas o financieras, no cambió precios, programas, credenciales o límites y no apagó pilotos abiertos de otros trabajos.

Coolify **fryncfe19uww9nuwldqfctku** desplegó c4ecf6fc: contenedor saludable a las **22:11:02 UTC** y rollout completado a las **22:11:08 UTC** del 7 de diciembre. La nueva consulta se verificó en la aplicación después de iniciar sesión, recuperando ambos lotes y sus totales reales. La disponibilidad del servidor no sustituye a un recibo de entrega de Meta.

En ejecuciones separadas pasaron 281 pruebas backend tras la última fusión compartida, 79 enfocadas de recuperación/calendario/límites y 38 después del historial durable, además de pruebas frontend enfocadas, TypeScript, ESLint focalizado y build institucional. No se suman como pruebas únicas ni se afirma una suite global verde; el build conserva avisos previos de tamaño de chunks.

Graphify documenta este informe agregado y el AST del checkout, separado de la memoria comercial del CRM. No se publican teléfonos, nombres de destinatarios, identificadores nominales ni recibos privados. Los informes anteriores se mantienen como cortes históricos, incluyendo el estado pendiente documentado antes de esta recuperación.
