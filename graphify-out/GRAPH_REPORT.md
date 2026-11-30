# Grafo de continuidad de RinovaPlus

Vista específica de continuidad compilada el 30 de noviembre de 2026. Conserva los cortes históricos 24–28 y las fechas propias de nuevas fuentes; el AST refleja el checkout al construir. No equivale por sí sola a una lectura productiva en vivo ni a un inventario completo del repositorio o sus conversaciones.

Esta vista específica complementa el grafo general histórico en `graphify-out/live-project-20261126/`; no lo sustituye ni lo modifica.

## Alcance y procedencia

92 fuentes documentales/JSON agregados con lectura completa hasta EOF y SHA-256, más 118 archivos de código por AST. La vista dirigida contiene 2086 nodos y 4523 aristas en 124 comunidades. No incluye fichas nominales, teléfonos ni conversaciones privadas. El número de nodos no mide implementación ni aceptación.

Candidatos fechados presentes pero fuera de la selección semántica: []. Su aparición se informa; no se finge haberlos extraído.

## Integridad y límites

La extracción AST aporta 1400 nodos y 4802 aristas. Se excluyen de la vista 1104 aristas con extremo ausente. Sus afirmaciones originales se conservan en raw-extraction.json y sus detalles en integrity.json. Son referencias/importaciones fuera del ámbito o destinos no resueltos; no se han inventado nodos para completarlas.

También se excluyen explícitamente 2 autobucle(s) emitido(s) por el AST. Los originales permanecen en integrity.json y raw-extraction.json: un autobucle del extractor no acredita por sí mismo recursión funcional. Esta separación hace visible lo que Graphify descartaría internamente al construir la vista.

Hay 14 par(es) dirigido(s) con varias afirmaciones (16 arista(s) compactada(s)). Una identidad AST puede agrupar referencias de distintas líneas: no equivale a dos implementaciones distintas en este grafo. parallel_assertions preserva las procedencias en graph.json; el original completo permanece en raw-extraction.json.

Pares compactados y ubicaciones: [{"source": "backend_tests_test_social_delivery_diagnostics_test_authentic_request_text_is_replyable_on_both_meta_channels_without_folder_grants", "target": "backend_tests_test_social_delivery_diagnostics_py_parametrize", "locations": [{"source_file": "backend/tests/test_social_delivery_diagnostics.py", "source_location": "L17"}, {"source_file": "backend/tests/test_social_delivery_diagnostics.py", "source_location": "L18"}]}, {"source": "frontend_src_institution_comments", "target": "frontend_src_institution_api", "locations": [{"source_file": "frontend/src/institution/Comments.tsx", "source_location": "L5"}, {"source_file": "frontend/src/institution/Comments.tsx", "source_location": "L6"}]}, {"source": "frontend_src_test_commentthreads_test", "target": "frontend_src_institution_api", "locations": [{"source_file": "frontend/src/test/commentThreads.test.tsx", "source_location": "L10"}, {"source_file": "frontend/src/test/commentThreads.test.tsx", "source_location": "L11"}]}, {"source": "backend_app_institutional_prospect_import", "target": "backend_app_institutional_prospect_import_prepare", "locations": [{"source_file": "backend/app/institutional/prospect_import.py", "source_location": "L109"}, {"source_file": "backend/app/institutional/prospect_import.py", "source_location": "L171"}]}, {"source": "backend_tests_test_storage_contention_test_snapshot_reads_and_serialized_writes_both_require_live_scope_and_authority", "target": "backend_tests_test_storage_contention_py_parametrize", "locations": [{"source_file": "backend/tests/test_storage_contention.py", "source_location": "L57"}, {"source_file": "backend/tests/test_storage_contention.py", "source_location": "L58"}]}, {"source": "backend_tests_test_grounded_social_replies_test_message_worker_sends_generated_text_or_hands_off", "target": "backend_tests_test_grounded_social_replies_py_parametrize", "locations": [{"source_file": "backend/tests/test_grounded_social_replies.py", "source_location": "L241"}, {"source_file": "backend/tests/test_grounded_social_replies.py", "source_location": "L244"}, {"source_file": "backend/tests/test_grounded_social_replies.py", "source_location": "L245"}, {"source_file": "backend/tests/test_grounded_social_replies.py", "source_location": "L246"}]}, {"source": "backend_tests_test_language_complexity_test_current_need_not_crm_stage_selects_cost_route", "target": "backend_tests_test_language_complexity_py_parametrize", "locations": [{"source_file": "backend/tests/test_language_complexity.py", "source_location": "L19"}, {"source_file": "backend/tests/test_language_complexity.py", "source_location": "L30"}]}, {"source": "frontend_src_modules_agents_agentspanel_agentspanel", "target": "frontend_src_modules_agents_agentspanel_emptystage", "locations": [{"source_file": "frontend/src/modules/agents/AgentsPanel.tsx", "source_location": "L131"}, {"source_file": "frontend/src/modules/agents/AgentsPanel.tsx", "source_location": "L1691"}]}, {"source": "frontend_src_shared_siieenvironment", "target": "frontend_src_shared_siieenvironment_siieenvironment", "locations": [{"source_file": "frontend/src/shared/siieEnvironment.ts", "source_location": "L3"}, {"source_file": "frontend/src/shared/siieEnvironment.ts", "source_location": "L35"}]}, {"source": "backend_app_institutional_commercial_followup", "target": "backend_app_institutional_commercial_followup_apply", "locations": [{"source_file": "backend/app/institutional/commercial_followup.py", "source_location": "L525"}, {"source_file": "backend/app/institutional/commercial_followup.py", "source_location": "L552"}]}, {"source": "frontend_src_institution_workspace", "target": "frontend_src_institution_inboxpresentation", "locations": [{"source_file": "frontend/src/institution/Workspace.tsx", "source_location": "L44"}, {"source_file": "frontend/src/institution/Workspace.tsx", "source_location": "L56"}]}, {"source": "backend_app_institutional_whatsapp_gemini_worker_once", "target": "backend_app_institutional_workspace_primary", "locations": [{"source_file": "backend/app/institutional/whatsapp_gemini.py", "source_location": "L771"}, {"source_file": "backend/app/institutional/whatsapp_gemini.py", "source_location": "L775"}]}, {"source": "backend_app_institutional_comment_ai_drafts_suggest", "target": "backend_app_institutional_workspace_primary", "locations": [{"source_file": "backend/app/institutional/comment_ai.py", "source_location": "L403"}, {"source_file": "backend/app/institutional/comment_ai.py", "source_location": "L409"}]}, {"source": "backend_app_institutional_comment_automation_worker_once", "target": "backend_app_institutional_workspace_primary", "locations": [{"source_file": "backend/app/institutional/comment_automation.py", "source_location": "L449"}, {"source_file": "backend/app/institutional/comment_automation.py", "source_location": "L453"}]}].

Enlaces documento→código: 31, exclusivamente por rutas literales presentes en las fuentes. Dirección conservada mediante DiGraph. Graphify agrupa comunidades sobre una proyección no dirigida internamente; esto no cambia la dirección de las aristas exportadas.

## Seguimientos: lectura correcta

El avance comercial, la etapa CRM, el consentimiento y los recibos de entrega son conceptos distintos. Los cortes documentan formulario enviado, interés confirmado y casos por aclarar; una respuesta no equivale a matrícula. Los avances excluyen la reactivación general y orientan el próximo seguimiento. Los borradores de flujos no prueban activación ni aprobación de Meta. Consultar las fuentes y fechas de cada nodo antes de usarlo para actuar.

P23 conserva 0/9 aceptaciones: la recepción real SIIE no equivale al evento sintético, a vínculo de identidad aceptado ni a PDF/pagos finalizados. P24 sigue como diagnóstico: 0% de implementación y 0/6 aceptaciones. Las propuestas de rendimiento no se presentan como cambios publicados. Los errores y cortes históricos permanecen diferenciados del estado actual.

## Comunidades y cohesión

La cohesión es el resultado numérico de Graphify, sin umbral de aprobación.

| Comunidad | Nodos | Cohesión |
|---|---:|---:|
| providers.py | 71 | 0.060362173038229376 |
| test comment private.py | 53 | 0.07474600870827286 |
| Seguimiento comercial | 51 | 0.0784313725490196 |
| Espacio institucional | 47 | 0.0786308973172988 |
| Becas opcionales y valor de | 46 | 0.05893719806763285 |
| grounded replies.py | 34 | 0.10338680926916222 |
| Gestión de campañas | 33 | 0.16856060606060605 |
| Avance comercial y exclusiones | 32 | 0.08064516129032258 |
| api.tsx | 32 | 0.10483870967741936 |
| Importación de noviembre y campañas | 31 | 0.11827956989247312 |
| .transaction() | 30 | 0.15632183908045977 |
| comment automation.py | 30 | 0.14482758620689656 |
| domain.py | 30 | 0.10574712643678161 |
| Panel de mensajería masiva | 29 | 0.0812807881773399 |
| useInstitution() | 29 | 0.15270935960591134 |
| channel workspace.py | 28 | 0.11375661375661375 |
| whatsapp gemini.py | 28 | 0.12962962962962962 |
| test language stages.py | 28 | 0.15343915343915343 |
| Worker | 27 | 0.11965811965811966 |
| siie local.py | 27 | 0.11965811965811966 |
| automatic optout.py | 26 | 0.1076923076923077 |
| campaign models.py | 26 | 0.11384615384615385 |
| siie preicfes.py | 26 | 0.23692307692307693 |
| Panel de campañas y seguimiento | 26 | 0.09230769230769231 |
| Seguimientos con beca activados sin | 25 | 0.11 |
| workspace.py | 25 | 0.12 |
| test siie environment finance.py | 25 | 0.12 |
| Guardado concurrente y baja expresa | 24 | 0.10869565217391304 |
| InboxPresentation.tsx | 24 | 0.10507246376811594 |
| Seguimientos con beca aprobados por | 23 | 0.1225296442687747 |
| prospect import.py | 23 | 0.2015810276679842 |
| Workers | 23 | 0.1225296442687747 |
| channel outbox.py | 23 | 0.1541501976284585 |
| test uncertain turn continuation.py | 23 | 0.1225296442687747 |
| Comments.tsx | 23 | 0.11067193675889328 |
| Seguimiento por tiempo y lista | 22 | 0.11688311688311688 |
| Strict | 22 | 0.11255411255411256 |
| Eventos y recibos entrantes | 21 | 0.18571428571428572 |
| Evidencia posterior de seguimiento —27Nov2026 | 20 | 0.1631578947368421 |
| campaign inactivity.py | 20 | 0.2 |
| Seguimientos con beca desde campañas | 20 | 0.1368421052631579 |
| Baja global y negociación con | 20 | 0.1 |
| HTTPException | 19 | 0.24561403508771928 |
| test continuity pilot.py | 19 | 0.17543859649122806 |
| current() | 19 | 0.1695906432748538 |
| siie webhook.py | 19 | 0.16374269005847952 |
| generation.py | 19 | 0.14035087719298245 |
| Tres seguimientos por avance activados | 18 | 0.1568627450980392 |
| Formularios, orientación de pago y | 18 | 0.1503267973856209 |
| Inbox: remarketing e identidad de | 18 | 0.1111111111111111 |
| Gestión de campañas | 17 | 0.3014705882352941 |
| Precios recuperados, comentarios y escala | 17 | 0.125 |
| DiagnosticsWorkspace.tsx | 17 | 0.16176470588235295 |
| Seguimiento y preferencias | 16 | 0.16666666666666666 |
| Evidencia final de seguimiento desde | 16 | 0.19166666666666668 |
| Entrega y listas de seguimiento | 16 | 0.175 |
| Evidencia final de bloqueos y | 16 | 0.19166666666666668 |
| api.py | 16 | 0.23333333333333334 |
| rows() | 16 | 0.26666666666666666 |
| test reply turns.py | 16 | 0.24166666666666667 |
| runtime() | 16 | 0.30833333333333335 |
| Bloqueos del servidor y prioridad | 16 | 0.19166666666666668 |
| Contrato y límites SIIE | 16 | 0.14166666666666666 |
| Importación de prospectos | 15 | 0.21904761904761905 |
| siie preicfes client.py | 15 | 0.26666666666666666 |
| Continuidad del Inbox, voces y | 15 | 0.13333333333333333 |
| Inbox: stickers, turnos pendientes y | 15 | 0.13333333333333333 |
| Inbox: página acotada y recuperación | 15 | 0.13333333333333333 |
| campaign runtime.py | 14 | 0.3626373626373626 |
| Eventos y recibos entrantes | 14 | 0.21978021978021978 |
| channel recovery.py | 14 | 0.24175824175824176 |
| test language complexity.py | 14 | 0.2857142857142857 |
| Evidencia agregada de baja global | 14 | 0.14285714285714285 |
| postgres sql() | 13 | 0.2564102564102564 |
| Cursor | 13 | 0.23076923076923078 |
| Información pendiente por programa — | 13 | 0.15384615384615385 |
| Auditoría integral de fichas y | 13 | 0.1794871794871795 |
| Importación del lote 2026 | 12 | 0.16666666666666666 |
| Políticas de campañas | 12 | 0.24242424242424243 |
| Duraciones, jornadas y herencia de | 12 | 0.16666666666666666 |
| SIIE: diagnóstico mínimo de rechazos | 12 | 0.16666666666666666 |
| Evidencia agregada de formularios, pago | 11 | 0.2 |
| test siie validation diagnostics.py | 11 | 0.38181818181818183 |
| AgentsPanel.tsx | 11 | 0.2545454545454545 |
| Eventos y recibos entrantes | 10 | 0.35555555555555557 |
| language resilience.py | 10 | 0.26666666666666666 |
| Registration | 10 | 0.37777777777777777 |
| test social diagnostics contacts.py | 10 | 0.24444444444444444 |
| test storage contention.py | 10 | 0.24444444444444444 |
| Motores por etapa | 10 | 0.2222222222222222 |
| Campaña PRE-ICFES y destinos | 9 | 0.2222222222222222 |
| Piloto y recepción SIIE | 9 | 0.2222222222222222 |
| Diagnóstico de listas | 9 | 0.2222222222222222 |
| Detalle de conversación | 8 | 0.35714285714285715 |
| Informe y consultas agregadas | 8 | 0.25 |
| Horarios y costes | 8 | 0.25 |
| LanguageResilience.tsx | 7 | 0.3333333333333333 |
| Respuesta y entrada al Inbox | 6 | 0.3333333333333333 |
| Ediciones y remitentes | 6 | 0.3333333333333333 |
| Prospectos y promoción PRE-ICFES | 6 | 0.3333333333333333 |
| Campañas por programa | 6 | 0.3333333333333333 |
| Corte SIIE entorno y piloto | 6 | 0.3333333333333333 |
| ConversationSalesMemory.tsx | 6 | 0.3333333333333333 |
| broadcast consent correction.py | 5 | 0.4 |
| Entrega y recibos | 5 | 0.6 |
| Espera interna y continuidad | 5 | 0.5 |
| Recuperación de respuestas | 5 | 0.4 |
| # P22 · Costo y | 4 | 0.5 |
| Preferencias y exclusiones | 4 | 0.6666666666666666 |
| Entry | 4 | 0.5 |
| Política de abono inicial | 4 | 0.5 |
| Contención de almacenamiento | 4 | 0.5 |
| Intereses en clases abiertas | 4 | 0.5 |
| Preparación del receptor SIIE | 4 | 0.6666666666666666 |
| Métricas de campañas | 3 | 0.6666666666666666 |
| # P22 · Selección económica | 2 | 1.0 |
| # SIIE · Consulta del | 2 | 1.0 |
| # SIIE: financiación y diagnóstico | 2 | 1.0 |
| Promoción y bandeja entrante | 2 | 1.0 |
| { | 2 | 1.0 |
| { | 2 | 1.0 |
| { | 2 | 1.0 |
| { | 2 | 1.0 |
| Evidencia agregada SIIE Test | 1 | 1.0 |

## Nodos centrales

```json
[
  {
    "id": "backend_app_institutional_workspace_rows",
    "label": "rows()",
    "degree": 56
  },
  {
    "id": "frontend_src_institution_api_useinstitution",
    "label": "useInstitution()",
    "degree": 46
  },
  {
    "id": "backend_app_institutional_siie_webhook_strict",
    "label": "Strict",
    "degree": 39
  },
  {
    "id": "backend_app_institutional_postgres_dialect_postgres_sql",
    "label": "postgres_sql()",
    "degree": 34
  },
  {
    "id": "backend_app_institutional_campaigns_key",
    "label": "key()",
    "degree": 32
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

Cero invocaciones externas de modelos desde este constructor. La extracción semántica fue realizada por la sesión y sus subagentes; sus tokens y coste no se midieron. Los ceros heredados del protocolo no representan consumo total nulo. AST y exportación son locales. Versión Graphify: `0.9.36`. Huella de entradas: `a4a6bb1c270797d4f575c36f61995dcdcc3b690f8d0286f7cc41719f80becf46`. El informe nativo de la API Graphify se conserva como graphify-analysis-native.md; este es el informe en español.
