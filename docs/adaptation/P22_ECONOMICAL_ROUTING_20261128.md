# P22 · Selección económica por consulta · 28 de noviembre de 2026

El titular elige Flash para atención habitual, Sonnet para casos complejos y Haiku como respaldo, después de la [comparación con contexto completo](P22_FULL_CONTEXT_COST_20261128.md). Implementación `238f75c`; este corte documenta la comprobación y configuración nativa posteriores, sin atribuir aceptación comercial completa a pruebas técnicas.

`2d264f6` aclara también en el constructor de cada agente que el modelo habitual atiende los precios publicados en cualquier etapa y el complejo atiende objeciones/comparaciones. Los selectores heredados no indican un cambio manual del modelo guardado en cada perfil; decide la política central por consulta.

## Qué cambia

El modo optativo `turn_complexity` usa el modelo habitual en cualquier etapa CRM para saludos, información del programa, precios publicados y pasos normales de inscripción. Objeciones, comparaciones, reajustes financieros y contradicciones usan el complejo. El turno pendiente completo y la continuidad breve de una objeción cuentan; sin contexto de clasificación se conserva el complejo. La selección es determinista, no añade otra inferencia de clasificación. No acredita comprensión perfecta de toda variante lingüística.

Ambas rutas pasan directamente a los respaldos aprobados, sin escalar automáticamente Flash a Sonnet por un fallo. El modo anterior `crm_stages` sigue siendo el predeterminado de configuraciones existentes. Audio e imágenes conservan sus modelos explícitos y sus verificaciones de modalidad. Habilitar esta política no cambia permisos, precios, fichas, memoria, Humano, bajas ni la pasarela de pagos.

La política institucional de 4.000 tokens ya regía los chats automáticos. El simulador con modelo explícito omitía esa herencia y utilizaba los 700 antiguos del perfil. Ahora conserva el modelo de prueba y toma el máximo efectivo del motor, salvo límite explícito de prueba; respeta la capacidad máxima declarada por el catálogo. La interfaz ofrece 4.000 y muestra el máximo real en el preflight. No se confunden los aproximadamente 20.000 tokens de entrada con el máximo de salida.

## Verificación local

- 252 pruebas focalizadas de backend pasan: selección por dificultad, modo anterior, límites, permisos, fuentes, contexto y contratos de respaldo. Incluyen 50 casos nuevos.
- Una caída HTTP 503 sintética fuerza habitual → respaldo con el mismo contexto y 4.000 tokens, dos inferencias y sin enviar mensajes al canal. No es una interrupción real provocada en producción.
- 24 pruebas de interfaz pasan; tipos, ESLint de archivos modificados, Ruff E9/F y compilación institucional pasan. Aviso existente de bundle de más de 500 kB conservado. No se afirma suite completa verde ni carga representativa.

## Verificación nativa

El estado y los ensayos efectivamente observados se registran en [la evidencia agregada](../../artifacts/live/p22-economical-routing-20261128.json). Una muestra aislada no prueba una conmutación real automática del canal ni acredita calidad comercial universal. Los costos de inferencia se estiman con tokens reportados y precios del catálogo; no son conciliación de factura ni caché.

La política quedó guardada y reconsultada en la revisión 41: Flash 3.8 habitual, Sonnet 4.6 complejo, Haiku 5.5 único respaldo; todos mediante OpenRouter, máximo 4.000. El frontend terminó en 62 s. El backend terminó en 333 s, con salud confirmada a las 01:06:00 UTC del 29 de noviembre (20:06 del 28 en Bogotá).

La aclaración final de interfaz `2d264f6` terminó en 46 s, salud a las 01:13:21 UTC y rollout a las 01:13:26 UTC. El estado Degraded observado durante ese reemplazo volvió a Running; no se afirma ausencia de cualquier demora durante el cambio. El backend conserva la implementación ya comprobada, sin otro despliegue por modificar texto de interfaz.

| Ensayo aislado | Modelo efectivamente elegido | Entrada/salida | Generación | USD estimados |
|---|---|---:|---:|---:|
| Financiación y beca, modelo explícito sin override de tokens | Haiku 5.5 | 27.395 / 1.845 | 9,601 s | 0,003662 |
| Financiación publicada, motor guardado sin override de modelo | Flash 3.8 | 16.386 / 898 | 10,371 s | 0,015657 |
| Objeción y comparación, motor guardado sin override de modelo | Sonnet 4.6 | 20.491 / 382 | 13,655 s | 0,067203 |

Los tres completaron JSON; total conocido de esta ronda USD 0,086522. Los preflights de las dos rutas muestran 4.000 y selección automática habitual/compleja aun sin etapa CRM. Flash usó el abono mínimo, calendario y beca, sin etiquetas A1/A2; Sonnet conservó nombre, ciudad y objetivo ficticios. Haiku completó la estructura a 4.000, pero volvió a usar A1/A2 y fue extenso: sigue siendo un defecto comercial pendiente de revisar en el piloto. No se atribuye el menor costo de una muestra a una garantía para todo el tráfico.

El primer ensayo nativo de caída 503 devolvió error de consulta DB; la consulta de recuperación no encontró operación para el actor. Se conserva ese resultado sin atribuir inferencia, conmutación o costo no confirmados. La evidencia separa cualquier ensayo posterior por otra causa. No se provocó una caída de los modelos que atienden clientes ni se repitieron envíos de canal.

Un ensayo distinto de saturación **429 pasó**: principal ficticio sin invocación externa → Haiku 5.5 real por OpenRouter, una sola llamada; nombre, programa, duración y jornada conservados. Reportó 6.415 tokens de entrada, 287 de salida y 7,165 s; USD 0,000785 estimados (reserva conservadora USD 0,001899 bajo el tope USD 0,05). El arnés técnico utiliza un contexto pequeño ficticio y máximo propio de 700; no se presenta como prueba completa de 4.000, ya acreditada por el simulador de agentes. Su etiqueta del principal muestra la configuración general histórica de Gemini, pero ese principal es sintético y **no se llamó a Gemini directo**. La política productiva sigue OpenRouter/Flash-Sonnet-Haiku. Los cuatro ensayos nuevos conocidos suman USD 0,087307, sin sumar un costo no confirmado al intento 503 anterior.

## Continuidad

P22 mantiene técnico 3/5 y comercial 0/5 hasta aceptación del piloto; esta selección del titular no sustituye los demás criterios. P13/P19/P21 iniciales y P24 conservan sus estados anteriores. [P23/SIIE](P23_SIIE_REGISTRATION.md) espera al equipo de SIIE el lunes 30 de noviembre: no repetir inscripción, asignación ni emisión del volante rechazado. Este cambio no hace operaciones SIIE, pagos, correos ni apagados.
