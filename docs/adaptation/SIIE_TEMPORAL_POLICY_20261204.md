# SIIE · Política temporal por ambiente — 4 de diciembre de 2026

Estado: **activa en SIIE Test y comprobada después del rollout**. Variable guardada en Runtime y código publicado; backend `0f88790f` (implementación `f7fa56e4`) Finished/Success, saludable el 4 de diciembre a las **23:15:11 UTC (18:15:11 Bogotá)**, rollout terminado23:15:18UTC. Los procesos se reiniciaron en el nuevo contenedor. No bastó agregar la variable: se comprobó la política efectiva del código instalado.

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

## Activación y comprobación nativa

El titular confirmó guardar el JSON y redesplegar. Coolify guardó la variable literal en Runtime, con Build time apagado. Las credenciales no se editaron. El módulo instalado tiene SHA-256 `26079399491f29901239d144708862161e78c0c8b0073e4716ab7bdabd7981f2`, cotejado con el repositorio. Tanto el selector de política como `siie_api.status()` informaron `ignore_remote_clock` para la URL exacta de Test. La URL `https://siieplus.online/SIIEWEBPLUS/` sin excepción devolvió `strict`. La autenticación actual siguió siendo `shared_token`, con credencial configurada.

Después del cierre del rollout se ejecutaron las lecturas existentes desde el mismo contenedor y los clientes de Rinova, con la clave actual:

| GET existente | Resultado posterior al rollout | Duración |
|---|---|---:|
| `Periodos.aspx` | Contrato aceptado, 1 registro, read-only y sin guardar | 287,2 ms |
| `Commercial/Programs.aspx`, período existente129 | Contrato aceptado, 25 registros, read-only y sin guardar | 239,2 ms |
| `Commercial/Offer.aspx`, oferta existente1211-n1 | Detalle aceptado, read-only y sin guardar | 245,4 ms |

El catálogo conservó `generated_at=2026-12-05T02:16:52.3900430Z` y el detalle `2026-12-05T02:16:52.6293788Z`, con el proceso de Rinova registrando su consulta alrededor de23:16:56UTC del4de diciembre. Se aceptaron sin corregir el reloj de origen ni restarles horas. Tres lecturas previas a finalizar el healthcheck también fueron aceptadas; sus resultados se conservan por separado, no se presentan como la comprobación posterior al rollout. Total diagnóstico: seis GET y cero POST.

En un proceso diagnóstico independiente dentro del contenedor nuevo se verificaron también los validadores instalados, **sin llamar a Ingress ni escribir recibos**: metadatos/evento sintético900días adelante aceptados sin alteración; expiración financiera pasada rechazada; token actual aceptado y token incorrecto rechazado403; HMAC con timestamp original adelantado un año aceptado y tres alteraciones de firma/cuerpo/timestamp rechazadas403. Los ejemplos fueron sintéticos y las claves/firma/cuerpos no se imprimieron. La persistencia de duplicados y orden por secuencia se acredita con PostgreSQL aislado de la corrida de628pruebas, no con eventos ficticios al receptor real.

No hubo cambios de código adicionales durante esta activación; se conservaron las pruebas ya aprobadas y se comprobó el código desplegado. No se renovaron vínculos ni se habilitaron herramientas/escrituras financieras o la pasarela. Ninguna lectura creó una inscripción, asignación, emisión, pago o mensaje. La omisión permanecerá mientras exista la entrada exacta en la variable; no hay tarea que reactive automáticamente los controles.

## Alcance y antecedentes

Esta instrucción sustituye la propuesta de corregir/sincronizar el reloj de SIIE del apartado P25-S04 del informe anterior. La calidad de formato/zona sigue siendo obligatoria; la codificación de la etiqueta de Beca es otro pendiente independiente. P25 conserva 22/32 operaciones con caso nativo y 2/8 aceptaciones; P26 conserva 0/8. No hay nueva inscripción, asignación, emisión, pago, Moodle, envío al contacto, cambio de precios/modelos, DDL o apagado.
