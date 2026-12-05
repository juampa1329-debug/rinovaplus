# Importador Excel en producción y segundo corte de entregas — 05 diciembre 2026

Este registro complementa `WPP_RED_STRIPE_IMPORT_LAUNCH_20261205.md`; conserva el primer corte como histórico y no lo sustituye por una afirmación de entrega completa.

## Publicación y prueba nativa

El commit funcional `364ab750` se integró sin sobrescribir producción en `745a0afb61d8425f8f9e42bf8e746497d642ca72`. Ambos se publicaron por push normal a la rama de trabajo y a deploy/coolify-rinovaplus, sin force y sin modificar main. Un rechazo non-fast-forward inicial se resolvió integrando los cambios concurrentes; la consulta Git del remoto advirtió una referencia transitoria Codex corrupta, pero los objetos y la referencia de producción recibidos se verificaron e integraron. No se borraron referencias ni se relajaron verificaciones de seguridad.

Backend Coolify: trabajo `alpavkcpmgurgdbnzbs59cdn`, commit `745a0afb`, Finished. El contenedor nuevo confirmó healthy a las 17:47:05 UTC, retorno cero de `/health/ready`, `status:ready`, `scope:postgres_deployment`; rolling update terminado a las 17:47:12 UTC. Se respetó el periodo de inicio de 240 segundos; no se forzó un reinicio ni se redujo el healthcheck.

Frontend inicial: webhook `wnomid3dkpxvqf5c4motwkhh`, commit `745a0afb`, Success en 51 segundos. La aclaración de interfaz «si una persona no tiene nombre, puede pasar con teléfono válido y recibirá un saludo general» se publicó en `fc92342c52defc0179133bb9dafe2664049cfb00`: webhook `pqhujlq59f0e3nly8n50ja1r`, Success en 46 segundos y recurso Running. Esta última modificación es texto de interfaz, sin cambios en validación, consentimiento o mensajes.

Prueba nativa con el Excel real, sin otra alta:

1. Archivo .xlsx aceptado por el nuevo asistente visible en CRM.
2. Hoja SEGUIMIENTO WP, encabezado rojo 202, primera fila 203 y última 502.
3. Columnas propuestas y verificadas: nombre 1, teléfono 2, programa 3, observaciones 4; otras columnas no seleccionadas. Estado de origen predeterminado Pendiente de calificación, sin fechas de conversación inventadas.
4. «Revisar filas seleccionadas» produce las mismas 297 entradas y una tabla legible con nombre, teléfono, programa y motivo de revisión.
5. «Contrastar con CRM» devuelve 168 importados / 129 para revisión / cero listos. Los 297 tríos referencia–resultado–ID coinciden exactamente con el recibo de la primera importación. Botón de alta deshabilitado y cero botones de traspaso a campaña al tratarse sólo de una consulta; las campañas no se duplican.

No se repitió el alta ni se fabricaron contactos de prueba. El traspaso de fichas recién creadas a un borrador de campaña, la conservación de IDs al seleccionar cuenta, el saludo genérico y la exclusión de etapas avanzadas están cubiertos por las pruebas frontend; esta comprobación en producción se limitó a lectura, mapeo y contraste del lote existente.

## Segundo corte secuencial de las 29 campañas

Los 29 CSV nuevos contienen exactamente los mismos 168 teléfonos y destinatarios únicos de las selecciones preparadas. Auditoría terminada a las 18:02:12 UTC:

| Medida | Cantidad |
|---|---:|
| Intentos | 39 |
| Aceptados por Meta | 39 |
| Entregados, incluyendo leídos | 33 |
| Leídos | 2 |
| Respuestas atribuidas | 1 |
| Enviado sin entrega posterior observada | 4 |
| Fallidos después de aceptación | 2 |
| Preparados todavía sin intento | 129 |
| Resultados inciertos | 0 |
| Máximo de intentos por destinatario | 1 |

Los dos errores son `provider_delivery_failed`. Son fallos individuales posteriores a la aceptación, no evidencia de parada total del servidor. No hubo reintentos manuales ni replay de trabajos. Los workers autorizados continúan con cadencia 3.000/24h y 30 segundos. Una aceptación, una entrega y una lectura son eventos distintos; las 33 entregas incluyen las dos lecturas, y una respuesta sólo se cuenta cuando referencia el mensaje.

El listado consultado durante este segundo corte mostró 230 campañas totales, 25 borradores históricos, 23 actuales y 182 finalizadas. Cinco de las actuales corresponden a campañas anteriores; en ese listado había 18 campañas actuales y 11 concluidas del nuevo lote. Los estados y CSV son lecturas secuenciales mientras los workers siguen actuando; no un censo simultáneo. Completada no equivale a entrega a todas las personas.

Una consulta de exportación se interrumpió y se recuperó desde el mismo detalle de campaña, sólo lectura. No se volvió a activar ni preparar esa campaña. La recarga de aplicación inicialmente rechazada por revisión automática se realizó después de comprobar que el alta había terminado, su recibo estaba descargado y no existían formularios editables ni cambios por guardar; no queda una acción bloqueada.

Las 53 posibles coincidencias y los 76 casos sin ruta válida permanecen para revisión; los 32 contactos nuevos sin nombre sí forman parte de las campañas con saludo general. Se mantienen las exclusiones por bajas, avances, Humano y duplicados. No se atribuye a este trabajo la revisión individual del historial de esas 53 coincidencias.

Los recibos nominales y las exportaciones se guardan sólo en `.local/wpp-followup-20261205/`. El informe público y el grafo contienen únicamente cifras agregadas y procedencia. No se modificaron seguimientos históricos, precios, SIIE, modelos, matrícula, pagos, DDL ni semillas. Los pendientes y límites de aceptación de trabajos anteriores siguen vigentes.
