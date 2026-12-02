# Eliminación recuperable de contactos y reutilización de números

Solicitud del titular: eliminar contactos del CRM, como el participante de pruebas, con contraseña de administrador para reutilizar su número. Afecta contactos y conversaciones; no elimina cuentas de acceso de Rinova ni registros académicos de SIIE.

## Comportamiento

- Ficha CRM → **Eliminar contacto** → revisión de la persona, conversaciones e identidades → confirmación explícita → contraseña de la cuenta administradora. La contraseña se valida en el flujo de autenticación existente; no se añade al comando ni al historial. La sesión debe haberse confirmado después de emitir esa revisión concreta, aunque ya tuviera autenticación reciente.
- Sólo propietario y administrador. Comprobación en servidor además de ocultar el control. Revisión firmada, ligada a actor, institución, contacto y huella de datos, mensajes y control; caduca en cinco minutos. Una actividad concurrente obliga a revisar otra vez.
- Eliminación lógica recuperable: se oculta la ficha del CRM y del Inbox, cierra sus conversaciones en Humano, incrementa sus fronteras de autorización y cancela únicamente envíos no iniciados. Un envío en curso o una operación financiera conocida pendiente bloquean la eliminación hasta aclarar su resultado.
- Se retiran las rutas activas del contacto y se libera su teléfono. La siguiente entrada auténtica obtiene otro contacto, conversación e identidad de canal. No hereda memoria, elección de plan, autorización financiera ni consentimiento comercial. Los eventos atrasados y las importaciones anteriores a la eliminación se conservan en su generación original, incluidos alias autenticados de WhatsApp y reutilizaciones sucesivas.
- Mensajes, archivos, recibos del proveedor, asignaciones, órdenes y referencias financieras mantienen sus identificadores originales. La copia de recuperación y las referencias de rutas se cifran en el almacén institucional existente. No hay DDL, purga física, borrado SIIE, pago ni reasignación académica.
- **No contactar prevalece**: se oculta la ficha, pero se conservan teléfono/rutas y la baja; ese número no se libera para evadir la solicitud. Unificar fichas requiere resolver primero la unificación activa. Las identidades de la integración antigua requieren revisión/migración antes de liberar rutas.
- CRM → **Papelera de contactos** permite restaurar. Si otra ficha ya ocupa el número o la identidad, se conserva la papelera y no se mezclan historiales. La restauración conserva Humano/cierre y no reactiva campañas ni herramientas financieras.

## Evidencia local

551 comprobaciones backend focalizadas y 9 de interfaz pasan. Incluyen 28 casos del nuevo ciclo: permisos negativos, confirmación no coercible, contraseña posterior a revisión, revisión alterada/vencida/de otro actor, cambio de mensaje o teléfono, aislamiento institucional, envío en curso, conciliación financiera, baja, repetición idempotente, recuperación y conflicto de número. El consumidor de ingreso real se ejecutó con transporte/almacén aislados: entrada nueva crea otro hilo; entrada tardía mantiene el anterior y no agenda IA. Los SQL nuevos se convierten con el dialecto productivo y se analizan mediante PostgreSQL AST. Dos casos adicionales ejecutan el SQL de alias sobre SQLite aislado: una ruta retirada queda excluida y una baja con ruta conservada sigue ligada al hilo Humano anterior. No son llamadas externas ni una aceptación universal de canales.

Tipos, ESLint modificado, Ruff E9/F y build `vite.workspace.config.ts` pasan; se conserva la advertencia histórica de chunks grandes. El primer intento de build usó un nombre de configuración inexistente; se corrigió el comando, no el código del producto. Los fixtures anteriores de recepción se ampliaron con la ausencia explícita de rutas retiradas, manteniendo sus aserciones de bajas, edición e importación.

La publicación y el ensayo nativo se registran por separado a continuación; pytest por sí solo no acredita la liberación del número. La nueva inscripción completa desde formulario/webhook aún no se ha ejecutado. P25 conserva 22/32 operaciones observadas y 2/8 cierres; P26 conserva 0/8 aceptaciones y Producción desactivada.

## Estado del ensayo previo

Antes de esta implementación se reinició de forma reversible el contexto del único chat de prueba, se guardó su etapa Nuevo y se limpiaron los campos comerciales de tipo/interés. Se retiró su permiso financiero anterior y se dejó Humano; recepción SIIE habilitada, escrituras y pasarela desactivadas. Esto fue preparación, no eliminación de la ficha. El formulario Test abierto para revisar requisitos se cerró sin rellenar ni confirmar.

El ensayo posterior usará el mismo número con otra inscripción ficticia y documento distintos; los registros financieros anteriores permanecen separados. Identificadores y datos nominales sólo en el anexo privado local. No repetir formularios o emisiones existentes.

## Publicación y ensayo nativo

Código `a0cbbb5dae971a709426083e9f3e8c2a27b8f970` publicado en trabajo y despliegue; main conservada. Coolify: backend `ddbtfulfsxsdss5yr583ynt1` Finished/Success, duración 4 min 34 s; frontend `4cjoqpykxoros87vbbzuyyjz` Finished/Success, duración 1 min 4 s. Ambas corridas identifican ese commit. No se necesita otro redeploy del backend por este cierre documental.

Desde la interfaz recién publicada se revisó exclusivamente el contacto de prueba: una conversación y una identidad. Primera eliminación solicitó contraseña; tras autenticar se retiró del Inbox, cuya búsqueda quedó en cero, y apareció en la papelera. Se probó una restauración nativa, con confirmación de Humano, cierre conservado y clasificación SIIE sin promociones. Se ejecutó otra revisión y una segunda eliminación; volvió a pedir contraseña pese a la autenticación reciente anterior. La papelera actualizada contiene nuevamente ese único contacto y ofrece restaurarlo. Estado final: contacto de prueba eliminado de manera recuperable y número liberado. Dos eliminaciones y una restauración locales; ninguna inscripción, asignación, emisión, mensaje externo, pago o llamada SIIE nuevos.

Se solicitó una entrada genuina desde el mismo número para verificar en vivo el nuevo ContactId/ConversationId/IdentityId. **Pendiente** al corte: no se acredita creación del nuevo chat ni el recorrido automático desde otro formulario. La conservación de generaciones y el ingreso nuevo/tardío están cubiertos localmente; no se convierten en una prueba externa sin esa entrada.

## Entrada nueva tras papelera y piloto propio

El 2 de diciembre llegó un mensaje auténtico a las **14:18 Bogotá** usando el mismo número de prueba. Se observó un UUID de conversación distinto del archivado, historial nuevo desde ese saludo, memoria inicialmente vacía y ausencia de identificación SIIE corroborada. Las referencias nominales se conservan sólo en el protocolo privado. Esto completa la comprobación nativa de reutilización del número tras la eliminación recuperable; no es una prueba de que las tres tablas físicas fueron recreadas ni de que todo evento atrasado posible esté cubierto.

Después se registró una inscripción ficticia nueva en SIIE Test. Su webhook y verificación de identidad pertenecen al chat nuevo; no se reutilizaron el permiso, las operaciones ni el PDF del archivado. Hubo interrupción por Humano y reanudación administrativa explícita; luego la IA asignó contado, emitió el volante y adjuntó el PDF con un intento y Leído. Véase PREICFES_NEW_SUPPORT_RECOVERY_20261202.md para límites, incidencias y cierre. El contacto anterior permanece recuperable; no se restauró ni purgó durante este ensayo.

## Reutilización adicional para el ensayo financiado

Por nueva solicitud del titular se revisó y retiró de forma recuperable la atención usada en contado, otra vez con contraseña posterior a la revisión. Una conversación y una identidad; búsqueda actualizada cero. La entrada auténtica de las 15:37 Bogotá creó otra conversación distinta de ambas anteriores, en IA y con memoria vacía. Se completó un formulario ficticio Test propio y la IA llevó el nuevo trámite hasta el PDF del abono financiado, con un intento y Leído, sin pausa Humano ni reanudación administrativa durante el flujo. No se restauraron, alteraron o reutilizaron las operaciones financieras anteriores. El [informe del ensayo financiado](PREICFES_FINANCED_RESTART_20261202.md) conserva la secuencia y sus límites; referencias nominales sólo en el protocolo privado.
