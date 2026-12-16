# Integración de los 449 retenidos por teléfono — 10 de diciembre de 2026

## Orden y resultado

El titular aclaró que, si coincide el teléfono, deben fusionarse los datos con la ficha existente. Esta orden amplía la resolución del lote retenido documentado en MASTERCLASS_PREICFES_LAUNCH_20261210.md; no convierte una coincidencia de nombre o correo en prueba suficiente, ni autoriza reemplazar bajas o avances. Los archivos originales y el informe del corte anterior se conservaron.

Las 449 entradas iniciales eran 437 posibles coincidencias CRM y 12 problemas de origen. El contraste nuevo encontró 422 con una ficha principal única por teléfono, 13 teléfonos asociados a dos fichas principales y 14 sin coincidencia utilizable. Las primeras 422 se integraron; después se unificaron de forma reversible los 13 pares y se integraron sus fuentes. Resultado: 435 entradas resueltas en 435 fichas principales y 14 retenidas, sin crear otras fichas. Son unidades CRM y de comunicación; el teléfono compartido no acredita por sí solo identidad legal.

| Fuente | Integradas por teléfono | Retenidas |
|---|---:|---:|
| PREICFES ALTA COMPETENCIA (5).xlsx | 150 | 5 |
| PREINSCRITOS_SIIE.xlsx | 285 | 9 |
| Total del lote retenido | 435 | 14 |

Los 14 casos restantes son ocho cuyo teléfono no coincide con una ficha existente y seis con teléfono inválido. Una coincidencia sólo por nombre o correo no cumple la regla del titular. Los conflictos de nombres/correos que sí tenían un teléfono exacto se conservaron como datos de origen; no se reemplazó el nombre o correo ya registrado. Las 18 altas y tres campañas del trabajo anterior permanecen como otro lote; no se suman otra vez a las 435 integraciones.

## Integración y conservación de datos

Se añadió a CRM → Importar preinscritos una sección nativa «Integrar coincidencias por teléfono». Recibe el mismo lote Excel/JSON revisado, contrasta en lotes de hasta diez y muestra coincidencias, integraciones y retenidos con descarga de recibos. El número se normaliza con prefijo colombiano; se acepta el teléfono guardado o una identidad telefónica auténtica del canal. No se adivinan rutas a partir de @usuarios, nombres o correos.

En una ficha única se acumulan programas/intereses, fuentes y notas de procedencia; las fechas son administrativas de origen, nunca fechas de conversación. Los campos escalares existentes prevalecen, se conserva la referencia/huella de importación anterior y no se sobrescriben nombre, teléfono, programa académico vinculado, etapa, asesor, conversaciones, documentos, control humano ni restricciones. Si una lista supera el tamaño del campo, se conserva el valor existente y el detalle completo queda en las notas y registros originales. Las relaciones de masterclass siguen siendo opciones propuestas por el titular, no elecciones adicionales confirmadas por cada cliente.

Cada fuente integrada obtiene un recibo durable separado por referencia y huella. Un reenvío de la misma solicitud reutiliza su operación; una revisión posterior reconoce la fuente ya integrada. Cambiar el contenido de una referencia retenida por huella exige revisión. El preflight está ligado mediante HMAC a la fuente, ficha principal, valores anteriores, identidad canónica y propuesta; al aplicar se reconsulta y se comprueban los valores actuales antes de escribir. No se cambió la validación global de otros comandos CRM.

## Trece unificaciones reversibles

El preflight inicial identificó 13 pares distintos, con 26 fichas originales; sus identificadores eran disjuntos de las 422 fichas ya integradas. Se habilitó explícitamente la opción «Unificar de forma reversible las fichas que comparten exactamente el teléfono». La revisión mostró 13 aptas, cero retenidas; los 13 recibos finales acreditan una integración y un vínculo reversible por entrada.

La operación usa el mecanismo existente crm_workspace.Merge, conserva las filas y conversaciones originales y puede separarse desde «Identidad y unificación reversible». Mantiene como principal una ficha avanzada; entre prospectos ordinarios, prioriza la que tiene conversación. No divide grupos previos ni oculta una ficha avanzada para integrar otro grupo. Se conserva el conjunto de intereses; no se mueve ni modifica el expediente académico. Las notas identifican la regla operativa del titular y los nombres originales, sin afirmar identidad legal por compartir número.

Los vínculos requieren autoridad reciente y confirmación explícita. Su firma incluye las fichas, grupos y contexto revisado; cambios de esas fichas obligan a revisar de nuevo. El aplicador nativo comprueba otra vez las condiciones del grupo. Una baja en cualquier identidad canónica continúa excluyendo el conjunto; no se concedieron ni renovaron autorizaciones. La unificación no crea mensajes o campañas, ni modifica trabajos de entrega inciertos, límites o cadencias.

## Incidencias y verificación

La primera integración se interrumpió después de 170 confirmadas por una respuesta tardía del servidor. Se retomó con la solicitud pendiente en memoria y los recibos durables, hasta completar las 422; no se repitieron altas ni notas ya confirmadas. Dos intentos del panel de unificación anterior fueron rechazados por versión global y no persistieron ningún vínculo. El nuevo camino valida el contexto de las fichas concretas, conservando la comparación de valores y los controles del unificador nativo.

Las confirmaciones de identidad se hicieron en el formulario nativo con la contraseña guardada, comprobando únicamente indicadores booleanos. El segundo campo no era correo y se dejó intacto; no se leyeron secretos. En una comprobación posterior del CRM, un teléfono que antes mostraba dos resultados pasó a uno, con dos registros vinculados y la opción nativa de separar el original.

La lectura final del lote completo, sin volver a aplicar integraciones, devolvió 435 fuentes «ya integradas; no se repite» y 14 retenidas. Se contrastaron las 449 referencias exactamente con las fuentes privadas y los recibos de 422 y 13. Los 435 identificadores principales son distintos; los 13 recibos de unificación coinciden con los candidatos originales. El JSON agregado de esta revisión registra su fecha UTC; no es un censo de etapas ni una garantía sobre entregas posteriores.

## Código, despliegue y documentación

Cambios funcionales 57e2faac y e2421cd9c, con merges normales que preservan ee75e680, c50eda0d y 0107d59c del trabajo concurrente. Rama de trabajo y deploy publicadas sin force; main intacta. El despliegue final 89bac614e8b816cfa36943ede88ee59815c58de7, Coolify xqrckivncjkvslmbomnlabrt, terminó con contenedor healthy y rolling update completado. El despliegue inicial cef805c001ab153a4a08fe2fc4c28d3f807f2d75, nr4afz3hghkwzkqbox1dcctl, también quedó sano antes de ejecutar las 422 integraciones. No se repitió un redeploy tras una interrupción ni se cancelaron despliegues concurrentes.

Validación: 65 pruebas backend focales, nueve frontend, TypeScript, ESLint focal, Ruff F/E9 y compilaciones general/workspace correctas. Las cuatro consultas de teléfono/grupos se validaron tras traducir a SQL de producción. La primera ampliación de pruebas no encontró pglast en la ruta; se usó la dependencia ya instalada y las verificaciones finales pasaron. Se conserva el aviso previo de chunks grandes; no se declara una suite global completa.

Recibos nominales, teléfonos, identificadores y notas únicamente en `.local/import-20261210`. Informe y JSON públicos agregados, sin datos personales. Graphify incluye este resultado separado de la memoria CRM y conserva el corte histórico de los 449 retenidos. El merge concurrente incorporó dos documentos SIIE nuevos y una actualización de P25: se extrajeron las nuevas fuentes y se releyó/reextrajo P25 completa, preservando el resto del fragmento, sin refrescar hashes a ciegas. El constructor offline incluye los cuatro archivos nuevos de implementación/pruebas; esos cambios documentales no requieren otro despliegue backend.
