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

549 comprobaciones backend focalizadas y 9 de interfaz pasan. Incluyen 26 casos del nuevo ciclo: permisos negativos, confirmación no coercible, contraseña posterior a revisión, revisión alterada/vencida/de otro actor, cambio de mensaje o teléfono, aislamiento institucional, envío en curso, conciliación financiera, baja, repetición idempotente, recuperación y conflicto de número. El consumidor de ingreso real se ejecutó con transporte/almacén aislados: entrada nueva crea otro hilo; entrada tardía mantiene el anterior y no agenda IA. Los SQL nuevos se convierten con el dialecto productivo y se analizan mediante PostgreSQL AST. No son llamadas externas ni una aceptación universal de canales.

Tipos, ESLint modificado, Ruff E9/F y build `vite.workspace.config.ts` pasan; se conserva la advertencia histórica de chunks grandes. El primer intento de build usó un nombre de configuración inexistente; se corrigió el comando, no el código del producto. Los fixtures anteriores de recepción se ampliaron con la ausencia explícita de rutas retiradas, manteniendo sus aserciones de bajas, edición e importación.

Publicación y eliminación nativa del contacto de prueba se registrarán después de observarlas. No dar el número por liberado a partir de pytest. La nueva inscripción completa desde formulario/webhook aún no se ha ejecutado. P25 conserva 22/32 operaciones observadas y 2/8 cierres; P26 conserva 0/8 aceptaciones y Producción desactivada.

## Estado del ensayo previo

Antes de esta implementación se reinició de forma reversible el contexto del único chat de prueba, se guardó su etapa Nuevo y se limpiaron los campos comerciales de tipo/interés. Se retiró su permiso financiero anterior y se dejó Humano; recepción SIIE habilitada, escrituras y pasarela desactivadas. Esto fue preparación, no eliminación de la ficha. El formulario Test abierto para revisar requisitos se cerró sin rellenar ni confirmar.

El ensayo posterior usará el mismo número con otra inscripción ficticia y documento distintos; los registros financieros anteriores permanecen separados. Identificadores y datos nominales sólo en el anexo privado local. No repetir formularios o emisiones existentes.
