# Edición del nombre de los canales — 2026-12-01

## Resultado

En Canales, seleccionar una cuenta y pulsar **Editar nombre**, escribir el nombre y pulsar **Guardar nombre**. La acción sirve para WhatsApp, Instagram, Facebook, Messenger y TikTok. Cambia el nombre interno mostrado en Rinova; no solicita cambiar el nombre público del negocio en Meta.

El editor usa la operación existente PUT channels/{id} con display_name y values vacío, revisión, versiones de cuenta/aplicación e identificador de operación. El backend ya diferencia esta actualización cosmética: conserva conexión, enrutamiento y credenciales. No hay cambios de backend, esquema o migraciones.

Los usuarios con permiso de escritura pueden editar. Se rechazan nombres vacíos, se recortan espacios y se mantiene el límite de 160 unidades UTF-16. Cancelar no escribe; un error conserva lo escrito. El foco regresa a Editar nombre. Un borrador de configuración debe terminarse antes de abrir el nombre; mientras se edita el nombre, configuración y acciones de conexión quedan deshabilitadas. Se conserva el control de concurrencia e idempotencia del servidor.

## Validación local y límites

- 9 regresiones del editor: cinco tipos de canal, petición cosmética con versiones, lista/título actualizados, foco, cancelar/vacío, rechazo concurrente, borrador de configuración y usuario de lectura.
- 4 regresiones existentes de errores de canales: aprobadas.
- 3 pruebas existentes del backend test_channel_inbox_labels.py: aprobadas, incluyendo autoridad reciente y conservación del estado del proveedor.
- Archivo institutionChannelsP4.test.tsx: 19 aprobadas y 1 fallo previo en instrucciones de comentarios (línea 733). El mismo fallo se reprodujo con Channels.tsx original de 9951506; no se declara la suite completa aprobada.
- Typecheck, ESLint de los dos archivos y build: aprobados. Vite conserva aviso de bundle mayor de 500 kB.

El primer montaje del test de conflicto no incluía showModal de jsdom y falló buscando el diálogo; se completó el montaje igual que las pruebas existentes y las 13 regresiones focalizadas pasaron. El primer contraste histórico tuvo un error de decodificación del arnés; se repitió con UTF-8 y corroboró el fallo previo.

No se cambió el nombre de ninguna cuenta real ni se enviaron mensajes durante esta unidad. Estas pruebas locales no acreditan el despliegue de Coolify. Publicación solicitada en codex/channel-name-editor y deploy/coolify-rinovaplus, conservando el avance concurrente 64ae397. Tras el redeploy, comprobar el nuevo botón en Canales. Para revertir la UI, revertir el commit de esta unidad; los nombres guardados son datos y se conservan.

## Continuidad

Evidencia: artifacts/live/channel-names-20261201.json. Grafo documental aislado: graphify-out/channel-names-20261201/graph.json, comprobable offline con python -B backend/tools/channel_names_graph.py check. Sus relaciones y hashes acreditan procedencia de archivos, no ejecución ni aceptación externa. Grafos históricos intactos.

Roadmap documental sin cambios: general 93,62%; P0/P1/P2/P3/P5/P6 100%; P4/P7 82,29%; P8/P10 95%; P9 93,75%; P11 72,50%; P12 auxiliar 0%, fuera del denominador. No cierra dependencias institucionales.
