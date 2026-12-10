# Reintento de corrección de once seguimientos SIIE - 10 de diciembre de 2026

El titular solicitó un nuevo intento sobre los once aspirantes existentes, incluyendo la información del asesor. Se usaron la URL y la credencial productiva ya configuradas, sin leer ni exportar la clave, sin SQL en SIIE y sin cambiar la aplicación o sus configuraciones.

## Resultado confirmado

Once PUT a los mismos IDs de seguimiento fueron aceptados con HTTP200 y comprobante validado; todos pasaron de revisión1 a revisión2. La lectura posterior de ficha e historial verificó los once en En Negociación (ID1), autor estable rinova, nombre de autor CRM RinovaPlus / Rinova y las observaciones enviadas. Estas contienen un resumen factual de las conversaciones revisadas y la referencia histórica del primer próximo contacto a ocho horas del primer envío registrado. Las asignaciones se reconsultaron en Rinova: las once conversaciones no tienen responsable humano asignado; no se inventó uno.

Se conservaron los IDs de aspirante, seguimiento, seguimiento CRM, oferta y período. No aumentó el número de entradas de historial de ninguna ficha; Bartender conserva su gestión nativa adicional. Cero altas de aspirante, cero seguimientos nuevos, cero reintentos automáticos y cero resultados inciertos. Diez personas conservan once combinaciones persona/programa, con Barismo y Bartender separados. No repetir estas once correcciones: ya están confirmadas en revisión2; cualquier corrección posterior exige lectura vigente y un UUID de operación nuevo.

La API expone autorCrmId y autorCrmNombre. No expone una operación o dos campos independientes para Asesor/Responsable del aspirante. Lo verificado como guardado es la autoría CRM y su identificación en Observacion; no se presenta como una asignación comprobada en otra entidad. No se envió Usuario; SIIE devuelve su origen técnico CRMRINOVAPLUS.

## Diferencia comprobada en el próximo contacto

Los once cuerpos enviaron proximoContacto como YYYY-MM-DD, conforme al contrato disponible, conservando ocurridoUtc del seguimiento original. El servidor aceptó la operación, pero la lectura devuelve 2026-12-09T00:00:00 para los once, diferente de las fechas enviadas. Por ejemplo, para el aspirante57973 se envió2026-12-07 y se leyó2026-12-09. El texto completo de fecha/hora solicitado sí quedó en Observacion, cuya igualdad exacta se verificó, pero eso no acredita el guardado en FechaProxSeguimiento/Hora.

SIIE debe revisar el mapeo DTO→parámetro SQL→columna y devolver el valor persistido. La API actual sólo documenta una fecha para proximoContacto; el instante completo de próximo contacto sigue pendiente del cambio de contrato ya especificado. No se altera ocurridoUtc para simular la hora futura, no se cambia el reloj y no se repiten once PUT ya confirmados para intentar forzar ese campo.

## Evidencia y alcance

El corte de comprobantes del backend es2026-12-10T15:38:24.207794+00:00 (10:38:24 Bogotá). Se conservaron operación, correlación, revisión, hash del cuerpo y verificaciones en el archivo privado .local/siie-assignment-refresh-20261210/retry-confirmed.json. No contiene token, documento, teléfono, correo ni nombre personal del aspirante. El recibo público es agregado; no se exportan las fichas o las conversaciones.

Los once rechazos409native_followup_changed del intento previo se conservan como historia. Este nuevo intento tuvo once aceptaciones; no se afirma por qué cambió el comportamiento del proveedor, porque no se inspeccionó su implementación. Un error local al copiar el recibo comprimido se corrigió antes de guardarlo; la segunda copia validó longitud, checksum de compresión y once registros, sin otra solicitud remota.

No hubo pruebas de código ni despliegues: la validación fue lectura posterior real de los datos escritos. El receptor y las campañas de Rinova permanecen intactos. No se reabrió el PDF.

Roadmap sin cambios: general93,62%; P0–P3 100%; P4 82,29%; P5–P6 100%; P7 82,29%; P8 95%; P9 93,75%; P10 95%; P11 72,50%; P12 auxiliar0% fuera del denominador.
