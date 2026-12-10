# Verificación de requisitos en agentes — 10 de diciembre de 2026

Seis pruebas reales con proveedor, en producción, completadas: Inglés diurno y nocturno, Cocina diurna y nocturna, Repostería y el orientador institucional. Las seis respuestas indican que no es obligatorio ser bachiller y aceptan certificado de estudios de noveno grado o superior. Ninguna requirió derivación. Las cinco fichas activas conservan la aclaración guardada previamente. No se enviaron mensajes a contactos durante estas pruebas.

La prueba del orientador incluyó la afirmación previa de que había que esperar a terminar bachillerato, ausencia de diploma y certificado de noveno; corrigió la afirmación.

## Corrección

El selector de contexto no reconocía «bachiller» ni «noveno» como consulta de requisitos y podía omitir la fuente vigente. Además, «hay que ser bachiller para estudiar» coincidía indebidamente con una solicitud de temario. Se corrigieron esas detecciones y se conserva íntegro el requisito revisado. Una consulta exclusiva de requisitos deja fuera la presentación extensa y los planes de pago no solicitados; las preguntas combinadas conservan sus campos explícitos.

Código final: `119939072d055aaaaf625c06b14896302606afa1`. Despliegue Coolify: `fzct0xsx06zml9t6duv9zjqc`, Finished, contenedor healthy y readiness ready. Fuente esperada SHA256: `8545760990b513aae9f973c94f2253f6d86c36b132cca7cd79f8a6bfe0694c3d`.

## Validación y fallos conservados

124 pruebas focales/relacionadas pasan; 15 regresiones nuevas incluidas. Ruff F/E9 pasa. El test de comparación de múltiples programas conserva un fallo previo de presupuesto de contexto, reproducido en el checkout sin cambios con los mismos tamaños. No se afirma que pase toda la suite.

Primer intento de Inglés: límite de salida JSON; segundo: derivación incorrecta por ausencia de requisitos. Primer despliegue: Inglés diurno/nocturno, Repostería y orientador respondieron bien; Cocina se detuvo antes del proveedor por contexto demasiado amplio. Se conservan esos resultados y se corrigió la causa. En el despliegue final las seis pruebas respondieron correctamente. No se cambiaron modelos, límites de tokens, asignaciones, permisos, controles humanos ni reglas de matrícula.

Las pruebas acreditan las respuestas observadas y la corrección de recuperación; no equivalen a una garantía absoluta de toda respuesta futura de un modelo generativo.

## Respuestas observadas

### Inglés diurno

¡Hola! Te cuento que no es obligatorio ser bachiller para ingresar a Proeficiencia en Inglés 🙂.

Si no tienes diploma de bachiller o acta de grado, sí se acepta un certificado de estudios que acredite que estás cursando noveno grado o un nivel superior. El único requisito de edad es tener al menos 16 años cumplidos.

Es una excelente oportunidad para fortalecer tu perfil. ¿Te gustaría conocer las opciones de jornada disponibles?

### Inglés nocturno

¡Hola! No es obligatorio ser bachiller para ingresar a Proeficiencia en Inglés 😊.

Si no cuentas con el diploma o acta de grado, sí se acepta un certificado de estudios que acredite estar cursando noveno grado o un grado superior (el requisito de edad mínima es de 16 años).

¿Te gustaría conocer las jornadas y horarios disponibles para organizar tu tiempo?

### Cocina diurna

¡Hola! No es obligatorio ser bachiller para estudiar Cocina Nacional e Internacional 👨‍🍳.

Si no cuentas con diploma de bachiller o acta de grado, se acepta un certificado de estudios que acredite estar cursando noveno grado o un grado superior, siempre que tengas al menos 16 años cumplidos.

¿Te gustaría conocer los demás documentos o ver cómo adelantar tu inscripción?

### Cocina nocturna

No es obligatorio ser bachiller para estudiar Cocina Nacional e Internacional 👨‍🍳.

Si no cuentas con diploma de bachiller o acta de grado, sí se acepta un certificado de estudios que acredite estar cursando noveno grado o un grado superior. Ten presente que la edad mínima de ingreso es de 16 años cumplidos.

¿Te gustaría conocer los demás requisitos médicos y de documentación para iniciar tu proceso?

### Repostería

No es obligatorio ser bachiller para estudiar Repostería y Pastelería en CBN 🎂.

Si no cuentas con diploma de bachiller o acta de grado, sí se acepta un certificado de estudios que acredite estar cursando noveno grado o un grado superior, siempre que tengas 16 años cumplidos.

¿Te gustaría conocer los demás documentos requeridos para iniciar tu inscripción?

### Orientador institucional

No es obligatorio ser bachiller para el curso de Inglés en CBN 🙂

Si tienes un certificado de estudios que acredite que estás cursando noveno grado o un grado superior, eso es suficiente para inscribirte. No se exige diploma de bachiller ni acta de grado.

¿Te gustaría saber cómo avanzar con la inscripción?

Roadmap institucional sin nueva aceptación: general 93,62%; P0–P3 100%; P4 82,29%; P5–P6 100%; P7 82,29%; P8 95%; P9 93,75%; P10 95%; P11 72,50%; P12 auxiliar 0%, fuera del denominador general.
