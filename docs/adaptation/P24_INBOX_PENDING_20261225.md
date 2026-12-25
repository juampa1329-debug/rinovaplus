# P24 · Campañas sin respuesta en la bandeja — 25 de diciembre de 2026

El historial examinado de Producción contiene 17 cancelaciones por tiempo de espera en el filtro de campañas pendientes. La consulta de comentarios comparte la llamada en Python. La firma de la sentencia permitió distinguirlas. Dos comparaciones de sólo lectura en instantáneas consistentes de PostgreSQL devolvieron los mismos 3.177 identificadores en ambas versiones. Las parejas midieron 102,7 → 75,9 y 100,3 → 75,7 ms en ejecuciones normales. En EXPLAIN se observaron 87.155 → 9.218 accesos a bloques compartidos. Las mediciones corresponden al filtro y excluyen navegador y red.

```mermaid
flowchart LR
  A[Intentos de campaña] --> B[Conversaciones con salidas de campaña]
  C[Mensajes entrantes] --> D[Conversaciones con respuesta]
  B --> E[EXCEPT]
  D --> E
  E --> F[Pendientes únicos excluidos de la bandeja]
  F --> G[Conteo y página autorizados]
```

La operación usa la misma instantánea, mantiene el cruce por institución y trabajo de envío y elimina duplicados. Al recibir una entrada, el chat se libera en la lectura siguiente. El filtro de comentarios, los permisos, la paginación y el límite de ocho segundos conservan sus reglas.

En PostgreSQL local, 70.086 mensajes y 1.200 intentos repetidos dieron igualdad exacta en 144 lecturas repartidas entre ambas versiones con 1, 5, 10 y 20 conexiones. Con 20, el p95 del filtro pasó de 107,15 y 118,44 ms a 52,16 y 49,06 ms en dos rondas por versión.

La prueba independiente de la aplicación con p24_load_rehearsal, 4.500 conversaciones y 54.000 mensajes ficticios completó 360 solicitudes mixtas y 20 lecturas con un escritor bloqueado. Cero errores, cero envíos a proveedores y 900 chats en Humano conservados. El p95 de la bandeja con 20 usuarios fue de 529 ms en el ensayo mixto. Esta prueba mide la aplicación y PostgreSQL y excluye la red externa. El CRM llegó a 8,4 s en ese lote y merece una revisión aparte.

Regresión de bandeja y P24 en el entorno local con PostgreSQL habilitado para membresía: 292 aprobadas y 9 omitidas. En la comparación adicional de CRM hubo 5 aprobadas y 4 agotamientos al ejecutar la referencia histórica de búsqueda vacía. Las 9 comparaciones pasaron dando 45 segundos únicamente a la referencia antigua en la base desechable.

Pendiente observar las cancelaciones durante un pico real tras el despliegue. Si se requiere revertir, basta revertir el cambio de consulta y redesplegar el backend. P24 continúa abierta.

## Filtro explícito de Remarketing

La verificación en el navegador encontró un segundo límite en el conteo de Remarketing. La sentencia de listing agotó 8 s al comprobar cada conversación frente a los intentos y eventos de campañas. PostgreSQL ahora junta los mensajes vinculados por institución y cola con UNION ALL y comprueba pertenencia con IN. La vista de pendientes exige que falte una entrada posterior al envío. El conteo y la página usan la misma condición y los resultados ya filtrados llevan la marca de origen sin repetir la consulta. Se mantienen los perfiles sin eventos nativos.

En lectura acotada en el servidor, el conteo propuesto de pendientes devolvió 4.914 en 407,3 ms. En la base desechable con 70.086 mensajes, ambas vistas coincidieron con un cálculo independiente basado en secuencias máximas. Con 20 conexiones, p95 de 175 ms en pendientes y 184 ms en todos los orígenes. Una segunda prueba HTTP de ocho vistas de bandeja, usando la herramienta local con la lista de rutas ampliada en memoria, completó 576 solicitudes y otras 20 con un escritor activo, cero errores, p95 mixto de 539 ms con 20 usuarios. El conjunto ampliado de regresión pasó 574 pruebas con 9 omitidas y la última revisión focal pasó 95, incluidas las comparaciones del listado autenticado y los reintentos.
