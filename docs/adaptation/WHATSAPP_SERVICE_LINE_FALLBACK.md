# Línea de respaldo para WhatsApp

RinovaPlus puede continuar una respuesta de admisiones por el 311 cuando Meta confirma un rechazo por facturación en el 0202 o el 4060. Acepta el error `131042` tanto en el envío como en el webhook de estado. La respuesta se registra en el hilo real de destino e indica que Admisiones escribe desde la línea principal.

## Alcance

- El destinatario debe tener una conversación auténtica con la cuenta de respaldo en las últimas 24 horas. Las dos rutas deben tener el mismo número exacto de WhatsApp y la misma ficha canónica. La ruta se revalida antes del envío.
- El respaldo conserva el resultado original y el control de los dos hilos. Excluye contactos dados de baja, chats cerrados o en Humano, mensajes inciertos y respuestas que ya tuvieron una parte enviada. Las respuestas con adjuntos, incluidos los volantes, requieren revisión.
- Si el primer envío falla, el chat original queda no leído. Cuando falta una ruta o está cerrada la ventana, queda una tarea para Admisiones. El indicador de escritura, que también confirma lectura a Meta, se desactiva en las cuentas de origen configuradas. La opción de no leído de WhatsApp Business sigue siendo local a la app.
- La siguiente respuesta en el 311 puede recuperar una pregunta reciente del hilo original por su referencia interna. El contexto redacciona identificadores con el filtro existente y conserva el mensaje en su cuenta original.

## Configuración

Definir `WHATSAPP_SERVICE_FALLBACK` como variable de ejecución del backend. Debe contener los WABA ID y los nombres exactos de las cuentas de Canales. Ejemplo con referencias ficticias.

```json
{"sources":{"111110202":"WhatsApp · CBN 0202","111114060":"Admisiones CBN 2"},"target":{"waba":"111117294","name":"WhatsApp · CBN"}}
```

La variable vacía deja el respaldo desactivado. La ruta empieza con los fallos nuevos. Un aviso que inicie conversación fuera de la ventana requiere una plantilla de servicio aprobada y los permisos de contacto correspondientes. Este flujo conserva esos casos para el asesor.
