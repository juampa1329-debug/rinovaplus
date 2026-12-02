# Orientación financiera compartida · 2 de diciembre de 2026

Estado: implementación, regresión focalizada y despliegue del backend completados y comprobados en Coolify. No activa SIIE Producción ni amplía los permisos de los pilotos.

## Problema y resultado

Una consulta sobre dónde pagar un volante y qué hacer después quedó sin respuesta. El diagnóstico nativo del 1 de diciembre, 15:17:54 Bogotá, mostró OpenRouter/Flash completado y `gemini_handoff`: derivación a Humano, tarea prioritaria y cero respuesta de ese turno. La captura muestra un documento Test. No se atribuye el caso a truncación o rechazo del canal. Referencias nominales sólo en el protocolo privado.

El procedimiento común ahora distingue orientación —banco, volante y pasos posteriores— de confirmar/conciliar pagos, modificar planes, devoluciones, excepciones o solicitar una persona. La orientación utiliza los medios institucionales revisados, sin reiniciar la venta ni depender de que la etapa CRM haya cambiado desde Seguimiento.

El backend reconoce únicamente consultas procedimentales claras del turno privado completo. Si el modelo deriva una de ellas con respuesta vacía, emite orientación fija por la cola habitual. Esas consultas no pueden activar herramientas financieras aunque el modelo las solicite. Si el trámite autorizado indica Test, sustituye incluso instrucciones bancarias generadas por el aviso de no pagar. Sin trámite verificado, la advertencia es condicional: no se infiere entorno de la configuración global, un número, una cita o una afirmación del cliente.

Las consultas de verificación y las peticiones de una persona mantienen su derivación y tarea existentes; no se convierten en una respuesta que apruebe el pago. Los controles de Humano, No contactar, identidad, cuenta, historial, lease y ventana de envío se conservan. Tampoco se sobreescribe una espera permitida. No se reabre ningún turno antiguo ni se reenvía un PDF para validar este cambio.

## Información aprobada por el titular

- Banco: **Davivienda**. Puntos indicados en Santa Marta: **Centro Comercial Buenavista** y **Centro Comercial Las Olas**; no se suministraron horarios o direcciones precisas.
- El titular confirmó después que **el volante oficial ya contiene los datos necesarios para pagar en el banco**. La IA debe orientar a llevarlo a Davivienda; no pedir ni enumerar cuenta, convenio o NIT, ni dejar esos datos como requisito pendiente para pagar.
- Se conservan las opciones ya revisadas: tarjeta en Admisiones, Avenida del Libertador #13-45, frente a la Registraduría; sin Addi ni Sistecrédito.
- Después del pago, conservar el comprobante. La validación corresponde a Tesorería; el canal concreto para reportarlo, si se exige un envío, aún debe definirse. No inventar que ya se recibió/concilió ni que existe un canal de reporte aprobado.
- Un volante Test no debe pagarse. Emitir o descargar un PDF no confirma pago ni matrícula.

## Integración en los agentes

La política institucional común alcanza al orientador, especialistas y borradores/simuladores. La skill nativa CRM `pricing` incluye las ramas banco/volante/pospago/Test/revisión; las menciones de banco y volante la seleccionan. Paquete comercial v9, misma biblioteca de 37 recursos y manifiesto de hashes actualizado sólo para `pricing`. No se instalaron conectores ejecutables ni se concedieron permisos mediante una skill.

La guía `pricing` quedó en **2.855 caracteres**, frente a **2.938** del original. Se mantuvieron sus reglas de tarifas, calendario, abono mayor y reajuste por Tesorería; no se aumentaron los límites de guías ni de contexto. Se separaron los hechos bancarios de las instrucciones de conducta para evitar repetir el procedimiento dentro de las fuentes.

El contexto de herramientas autorizado aporta sólo la etiqueta de entorno adicional; mantiene la comprobación del grant y remitente antes de construirlo. No se añaden consultas SIIE, generación de volante, pago, identificadores personales ni permisos nuevos por responder una duda bancaria. La respuesta de respaldo queda marcada en el registro de la operación.

## Verificación y límites

**549 pruebas focalizadas pasaron, 1 caso excluido tras corroborar su fallo previo.** Incluyen 50 casos nuevos de preguntas procedimentales, consultas mixtas pendientes, confirmación/excepciones, persona solicitada, Test, contexto desconocido, prompts comunes y worker real con proveedores simulados. Se comprueba que las etiquetas de herramienta incorrectas no ejecutan operaciones y que cambios de control/historial impiden enviar. Ruff E9/F pasa. No hubo inferencias pagadas, envíos a contactos ni operaciones SIIE en esta regresión.

La ampliación inicial de `pricing` excedió el máximo en tres simulaciones; se compactó y esos casos pasaron, conservando las guías completas. El primer arnés del worker también requería ajustar su expectativa al texto de respaldo; quedó corregido.

`test_program_context_budget.py::test_large_comparisons_keep_selected_financing_whole_and_mark_omissions` falla por `admissions_context_limit` / 413 tanto antes como después de este cambio. Se ejecutó aisladamente contra el backend original de `64ae397` exportado con `git archive`: `system_chars=27506`, `evidence_chars=23649`; el límite es de 40.000 para ese caso. No se declara la suite global verde ni se aumenta ese límite para ocultarlo. Queda un pendiente separado de comparación extensa; las pruebas restantes de ese archivo pasan.

Se integró por avance directo **15c6a2a2**, editor de nombres de canales publicado por otro colaborador. Sus archivos de interfaz, pruebas e informe se conservan sin reescribir. La referencia interna de Codex que dificulta `git fetch` no se borró; se verificaron el commit remoto objetivo, su ancestro y la ausencia de objetos faltantes antes de integrarlo.

## Publicación verificada

Commit `c2cb9926c2bd8c64aa13c23d3f094f0dff17bab2` publicado en `codex/siie-preicfes-agent` y `deploy/coolify-rinovaplus`, conservando `15c6a2a2`; `main` intacta. Tras integrar, se repitió la regresión: 549 aprobadas, 1 excluida, 2,47 s; Ruff E9/F aprobado.

Despliegue nativo Coolify `xd4vj5bttzezsudpbmzpor7v`: Finished / Success, inicio 2 de diciembre a las 14:51:41 UTC. Contenedor del commit correcto `healthy` a las 14:55:59 UTC, `/health/ready` devolvió `ready`, scope `postgres_deployment`, código de salida 0; sustitución del contenedor anterior completada a las 14:56:05 UTC. Sólo se redesplegó el backend de este cambio. No se envió un mensaje real nuevo ni se reprodujo un turno histórico como prueba del despliegue.

## Alcance conservado

P25 permanece 22/32 operaciones observadas y 2/8 criterios, con sus bloqueos de SIIE/Rinova pendientes. P26 sigue 0/8 y sin activar Producción. Este cambio mejora la orientación de conversaciones; no generaliza la preparación, identidad, asignación o emisión de trámites. Sin DDL, seeds, cambios de modelos, precios, fechas, consentimiento o configuración de escrituras. No se enviaron mensajes ni se repitieron operaciones de contactos históricos.

La [evidencia estructurada](../../artifacts/live/financial-orientation-20261202.json) y el grafo documental aislado registran este alcance; no constituyen memoria del CRM ni aceptación comercial universal.
