# SIIE · Política temporal por ambiente — 4 de diciembre de 2026

Estado: implementación y pruebas locales aprobadas; configuración preparada en Coolify, sin guardar. Despliegue y GET posteriores pendientes. No se declara activa una variable preparada ni suficiente agregarla sin publicar el código.

## Configuración exacta

El backend actual utiliza `https://siieplus.online/SIIEWebPlusTest/`. La variable nueva se configura como JSON literal, disponible en Runtime y no en Build time:

```text
SIIE_TEMPORAL_POLICIES={"https://siieplus.online/SIIEWebPlusTest/":"ignore_remote_clock"}
```

El nombre «Production» en la lista de variables de Coolify corresponde al despliegue de RinovaPlus; la excepción de este JSON corresponde exclusivamente a **SIIE Test**. No habilita SIIE Producción, sus escrituras, un piloto financiero ni la pasarela.

La coincidencia utiliza la URL completa y exacta, incluidos mayúsculas de la carpeta y barra final. No se hereda por host, prefijo o subcarpeta. Los ambientes sin entrada mantienen `strict`; también puede declararse `strict` explícitamente. Un JSON incorrecto, entradas duplicadas, modos desconocidos o una URL sin barra final se rechazan con `siie_temporal_policy_invalid`. No hay fecha de vencimiento, TTL, tarea de restauración ni reactivación automática.

## Omisiones y controles conservados

| Control | `strict` | `ignore_remote_clock` |
|---|---|---|
| Antigüedad/adelanto de `generated_at` | Ventana vigente de 24 horas | Se omite la comparación contra Rinova |
| `occurred_at` futuro | Hasta cinco minutos de adelanto | Se omite el rechazo por futuro |
| Timestamp HMAC | Ventana de ±300 segundos | Se omite sólo la ventana |
| Firma HMAC | Timestamp textual original + cuerpo crudo original, dominio y clave vigentes | Igual, obligatoria en modo HMAC |
| Autenticación por token | Token actual y comparación constante | Igual; no se cambia al otro modo |
| Fechas | Formato válido y zona horaria obligatoria | Igual |
| Recibos/orden | `event_id` persistente, conflicto de contenido y `sequence` | Igual |
| Vínculos, cotizaciones/planes y sesiones | Vencimiento/autorización vigentes | Igual |

No se cambia el reloj de SIIE ni se restan horas a sus datos. `generated_at` se devuelve intacto. `occurred_at` conserva la normalización ISO a UTC que ya tenía el modelo: conserva el instante declarado y no compensa desfases del reloj; no se modifica el cuerpo original usado para la firma. El digest semántico del evento conserva su contrato anterior, por lo que un reintento con distinto espaciado sigue siendo el mismo evento.

La antigua tolerancia fija de tres horas para eventos autenticados por token se sustituye por esta configuración explícita. Una credencial válida por sí sola no otorga la excepción a un ambiente no declarado. La política se captura junto al ambiente del GET; cambiar una URL durante la recepción de su respuesta no aplica la política de otro destino. No cambia el fingerprint del ambiente ni migra trabajos pendientes.

## Implementación

- `siie_temporal.py`: interpreta y valida el mapa, con límites de tamaño y entradas; no guarda fechas de expiración ni realiza llamadas externas.
- `siie_api.py`: captura la política de la URL del GET y omite sólo la comparación temporal de metadatos comerciales. Identidad, período, esquema, calidad de datos, credenciales y allowlist siguen vigentes. El estado del API expone el nombre de la política, sin secretos.
- `siie_webhook.py`: verifica credenciales y firma sobre los bytes originales, decide exclusivamente la ventana y entrega la misma política al validador de fecha. La persistencia cifrada, conflicto por `event_id`, orden por `sequence`, transacciones y confirmación tras commit no se modifican.
- No se modifica `siie_preicfes_client.future`, las comprobaciones de expiración de vínculos/cotizaciones, el control de sesiones o la autoridad del chat.

## Pruebas aisladas

**628 pruebas aprobadas** de todos los módulos SIIE y guardas de autenticación; incluye las nuevas y el caso PostgreSQL. No es la suite global de RinovaPlus. Ruff E9/F y diffcheck aprobados.

Se comprobaron fechas de metadatos a ±730 días, eventos a +900 días y timestamps HMAC a ±un año. Se aceptan sólo bajo la excepción exacta. En `strict` se conservan los rechazos y el límite HMAC exacto existente. No se aceptan fechas sin zona, formatos inválidos, claves o firmas incorrectas, otro cuerpo, otro timestamp, períodos/identidades diferentes ni una respuesta 401/403 de SIIE. No hay reintento con otra credencial.

PostgreSQL desechable de 155 tablas, rol de runtime sin privilegios: dos instancias de Ingress y conexiones independientes, recibos y enlace cifrados reales. El evento futuro válido se guardó una vez; su duplicado, con otro espaciado y firma recalculada, devolvió `duplicate=true` y revisión 1. Cambiar contenido del mismo `event_id` se rechazó. Un evento nuevo de secuencia 9 posterior al de secuencia 10 quedó `stale_ignored` y no alteró el snapshot. El duplicado de éste tampoco se reprocesó. Firma incorrecta no guardó recibo. Cero contactos nuevos y cero SendJobs en esa prueba. No hubo red hacia SIIE.

## Activación y comprobación nativa pendiente

1. Guardar únicamente el JSON anterior en Runtime del backend que atiende `/hooks/siie/v1`, con las credenciales actuales intactas.
2. Publicar el código, redesplegar el backend y comprobar salud del contenedor nuevo. Ese reinicio renueva los procesos del API y sus workers; no basta reiniciar el frontend.
3. Comprobar en el proceso instalado la URL exacta y el modo efectivo, sin imprimir claves ni tokens.
4. Repetir GET existentes de catálogos/detalle, conservando las fechas originales y verificando acceso con la clave actual. Las pruebas de firmas y duplicados son aisladas: no se enviarán eventos ficticios al receptor real para aumentar cobertura.
5. Registrar el resultado real y actualizar procedencia/roadmap. Si un GET requiere un vínculo vencido, se informará ese vencimiento; no se renovará ni se emitirá un volante para eludirlo.

El código y JSON están listos para revisión. La política del control del navegador exige confirmación puntual antes de activar esta omisión de un control temporal de seguridad. Esa confirmación no amplía permisos financieros.

## Alcance y antecedentes

Esta instrucción sustituye la propuesta de corregir/sincronizar el reloj de SIIE del apartado P25-S04 del informe anterior. La calidad de formato/zona sigue siendo obligatoria; la codificación de la etiqueta de Beca es otro pendiente independiente. P25 conserva 22/32 operaciones con caso nativo y 2/8 aceptaciones; P26 conserva 0/8. No hay nueva inscripción, asignación, emisión, pago, Moodle, envío al contacto, cambio de precios/modelos, DDL o apagado.
