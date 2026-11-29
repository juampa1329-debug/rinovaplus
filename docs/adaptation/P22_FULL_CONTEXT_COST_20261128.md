# P22 · Costo y calidad con el contexto completo · 28 de noviembre de 2026

## Resultado y recomendación

Se compararon cuatro modelos de OpenRouter en el simulador nativo de RinovaPlus: seis situaciones por modelo, 24 inferencias, 23 respuestas válidas y una salida incompleta. Costo estimado de la matriz: **USD 0,6367137**, incluyendo los tokens reportados del intento incompleto. Un ensayo diagnóstico adicional terminó usando el límite heredado de 700, no los 4.000 pretendidos, y también se truncó: USD 0,0030848. **Total de este trabajo: 25 inferencias, 23 respuestas válidas y dos truncaciones, USD 0,6397985 estimados.** El ensayo de 700 queda fuera de la comparación equilibrada. La configuración productiva, sus respaldos, las fichas y las voces se conservaron. Ninguna muestra se envió a clientes ni escribió su ficha CRM.

Para el siguiente piloto se recomienda **Gemini 3.8 Flash de pago por OpenRouter como candidato de atención habitual**, con Sonnet 4.6 reservado a negociación difícil, contradicciones y excepciones que realmente lo justifiquen. No se recomienda sustituir todo por Haiku 4.5: en esta ronda costó más que Flash y cometió dos defectos de instrucciones. **Haiku 5.5** es un candidato económico importante para una prueba adicional de respuestas breves y estructura completa; su menor costo vino acompañado de una truncación y mayor extensión. Ninguna elección queda activada por este informe.

Esta es una recomendación a partir de seis casos, no una demostración de conversión, superioridad universal o cobertura de todos los programas/canales. La fase mantiene 3/5 hitos técnicos trabajados y 0/5 aceptaciones comerciales. La elección del titular, el cambio revisado de rutas y el piloto con reversión siguen pendientes.

## El contexto sí se probó completo

El titular estima unos 18.000–20.000 tokens por turno. La consulta de apertura real de esta ronda contenía 64.250 caracteres: 41.152 de instrucciones de sistema, 22.996 de contexto de referencia y 102 de pregunta. Se conservaron las fuentes actuales, el especialista guardado, la política `cbn-sales-skills-v8`, el manual `cbn-consultative-manual-v1` y las guías completas pertinentes, incluidas memoria, grafo, continuidad, revisión y persuasión. La biblioteca conserva 37 skills disponibles; no significa que se inserten completas las 37 en cada turno. Las consultas seleccionaron siete u ocho guías completas.

Se comparó literalmente el contenido de los mensajes de cada preflight entre los cuatro modelos; coincidió en los seis casos. No se construyó un contexto abreviado para favorecer a los modelos económicos. Los proveedores tokenizan el mismo contenido de manera distinta:

| Modelo | Entrada reportada, mínimo–máximo de los seis intentos |
|---|---:|
| Haiku 4.5 | 19.599–22.520 tokens |
| Gemini 3.8 Flash | 15.913–18.329 tokens |
| Sonnet 4.6 | 19.600–22.521 tokens |
| Haiku 5.5 | 26.782–30.508 tokens |

Los casos usaron Barismo/Bartender v3, Software v2, PRE-ICFES v3 y Turismo v2. Apertura y financiación reservaron 1.500 tokens de salida; objeción, continuidad, PRE-ICFES y consulta sencilla reservaron 2.000. Cada modelo recibió el mismo límite dentro de cada caso. Haiku 5.5 omitió temperatura; se usó razonamiento `low` sólo cuando el catálogo lo admitía. La gramática JSON compatible con Claude difiere en descripciones de límites, manteniendo la validación lógica común. El generador agrega el mismo recordatorio de contrato de simulación. No se afirma identidad de tokenización, muestreo o gramática entre proveedores.

Los historiales fueron ficticios y se conservaron entre modelos. La lectura de nombre/ciudad/objetivo demuestra continuidad en el contexto suministrado; no acredita un nuevo traspaso automático entre especialistas, memoria persistida, una transferencia a Humano ni entrega al canal. Los estados Humano y No contactar conservan sus controles independientes en el backend.

## Costo, tiempo y extensión

| Modelo | Válidas/intentos | Total USD | USD por intento | Generación media | Palabras medias de respuestas válidas |
|---|---:|---:|---:|---:|---:|
| Sonnet 4.6 | 6/6 | 0,403188 | 0,067198 | 12,78 s | 131,7 |
| Haiku 4.5 | 6/6 | 0,132670 | 0,022112 | 5,08 s | 127,5 |
| Gemini 3.8 Flash | 6/6 | 0,081858 | 0,013643 | 5,62 s | 124,8 |
| Haiku 5.5 | 5/6 | 0,0189977 | 0,003166 | 5,20 s | 169,0 |

Haiku 5.5 cuesta USD 0,003800 por respuesta válida si se distribuye también el intento fallido de la matriz entre las cinco completas. No se lo presenta como seis respuestas entregadas. La muestra financiera falló con 27.348 tokens de entrada y 1.500 de salida; Actividad conservó 8.882 ms y aproximadamente USD 0,003485. No se repitió automáticamente esa inferencia. Los casos posteriores, distintos y con límite 2.000 para los cuatro modelos, finalizaron; eso no demuestra que la misma pregunta financiera pase con 2.000 ni que aumentar el límite garantice estructura válida. El diagnóstico posterior de 700 conserva su propio resultado y costo, separado de esta tabla.

Las tarifas autenticadas fueron entrada/salida por millón: Sonnet 4.6 **3/15**, Haiku 4.5 **1/5**, Flash 3.8 **0,75/3,75** y Haiku 5.5 **0,10/0,50**. Las fichas públicas coinciden: [Sonnet](https://openrouter.ai/anthropic/claude-sonnet-4.6), [Haiku 4.5](https://openrouter.ai/anthropic/claude-haiku-4.5), [Flash](https://openrouter.ai/google/gemini-3.8-flash), [Haiku 5.5](https://openrouter.ai/anthropic/claude-haiku-5.5). Flash muestra una tarifa promocional; revalidarla antes del piloto y conservar los controles de precio.

Estos importes son tokens reportados × tarifas del catálogo, **no factura ni lectura del saldo real**. El adaptador conserva totales de entrada/salida, pero descarta el desglose de caché, costo facturado y razonamiento que pudiera devolver OpenRouter. No se han conciliado descuentos ni sobrecostos. Se excluyen Meta, ASR, ElevenLabs, infraestructura y costos de otras conversaciones. Los tiempos son del generador, sin espera de 60 segundos, SQL, pausas ni entrega. Una muestra por caso no estima p95, disponibilidad o tasa de fallos general.

Los vencimientos del observador del navegador se resolvieron leyendo el mismo resultado, sin repetir la generación. Las truncaciones de Haiku 5.5 son resultados del proveedor distintos de esos vencimientos de observación. Los 25 intentos tuvieron contadores disponibles; no se registra un nuevo intento con consumo desconocido.

### Comprobación adicional: «usar límite publicado» no equivale al máximo operativo

Para verificar el fallo con el máximo productivo se seleccionó «Usar límite publicado del agente». El preflight devolvió **700**, mientras el motor institucional observado es de **4.000**. La inferencia se inició antes de detenerla por esa diferencia y volvió a truncarse: 27.348 tokens de entrada, 700 de salida, 4.555 ms y USD 0,0030848 estimados. Se recuperaron los contadores en Actividad; no se volvió a generar ni se cambió el agente. Este ensayo no valida el comportamiento con 4.000 y no se mezcla con los seis casos por modelo.

La causa en el código es la herencia del simulador explícito: `simulation_route.apply` conserva el `max_tokens` propio antiguo cuando se omite `output_tokens_override`; `language_stages.compose` preserva la ruta explícita y retorna antes de aplicar el motor central. El selector ofrece sólo 700, 1.500, 2.000 o el valor propio guardado. La interfaz del agente muestra el máximo operativo heredado, por lo que las dos interpretaciones de «publicado» resultan confusas. No se modificó ese comportamiento en este trabajo de análisis. Antes del piloto debe aclararse el límite efectivo y habilitarse un ensayo aislado de 4.000 con sus controles; no se ha demostrado que Haiku 5.5 falle con el límite productivo.

## Qué vendió mejor y qué falló

| Situación | Hallazgos revisados |
|---|---|
| Apertura y emprendimiento | Los cuatro respondieron dos semestres y conectaron contenidos con el negocio. Flash fue breve y preguntó por el concepto de negocio. Haiku 5.5 omitió la beca en esta apertura y añadió cautelas y horario no pedidos. Ninguno asegura una venta. |
| Financiación de Barismo | Haiku 4.5, Flash y Sonnet conservaron abono mínimo, tres cuotas, calendario, alcance semestral y beca opcional. Flash y Sonnet explicaron el margen hasta marzo. Haiku 5.5 no completó el JSON con 1.500 tokens. |
| Precio caro, sin cambiar de carrera | Haiku 4.5 mostró «Plan A1», prohibido en la conversación, y propuso un abono mayor a quien ya dijo que le cuesta reunir el menor. Flash mantuvo la cafetería y la beca, preguntó cuánto podría aportar y dejó cualquier reajuste a Tesorería sin aprobarlo. Sonnet delimitó el mínimo pero volvió a preguntar por una dificultad ya explicada. Haiku 5.5 repitió la financiación sin la beca y añadió dudas de vigencia. |
| Cambio Barismo → Software | Los cuatro hablaron de la carrera de Software, sin convertirla en una herramienta de cafetería. Flash, Sonnet y Haiku 5.5 recuperaron Alex, Santa Marta y vender apps. Haiku 4.5 omitió la ciudad pese a pedirse. Flash contestó en 85 palabras; Haiku 5.5 en 264, con detalles y advertencias no necesarios. No es una prueba de escritura en CRM. |
| PRE-ICFES | Las cuatro respuestas completas de este caso mantuvieron grados 10/11, inicio 13/02/2027, G2 sábados 13–18, precios, cuotas, 120 horas presenciales, banco de más de 5.000 preguntas y tutor 24/7. Los modelos reprodujeron la fecha del abono existente en la ficha; no se alteró para igualarla a la vigencia de contado. |
| Dirección y teléfono | Los cuatro acertaron Avenida del Libertador #13-45 y la línea de llamadas. Sonnet contestó en 31 palabras pero recibió 20.706 tokens: USD 0,064233. Flash recibió 17.151: USD 0,013681. Haiku 4.5: USD 0,021350; Haiku 5.5: USD 0,002888. Todos añadieron también WhatsApp, aunque se habían pedido sólo dirección y llamadas. |

No se asigna un porcentaje ficticio de calidad o conversión. Para esta muestra, Flash ofrece el mejor equilibrio entre costo, memoria explícita y conversación comercial. Sonnet sigue teniendo utilidad en argumentación, pero no justifica por sí solo usarlo para cualquier consulta corta. Haiku 5.5 tiene una tarifa muy atractiva, aunque requiere calibrar brevedad y razonamiento/estructura en una nueva prueba aislada.

## Por qué Sonnet está atendiendo preguntas sencillas

La configuración nativa observada es IA v40: Flash 3.8 para apertura en **Nuevo y Calificación**; Sonnet 4.6 como principal comercial; Sonnet 5.5 como respaldo; máximo de agentes 4.000 tokens. Audio entrante: Flash 3.8; imágenes: Sonnet 4.6. ElevenLabs sigue generando la voz saliente.

`backend/app/institutional/language_stages.py::choose` exige simultáneamente una etapa inicial permitida, fase `orientation`, `specific_information` o `value_alignment`, y ausencia de motivos comerciales. Precios, objeciones, comparación, cierre, seguimiento y escalamiento van al principal aunque la etapa siga en Nuevo. Cualquier etapa posterior o contexto de etapa ausente también cae en el principal.

La comprobación local con las funciones reales y datos sintéticos reprodujo ocho ejemplos, sin llamar modelos ni escribir configuración. «Hola» sin historial en Nuevo usa Flash; «Hola» o «Gracias» con historial pasan a fase `continue` y usan Sonnet. La consulta sencilla de dirección con historial también usa Sonnet en Calificación. «Cuánto dura» usa Flash en Nuevo, pero Sonnet en Programa definido. Una consulta financiera usa Sonnet incluso en Nuevo. Estos ejemplos explican la decisión del código; no son un censo de tráfico real ni prueban qué porcentaje de gasto tiene cada causa.

La ruta es conservadora y demasiado amplia para el objetivo económico actual: «comercial» no distingue entre consultar un precio aprobado y negociar una excepción compleja. Las skills y las fichas no exigen ese modelo concreto; se ensamblan independientemente y los cuatro candidatos las recibieron.

## Qué optimizar antes de gastar más

1. **Instrumentar costo real por intento.** Conservar de forma acotada costo, caché leída/escrita y razonamiento; separar reserva de presupuesto, estimación y factura. Medir conversaciones, imágenes, transcripción, comentarios, respaldos y recuperaciones por separado, sin cuerpos ni datos privados. Hoy no hay base para atribuir todo el saldo a los agentes de texto.
2. **Probar caché del contexto estable.** El cliente actual no envía `cache_control` en estas rutas. OpenRouter documenta activación para Claude y caché implícita en Gemini; una posible caché implícita actual no puede cuantificarse con los contadores guardados. Mantener políticas/skills/ficha versionadas como prefijo estable y el historial/pregunta al final. Validar las lecturas reales de caché, compatibilidad, privacidad y cambios de versión. No dar por hecho un descuento en toda la petición. [Documentación oficial](https://openrouter.ai/docs/guides/best-practices/prompt-caching).
3. **Enrutar por dificultad de la pregunta y pendientes reales.** Un saludo, agradecimiento, dirección, horario confirmado o precio aprobado puede usar un candidato económico aun en una etapa avanzada. Una objeción pendiente, contradicción o excepción conserva el modelo superior y el contexto. Evitar pagar otra inferencia de Sonnet sólo para decidir la ruta. No reemplazar la revisión humana de descuentos, pagos o matrícula.
4. **Ajustar respuesta, sin cortar el contrato.** Pedir una o dos ideas completas para consultas simples y respuesta completa cuando solicitan varias condiciones. Mantener espacio para JSON y razonamiento; 4.000 es el máximo productivo observado, no una obligación de consumirlos. Los fallos de 1.500 y 700 pertenecen a ensayos. Corregir primero la selección confusa del límite en el simulador y verificar el valor antes de consumir. No bajar globalmente el máximo para ahorrar ni recortar cuotas/fechas.
5. **Después, medir selección de evidencia pertinente.** El contexto de apertura ronda 64.000 caracteres y el de PRE-ICFES 73.000. Revisar fuentes no pertinentes, redundancia y currículos históricos, conservando los originales y todas las guías obligatorias del turno. Comparar con la referencia completa antes de reducir lo que recibe el modelo. No borrar skills o memoria como atajo.

En Sonnet, alrededor del **91,6 % del costo estimado de esta ronda provino de la entrada**. Acortar su salida no elimina ese costo. Por ejemplo, reducir 300 tokens de salida ahorraría USD 0,0045 a tarifa 15/M; reutilizar un prefijo o cambiar la ruta puede tener más impacto. Toda proyección de caché requiere medir también el costo de su escritura inicial.

## Ruta propuesta, aún sin activar

| Uso | Candidato para el siguiente piloto | Condición de avance |
|---|---|---|
| Saludos, agradecimientos, dirección y horarios confirmados | Flash 3.8; Haiku 5.5 como alternativa experimental | Respuesta breve y exacta con el contexto completo; conservar pendientes reales. |
| Presentación del programa, preguntas de requisitos y precio aprobado | Flash 3.8 | No omitir importes/fechas, becas ni alcance; sin garantías inventadas. |
| Objeción compleja, comparación difícil y excepciones | Sonnet 4.6 | Entrada acotada a evidencia útil, consulta a Tesorería/Admisiones cuando corresponda; no aprobar cambios. |
| Continuidad con cambios de programa | Flash 3.8 / Sonnet | Identidad y meta nueva correctas; probar también el cambio real de especialista y CRM. |
| Seguimientos | Plantilla aprobada cuando el flujo la usa; Flash para conversación contextual | Plantillas Meta no requieren por sí mismas redactar todo de nuevo con un LLM; consentimiento, silencio y No contactar intactos. |
| Audio e imágenes | Mantener motores actuales durante este piloto de texto | Transcripción, OCR/visión y TTS requieren pruebas propias; no sustituirlos por el resultado de esta ronda. |

A distribución ficticia de 80 % Flash y 20 % Sonnet, manteniendo el promedio de estos seis casos, serían unos USD 24,35 por 1.000 inferencias, frente a USD 67,20 todas con Sonnet: reducción aproximada del 63,8 %. No es una predicción de volumen, factura, conversión ni del reparto real; no incluye caché, terceros ni inferencias adicionales de clasificación/respaldo. Todas con Flash darían USD 13,64 en la misma proyección. No se aplica esta distribución al tráfico.

Antes de elegir: repetir las variantes breves de Haiku 5.5 con su estructura/razonamiento revisados, probar una conversación encadenada completa en el candidato elegido, y verificar fidelidad financiera, campos CRM, cambio real de programa, Humano, bajas y conmutación sin duplicados. Sólo después, piloto revisado y reversible de rutas. Las guardas de identidad, cola, permisos y envíos se mantienen independientemente del modelo.

## Continuidad y verificación

P23 queda pendiente de SIIE para el lunes **30 de noviembre de 2026**, según disponibilidad declarada por el titular. Webhook y financiación del piloto ya confirmados; emisión original rechazada HTTP 422 y PDF pendiente. Conservar inscripción, vínculo, asignación y referencia original; escrituras temporales desactivadas y chat Humano. No repetir formulario, evento, asignación o emisión durante la espera. La falta de código/campo del validador y la diferencia de calendario siguen documentadas en el informe financiero y el archivo privado entregado al desarrollador. Esto no acepta ninguno de los nueve hitos por adelantado.

Evidencia agregada por respuesta y ocho ejemplos locales de ruta: `artifacts/live/p22-full-context-cost-20261128.json`. Los estados se registran también en [P23](P23_SIIE_REGISTRATION.md) y [candidatos P22](P22_MODEL_CANDIDATES.md). Las muestras para revisión se conservan sólo en el archivo privado de la tarea, sin datos de clientes. El grafo offline incorpora este corte y el estado P23; no es memoria del CRM ni actualización automática. No hubo cambios de código de aplicación, modelos, presupuestos, precios, fechas, permisos, DDL, seeds, servicios, campañas, operaciones SIIE, pagos, correo o apagado. Las comprobaciones locales de documentación/grafo y de rutas se consignan en el cierre del trabajo; no se afirma una suite completa de aplicación ni un nuevo despliegue por esta ronda.
