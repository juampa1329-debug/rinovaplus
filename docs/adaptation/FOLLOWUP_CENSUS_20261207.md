# Censo completo de cobertura de seguimientos WhatsApp — 7 de diciembre de 2026

## Alcance y evidencia

Orden del titular: revisar todos los chats, actualizar sus seguimientos según los últimos mensajes y utilizar Meta desde CBN 311 para conversaciones de 0202 y 4060, conservando bajas, avances, atención humana y deduplicación. El titular posteriormente ratificó activar las campañas de seguimiento para cada grupo.

El censo nativo recorrió todas las páginas hasta `next_cursor=null`: **4.833 rutas de WhatsApp y 4.831 fichas CRM distintas**. Incluye rutas con historial de mensajes, no todas las fichas vacías del CRM. Son rutas y fichas, no personas únicas acreditadas por teléfono. La revisión fue secuencial; el último lote corresponde al **07/12/2026 a las 13:40:33 de Bogotá**. No es una instantánea simultánea de toda la institución.

La exportación nativa completa se conserva exclusivamente en `.local/followup-census-20261207/census.csv`; contiene información privada y no se incorpora a Git ni al grafo. Su hash y los conteos agregados están en `artifacts/live/followup-census-20261207.json`.

## Clasificación al corte

| Grupo | Rutas |
|---|---:|
| Esperando respuesta del contacto | 2.918 |
| Nos corresponde responder | 139 |
| Avance confirmado: seguimiento específico | 180 |
| Seguimiento detenido: revisión de la ejecución anterior | 746 |
| Atención humana pendiente | 159 |
| Excluido de seguimiento comercial | 133 |
| Sin intercambio verificable | 533 |
| Secuencia terminada: no reiniciar | 12 |
| Envío pendiente o incierto: revisar antes de repetir | 12 |
| Trámite de estudiante declarado | 1 |

Una entrada auténtica posterior a la última salida confirmada se clasifica como respuesta pendiente nuestra. Ausencia de respuesta no acredita lectura. Una secuencia terminada no equivale a una baja, y una habilitación vencida no equivale a una nueva revocación.

## Remitente de destino CBN 311

De las 2.918 rutas esperando respuesta, **17** tenían ruta y habilitación presentes en el destino al consultar; esto no certifica elegibilidad final ni vigencia hasta el cierre de 60 horas. **2.522** tenían únicamente el bloqueo de habilitación del destino. Para los otros remitentes había **260** rutas faltantes sobre fichas existentes, **27** coincidencias con otra ficha y **92** casos sin teléfono verificable para cambiar de cuenta. Estos 2.918 casos son propuestas de clasificación, no mensajes enviados ni inscripciones acreditadas.

El censo no crea contactos, rutas, consentimientos, campañas ni mensajes. Antes de cualquier envío se deben volver a comprobar el contexto auténtico, el estado comercial, control humano, bajas, identidad, historial, consentimiento, cadencia y versiones aprobadas de Meta. Las coincidencias de otra ficha y los usuarios sin ruta numérica no se resuelven mediante nombres o números inventados.

## Comprobaciones y límites

Se corrigió el permiso inexistente `campaigns.read` por el permiso vigente `campaigns.manage`. La primera consulta de 24 rutas superó el tiempo de espera; los lotes se redujeron a cuatro y la consulta de enlaces de seguimientos se acotó al recibo correspondiente. El censo conservó sus páginas confirmadas y continuó hasta terminar, sin repetir escrituras.

La clasificación de conversaciones atendidas se amplió con `awaiting_reply`, sin confundir una respuesta breve con información académica completa. Los estudiantes actuales declarados quedan fuera de la reconciliación comercial. La preparación revisada de rutas reutiliza la misma ficha y conversación, exige evidencia actual y no registra consentimientos ni envía mensajes.

Este informe documenta el censo terminado. Las activaciones posteriores y sus recibos corresponden a un informe separado; no deben inferirse a partir de estos conteos. Graphify es una vista documental offline y no constituye autoridad de entrega ni memoria comercial del CRM.
