# Piloto de continuidad y control Humano · 30 de noviembre de 2026

El titular autorizó un fallo controlado en un solo chat de prueba de WhatsApp. La condición inicial no contenía un envío incierto visible, por lo que una conversación normal no habría probado la rama de continuidad. Se añadió una preparación explícita y administrativa, separando la simulación del transporte real.

## Alcance del registro simulado

`7758876`, integrado en `f528684`, incorpora un panel nativo de Diagnósticos. Requiere permisos de administración y escritura del Inbox, reautenticación reciente, control Humano, conversación abierta, una sola identidad WhatsApp verificada y teléfono completo coincidente con el contacto y la identidad. Rechaza bajas y envíos activos. No altera credenciales, permisos ni configuración general.

La preparación crea un mensaje nuevo rotulado como prueba y una operación nueva. En una sola transacción convierte su trabajo en un estado terminal incierto, con un intento expresamente sintético y cero llamadas al proveedor. El trabajador nunca observa una versión enviable de ese registro. Los mensajes antiguos y las operaciones reales no se cambian ni se reintentan. Diagnósticos diferencia la simulación y sus contadores de los intentos de transporte.

La finalización exige el identificador exacto de ese registro, su marca, cuerpo, estado y contador sintéticos, sin identidad externa de envío, reserva o concesión. Conserva el mensaje y termina solamente la operación simulada. Un envío real queda protegido. La acción es idempotente mediante el identificador de operación existente.

## Comprobaciones

191 pruebas focalizadas de backend pasan, incluyendo las 17 del nuevo panel y las guardas de continuidad, contexto, despacho y control Humano. Son baterías con solapamiento: no se suman a las 90 iniciales. Pasan cuatro pruebas de frontend, tipos, ESLint de los archivos modificados, Ruff E9/F y la compilación institucional. El aviso histórico del bundle persiste; no se afirma una suite completa verde. Tras integrar documentación concurrente pasan 21 comprobaciones: 17 del piloto y cuatro de integridad del grafo.

La integración preservó la importación concurrente `0cc2f36`, sus datos agregados y ambos fragmentos documentales. Main sigue intacto. El ensayo real debe registrar por separado la preparación sintética, una entrada auténtica, la generación automática, sus entregas e intentos y la ausencia de respuesta en Humano. La instalación del panel no acredita por sí sola esos resultados.

## Estado del piloto

Coolify confirmó backend `ouufzhjxijmn17jswcqqjgwm` en `f528684`, Success en 262 segundos: saludable a las 17:28:03 UTC y actualización terminada a las 17:28:09 UTC. El frontend del mismo commit ya figuraba Success en 47 segundos; no se lanzó otro despliegue de interfaz. La primera consulta del panel coincidió con el backend anterior y no creó un registro; después del despliegue la recarga nativa permitió preparar el ensayo.

El panel confirmó una única preparación, tras reautenticación rutinaria, y cero llamadas a WhatsApp. Diagnósticos mostró «Simulación · Sin confirmar» y «1 intento sintético · 0 envíos a WhatsApp». El Inbox contenía un solo mensaje sintético. Se esperaron más de 60 segundos antes de activar IA únicamente en el chat autorizado. Se solicitó una entrada auténtica de PRE-ICFES al titular. Aún no se acredita la continuación automática real ni la comprobación negativa de Humano; faltan esas entradas y resultados.

P13, P19 y P21 iniciales, P22 técnico 3/5 y comercial 0/5, P23 0/9 y P24 aceptación 0/6 conservan sus estados. No se ejecutan operaciones de SIIE, pagos, correos o apagados durante este ensayo.

## Cambio de prioridad a Instagram

El titular pidió continuar las pruebas con Instagram antes de enviar la entrada del piloto de WhatsApp. Se devolvió el chat de prueba a Humano, se reconsultó ese control y se finalizó exclusivamente el registro simulado por el panel nativo. La confirmación visible indica que se conserva el registro y no se reenviará. Los mensajes reales anteriores permanecen intactos. No se acredita continuación automática ni prueba negativa de Humano por este cierre; el ensayo completo queda pendiente de entradas auténticas.
