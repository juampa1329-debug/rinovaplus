# Grafo de continuidad de RinovaPlus

Vista específica de continuidad compilada el 30 de noviembre de 2026. Conserva los cortes históricos 24–28 y las fechas propias de nuevas fuentes; el AST refleja el checkout al construir. No equivale por sí sola a una lectura productiva en vivo ni a un inventario completo del repositorio o sus conversaciones.

Esta vista específica complementa el grafo general histórico en `graphify-out/live-project-20261126/`; no lo sustituye ni lo modifica.

## Alcance y procedencia

88 fuentes documentales/JSON agregados con lectura completa hasta EOF y SHA-256, más 103 archivos de código por AST. La vista dirigida contiene 1889 nodos y 3943 aristas en 108 comunidades. No incluye fichas nominales, teléfonos ni conversaciones privadas. El número de nodos no mide implementación ni aceptación.

Candidatos fechados presentes pero fuera de la selección semántica: []. Su aparición se informa; no se finge haberlos extraído.

## Integridad y límites

La extracción AST aporta 1207 nodos y 4082 aristas. Se excluyen de la vista 966 aristas con extremo ausente. Sus afirmaciones originales se conservan en raw-extraction.json y sus detalles en integrity.json. Son referencias/importaciones fuera del ámbito o destinos no resueltos; no se han inventado nodos para completarlas.

También se excluyen explícitamente 1 autobucle(s) emitido(s) por el AST. Los originales permanecen en integrity.json y raw-extraction.json: un autobucle del extractor no acredita por sí mismo recursión funcional. Esta separación hace visible lo que Graphify descartaría internamente al construir la vista.

Hay 11 par(es) dirigido(s) con varias afirmaciones (13 arista(s) compactada(s)). Una identidad AST puede agrupar referencias de distintas líneas: no equivale a dos implementaciones distintas en este grafo. parallel_assertions preserva las procedencias en graph.json; el original completo permanece en raw-extraction.json.

Pares compactados y ubicaciones: [{"source": "backend_app_institutional_prospect_import", "target": "backend_app_institutional_prospect_import_prepare", "locations": [{"source_file": "backend/app/institutional/prospect_import.py", "source_location": "L109"}, {"source_file": "backend/app/institutional/prospect_import.py", "source_location": "L171"}]}, {"source": "backend_tests_test_storage_contention_test_snapshot_reads_and_serialized_writes_both_require_live_scope_and_authority", "target": "backend_tests_test_storage_contention_py_parametrize", "locations": [{"source_file": "backend/tests/test_storage_contention.py", "source_location": "L57"}, {"source_file": "backend/tests/test_storage_contention.py", "source_location": "L58"}]}, {"source": "backend_tests_test_grounded_social_replies_test_message_worker_sends_generated_text_or_hands_off", "target": "backend_tests_test_grounded_social_replies_py_parametrize", "locations": [{"source_file": "backend/tests/test_grounded_social_replies.py", "source_location": "L241"}, {"source_file": "backend/tests/test_grounded_social_replies.py", "source_location": "L244"}, {"source_file": "backend/tests/test_grounded_social_replies.py", "source_location": "L245"}, {"source_file": "backend/tests/test_grounded_social_replies.py", "source_location": "L246"}]}, {"source": "backend_tests_test_language_complexity_test_current_need_not_crm_stage_selects_cost_route", "target": "backend_tests_test_language_complexity_py_parametrize", "locations": [{"source_file": "backend/tests/test_language_complexity.py", "source_location": "L19"}, {"source_file": "backend/tests/test_language_complexity.py", "source_location": "L30"}]}, {"source": "frontend_src_modules_agents_agentspanel_agentspanel", "target": "frontend_src_modules_agents_agentspanel_emptystage", "locations": [{"source_file": "frontend/src/modules/agents/AgentsPanel.tsx", "source_location": "L131"}, {"source_file": "frontend/src/modules/agents/AgentsPanel.tsx", "source_location": "L1691"}]}, {"source": "frontend_src_shared_siieenvironment", "target": "frontend_src_shared_siieenvironment_siieenvironment", "locations": [{"source_file": "frontend/src/shared/siieEnvironment.ts", "source_location": "L3"}, {"source_file": "frontend/src/shared/siieEnvironment.ts", "source_location": "L35"}]}, {"source": "backend_app_institutional_commercial_followup", "target": "backend_app_institutional_commercial_followup_apply", "locations": [{"source_file": "backend/app/institutional/commercial_followup.py", "source_location": "L525"}, {"source_file": "backend/app/institutional/commercial_followup.py", "source_location": "L552"}]}, {"source": "frontend_src_institution_workspace", "target": "frontend_src_institution_inboxpresentation", "locations": [{"source_file": "frontend/src/institution/Workspace.tsx", "source_location": "L44"}, {"source_file": "frontend/src/institution/Workspace.tsx", "source_location": "L56"}]}, {"source": "backend_app_institutional_whatsapp_gemini_worker_once", "target": "backend_app_institutional_workspace_primary", "locations": [{"source_file": "backend/app/institutional/whatsapp_gemini.py", "source_location": "L770"}, {"source_file": "backend/app/institutional/whatsapp_gemini.py", "source_location": "L774"}]}, {"source": "backend_app_institutional_comment_ai_drafts_suggest", "target": "backend_app_institutional_workspace_primary", "locations": [{"source_file": "backend/app/institutional/comment_ai.py", "source_location": "L403"}, {"source_file": "backend/app/institutional/comment_ai.py", "source_location": "L409"}]}, {"source": "backend_app_institutional_comment_automation_worker_once", "target": "backend_app_institutional_workspace_primary", "locations": [{"source_file": "backend/app/institutional/comment_automation.py", "source_location": "L449"}, {"source_file": "backend/app/institutional/comment_automation.py", "source_location": "L453"}]}].

Enlaces documento→código: 31, exclusivamente por rutas literales presentes en las fuentes. Dirección conservada mediante DiGraph. Graphify agrupa comunidades sobre una proyección no dirigida internamente; esto no cambia la dirección de las aristas exportadas.

## Seguimientos: lectura correcta

El avance comercial, la etapa CRM, el consentimiento y los recibos de entrega son conceptos distintos. Los cortes documentan formulario enviado, interés confirmado y casos por aclarar; una respuesta no equivale a matrícula. Los avances excluyen la reactivación general y orientan el próximo seguimiento. Los borradores de flujos no prueban activación ni aprobación de Meta. Consultar las fuentes y fechas de cada nodo antes de usarlo para actuar.

P23 conserva 0/9 aceptaciones: la recepción real SIIE no equivale al evento sintético, a vínculo de identidad aceptado ni a PDF/pagos finalizados. P24 sigue como diagnóstico: 0% de implementación y 0/6 aceptaciones. Las propuestas de rendimiento no se presentan como cambios publicados. Los errores y cortes históricos permanecen diferenciados del estado actual.

## Comunidades y cohesión

La cohesión es el resultado numérico de Graphify, sin umbral de aprobación.

| Comunidad | Nodos | Cohesión |
|---|---:|---:|
| Gestión de campañas | 139 | 0.05421749556876238 |
| Eventos y recibos entrantes | 72 | 0.05516431924882629 |
| domain.py | 69 | 0.052429667519181586 |
| Strict | 55 | 0.0531986531986532 |
| Seguimiento comercial | 51 | 0.0784313725490196 |
| Espacio institucional | 47 | 0.0786308973172988 |
| grounded replies.py | 36 | 0.10158730158730159 |
| api.tsx | 35 | 0.09411764705882353 |
| .transaction() | 33 | 0.13636363636363635 |
| Avance comercial y exclusiones | 32 | 0.08064516129032258 |
| Importación de noviembre y campañas | 31 | 0.11827956989247312 |
| Panel de mensajería masiva | 29 | 0.0812807881773399 |
| test language stages.py | 28 | 0.15343915343915343 |
| useInstitution() | 27 | 0.15954415954415954 |
| comment automation.py | 26 | 0.16307692307692306 |
| whatsapp gemini.py | 26 | 0.16 |
| workspace.py | 26 | 0.11384615384615385 |
| siie preicfes.py | 26 | 0.23692307692307693 |
| Panel de campañas y seguimiento | 26 | 0.09230769230769231 |
| Formularios, orientación de pago y | 25 | 0.11333333333333333 |
| Seguimientos con beca activados sin | 25 | 0.11 |
| siie webhook.py | 25 | 0.14333333333333334 |
| InboxPresentation.tsx | 24 | 0.10507246376811594 |
| Seguimiento con cierre a sesenta | 23 | 0.11462450592885376 |
| Becas opcionales y valor de | 23 | 0.1225296442687747 |
| Seguimientos con beca aprobados por | 23 | 0.1225296442687747 |
| prospect import.py | 23 | 0.2015810276679842 |
| Seguimiento por tiempo y lista | 21 | 0.12857142857142856 |
| test uncertain turn continuation.py | 21 | 0.14285714285714285 |
| test siie environment finance.py | 21 | 0.1523809523809524 |
| Seguimientos con beca desde campañas | 20 | 0.1368421052631579 |
| Baja global y negociación con | 20 | 0.1 |
| Evidencia posterior de seguimiento —27Nov2026 | 19 | 0.16374269005847952 |
| Importación de prospectos | 19 | 0.16374269005847952 |
| Guardado concurrente y baja expresa | 19 | 0.14035087719298245 |
| Tres seguimientos por avance activados | 18 | 0.1568627450980392 |
| HTTPException | 18 | 0.2679738562091503 |
| Inbox: remarketing e identidad de | 18 | 0.1111111111111111 |
| api.py | 17 | 0.19852941176470587 |
| test continuity pilot.py | 17 | 0.19852941176470587 |
| test reply turns.py | 17 | 0.21323529411764705 |
| current() | 17 | 0.19852941176470587 |
| siie registration.py | 17 | 0.19852941176470587 |
| Precios recuperados, comentarios y escala | 17 | 0.125 |
| Seguimiento y preferencias | 16 | 0.16666666666666666 |
| Evidencia final de seguimiento desde | 16 | 0.19166666666666668 |
| Entrega y listas de seguimiento | 16 | 0.175 |
| Evidencia final de bloqueos y | 16 | 0.19166666666666668 |
| Bloqueos del servidor y prioridad | 16 | 0.19166666666666668 |
| Contrato y límites SIIE | 16 | 0.14166666666666666 |
| Cursor | 15 | 0.19047619047619047 |
| siie local.py | 15 | 0.20952380952380953 |
| siie preicfes client.py | 15 | 0.26666666666666666 |
| generation.py | 15 | 0.17142857142857143 |
| Continuidad del Inbox, voces y | 15 | 0.13333333333333333 |
| DiagnosticsWorkspace.tsx | 15 | 0.17142857142857143 |
| Inbox: stickers, turnos pendientes y | 15 | 0.13333333333333333 |
| Inbox: página acotada y recuperación | 15 | 0.13333333333333333 |
| test grounded social replies.py | 14 | 0.25274725274725274 |
| postgres sql() | 14 | 0.23076923076923078 |
| Evidencia agregada de baja global | 14 | 0.14285714285714285 |
| test language complexity.py | 13 | 0.32051282051282054 |
| Información pendiente por programa — | 13 | 0.15384615384615385 |
| Auditoría integral de fichas y | 13 | 0.1794871794871795 |
| Importación del lote 2026 | 12 | 0.16666666666666666 |
| Políticas de campañas | 12 | 0.24242424242424243 |
| language resilience.py | 12 | 0.21212121212121213 |
| program commercial.py | 12 | 0.22727272727272727 |
| Duraciones, jornadas y herencia de | 12 | 0.16666666666666666 |
| SIIE: diagnóstico mínimo de rechazos | 12 | 0.16666666666666666 |
| AgentsPanel.tsx | 11 | 0.2545454545454545 |
| diagnostics.py | 10 | 0.26666666666666666 |
| Motores por etapa | 10 | 0.2222222222222222 |
| Campaña PRE-ICFES y destinos | 9 | 0.2222222222222222 |
| project() | 9 | 0.3055555555555556 |
| Piloto y recepción SIIE | 9 | 0.2222222222222222 |
| Diagnóstico de listas | 9 | 0.2222222222222222 |
| Informe y consultas agregadas | 8 | 0.25 |
| Horarios y costes | 8 | 0.25 |
| voice transcripts.py | 7 | 0.2857142857142857 |
| LanguageResilience.tsx | 7 | 0.3333333333333333 |
| Respuesta y entrada al Inbox | 6 | 0.3333333333333333 |
| Ediciones y remitentes | 6 | 0.3333333333333333 |
| Prospectos y promoción PRE-ICFES | 6 | 0.3333333333333333 |
| Campañas por programa | 6 | 0.3333333333333333 |
| Corte SIIE entorno y piloto | 6 | 0.3333333333333333 |
| ConversationSalesMemory.tsx | 6 | 0.3333333333333333 |
| Espera interna y continuidad | 5 | 0.5 |
| Recuperación de respuestas | 5 | 0.4 |
| Cierre vigente de siete días | 4 | 0.6666666666666666 |
| # P22 · Costo y | 4 | 0.5 |
| FinancialInstallment | 4 | 0.5 |
| Entry | 4 | 0.5 |
| Política de abono inicial | 4 | 0.5 |
| Contención de almacenamiento | 4 | 0.5 |
| Intereses en clases abiertas | 4 | 0.5 |
| Preparación del receptor SIIE | 4 | 0.6666666666666666 |
| Métricas de campañas | 3 | 0.6666666666666666 |
| Métricas de seguimiento | 3 | 0.6666666666666666 |
| Baja manual con motivo, confirmación, | 3 | 0.6666666666666666 |
| # P22 · Selección económica | 2 | 1.0 |
| # SIIE · Consulta del | 2 | 1.0 |
| # SIIE: financiación y diagnóstico | 2 | 1.0 |
| contact changes.py | 2 | 1.0 |
| env() | 2 | 1.0 |
| { | 2 | 1.0 |
| { | 2 | 1.0 |
| Evidencia agregada SIIE Test | 1 | 1.0 |

## Nodos centrales

```json
[
  {
    "id": "backend_app_institutional_workspace_rows",
    "label": "rows()",
    "degree": 51
  },
  {
    "id": "frontend_src_institution_api_useinstitution",
    "label": "useInstitution()",
    "degree": 40
  },
  {
    "id": "backend_app_institutional_siie_webhook_strict",
    "label": "Strict",
    "degree": 38
  },
  {
    "id": "backend_app_institutional_campaigns_key",
    "label": "key()",
    "degree": 32
  },
  {
    "id": "backend_app_institutional_campaign_runtime_guard",
    "label": "guard()",
    "degree": 29
  }
]
```

## Conexiones entre comunidades

```json
[
  {
    "source": "Estado general nativo versión cinco y traza de ajuste",
    "target": "Flujo y activador generales activos versión cinco",
    "source_files": [
      "artifacts/live/followup-60h-meta-benefits-20261127.json",
      "docs/adaptation/FOLLOWUP_60H_META_BENEFITS_20261127.md"
    ],
    "confidence": "INFERRED",
    "relation": "semantically_similar_to",
    "why": "inferred connection - not explicitly stated in source; crosses file types (code ↔ doc); connects across different repos/directories; semantically similar concepts with no structural link"
  },
  {
    "source": "Tres borradores sin destinatarios preparados, activaciones o pruebas",
    "target": "Tres campañas recargadas como borrador versión uno",
    "source_files": [
      "artifacts/live/followup-60h-meta-benefits-20261127.json",
      "docs/adaptation/FOLLOWUP_60H_META_BENEFITS_20261127.md"
    ],
    "confidence": "INFERRED",
    "relation": "semantically_similar_to",
    "why": "inferred connection - not explicitly stated in source; crosses file types (code ↔ doc); connects across different repos/directories; semantically similar concepts with no structural link"
  },
  {
    "source": "Dos flujos y activadores permanecen en borrador",
    "target": "Preflight inicial detectó referencia Meta obsoleta y fue corregido",
    "source_files": [
      "artifacts/live/scholarship-followup-drafts-20261128.json",
      "docs/adaptation/SCHOLARSHIP_FOLLOWUP_DRAFTS_20261128.md"
    ],
    "confidence": "INFERRED",
    "relation": "semantically_similar_to",
    "why": "inferred connection - not explicitly stated in source; crosses file types (code ↔ doc); connects across different repos/directories; semantically similar concepts with no structural link"
  },
  {
    "source": "Vínculos y variables corregidos sin nuevos envíos",
    "target": "Cero ejecuciones y operaciones nuevas de envío",
    "source_files": [
      "artifacts/live/scholarship-followup-drafts-20261128.json",
      "docs/adaptation/SCHOLARSHIP_FOLLOWUP_DRAFTS_20261128.md"
    ],
    "confidence": "INFERRED",
    "relation": "semantically_similar_to",
    "why": "inferred connection - not explicitly stated in source; crosses file types (code ↔ doc); connects across different repos/directories; semantically similar concepts with no structural link"
  },
  {
    "source": "Estados activos y misma población preservada en dos acciones",
    "target": "Mismos ciento noventa y cinco generales preservados dos veces",
    "source_files": [
      "artifacts/live/scholarship-followup-activation-20261128.json",
      "docs/adaptation/SCHOLARSHIP_FOLLOWUP_ACTIVATION_20261128.md"
    ],
    "confidence": "INFERRED",
    "relation": "semantically_similar_to",
    "why": "inferred connection - not explicitly stated in source; crosses file types (code ↔ doc); connects across different repos/directories; semantically similar concepts with no structural link"
  }
]
```

## Consultas sugeridas

Usar etiquetas presentes en graph.json; la búsqueda por términos no presentes puede omitir conceptos. El recorrido demuestra acceso al grafo, no ejecución de seguimiento ni estado productivo.

- `python backend/tools/conversation_continuity_graph.py query`
- `graphify query "P23 aceptación webhook recepción" --budget 1200`

## Reproducir y comprobar vigencia

Ejecutar con el intérprete local que tenga instalado graphifyy:

```text
python backend/tools/conversation_continuity_graph.py build
python backend/tools/conversation_continuity_graph.py check
```

`build` usa únicamente AST local y fragmentos revisados; no llama modelos, SQL, HTTP, RinovaPlus ni Meta. Exporta JSON antes del HTML y del informe; respeta el bloqueo de reducción de Graphify y no usa force. `check` compara SHA-256 de fuentes, fragmentos, constructor y grafo; también detecta documentos nuevos del ámbito fechado 24–28 de noviembre. Devuelve código 2 ante cambios, faltantes o nuevas fuentes aún no incluidas.

Cada construcción también regenera `query-followup.json` y `query-followup.txt` mediante una consulta real de Graphify, limitada a conceptos semánticos del informe de seguimiento y su evidencia final, profundidad1 y hasta8.000 tokens estimados. Usa sólo términos de etiquetas, conserva la dirección y excluye anclas documentales y módulos AST para acotar el vecindario. Exige que todos los nodos encontrados se impriman, sin truncamiento. El JSON guarda contadores, ámbito, comando reproducible y SHA-256 del grafo. No ejecuta acciones en RinovaPlus.

Para ampliar el ámbito, leer íntegramente el documento nuevo y añadir un fragmento `docs/adaptation/fragments/continuity-20261127-03.json` con `nodes`, `edges`, `hyperedges`, `coverage` (líneas hasta EOF) y `source_sha256` (bytes del archivo). Usar rutas relativas con `/`, `_origin: semantic`, evidencia y confianza; no basta actualizar el hash sin renovar la extracción. El constructor descubre todos los fragmentos de ese prefijo y exige cobertura sin solapamientos. Para nuevas áreas de código, ampliar CODE_SOURCES deliberadamente y reconstruir.

No se instalaron hooks de Git, observadores, servicios ni automatización de actualización. Esto es un snapshot; no se mantiene solo. El manifiesto enumera exactamente lo incluido. Los archivos graphify-out/ se escriben en el árbol de trabajo; su publicación depende de las reglas del repositorio.

La generación del HTML es local. El visualizador estándar de Graphify carga vis-network desde un CDN cuando se abre; no se descargó esa biblioteca durante la construcción. JSON, informe y comprobación de vigencia no la necesitan.

## Coste y reproducibilidad

Cero invocaciones externas de modelos desde este constructor. La extracción semántica fue realizada por la sesión y sus subagentes; sus tokens y coste no se midieron. Los ceros heredados del protocolo no representan consumo total nulo. AST y exportación son locales. Versión Graphify: `0.9.36`. Huella de entradas: `4b4be3d8e9f582d26fb8175a3441c4a6a28f442b4f6f28ba13632d36ff7b767c`. El informe nativo de la API Graphify se conserva como graphify-analysis-native.md; este es el informe en español.
