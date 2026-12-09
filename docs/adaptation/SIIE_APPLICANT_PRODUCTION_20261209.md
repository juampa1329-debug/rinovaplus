# Webhook de aspirantes: contrato de producción

9 de diciembre de 2026. Cambio acotado al receptor de aspirantes; sin altas nuevas en SIIE, reenvío de eventos reales, cambios del token ni activación de otras escrituras.

## Contrato

- URL conservada: `POST https://app.rinovaplus.com/hooks/siie/aspirantes/v1`.
- `Content-Type: application/json` y `Authorization: Bearer <token dedicado actual>`; sin secreto en URL. Se conserva `SIIE_APPLICANTS_WEBHOOK_TOKEN`, sin rotación ni exportación.
- Producción debe enviar exactamente `environment: "production"`. Test conserva `environment: "test"`. No se aceptan alias como `prod` o `Produccion`.
- `schema_version: "siie-aspirantes-v1"`, `event_type: "applicant.created"`, `event_id` UUID y `occurred_at` ISO 8601 con zona horaria.
- Los trece campos de `data` siguen presentes: `Id_Aspirante`, `Id_DocAspirante`, `TipoId`, `NombreAspirante`, `PrimerApellido`, `SegundoApellido`, `Telefono`, `Celular`, `Mail`, `Id_PrgOfrecido`, `Cnfrmdo`, `Id_Periodo`, `Interna`.
- `PrimerApellido`, `SegundoApellido`, `Telefono`, `Celular`, `Mail`, `Cnfrmdo` e `Interna` conservan la aceptación de `null` y `""`. Al guardar/consultar, las cadenas vacías se representan como dato ausente. No se inventa un apellido. Documento/teléfonos permanecen como texto; IDs como enteros nativos.

El backend admite el ambiente correspondiente a su origen SIIE configurado: `https://siieplus.online/SIIEWEBPLUS/` para producción y `https://siieplus.online/SIIEWebPlusTest/` para Test. Las mayúsculas del path no cambian el ámbito. Un evento de otro ambiente se rechaza con HTTP 409 `siie_applicant_webhook_environment_mismatch`, antes de almacenar datos.

Tras confirmar la transacción devuelve HTTP 200, conservando estas cuatro propiedades:

```json
{
  "received": true,
  "duplicate": false,
  "event_id": "<UUID original del emisor>",
  "idAspirante": 451
}
```

El ejemplo usa un ID sintético. Un reintento idéntico conserva cuerpo y `event_id` y devuelve `duplicate: true`. Un `event_id` cuyo contenido cambia devuelve 409; otro evento idéntico del mismo aspirante no crea otro vínculo. Una modificación del contenido del aspirante ya recibido también conserva el conflicto 409: esta entrada sigue siendo `applicant.created`, no una actualización silenciosa.

## Separación y compatibilidad

Los vínculos de aspirante y los recibos de evento usan namespaces distintos para Test y producción. El mismo `Id_Aspirante` o `event_id` en ambos ambientes no comparte un registro. Los antiguos vínculos de Test conservan sus claves y sus recibos sin migración ni reescritura de huellas. La compatibilidad con los recibos antiguos se comprueba exclusivamente bajo Test y con un vínculo de ese namespace.

La consulta de recibos filtra el ambiente en SQL antes de paginar; una página de producción no muestra metadatos de Test. Los registros históricos sin etiqueta de ambiente pertenecen al receptor anterior, que sólo aceptaba Test. Se conservan los permisos de CRM para lista y detalle. La interfaz identifica el ambiente activo.

## Recuperación

Antes de publicar, la consulta de sólo lectura del 9 de diciembre a las 09:33:54 de Bogotá no encontró recibos para ninguno de los cinco IDs solicitados, ni en producción ni bajo sus referencias de Test. La evidencia nominal queda privada en `.local/siie-applicant-production-20261209/receipt-check.json`. Es una comprobación del almacén de este receptor, no de todas las tablas o integraciones de SIIE.

SIIE debe recuperar exclusivamente la entrega del evento del aspirante ya existente, conservando su ID, oferta, período y `event_id`; no volver a llamar al alta ni volver a crear aspirantes. Ante timeout/429/5xx, conservar el evento y aplicar espera progresiva. No confirmar entrega ante 409/422 sin resolver primero ambiente o contrato. Rinova no reenvía los cinco eventos en este trabajo.

## Incidencia de asesor y estado de las once solicitudes anteriores

El propietario confirma que no quedaron grabados. La aceptación de `RecibirPreinscripcion` no acreditaba la persistencia de `Asesor`, `Responsable` o `Estado`: esos campos adicionales no figuran en su contrato legacy y las respuestas no los confirmaban. Esta habilitación del webhook no los corrige retroactivamente; tampoco los añade a los trece campos del evento.

Para el estado de seguimiento, el contrato disponible define `Seguimientos.aspx` con `idEstadoSeguimiento`, `idAspirante`, `idPeriodo`, operación/revisión y autor CRM (`autorCrmId`, `autorCrmNombre`). El usuario nativo `CRMRINOVAPLUS` y el asesor de origen son conceptos separados. Para asignar un asesor/responsable al aspirante se necesita confirmar la operación y el ID nativo que SIIE persiste, sin inventar nombres de campos ni mapear «Calificación» o «Seguimiento» a un estado académico arbitrario. No se repiten altas para corregir esa incidencia.

## Validación

77 pruebas backend focalizadas y 12 frontend pasan, incluidos aislamiento con el mismo ID en ambos ambientes, reintento histórico Test, vacíos, conflictos, ACK, autenticación y paginación filtrada. TypeScript y ESLint focal pasan. La primera preparación de pytest no pudo usar el temporal del sistema; se cambió a un directorio aislado del workspace. La siguiente detectó dependencias auxiliares ausentes y un fixture SQL incompleto; se corrigieron antes del resultado final. No se declara suite global ni aceptación institucional nueva.

Publicación comprobada: revisión `a633691553df3c18302fead92c9c2261324dda44`. Backend Coolify `dctfll4c11pos546tjunfkvo`, Success, duración 5m49s; frontend `6beameuc3mg8xa1cdgbpqmsu`, Success, duración 1m18s. Se respetó el período de salud configurado de 240 segundos; no se modificaron variables ni otras aplicaciones.

La comprobación pública posterior del backend nuevo, a las 09:48:52 de Bogotá (hora informada por el servidor), devolvió HTTP 403 sin token y HTTP 422 `siie_applicant_webhook_invalid_event` con el token existente y cuerpo vacío. Esto verifica la autenticación y que se retiró la restricción Test; no es un evento aceptado ni una creación de prueba. Durante la transición hubo un 404 del contenedor anterior seguido por un 422 del nuevo; se esperó al Success y se repitieron únicamente estas comprobaciones sin evento real. Los hashes normalizados de los dos módulos backend desplegados coinciden con los de las fuentes probadas.

La consulta final de sólo lectura del mismo corte volvió a encontrar cero recibos para los cinco IDs solicitados, tanto bajo producción como Test. La consulta paginada de producción también funcionó en PostgreSQL y devolvió cero filas. El equipo SIIE puede recuperar la entrega de esos eventos conservando los aspirantes existentes. Este trabajo no envió sus eventos ni creó aspirantes. La persistencia y el ACK 200 de un evento real recuperado quedan por observar durante esa entrega; el contrato 200 y la deduplicación están comprobados con pruebas sintéticas locales.

Continuidad: [tarea](../../tasks/siie-applicant-production-20261209.json) y [grafo estático de las cinco fuentes](../../graphify-out/siie-applicant-production-20261209/graph.json). El grafo conserva hashes LF y relaciones de este cambio; no sustituye los recibos operativos ni modifica grafos congelados o la aceptación del roadmap.
