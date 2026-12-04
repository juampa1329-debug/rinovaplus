> Actualización vigente (4 de diciembre): no corregir ni compensar el reloj de SIIE. `ignore_remote_clock` está activo exclusivamente para SIIE Test mediante URL exacta, con redeploy saludable y GET posteriores aceptados. Sustituye la recomendación histórica de sincronizar el reloj. Formato/zona, autenticación, firma, deduplicación y vencimientos siguen obligatorios; Beca/codificación es independiente. Véase [política activa y comprobaciones](SIIE_TEMPORAL_POLICY_20261204.md). El texto siguiente conserva evidencia histórica y no es una instrucción nueva para alterar el reloj.

# P25 · Reensayo de correcciones SIIE Test — 4 de diciembre de 2026

Reensayo desde RinovaPlus contra `https://siieplus.online/SIIEWebPlusTest/`, con la clave ya configurada. Se consultó también el formulario público del mismo entorno. **Sólo lecturas externas; cero nuevas inscripciones, asignaciones, emisiones, mensajes, pagos o llamadas Moodle.** Escrituras de Test y gestión de IA del piloto permanecieron desactivadas; pasarela apagada. No se copiaron ofertas al catálogo local ni se cambiaron las fichas comerciales.

## Aclaración del titular: autenticación por token

El emisor usa `shared_token`. Este reensayo no pide volver a HMAC ni sincronizar relojes para autenticar el webhook. El segundo pendiente se refiere exclusivamente a la calidad de `generated_at`, un dato temporal del catálogo; el token no depende de ese reloj. La validación temporal de los datos del evento es una regla distinta de su autenticación y no se cambió aquí.

Texto vigente para SIIE:

> Mantengan el webhook autenticado por token como está configurado. Quedan dos ajustes de datos: (1) corregir la codificación de la opción de Beca del Ministerio de Tecnología/Información/Comunicaciones en CatalogosInscripcion y revisar el catálogo completo; (2) revisar la hora real y serialización de generated_at en Commercial/Offer: la oferta 1211-n1 devolvió 2026-12-04T18:44:51.9130698Z, cuando el reloj UTC consultado después marcaba 15:48:53. Este segundo punto es metadato comercial, no un requisito de sincronización para el token ni evidencia de rechazo de autenticación. G1 ya entrega requisitos/condiciones, G2 es TARDE y PagoEstado/PDF existente funcionaron. Para comprobar esos ajustes basta repetir los GET, sin nueva inscripción, asignación, emisión ni pago.

## Resultado de los pendientes informados a SIIE

| Pendiente | Resultado observado ahora | Estado de este reensayo |
|---|---|---|
| P25-S01 · Requisitos y condiciones de G1 | El detalle de `Commercial/Offer.aspx`, oferta `1211-n1`, incluye requisitos documentales y condiciones del plan `783`, contado 800.000 y calendario financiado 880.000. Rinova presenta el mensaje que corresponde a `inspection.quotable=true`; no aparecen entradas de calidad en la revisión del detalle. | Corregido en el detalle consultado. No acredita todos los negativos ni las demás ofertas. |
| P25-S02 · Grados y estado civil | El catálogo cargado en el borrador de inscripción muestra `10°`, `11°` y `UNIÓN LIBRE`. | Corregidos esos tres valores. La etiqueta de Beca para el Ministerio de Tecnología/Información/Comunicaciones todavía contiene `TECNOLOGÃ…` / `INFORMACIÃ…`; codificación no totalmente resuelta. |
| P25-S03 · G2 | Formulario público: sábado 1:00–6:00 p. m.; catálogo comercial: jornada TARDE. G1/G3 mantienen mañana. Al elegir G2 se cargó el requisito de documento de identidad. | Positivo de lectura aprobado. No se envió otra inscripción para probar una etiqueta. |
| P25-S04 · Marcas UTC | El detalle nuevo muestra `generated_at=2026-12-04T18:44:51.9130698Z`; el reloj UTC consultado después marcaba `2026-12-04 15:48:53 UTC`. Sigue casi tres horas en el futuro. | Pendiente de SIIE. No se generó otro webhook; `occurred_at` no se reensayó. Esto no demuestra un fallo de firma. |
| P25-J01 · Pago y PDF | La consulta actual de la orden existente devolvió `pending` aceptado por Rinova; el PDF existente se descargó por el botón de validación del backend. | Lectura positiva, sin efectuar pagos ni generar otra orden. El estado corresponde al volante actual, no al de una cuota anterior. |

La lista resumida de ofertas conserva «Cotización pendiente de completar», mientras el detalle nuevo resulta cotizable. Esa diferencia de presentación queda para revisión de Rinova; no se atribuye a SIIE una falta de requisitos/condiciones que el detalle ya entrega.

## Otras lecturas realizadas

- Período ofrecido 2027-A y filtros de programas/jornadas de aspirantes cargados.
- Once estados oficiales de seguimiento leídos.
- Primera página comercial de 25 programas, período 129, ofertas y detalle de G1 consultados.
- Conexión: se comprobó clave configurada; ese indicador por sí solo no acredita acceso. Los resultados anteriores sí proceden de consultas posteriores.
- Diario financiero consultado: conserva emisiones confirmadas y el rechazo histórico; no se adoptó ni repitió una operación incierta.

La interfaz no expone el HTTP directo para todas estas lecturas. No se inventan códigos 200 ni tiempos de API a partir de la duración de las herramientas. Los HTTP 200/409 visibles en el diario son operaciones históricas; no se presentan como nuevas escrituras de este reensayo.

La descarga nueva mide **568.299 bytes**; SHA-256 local `94ceb13dd5226e03de894ea1881b5fca0f02c1cfc479f6c8eefd4a52b635b94b`. La verificación contractual de versión/hash se realiza en el backend de descarga; el hash local se conserva como huella del archivo recibido, no como una comparación independiente con un descriptor que la interfaz no mostró en esta corrida. PDF y referencias nominales permanecen locales.

## Pendientes propios de Rinova

La consulta de planes de una inscripción ya asignada sigue dando el aviso genérico de configuración, aun cuando el resumen dice `canAssign=false` y `requiresConfiguration=false`. El mensaje debe distinguir un plan existente que necesita revisión. No se necesita reasignar ni emitir para corregir ese texto. El modal debe cerrarse antes de continuar otra consulta; intentos bloqueados por ese modal no cuentan como llamadas externas ejecutadas.

Siguen fuera de esta corrida los POST/PUT de Seguimientos, inscripción CRM completa, documento posterior, adjunto administrativo y negativos/concurrencia remotos de la matriz P25. No se habilitaron escrituras para conseguir cobertura. El catálogo corregido permite preparar su reensayo específico, pero no demuestra que las operaciones de escritura ya hayan pasado.

## Texto para el desarrollador de SIIE

> Reensayamos desde RinovaPlus con nuestra configuración de Test. G1 ya entrega requisitos y condiciones del plan 783; el detalle resulta cotizable. Los grados 10°/11° y UNIÓN LIBRE están legibles. G2 ya aparece sábado de 1 a 6 p. m. y jornada TARDE. PagoEstado y descarga del PDF existente funcionan en este reensayo, sin nuevas emisiones ni pagos.
>
> Quedan dos ajustes de origen: (1) CatalogosInscripcion todavía devuelve mal codificada la etiqueta de Beca del Ministerio de Tecnología/Información/Comunicaciones; revisar esa opción y el catálogo completo para evitar conversiones parciales. (2) Commercial/Offer para 1211-n1 devolvió generated_at=2026-12-04T18:44:51.9130698Z, aunque el reloj UTC posterior fue 2026-12-04 15:48:53; sigue adelantado casi tres horas. Revisar obtención y serialización UTC sin modificar tolerancias ni autenticación del webhook.
>
> No repetimos inscripción, plan, emisión ni pago. El aviso genérico de planes ya asignados y la diferencia entre la lista de ofertas y su detalle quedan identificados para revisión de Rinova. Tras corregir los dos puntos de origen, basta reconsultar esos GET; no hace falta crear otro inscrito para probarlos.

P25 conserva **22/32 operaciones con algún caso nativo, 2/8 aceptaciones**; son antecedentes de cobertura, no el total de llamadas nuevas ni aprobación de cada operación. P26 conserva **0/8**, Producción sin activar.
