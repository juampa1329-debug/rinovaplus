# Grafo de continuidad de RinovaPlus

Vista específica de continuidad compilada el 16 de diciembre de 2026. Conserva los cortes históricos y las fechas propias de nuevas fuentes; el AST refleja el checkout al construir. No equivale por sí sola a una lectura productiva en vivo ni a un inventario completo del repositorio o sus conversaciones.

Esta vista específica complementa el grafo general histórico en `graphify-out/live-project-20261126/`; no lo sustituye ni lo modifica.

## Alcance y procedencia

234 fuentes documentales/JSON agregados con lectura completa hasta EOF y SHA-256, más 177 archivos de código por AST. La vista dirigida contiene 3737 nodos y 7689 aristas en 221 comunidades. No incluye fichas nominales, teléfonos ni conversaciones privadas. El número de nodos no mide implementación ni aceptación.

Candidatos fechados presentes pero fuera de la selección semántica: []. Su aparición se informa; no se finge haberlos extraído.

## Integridad y límites

La extracción AST aporta 2098 nodos y 7268 aristas. Se excluyen de la vista 1609 aristas con extremo ausente. Sus afirmaciones originales se conservan en raw-extraction.json y sus detalles en integrity.json. Son referencias/importaciones fuera del ámbito o destinos no resueltos; no se han inventado nodos para completarlas.

También se excluyen explícitamente 2 autobucle(s) emitido(s) por el AST. Los originales permanecen en integrity.json y raw-extraction.json: un autobucle del extractor no acredita por sí mismo recursión funcional. Esta separación hace visible lo que Graphify descartaría internamente al construir la vista.

Hay 29 par(es) dirigido(s) con varias afirmaciones (31 arista(s) compactada(s)). Una identidad AST puede agrupar referencias de distintas líneas: no equivale a dos implementaciones distintas en este grafo. parallel_assertions preserva las procedencias en graph.json; el original completo permanece en raw-extraction.json.

Pares compactados y ubicaciones: [{"source": "backend_app_institutional_followup_assignment", "target": "backend_app_institutional_campaigns", "locations": [{"source_file": "backend/app/institutional/followup_assignment.py", "source_location": "L16"}, {"source_file": "backend/app/institutional/followup_assignment.py", "source_location": "L88"}]}, {"source": "backend_app_institutional_followup_assignment", "target": "backend_app_institutional_followup_assignment_register", "locations": [{"source_file": "backend/app/institutional/followup_assignment.py", "source_location": "L275"}, {"source_file": "backend/app/institutional/followup_assignment.py", "source_location": "L293"}]}, {"source": "backend_tests_test_broadcast_registered_setup", "target": "backend_app_institutional_broadcast_prospects", "locations": [{"source_file": "backend/tests/test_broadcast_registered_setup.py", "source_location": "L12"}, {"source_file": "backend/tests/test_broadcast_registered_setup.py", "source_location": "L37"}]}, {"source": "backend_app_institutional_followup_recovery", "target": "backend_app_institutional_followup_recovery_register", "locations": [{"source_file": "backend/app/institutional/followup_recovery.py", "source_location": "L233"}, {"source_file": "backend/app/institutional/followup_recovery.py", "source_location": "L255"}]}, {"source": "backend_app_institutional_followup_routes", "target": "backend_app_institutional_followup_routes_review", "locations": [{"source_file": "backend/app/institutional/followup_routes.py", "source_location": "L23"}, {"source_file": "backend/app/institutional/followup_routes.py", "source_location": "L105"}]}, {"source": "backend_app_institutional_followup_routes", "target": "backend_app_institutional_followup_routes_prepare", "locations": [{"source_file": "backend/app/institutional/followup_routes.py", "source_location": "L91"}, {"source_file": "backend/app/institutional/followup_routes.py", "source_location": "L118"}]}, {"source": "backend_tests_test_campaign_replacement", "target": "backend_app_institutional_campaigns", "locations": [{"source_file": "backend/tests/test_campaign_replacement.py", "source_location": "L16"}, {"source_file": "backend/tests/test_campaign_replacement.py", "source_location": "L261"}]}, {"source": "backend_tests_test_campaign_replacement_test_unstarted_send_transfers_only_if_no_native_or_linked_work", "target": "backend_tests_test_campaign_replacement_py_parametrize", "locations": [{"source_file": "backend/tests/test_campaign_replacement.py", "source_location": "L192"}, {"source_file": "backend/tests/test_campaign_replacement.py", "source_location": "L193"}]}, {"source": "backend_tests_test_meta_history", "target": "backend_app_institutional_reply_delivery", "locations": [{"source_file": "backend/tests/test_meta_history.py", "source_location": "L14"}, {"source_file": "backend/tests/test_meta_history.py", "source_location": "L90"}]}, {"source": "backend_tests_test_social_delivery_diagnostics_test_authentic_request_text_is_replyable_on_both_meta_channels_without_folder_grants", "target": "backend_tests_test_social_delivery_diagnostics_py_parametrize", "locations": [{"source_file": "backend/tests/test_social_delivery_diagnostics.py", "source_location": "L17"}, {"source_file": "backend/tests/test_social_delivery_diagnostics.py", "source_location": "L18"}]}, {"source": "frontend_src_institution_comments", "target": "frontend_src_institution_api", "locations": [{"source_file": "frontend/src/institution/Comments.tsx", "source_location": "L5"}, {"source_file": "frontend/src/institution/Comments.tsx", "source_location": "L6"}]}, {"source": "frontend_src_test_commentthreads_test", "target": "frontend_src_institution_api", "locations": [{"source_file": "frontend/src/test/commentThreads.test.tsx", "source_location": "L10"}, {"source_file": "frontend/src/test/commentThreads.test.tsx", "source_location": "L11"}]}, {"source": "backend_app_institutional_prospect_import", "target": "backend_app_institutional_prospect_import_prepare", "locations": [{"source_file": "backend/app/institutional/prospect_import.py", "source_location": "L109"}, {"source_file": "backend/app/institutional/prospect_import.py", "source_location": "L171"}]}, {"source": "backend_app_institutional_prospect_phone_matches", "target": "backend_app_institutional_prospect_phone_matches_apply", "locations": [{"source_file": "backend/app/institutional/prospect_phone_matches.py", "source_location": "L38"}, {"source_file": "backend/app/institutional/prospect_phone_matches.py", "source_location": "L210"}]}, {"source": "backend_tests_test_storage_contention_test_snapshot_reads_and_serialized_writes_both_require_live_scope_and_authority", "target": "backend_tests_test_storage_contention_py_parametrize", "locations": [{"source_file": "backend/tests/test_storage_contention.py", "source_location": "L57"}, {"source_file": "backend/tests/test_storage_contention.py", "source_location": "L58"}]}, {"source": "backend_app_institutional_whatsapp_gemini", "target": "backend_app_institutional_whatsapp_gemini_dispatch_authorized", "locations": [{"source_file": "backend/app/institutional/whatsapp_gemini.py", "source_location": "L380"}, {"source_file": "backend/app/institutional/whatsapp_gemini.py", "source_location": "L385"}]}, {"source": "backend_app_institutional_whatsapp_gemini", "target": "backend_app_institutional_whatsapp_gemini_reply_context", "locations": [{"source_file": "backend/app/institutional/whatsapp_gemini.py", "source_location": "L470"}, {"source_file": "backend/app/institutional/whatsapp_gemini.py", "source_location": "L477"}]}, {"source": "backend_tests_test_grounded_social_replies_test_message_worker_sends_generated_text_or_hands_off", "target": "backend_tests_test_grounded_social_replies_py_parametrize", "locations": [{"source_file": "backend/tests/test_grounded_social_replies.py", "source_location": "L244"}, {"source_file": "backend/tests/test_grounded_social_replies.py", "source_location": "L247"}, {"source_file": "backend/tests/test_grounded_social_replies.py", "source_location": "L248"}, {"source_file": "backend/tests/test_grounded_social_replies.py", "source_location": "L249"}]}, {"source": "backend_tests_test_language_complexity_test_current_need_not_crm_stage_selects_cost_route", "target": "backend_tests_test_language_complexity_py_parametrize", "locations": [{"source_file": "backend/tests/test_language_complexity.py", "source_location": "L19"}, {"source_file": "backend/tests/test_language_complexity.py", "source_location": "L30"}]}, {"source": "frontend_src_modules_agents_agentspanel_agentspanel", "target": "frontend_src_modules_agents_agentspanel_emptystage", "locations": [{"source_file": "frontend/src/modules/agents/AgentsPanel.tsx", "source_location": "L131"}, {"source_file": "frontend/src/modules/agents/AgentsPanel.tsx", "source_location": "L1691"}]}, {"source": "backend_tests_test_siie_environment_finance_test_order_and_reconciliation_preserve_only_exact_whole_amount", "target": "backend_tests_test_siie_environment_finance_py_parametrize", "locations": [{"source_file": "backend/tests/test_siie_environment_finance.py", "source_location": "L370"}, {"source_file": "backend/tests/test_siie_environment_finance.py", "source_location": "L371"}]}, {"source": "frontend_src_shared_siieenvironment", "target": "frontend_src_shared_siieenvironment_siieenvironment", "locations": [{"source_file": "frontend/src/shared/siieEnvironment.ts", "source_location": "L3"}, {"source_file": "frontend/src/shared/siieEnvironment.ts", "source_location": "L35"}]}, {"source": "backend_app_institutional_broadcast_prospects_prospectsetup", "target": "backend_app_institutional_broadcast_models_consentwrite", "locations": [{"source_file": "backend/app/institutional/broadcast_prospects.py", "source_location": "L26"}, {"source_file": "backend/app/institutional/broadcast_prospects.py", "source_location": "L15"}]}, {"source": "backend_app_institutional_broadcast_prospects_setup", "target": "backend_app_institutional_broadcast_models_consentwrite", "locations": [{"source_file": "backend/app/institutional/broadcast_prospects.py", "source_location": "L295"}, {"source_file": "backend/app/institutional/broadcast_prospects.py", "source_location": "L295"}]}, {"source": "backend_app_institutional_commercial_followup", "target": "backend_app_institutional_commercial_followup_apply", "locations": [{"source_file": "backend/app/institutional/commercial_followup.py", "source_location": "L559"}, {"source_file": "backend/app/institutional/commercial_followup.py", "source_location": "L616"}]}, {"source": "frontend_src_institution_broadcastworkspace", "target": "frontend_src_institution_importcampaigndraft", "locations": [{"source_file": "frontend/src/institution/BroadcastWorkspace.tsx", "source_location": "L2"}, {"source_file": "frontend/src/institution/BroadcastWorkspace.tsx", "source_location": "L6"}]}, {"source": "frontend_src_institution_workspace", "target": "frontend_src_institution_inboxpresentation", "locations": [{"source_file": "frontend/src/institution/Workspace.tsx", "source_location": "L51"}, {"source_file": "frontend/src/institution/Workspace.tsx", "source_location": "L63"}]}, {"source": "backend_app_institutional_whatsapp_gemini_worker_once", "target": "backend_app_institutional_workspace_primary", "locations": [{"source_file": "backend/app/institutional/whatsapp_gemini.py", "source_location": "L978"}, {"source_file": "backend/app/institutional/whatsapp_gemini.py", "source_location": "L982"}]}, {"source": "backend_app_institutional_diagnostics_read", "target": "backend_app_institutional_workspace_rows", "locations": [{"source_file": "backend/app/institutional/diagnostics.py", "source_location": "L51"}, {"source_file": "backend/app/institutional/diagnostics.py", "source_location": "L84"}]}].

Enlaces documento→código: 49, exclusivamente por rutas literales presentes en las fuentes. Dirección conservada mediante DiGraph. Graphify agrupa comunidades sobre una proyección no dirigida internamente; esto no cambia la dirección de las aristas exportadas.

## Seguimientos: lectura correcta

El avance comercial, la etapa CRM, el consentimiento y los recibos de entrega son conceptos distintos. Los cortes documentan formulario enviado, interés confirmado y casos por aclarar; una respuesta no equivale a matrícula. Los avances excluyen la reactivación general y orientan el próximo seguimiento. Los borradores de flujos no prueban activación ni aprobación de Meta. Consultar las fuentes y fechas de cada nodo antes de usarlo para actuar.

P23 conserva 0/9 aceptaciones: la recepción real SIIE no equivale al evento sintético, a vínculo de identidad aceptado ni a PDF/pagos finalizados. P24 sigue como diagnóstico: 0% de implementación y 0/6 aceptaciones. Las propuestas de rendimiento no se presentan como cambios publicados. Los errores y cortes históricos permanecen diferenciados del estado actual.

## Comunidades y cohesión

La cohesión es el resultado numérico de Graphify, sin umbral de aprobación.

| Comunidad | Nodos | Cohesión |
|---|---:|---:|
| FOLLOWUP RESCUE 30DIC 20261220.md | 124 | 0.016129032258064516 |
| domain.py | 77 | 0.050239234449760764 |
| Espacio institucional | 71 | 0.05191146881287726 |
| Respuestas entrantes, clasificación y límites | 69 | 0.05413469735720375 |
| channel workspace.py | 63 | 0.059907834101382486 |
| Gestión de campañas | 54 | 0.09433962264150944 |
| broadcast models.py | 47 | 0.08880666049953746 |
| broadcasts.py | 47 | 0.10175763182238667 |
| grounded replies.py | 46 | 0.08888888888888889 |
| Panel de mensajería masiva | 44 | 0.0613107822410148 |
| prospect phone matches.py | 43 | 0.12403100775193798 |
| siie webhook.py | 43 | 0.09191583610188261 |
| test siie environment finance.py | 43 | 0.09080841638981174 |
| SIIE AGENT AUTOMATION 20261201.md | 43 | 0.07198228128460686 |
| channel outbox.py | 42 | 0.09872241579558652 |
| ValueError | 42 | 0.07084785133565621 |
| SIIE COMMERCIAL CHAT TEST.md | 41 | 0.04878048780487805 |
| test comment private.py | 40 | 0.09743589743589744 |
| .transaction() | 39 | 0.1106612685560054 |
| test language complexity.py | 39 | 0.1282051282051282 |
| P25: validación Test histórica y | 38 | 0.08534850640113797 |
| useInstitution() | 38 | 0.11095305832147938 |
| program commercial.py | 36 | 0.08095238095238096 |
| Evidencia agregada de341altas y13borradores;04Dic08:44Bogota | 35 | 0.13277310924369748 |
| followup recovery.py | 35 | 0.11596638655462185 |
| postgres sql() | 35 | 0.09915966386554621 |
| test conversation delivery.py | 35 | 0.10588235294117647 |
| campaign runtime.py | 34 | 0.1354723707664884 |
| Finance | 34 | 0.2192513368983957 |
| FOLLOWUP RESCUE ASSIGNMENT 20261221.md | 34 | 0.058823529411764705 |
| Eventos y recibos entrantes | 33 | 0.14015151515151514 |
| Avance comercial y exclusiones | 32 | 0.08064516129032258 |
| ProspectImport.tsx | 32 | 0.07661290322580645 |
| Importación de noviembre y campañas | 31 | 0.11827956989247312 |
| 16 campanas nuevas v1 activadas | 31 | 0.15698924731182795 |
| channel workers.py | 30 | 0.09425287356321839 |
| providers.py | 30 | 0.1632183908045977 |
| Inscritos PRE-ICFES: aviso activo y | 30 | 0.06896551724137931 |
| rows() | 29 | 0.1921182266009852 |
| Baja global y negociación con | 29 | 0.06896551724137931 |
| FOLLOWUP WP NEW CONTACTS 30DIC | 29 | 0.06896551724137931 |
| FollowupRecovery.tsx | 29 | 0.0812807881773399 |
| consent() | 28 | 0.1746031746031746 |
| comment automation.py | 28 | 0.15079365079365079 |
| siie preicfes client.py | 28 | 0.15079365079365079 |
| Gaira Gourmet: importación y lanzamiento | 27 | 0.13675213675213677 |
| Panel de campañas y seguimiento | 27 | 0.08831908831908832 |
| Alta y campañas de los | 26 | 0.14153846153846153 |
| PRE-ICFES: nuevos del Excel y | 26 | 0.13846153846153847 |
| Strict | 26 | 0.24307692307692308 |
| whatsapp gemini.py | 26 | 0.15076923076923077 |
| workspace.py | 26 | 0.11384615384615385 |
| Masterclasses relacionadas y PRE-ICFES5 — | 26 | 0.09846153846153846 |
| Seguimientos con beca activados sin | 25 | 0.11 |
| test uncertain turn continuation.py | 25 | 0.11666666666666667 |
| Guardado concurrente y baja expresa | 24 | 0.10869565217391304 |
| Seguimiento con cierre a sesenta | 23 | 0.11462450592885376 |
| PREICFES: 82 revisados, 46 destinatarios | 23 | 0.17391304347826086 |
| Becas opcionales y valor de | 23 | 0.1225296442687747 |
| Seguimientos con beca aprobados por | 23 | 0.1225296442687747 |
| campaign inactivity.py | 23 | 0.1541501976284585 |
| plan() | 23 | 0.1541501976284585 |
| prospect import.py | 22 | 0.17316017316017315 |
| Comments.tsx | 22 | 0.11688311688311688 |
| Gestión de campañas | 21 | 0.20476190476190476 |
| prospect excel.py | 21 | 0.23809523809523808 |
| test reply rate recovery.py | 21 | 0.22380952380952382 |
| Evidencia posterior de seguimiento —27Nov2026 | 20 | 0.1631578947368421 |
| test broadcast registered notice.py | 20 | 0.17894736842105263 |
| test social delivery diagnostics.py | 20 | 0.14736842105263157 |
| test grounded social replies.py | 20 | 0.20526315789473684 |
| Seguimientos con beca desde campañas | 20 | 0.1368421052631579 |
| Seguimiento por tiempo y lista | 20 | 0.13157894736842105 |
| FollowupRoutes.tsx | 20 | 0.10526315789473684 |
| 11campanasv1 para92elegibles0excluidos; informacion pendiente porgrupo,nocampo | 19 | 0.18128654970760233 |
| siie preicfes.py | 19 | 0.14035087719298245 |
| Tres seguimientos por avance activados | 18 | 0.1568627450980392 |
| Formularios, orientación de pago y | 18 | 0.1503267973856209 |
| Revisión de los 41 grupos | 18 | 0.20915032679738563 |
| WPP RED STRIPE IMPORT LAUNCH | 18 | 0.1437908496732026 |
| Cursor | 18 | 0.1503267973856209 |
| test reply turns.py | 18 | 0.20915032679738563 |
| Inbox: remarketing e identidad de | 18 | 0.1111111111111111 |
| Clasificación comercial y rutas de | 17 | 0.13970588235294118 |
| api.py | 17 | 0.22058823529411764 |
| test meta history.py | 17 | 0.19852941176470587 |
| test continuity pilot.py | 17 | 0.19852941176470587 |
| generation.py | 17 | 0.15441176470588236 |
| Precios recuperados, comentarios y escala | 17 | 0.125 |
| Seguimiento y preferencias | 16 | 0.16666666666666666 |
| Evidencia final de seguimiento desde | 16 | 0.19166666666666668 |
| PREICFES archivo3:18nuevas fichas ycampana encurso | 16 | 0.2 |
| Entrega y listas de seguimiento | 16 | 0.175 |
| Evidencia final de bloqueos y | 16 | 0.19166666666666668 |
| siie api.py | 16 | 0.275 |
| link exact person() | 16 | 0.21666666666666667 |
| Bloqueos del servidor y prioridad | 16 | 0.19166666666666668 |
| Contrato y límites SIIE | 16 | 0.14166666666666666 |
| FollowupAssignments.tsx | 16 | 0.15 |
| Gaira: quince revisados y ocho | 15 | 0.26666666666666666 |
| language resilience.py | 15 | 0.2 |
| PRE-ICFES Excel8: ocho altas y | 15 | 0.13333333333333333 |
| Continuidad del Inbox, voces y | 15 | 0.13333333333333333 |
| Inbox: stickers, turnos pendientes y | 15 | 0.13333333333333333 |
| Inbox: página acotada y recuperación | 15 | 0.13333333333333333 |
| Recuperación de seguimientos detenidos — | 14 | 0.17582417582417584 |
| siie environment.py | 14 | 0.25274725274725274 |
| PRE-ICFES: revisión de161coincidencias y campaña | 14 | 0.16483516483516483 |
| PRE-ICFES(6):siete altas y campaña15Dic2026 | 14 | 0.16483516483516483 |
| PRE-ICFES(7):diez altas y campaña16Dic2026 | 14 | 0.16483516483516483 |
| Auditoría integral de fichas y | 14 | 0.16483516483516483 |
| DiagnosticsWorkspace.tsx | 14 | 0.18681318681318682 |
| Evidencia agregada de baja global | 14 | 0.14285714285714285 |
| Nuevos de PRE-ICFES4 y preinscritos7–9Dic | 13 | 0.20512820512820512 |
| Entregas de las mismas431 recuperaciones | 13 | 0.19230769230769232 |
| Masterclass actualizado: ocho fichas y | 13 | 0.23076923076923078 |
| Atención de dos chats y | 13 | 0.20512820512820512 |
| Recuperación de identidad y respuesta | 13 | 0.19230769230769232 |
| channel recovery.py | 13 | 0.2564102564102564 |
| PRE-ICFES: comparación, 19 altas y | 13 | 0.1794871794871795 |
| Duraciones, jornadas y herencia de | 13 | 0.15384615384615385 |
| # Instagram y privados desde | 13 | 0.2564102564102564 |
| Importación del lote 2026 | 12 | 0.16666666666666666 |
| Censo completo de cobertura WhatsApp | 12 | 0.21212121212121213 |
| test followup recovery report.py | 12 | 0.2727272727272727 |
| test social diagnostics contacts.py | 12 | 0.21212121212121213 |
| PRE-ICFES inscritos:preparación del aviso de | 12 | 0.19696969696969696 |
| PRE-ICFES Excel9: tres altas y | 12 | 0.16666666666666666 |
| SIIE: diagnóstico mínimo de rechazos | 12 | 0.16666666666666666 |
| Diecisiete cierres cancelados por autorización | 11 | 0.23636363636363636 |
| Evidencia agregada de formularios, pago | 11 | 0.2 |
| ## P25 y P26: pruebas | 11 | 0.2545454545454545 |
| # SIIE · Consulta del | 11 | 0.2727272727272727 |
| test siie validation diagnostics.py | 11 | 0.38181818181818183 |
| AgentsPanel.tsx | 11 | 0.2545454545454545 |
| Trece campanas Nov-Dic yMasterclass activadas; | 10 | 0.3333333333333333 |
| Plantilla conjunta enviada a revision | 10 | 0.3333333333333333 |
| Políticas de campañas | 10 | 0.28888888888888886 |
| test followup routes.py | 10 | 0.24444444444444444 |
| PREICFES EXCEL10 NEW CONTACTS LAUNCH | 10 | 0.2 |
| Motores por etapa | 10 | 0.2222222222222222 |
| Una prueba manual aislada por | 9 | 0.3888888888888889 |
| Campaña PRE-ICFES y destinos | 9 | 0.2222222222222222 |
| Coexistencia de WhatsApp: implementación, operación | 9 | 0.25 |
| PREICFES EXCEL11 NEW CONTACTS LAUNCH | 9 | 0.2222222222222222 |
| Piloto y recepción SIIE | 9 | 0.2222222222222222 |
| Diagnóstico de listas | 9 | 0.2222222222222222 |
| pilot() | 8 | 0.25 |
| Informe y consultas agregadas | 8 | 0.25 |
| Horarios y costes | 8 | 0.25 |
| channel reactions.py | 7 | 0.47619047619047616 |
| .event time() | 7 | 0.3333333333333333 |
| Fichas y respuesta inicial desde | 7 | 0.2857142857142857 |
| LanguageResilience.tsx | 7 | 0.3333333333333333 |
| reply recovery.py | 6 | 0.3333333333333333 |
| Respuesta y entrada al Inbox | 6 | 0.3333333333333333 |
| Ediciones y remitentes | 6 | 0.3333333333333333 |
| Prospectos y promoción PRE-ICFES | 6 | 0.3333333333333333 |
| PRICES AGENT ATTENTION 20261204 - | 6 | 0.3333333333333333 |
| Campañas por programa | 6 | 0.3333333333333333 |
| Corte SIIE entorno y piloto | 6 | 0.3333333333333333 |
| Espera interna y continuidad | 5 | 0.5 |
| Recuperación de respuestas | 5 | 0.4 |
| PREICFES NEW SUPPORT RECOVERY 20261202 | 5 | 0.4 |
| PROGRAM MISSING INFORMATION 20261126 - | 5 | 0.4 |
| Línea de respaldoWhatsApp — documentación | 5 | 0.4 |
| .valid() | 4 | 0.5 |
| CONTACT LIFECYCLE 20261202 - fuente | 4 | 0.5 |
| Política de abono inicial | 4 | 0.5 |
| Contención de almacenamiento | 4 | 0.5 |
| Intereses en clases abiertas | 4 | 0.5 |
| Preparación del receptor SIIE | 4 | 0.6666666666666666 |
| PREICFES FINANCED RESTART 20261202 - | 3 | 0.6666666666666666 |
| # P22 · Selección económica | 2 | 1.0 |
| # SIIE: financiación y diagnóstico | 2 | 1.0 |
| { | 2 | 1.0 |
| { | 2 | 1.0 |
| { | 2 | 1.0 |
| Evidencia agregada SIIE Test | 1 | 1.0 |
| P24 TRANSACTION COLD WARM 20261204.md | 1 | 1.0 |
| p24-transaction-cold-warm-20261204.json | 1 | 1.0 |
| prices-agent-attention-20261204.json | 1 | 1.0 |
| INBOX AD NOTICES PHONE HANDOFF | 1 | 1.0 |
| inbox-ad-notices-phone-handoff-20261203.json | 1 | 1.0 |
| PROGRAM DAYS PRICE VERIFICATION 20261202.md | 1 | 1.0 |
| program-days-price-verification-20261202.json | 1 | 1.0 |
| SERVICE REENTRY PRICES 20261202.md | 1 | 1.0 |
| service-reentry-prices-20261202.json | 1 | 1.0 |
| contact-lifecycle-20261202.json | 1 | 1.0 |
| P24 REMAINING SOAK 20261204.md | 1 | 1.0 |
| p24-remaining-soak-20261204.json | 1 | 1.0 |
| P24 COUNTS LOAD 20261204.md | 1 | 1.0 |
| p24-counts-load-20261204.json | 1 | 1.0 |
| P24 INBOX PERFORMANCE 20261204.md | 1 | 1.0 |
| p24-inbox-performance-20261204.json | 1 | 1.0 |
| P24 PERFORMANCE STATUS 20261204.md | 1 | 1.0 |
| followup-rescue-30dic-20261220.json | 1 | 1.0 |
| followup-rescue-assignment-20261221.json | 1 | 1.0 |
| preicfes-excel11-new-contacts-20261221.json | 1 | 1.0 |
| FINANCIAL ORIENTATION 20261202.md | 1 | 1.0 |
| financial-orientation-20261202.json | 1 | 1.0 |
| SKILL.md | 1 | 1.0 |
| siie-agent-automation-20261201.json | 1 | 1.0 |
| PREICFES PAYMENT MESSAGES 20261204.md | 1 | 1.0 |
| preicfes-payment-messages-20261204.json | 1 | 1.0 |
| PREICFES FLEXIBLE IDENTITY 20261202.md | 1 | 1.0 |
| preicfes-flexible-identity-20261202.json | 1 | 1.0 |
| PREICFES AUTOMATIC PREPARATION 20261202.md | 1 | 1.0 |
| preicfes-financed-restart-20261202.json | 1 | 1.0 |
| preicfes-automatic-preparation-20261202.json | 1 | 1.0 |
| PREICFES WEBHOOK CHAT START 20261204.md | 1 | 1.0 |
| VOICE LINKS TEXT 20261202.md | 1 | 1.0 |
| voice-links-text-20261202.json | 1 | 1.0 |
| PREICFES NEXT INSTALLMENT 20261202.md | 1 | 1.0 |
| preicfes-next-installment-20261202.json | 1 | 1.0 |
| Rinova-P25.md | 1 | 1.0 |
| preicfes-webhook-chat-start-20261204.json | 1 | 1.0 |
| SIIE TEMPORAL POLICY 20261204.md | 1 | 1.0 |
| siie-temporal-policy-20261204.json | 1 | 1.0 |
| SIIE API RECHECK 20261204.md | 1 | 1.0 |
| siie-api-recheck-20261204.json | 1 | 1.0 |

## Nodos centrales

```json
[
  {
    "id": "backend_app_institutional_postgres_dialect_postgres_sql",
    "label": "postgres_sql()",
    "degree": 77
  },
  {
    "id": "backend_app_institutional_workspace_rows",
    "label": "rows()",
    "degree": 77
  },
  {
    "id": "frontend_src_institution_api_useinstitution",
    "label": "useInstitution()",
    "degree": 70
  },
  {
    "id": "backend_app_institutional_siie_webhook_strict",
    "label": "Strict",
    "degree": 57
  },
  {
    "id": "backend_app_institutional_campaigns_key",
    "label": "key()",
    "degree": 37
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

`build` usa únicamente AST local y fragmentos revisados; no llama modelos, SQL, HTTP, RinovaPlus ni Meta. Exporta JSON antes del HTML y del informe; respeta el bloqueo de reducción de Graphify y no usa force. `check` compara SHA-256 de fuentes, fragmentos, constructor y grafo; también detecta documentos nuevos de las fechas incluidas en el ámbito. Devuelve código 2 ante cambios, faltantes o nuevas fuentes aún no incluidas.

Cada construcción también regenera `query-followup.json` y `query-followup.txt` mediante una consulta real de Graphify, limitada a conceptos semánticos del informe de seguimiento y su evidencia final, profundidad1 y hasta8.000 tokens estimados. Usa sólo términos de etiquetas, conserva la dirección y excluye anclas documentales y módulos AST para acotar el vecindario. Exige que todos los nodos encontrados se impriman, sin truncamiento. El JSON guarda contadores, ámbito, comando reproducible y SHA-256 del grafo. No ejecuta acciones en RinovaPlus.

Para ampliar el ámbito, leer íntegramente el documento nuevo y añadir un fragmento `docs/adaptation/fragments/continuity-20261127-03.json` con `nodes`, `edges`, `hyperedges`, `coverage` (líneas hasta EOF) y `source_sha256` (bytes del archivo). Usar rutas relativas con `/`, `_origin: semantic`, evidencia y confianza; no basta actualizar el hash sin renovar la extracción. El constructor descubre todos los fragmentos de ese prefijo y exige cobertura sin solapamientos. Para nuevas áreas de código, ampliar CODE_SOURCES deliberadamente y reconstruir.

No se instalaron hooks de Git, observadores, servicios ni automatización de actualización. Esto es un snapshot; no se mantiene solo. El manifiesto enumera exactamente lo incluido. Los archivos graphify-out/ se escriben en el árbol de trabajo; su publicación depende de las reglas del repositorio.

La generación del HTML es local. El visualizador estándar de Graphify carga vis-network desde un CDN cuando se abre; no se descargó esa biblioteca durante la construcción. JSON, informe y comprobación de vigencia no la necesitan.

## Coste y reproducibilidad

Cero invocaciones externas de modelos desde este constructor. La extracción semántica fue realizada por la sesión y sus subagentes; sus tokens y coste no se midieron. Los ceros heredados del protocolo no representan consumo total nulo. AST y exportación son locales. Versión Graphify: `0.9.36`. Huella de entradas: `99f6a8291dfd25bdd5742274d1e55d46fec24dac1dbfdce6da037685cb4572a7`. El informe nativo de la API Graphify se conserva como graphify-analysis-native.md; este es el informe en español.
