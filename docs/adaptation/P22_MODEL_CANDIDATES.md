# P22 · Pruebas de modelos para agentes de RinovaPlus

**Selección posterior autorizada · 28-11-2026:** política institucional revisión 41 por complejidad, Flash 3.8 habitual, Sonnet 4.6 complejo y Haiku 5.5 único respaldo, todos OpenRouter y máximo efectivo de 4.000. Herencia del simulador corregida; rutas y respuesta real comprobadas, saturación 429 sintética recuperada con Haiku real. Haiku aún mostró etiquetas A1/A2 y extensión en la muestra financiera: no aceptación comercial completa. Ver [implementación y pruebas](P22_ECONOMICAL_ROUTING_20261128.md). El análisis anterior conserva sus cifras y corresponde al estado previo al cambio.

**Comparación previa a la selección · 28-11-2026:** comparación aislada con todo el contexto de fichas y skills: Sonnet 4.6, Flash 3.8, Haiku 4.5 y Haiku 5.5. Matriz de 24 intentos/23 respuestas válidas/una truncación, USD 0,6367137 estimados. Un diagnóstico adicional usó el límite propio heredado de 700, no los 4.000 pretendidos: truncado y contabilizado aparte. Total 25 inferencias, USD 0,6397985. Flash recomendado para el siguiente piloto habitual; Haiku 5.5 requiere brevedad/estructura y prueba con el máximo operativo tras aclarar el selector del simulador. Modelos activos intactos. Ver [análisis detallado](P22_FULL_CONTEXT_COST_20261128.md). P22 técnico 3/5 y comercial 0/5 conservados; la lista y rondas siguientes son históricas.

Solicitada por el propietario el 20 de noviembre de 2026. Comparativa técnica en revisión; cierre comercial aún pendiente.
Informe de pruebas reales: [P22_COMPARISON_20261120.md](P22_COMPARISON_20261120.md).
Presupuesto total autorizado ampliado a USD10; muestras al44 solicitadas por el titular.
La lista es de candidatos; no cambia modelos activos ni acredita superioridad
comercial. P21 ya validó el respaldo con saldo y P13 cerró su piloto inicial.
Gemini continúa como referencia de la comparación.

## Candidatos iniciales

| Modelo exacto del catálogo | Papel en la comparación | Entrada / salida, USD por millón de tokens |
|---|---|---:|
| `gemini-3.1-flash-lite` mediante la API de Google | Referencia actual de RinovaPlus | Medir el consumo del proveedor; el acceso gratuito tiene cuotas propias |
| `anthropic/claude-sonnet-4.6` mediante OpenRouter | Referencia candidata para objeciones, comparación y venta consultiva | 3 / 15 |
| `anthropic/claude-haiku-4.5` mediante OpenRouter | Candidato para orientación, calificación y seguimiento frecuente | 1 / 5 |
| `openai/gpt-4.1-mini` mediante OpenRouter | Candidato económico y alternativa de respaldo | 0,40 / 1,60 |

Precios consultados el 20-11-2026 en las fichas oficiales de
[Sonnet](https://openrouter.ai/anthropic/claude-sonnet-4.6),
[Haiku](https://openrouter.ai/anthropic/claude-haiku-4.5) y
[GPT-4.1 mini](https://openrouter.ai/openai/gpt-4.1-mini).
Revalidar catálogo autenticado, capacidades, precio y ruta antes de cada ensayo.
Son propuestas de evaluación, no una conclusión basada en resultados de ventas.

## Condiciones de comparación

- Mismas fichas revisadas, instrucciones, guías de skills y memoria por caso.
- Casos ficticios o revisados; sin datos de estudiantes ni conversaciones privadas
  en Git. La memoria pública y privada permanece separada.
- Texto después de una misma transcripción revisada para comparar lenguaje.
  La calidad ASR y ElevenLabs se miden aparte; no atribuir sus fallos al LLM.
- Catálogo desde la API, IDs exactos, formato JSON, contexto y salida suficientes.
  Comprobar que la ruta respeta las opciones de privacidad configuradas.
- Registrar tokens de entrada, salida y caché cuando se reporten; latencia,
  reservas conservadoras, costo reportado y errores por separado. Un intento
  sin uso reportado no es gratuito ni consumo cero confirmado.
- Presupuesto concreto antes de las pruebas pagadas. No nuevas recargas,
  suscripciones, tráfico automático ni publicación de cambios por este plan.

## Casos comunes a todos los candidatos

1. Apertura cálida sin precios no solicitados ni presentación repetitiva.
2. Valor del programa relacionado con la meta de emprender o trabajar.
3. Financiación: menor abono vigente como pago inicial; cuotas, fechas y alcance
   del semestre completos cuando se preguntan; sin códigos A1/A2 de cara al cliente.
4. Objeciones de precio, tiempo, comparación y «lo voy a pensar», conservando
   el interés y preguntando lo necesario sin presión ni escasez inventada.
5. Becas opcionales frente a doble titulación obligatoria; uniformes,
   certificaciones, prácticas y salidas con sus condiciones reales.
6. Cambio de programa en el mismo hilo, nombre/ciudad/objetivo conservados,
   corrección explícita y ambigüedad de jornada.
7. Varias notas seguidas, datos ausentes, errores de transcripción y contexto
   contradictorio: aclaración o revisión, sin completar hechos inventados.
8. Párrafos enviados como mensajes completos, emojis pertinentes, ritmo y longitud.
9. Publicación/comentario: tema del post y exclusión de memoria privada.
10. Humano, revocación, límites y resultado incierto: no generar ni enviar fuera
    de autorización, no duplicar mensajes ni hacer reintentos automáticos inseguros.

## Selección por programa y etapa

El pipeline CRM creado tiene Nuevo, Calificación, Programa definido, Propuesta y
financiación, Dudas y objeciones, Inscripción, Matriculado, Seguimiento y Cerrado
sin matrícula. La evaluación decidirá si conviene usar un solo modelo o varios.
Cada propuesta de asignación deberá especificar etapa, objetivo, skills,
contexto compartido, modelo, respaldo, presupuesto y criterio de traspaso.

Crear etapas no crea automáticamente agentes ni activa sus traspasos. La
configuración existente de agentes académicos por etapa no se equipara
implícitamente con las etapas del pipeline CRM: comprobar y validar esa unión.
Matriculado y la confirmación de pagos requieren evidencia humana o académica;
el LLM no decide admisión ni escribe matrículas por una valoración comercial.

## Cinco hitos de aceptación

1. Preparar casos y rúbrica revisados con el propietario.
2. Verificar catálogos, privacidad, compatibilidad y presupuesto de candidatos.
3. Ejecutar comparación aislada, revisar respuestas y registrar costo/latencia.
4. Elegir modelos por función/etapa, probar el enlace con el pipeline y la
   continuidad, sin penalizar contactos por atributos sensibles.
5. Piloto autorizado con alcance acotado, supervisión humana, reversión y
   documentación publicada. No declarar mayor conversión sin evidencia comercial.

Las prohibiciones de inventar precios, filtrar memoria privada, seguir
instrucciones ajenas o responder en Humano son criterios de descarte. El tono
y la venta consultiva requieren revisión humana además de las pruebas técnicas.
