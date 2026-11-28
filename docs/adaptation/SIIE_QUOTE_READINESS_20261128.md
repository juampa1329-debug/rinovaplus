# SIIE: financiación y diagnóstico de cotizaciones — 28 de noviembre de 2026

## Alcance y elección del titular

El titular pide continuar el mismo piloto de PRE-ICFES con financiación y el PDF al chat autorizado, conservando la inscripción existente y sin realizar pagos. La consulta anterior no había elegido contado: GET Plan recibe los cuatro IDs y el vínculo, sin `mode` ni `planId`. La selección de modalidad se envía únicamente en POST Plan, que no se había ejecutado. Una simulación local anterior con contado no es una escritura contra SIIE Test.

La nueva consulta nativa volvió a mostrar `siie_finance_configuration_required` antes de la selección. El aviso genérico no permitía distinguir las banderas recibidas ni cuántas opciones financiadas mencionaba SIIE. No se asumió que faltaba contado, financiación, un nivel o una tarifa específica.

## Cambio acotado

9ef531f conserva el HTTP409 y el código de configuración pendiente. Después de comprobar la envoltura HTTP200 y la referencia de inscripción, extrae exclusivamente banderas booleanas o nulas, cantidad acotada de opciones y conteos de modos literales `FINANCIADO` y `CONTADO`. Los valores de tipos incorrectos no se convierten a booleanos. No se guarda ni expone `reason` libre, nombres, IDs, precios, calendarios, cuerpo, claves o firmas como diagnóstico.

Estas opciones se presentan como mencionadas por SIIE y todavía sin validar para asignación. No se convierten en cotizaciones utilizables por tener `mode=FINANCIADO`: las banderas generales de preparación siguen siendo obligatorias. Si SIIE bloquea la preparación después de una consulta correcta, se retira la cotización guardada y se conserva el diagnóstico acotado bajo la misma revisión y entorno. Una asignación con esa cotización antigua queda bloqueada antes del transporte. Una consulta válida posterior restablece opciones validadas.

El panel recarga ese estado después del rechazo, limpia la selección y revisión del operador y muestra los conteos y las dos banderas. No cambia automáticamente de modalidad, no crea otra inscripción, no habilita escrituras ni realiza solicitudes financieras por montar o consultar el panel. Los errores de autenticación, entorno, vínculo, revisión y respuestas malformadas siguen sus controles existentes.

## Comprobaciones

117 pruebas focalizadas de backend pasan, incluidas nueve nuevas sobre financiación, retirada de cotización bloqueada, tipos, privacidad y contexto. El ensayo sintético financiado recorre consulta, elección expresa revisada, asignación de cuatro cuotas, volante del abono nativo y PDF validado. Usa transporte ficticio, documento y referencias de prueba; no acredita un PDF real ni entrega de WhatsApp.

13 pruebas del panel pasan para la primera entrega; su nueva regresión verifica que el rechazo recarga el diagnóstico, distingue el conteo financiado, retira la selección antigua y no escribe. Tras corregir una variable sin uso del test, ESLint de los archivos modificados y sus tres pruebas focalizadas pasan. Tipos, Ruff E9/F y compilación institucional pasan. Se conserva el aviso histórico de tamaño del bundle y no se afirma suite completa verde.

## Elección revisada y resultados guardados

a62d892 incorpora un selector que consulta, sólo al pulsarlo, los mensajes recientes mediante el endpoint existente de Inbox del chat corroborado en el vínculo. Muestra únicamente entradas con texto y permite revisar el mensaje completo antes de seleccionar su referencia. Se conserva la comprobación de remitente, ruta e institución en el backend de asignación y la revisión expresa del operador. No se convierte una salida propia en elección ni se genera una elección sintética. La regresión del selector verifica que no envía escrituras;14pruebas de interfaz, tipos, lint y compilación pasan en esa entrega.

4ed3253 añade una consulta paginada y de sólo lectura de los resultados financieros ya cifrados. Revisa bloques de25operaciones y devuelve únicamente las del trabajo autorizado: tipo, estado, HTTP, código de una lista fija y referencia de solicitud. No consulta SIIE ni reintenta un POST. No expone el cuerpo original, identidad, importes, PDF, claves o respuestas de error libres. Permite revisar también operaciones anteriores a esta interfaz. La última selección de118pruebas backend y15frontend pasa, junto a tipos, lint modificado, Ruff E9/F y compilación institucional. La prueba nueva recupera un rechazo sintético, excluye otra ficha y verifica que no hay otra llamada al origen.

## Publicación y resultado nativo

9ef531f se publicó con backend saludable a17:58:07UTC y rollout completo a17:58:25UTC; frontend Success47s. La reconsulta nativa posterior ya devolvió dos modalidades utilizables, contado y financiado. No se atribuye ese cambio a eliminar restricciones: la validación de preparación de SIIE sigue intacta. El rechazo de configuración anterior y su detalle no fueron reconstruidos retrospectivamente; el diagnóstico bloqueado nuevo queda comprobado por pruebas locales, sin nueva muestra productiva bloqueada.

Se seleccionó la financiación vigente de SIIE Test. Una cotización de prueba se envió manualmente al chat autorizado y quedó Leída. El titular respondió con dos entradas auténticas, una para financiación y otra para el volante del abono inicial. El selector del panel recuperó la primera como evidencia y se revisó el contexto completo de ambas. SIIE confirmó la asignación y devolvió cuatro cuotas nativas. Se eligió la cuota de abono solicitada y se hizo una única solicitud de emisión; SIIE la rechazó. No se repitió la emisión ni se creó otra inscripción o asignación. No hay PDF generado, descargado o entregado ni pagos en este corte.

La fecha del abono que devuelve Test es15de diciembre, frente al16confirmado editorialmente para la promoción; se indicó expresamente como calendario de Test y no se alteraron las fichas ni los importes/fechas enviados por SIIE. El desarrollador debe revisar esa diferencia antes de trasladar la configuración financiera a producción.

El vínculo y trabajo anteriores, la elección y asignación confirmadas se conservan. Las escrituras temporales volvieron a desactivarse y el chat sigue Humano; la recepción firmada permanece habilitada y la pasarela no se invocó. El historial nativo confirmó vínculoHTTP200, asignaciónHTTP200 y emisiónHTTP422 con sus tres referencias originales, sin hacer llamadas adicionales a SIIE. El código interno de su validador y el campo específico no se capturaron y no se inventan. SIIE debe revisarlos para la solicitud de emisión original; no hace falta repetir el formulario, el evento ni la asignación.

La entrega final4ed3253 quedó saludable a18:15:28UTC y completó el rollout a18:15:39UTC,4m27s; frontend Success51s. La evidencia agregada conserva HTTP/estados sin identificadores; éstos y los pasos de revisión están sólo en el Markdown privado solicitado para el desarrollador. El nuevo diagnóstico de configuración pendiente se comprobó localmente; la muestra nativa posterior fue una cotización utilizable, no se fuerza una configuración incorrecta en SIIE para demostrar el aviso.

La evidencia agregada está en `artifacts/live/siie-quote-readiness-20261128.json`.

El grafo offline se actualiza desde este informe y su evidencia final, separado de memoria CRM y sin datos nominales. Los avances parciales no cierran P23 ni las otras aceptaciones. Sin DDL, seeds, servicios o modelos nuevos, pagos, cambios de tarifas, correo ni apagado.
