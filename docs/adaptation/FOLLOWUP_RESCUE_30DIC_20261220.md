# Clasificación y recuperación de seguimientos hasta el 30Dic — 20Dic2026

El titular pidió corregir vigencias y clasificar las fichas según sus últimos mensajes para que pasen a su campaña correspondiente. Se mantienen bajas, revocaciones, atención humana, avances, SIIE, pagos informados, identidad dudosa y deduplicación. Las secuencias terminadas no se reinician. Una consulta sin respuesta es trabajo de atención, no una persona que nos dejó en visto. El silencio no demuestra lectura.

Cinco flujos vencidos y sus cinco activadores se versionaron, comprobaron y activaron nativamente una vez por registro. Vigencia introducida 30Dic2026 23:59 en zona America/Bogota; ocho variables visibles de fecha de beca cambiaron del17 al30. Se conservan 8h,36h,cierre60h, filtros de programa/origen, exclusiones, quiet hours21–08 y cadencia3000/24h,30segundos. Guardar una nueva versión no equivale a enviar un mensaje.

| Flujo | Versión activa | Activador activo |
|---|---:|---:|
| CBN 311 · Campañas sin respuesta · Otros programas y PREICFES · 8-36-60h · 07Dic2026 | 4 | 2 |
| CBN 311 · Conversaciones con beca · Logística Aduanas Turismo · 8-36-60h · 07Dic2026 | 3 | 2 |
| CBN 311 · Conversaciones con beca · Gastronomía · 8-36-60h · 07Dic2026 | 3 | 2 |
| CBN · Beca Logística, Aduanas y Turismo · 8h, 36h y cierre 60h | 7 | 5 |
| CBN · Beca Gastronomía · 8h, 36h y cierre 60h | 7 | 5 |

La primera revisión falló dos veces antes de escribir fichas: PostgreSQL agotaba una sentencia global a los8segundos, source signals:196, write=False. backend/app/institutional/commercial_followup.py ahora pagina12identidades antes de abrir historiales, exige contacto y acota las rutas antes de unir los mensajes. Conserva todos los canales, etapas y avances para no perder formularios o pagos antiguos dentro del horizonte original90días. El fallback de conversación conserva sus propios controles. Apply revalida evidencia, firma y replay; no se subieron límites o timeouts.

backend/app/institutional/followup_recovery.py consulta la versión fuente inmutable cuando una corrección creó otra versión sobre el mismo flujo. La ejecución original sigue identificada por versión, época y contexto; el destino actual se revalida con las guardas de despacho. La recuperación sólo continúa el paso pendiente, usa la fecha original y no prepara otra vez un cierre existente. Se conserva el bloqueo si falta la versión fuente o su forma no es compatible.

Se integró producción c525d9ee9f3b6789299213135c6e02251d86e671 antes de publicar los cambios, preservando los cambios ajenos de SIIE, voz y adjuntos. Correcciones4f34b964c,9afdaea53,768ab8698,7105d231b,1c292f4a7 9292d7290 y7a59bd2c1; push normal a trabajo y deploy/coolify-rinovaplus, main intacta. Despliegue finalxsdqt4ouvmlxa3e1zqma9eta, healthy, Rolling update completed. 445 pruebas focales backend y75 frontend pasaron; TypeScript, ESLint focal, RuffF/E9 y build workspace202módulos correctos; SQL PostgreSQL acotado parseado. La suite global no fue ejecutada.

La primera consulta de asignación falló antes de registrar: PostgreSQL42703 source=plan:160 por seleccionar AttemptId inexistente en crm_broadcast7.Attempt. Se corrigió aQueueId (columna real), prueba de regresión con tabla de columnas reales,42 pruebas de asignación pasan. Sin operaciones de escritura de asignación previas al fallo.

La revisión reutiliza la ficha de origen de la misma cuenta, la resolución de otras cuentas sólo para el mismo alcance revisado y el recibo de conversación dentro de una sola invocación. Proyecta el programa declarado y aplica filtros antes de lecturas costosas, conservando la revisión completa posterior. No hay caché entre contactos, transacciones, revisión/registro o worker. Pruebas cubren aislamiento del alcance, proyección sin modificar ficha y repetición de guardas.

La nueva asignación revisada mantiene una sola ficha canónica y un solo flujo aprobado para el último envío auténtico. Excluye teléfonos en otras fichas canónicas, múltiples intereses ambiguos, bajas/revocaciones/correcciones de autorización sin registrar, atención humana, respuestas, avances incompatibles, pagos/SIIE y todo recorrido previo de esa salida. Revisión sólo lectura, registro firmado e idempotente y cola del worker con revalidación por persona; habilitación limitada al30Dic únicamente cuando logra inscribirse. El paso puede avanzar de8 a36 o60 mientras espera, pero nunca retrocede; las versiones, mensajes aprobados, variables y contexto permanecen ligados a la revisión. La vista nueva confirmó que el recorrido general original v4 ya utiliza Meta en8h; la copia general Meta v2 quedó PAUSADA antes de todo registro, sin activador ni ejecuciones. Su creación temporal produjo ambigüedad en una revisión sólo lectura de324 rutas/14aptas; se detuvo y reinició únicamente esa revisión sin escrituras de asignación. El original permanece activo, sin cambios de versión. Se conservan límite500 ejecuciones abiertas,3000/24h,30s y silencio21–08. Los resultados inciertos no se reintentan.

La preparación de rutas retiene cambios de evidencia individuales en vez de abortar todo el lote; conserva el rechazo previo de conflictos de identidad. Crear ruta no crea contacto, mensaje ni consentimiento. La interfaz nueva distingue rutas creadas de filas procesadas; una pestaña antigua sólo acredita procesadas y no debe presentarse como creación sin confirmación.

La clasificación nativa conserva la misma operación pendiente cuando el servidor está ocupado. No reenvía mensajes; registra avance comercial, etapa inicial cuando corresponde y tarea. Respeta etapas avanzadas y elecciones posteriores del asesor. Reautenticaciones guardadas inspeccionadas sólo mediante booleanos de campo lleno/correo, sin extraer secretos.

La tarea de asignación masiva nueva NO quedó terminada. Una interrupción reinició el navegador y cerró la pestaña tras observar2364rutas/1131aptas/1233retenidas, antes de cualquier registro. Una vista nueva consultó el mismo lote dfa67233-e5ee-46d2-ae73-19aa43af9a92:0registradas/0asignadas/0cola. La revisión parcial residía en memoria del navegador y se perdió. No presentar1131como asignadas, enviadas o cola duradera. Falta repetir revisión sólo lectura y registrar sus aptos; conservar clasificación terminada, rutas procesadas y33recuperaciones sin repetirlas. La nueva vista conserva remitente, vigencia, evidencia y código, sin lanzar otra revisión aún.

Resultados agregados observados al cierre; no mezclar fichas, rutas, ejecuciones o mensajes:

```json
{
  "final_stage_counts": {
    "Nuevo": 425,
    "Calificación": 322,
    "Programa definido": 32,
    "Propuesta y financiación": 0,
    "Dudas y objeciones": 0,
    "Inscripción": 41,
    "Matriculado": 30,
    "Seguimiento": 6209,
    "Cerrado sin matrícula": 83
  },
  "stage_total": 7142,
  "stage_cutoff_local": "2026-12-20T18:48:00-05:00",
  "classification": {
    "pages": 614,
    "unique_contacts": 1417,
    "changes": 1418,
    "complete": true
  },
  "census": {
    "routes": 7143,
    "contacts": 6814,
    "cutoff_local": "2026-12-20T18:24:15-05:00",
    "sequential": true,
    "groups": {
      "human_pending": 260,
      "awaiting_reply": 4389,
      "excluded": 162,
      "our_reply_due": 296,
      "uncertain_or_pending": 18,
      "finished_do_not_restart": 403,
      "progress_followup": 435,
      "stopped_review": 337,
      "no_verified_exchange": 842,
      "student_procedure": 1
    },
    "proposed_timing_not_enrollments": {
      "8h": 149,
      "36h": 185,
      "60h": 4041
    }
  },
  "recovery": {
    "candidates": 382,
    "review_eligible": 35,
    "review_held": 347,
    "registered": 33,
    "resumed": 33,
    "changed_held_at_register": 2,
    "pending": 0
  },
  "delivery_aggregate_all_three_cohorts": {
    "executions": 464,
    "includes_old_431": true,
    "new_today_33": true,
    "accepted_messages": 446,
    "delivered_including_read": 395,
    "read": 70,
    "explicitly_attributed_replies": 0,
    "provider_delivery_failed": 35,
    "unreachable": 1,
    "uncertain": 0,
    "queued_sendjob": 1,
    "cutoff_local": "2026-12-20T18:21:15-05:00"
  },
  "sender_route_preparation": {
    "fresh_review_clear": 695,
    "fresh_review_held_including_prepared_earlier": 342,
    "processed_lifetime_in_old_tab": 1015,
    "created_count_not_asserted": true,
    "complete": true,
    "contacts_created": 0,
    "messages_created": 0,
    "consents_created": 0
  },
  "assignment": {
    "cohort": "dfa67233-e5ee-46d2-ae73-19aa43af9a92",
    "complete": false,
    "review_last_observed_routes": 2364,
    "review_last_observed_eligible": 1131,
    "review_last_observed_held": 1233,
    "registered": 0,
    "enrolled": 0,
    "pending_server_queue": 0,
    "reason": "Browser session reset closed review tab before registration. Fresh native status confirms zero records for this cohort; partial signatures and cursor were not persisted. Do not claim 1131 assigned or sent.",
    "next_action": "Repeat read-only review in native CRM then register only apt fresh signed candidates; do not repeat completed classification, route creation, flow activations or 33 recovery registrations."
  }
}
```

| Etapa CRM al último corte | Fichas |
|---|---:|
| Nuevo | 425 |
| Calificación | 322 |
| Programa definido | 32 |
| Propuesta y financiación | 0 |
| Dudas y objeciones | 0 |
| Inscripción | 41 |
| Matriculado | 30 |
| Seguimiento | 6209 |
| Cerrado sin matrícula | 83 |

El censo se obtiene por lotes secuenciales y no constituye un corte atómico. Las cifras de rutas no garantizan personas únicas por teléfono. La clasificación de SIIE o un pago informado no acreditan una matrícula o pago financiero. Reanudado, registrado, preparado, aceptado, entregado y leído son estados diferentes. Las respuestas se atribuyen sólo con la evidencia nativa disponible.

No repetir versiones, activaciones, altas, grants, registros de recuperación ni mensajes después de una interrupción. Consultar el estado del mismo lote y su operación pendiente. Los casos retenidos conservan sus motivos; no borrar sus protecciones para aumentar el alcance. Sin DDL, cambios de precios globales, documentos legales, expedientes académicos, volantes/pagos SIIE, modelos, límites, servicios o pilotos. Documentación y Graphify offline separados de la memoria CRM; no redesplegar backend por los documentos finales.
