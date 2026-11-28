# SIIE: diagnóstico mínimo de rechazos del webhook — 28 de noviembre de 2026

## Solicitud y límite de la evidencia anterior

El titular solicita identificar únicamente la ruta y el código del validador de una inscripción de Test rechazada con HTTP422. Los valores recibidos, cuerpo, datos personales, claves, firmas e identificadores no forman parte de esta evidencia pública. La consulta nativa de logs filtrada a SIIE no mostró ese detalle; la revisión del código de la versión desplegada confirmó que se descartaba al convertir cualquier fallo de validación a `siie_webhook_invalid_event`. La búsqueda acotada no acredita un censo de todos los logs, pero esa captura del código explica por qué no puede recuperarse retrospectivamente la ruta desde el error genérico.

La reproducción local anterior del objeto enmascarado, con teléfono y correo sintéticos de formato válido y la misma longitud, produjo `occurred_at` / `value_error` al aplicar la regla de fecha futura. Esto es evidencia de una reproducción en ese momento, no el log del último intento comunicado ni una validación de los valores reales de teléfono y correo. El validador depende del reloj: una misma fecha puede dejar de ser futura más tarde. No se asigna retrospectivamente esa causa a un intento diferente sólo por compartir HTTP422.

## Cambio y protección de datos

8eb7c22 añade `siie_webhook_invalid_field field=<ruta> code=<código>` únicamente después de verificar la firma de la petición. La respuesta externa sigue siendo HTTP422 con `{"detail":"siie_webhook_invalid_event"}`. Ni la firma, su tolerancia de300segundos, el esquema, la fecha máxima futura de5minutos, la idempotencia, las referencias, los límites ni la condición de confirmar almacenamiento antes del acuse se amplían.

Las rutas proceden exclusivamente de los nombres estáticos de Event/Person y del índice válido0–17 de `documentos`. Nombres desconocidos se representan por `$` o `persona.$`: una clave inventada podría contener datos privados o instrucciones de log, por eso no se copia. Sólo se emiten códigos de una lista fija; los demás se convierten a `invalid_field`. Nunca se registra el error completo, `msg`, `ctx`, `input`, valor, excepción textual, UUID de evento, documento o identidad. Se limita a16errores por petición; no se incluyen valores ni conteos de datos del formulario.

JSON malformado, claves duplicadas y constantes no finitas se diagnostican como `$` / `invalid_json`. Las referencias adicionales nulas exigidas por el tipo de evento se diagnostican con la ruta estática correspondiente y `missing_reference`; mantienen el mismo rechazo externo de antes. Esos códigos sirven para localizar el problema, no acreditan un registro aceptado.

## Verificación

108 pruebas focalizadas pasan, incluidas14nuevas del diagnóstico: rutas exactas, índices de lista, tipos, referencia nula, correo/teléfono inválidos, fecha futura, claves duplicadas, nombres desconocidos, volumen acotado y ausencia de diagnóstico de campos antes de autenticar la firma. Se conserva el cuerpo HTTP422 exacto y no se accede a almacenamiento para eventos inválidos. La selección incluye firma, inscripción, deduplicación y piloto financiero. Ruff E9/F y diff check pasan. No cambió frontend y no se repite su suite por este cambio exclusivo del backend; no se afirma suite completa ni prueba conjunta remota aceptada.

Los cambios productivos concurrentes de seguimientos y contención se incorporaron por fast-forward hasta25681d5 antes de este cambio; permanecen intactos. El esquema entregado al desarrollador es una extracción separada y no autoriza otra inscripción, reactivar escrituras financieras, fabricar eventos ni repetir un POST incierto.

## Publicación y siguiente comprobación

Despliegue de8eb7c22 verificado: backend `x2oghhfgs3956ynyvhrjhwhu`, saludable 2026-11-28T17:22:13Z, rollout completo 2026-11-28T17:22:21Z. Frontend automático sin cambios de interfaz: sin cambios de código de interfaz. Detalle en `artifacts/live/siie-validation-diagnostics-20261128.json`. No se envió un evento firmado desde este equipo ni se leyó el secreto para generar uno.

El diagnóstico nuevo no reconstruye fallos históricos. SIIE debe corregir los datos desde su fuente y revisar/reintentar el mismo evento autorizado de la inscripción existente, con firma y timestamp nuevos, sin otra inscripción. Si vuelve a haber422, el operador de RinovaPlus podrá comunicar sólo ruta y código del nuevo intento. Si llega200, corroborar los cuatro IDs y documento en Test, revisar vínculo con el remitente auténtico y obtener elección expresa de plan antes del flujo de volante/PDF. No hay todavía nuevo acuse200, PDF ni entrega financiera acreditados por esta intervención.

Grafo offline de fuentes y AST actualizado sin nominales ni valores recibidos, separado de memoria CRM. P23 conserva0/9 y las demás aceptaciones no cambian. Sin DDL, seeds, servicios, nuevos modelos, mensajes manuales, operaciones SIIE de negocio, pagos, nuevas autorizaciones de promoción, correo o apagado.
