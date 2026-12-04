> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-04)

## Corpus Check
- 66 files · ~24,484 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 807 nodes · 1950 edges · 55 communities (54 shown, 1 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 112 edges (avg confidence: 0.79)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- test siie registration.py
- test institutional voice.py
- siie preicfes client.py
- HTTPException
- test siie environment finance.py
- test whatsapp coexistence.py
- test siie onboarding.py
- invoke()
- Espacio institucional
- test siie agent.py
- whatsapp gemini.py
- .advance()
- siie onboarding.py
- test grounded social replies.py
- api.tsx
- SiiePreicfes.tsx
- institutionWorkspace.test.tsx
- unavailable fallback()
- reply delivery.py
- capture()
- siie agent.py
- candidates()
- AgentFinance
- policy id()
- test transport service continuity.py
- useTask()
- useInstitution()
- Workers
- diagnostics.py
- confirmation matches()
- Strict
- edit identification()

## God Nodes (most connected - your core abstractions)
1. `invoke()` - 43 edges
2. `assigned()` - 24 edges
3. `event()` - 23 edges
4. `useInstitution()` - 22 edges
5. `Finance` - 21 edges
6. `enqueue()` - 19 edges
7. `finance_event()` - 19 edges
8. `current()` - 18 edges
9. `Worker` - 18 edges
10. `project()` - 18 edges

## Surprising Connections (you probably didn't know these)
- `chat()` --calls--> `blocked()`  [INFERRED]
  backend/app/institutional/siie_onboarding.py → backend/app/institutional/siie_classification.py
- `phone_hash()` --calls--> `phone()`  [INFERRED]
  backend/app/institutional/siie_classification.py → backend/app/institutional/siie_webhook.py
- `source()` --calls--> `blocked()`  [INFERRED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/siie_classification.py
- `Workers` --uses--> `Worker`  [INFERRED]
  backend/app/institutional/channel_workers.py → backend/app/institutional/siie_onboarding.py
- `Workers` --uses--> `Worker`  [INFERRED]
  backend/app/institutional/channel_workers.py → backend/app/institutional/whatsapp_gemini.py

## Import Cycles
- None detected.

## Communities (55 total, 1 thin omitted)

### Community 0 - "test siie registration.py"
Cohesion: 0.05
Nodes (60): blocked(), mark(), phone_hash(), promotion_exclusions(), Source-backed SIIE classification, distinct from marketing consent and tags., registered_contacts(), auth_mode(), credentials_configured() (+52 more)

### Community 1 - "test institutional voice.py"
Cohesion: 0.05
Nodes (68): plan_voice(), One note followed by clickable text, sharing the existing ordered outbox., assignment_options(), attach(), authorize_dispatch(), catalog_for(), check_decision(), complete() (+60 more)

### Community 2 - "siie preicfes client.py"
Cohesion: 0.07
Nodes (59): configured(), credential(), _fresh(), install(), _invalid(), normalize(), parameters(), period_binding() (+51 more)

### Community 3 - "HTTPException"
Cohesion: 0.12
Nodes (33): install(), accept_order(), Finance, flow(), install(), live(), configured_file_handler(), finance_event() (+25 more)

### Community 4 - "test siie environment finance.py"
Cohesion: 0.07
Nodes (42): current(), Environment, One runtime SIIE origin; durable work never migrates to another environment., request_context(), require(), assigned(), env(), fixture (+34 more)

### Community 5 - "test whatsapp coexistence.py"
Cohesion: 0.14
Nodes (28): attach_media(), history_status(), normalize(), peer(), project(), WhatsApp Business app onboarding and passive, account-scoped synchronization., Never interpret app echoes or historical messages as live inbound turns., recent_onboarding() (+20 more)

### Community 6 - "test siie onboarding.py"
Cohesion: 0.10
Nodes (26): explicit_mode(), A model label alone cannot authorize a financial choice or quoted input., enqueue(), Local transaction only. No HTTP, message, grant or financial operation., test_explicit_financing_vocabulary(), test_natural_cash_choices_are_unambiguous(), parametrize, PRE-ICFES preparation invariants; synthetic stores and mock HTTP only. (+18 more)

### Community 7 - "invoke()"
Cohesion: 0.13
Nodes (29): deliver_voucher(), invoke(), State-based tools: never reassign an existing plan or re-POST an uncertain…, require_confirmed(), Command, ExistingOrderReview, external_installment(), financed() (+21 more)

### Community 8 - "Espacio institucional"
Cohesion: 0.10
Nodes (22): Activity(), AssigneePicker(), CreateContact(), DateZone, Detail, DraftCache, Message, MessagePage (+14 more)

### Community 9 - "test siie agent.py"
Cohesion: 0.11
Nodes (22): Retain only a fixed code; never blame the source for a local preflight., requested(), tool_failure(), fixture, parametrize, Agent tools on the real finance journal/HTTP adapter; synthetic data only., test_agent_chooses_assigns_emits_and_downloads_without_registration_or_payment(), test_assignment_confirmation_names_the_selected_payment() (+14 more)

### Community 10 - "whatsapp gemini.py"
Cohesion: 0.18
Nodes (14): Only the P4 C10 event/outbound consumers run in this application., configured(), available(), configured_account(), dispatch_authorized(), finish(), model_config(), projection_model_binding() (+6 more)

### Community 11 - ".advance()"
Cohesion: 0.27
Nodes (4): PreparationFinance, Persist one outbox intent atomically with its workflow checkpoint., stable(), Worker

### Community 12 - "siie onboarding.py"
Cohesion: 0.20
Nodes (16): granted_flows(), authorize_dispatch(), begin_recovery(), chat(), normalized(), preicfes(), Durable, policy-authorized PRE-ICFES preparation. Never chooses a payment plan.…, Rechecked before remote requests and immediately before every send. (+8 more)

### Community 13 - "test grounded social replies.py"
Cohesion: 0.16
Nodes (10): parametrize, result(), test_generated_array_is_a_contract_failure_not_an_unknown_result(), test_generated_replies_are_not_limited_to_greetings(), test_own_crm_projection_cannot_rebind_a_different_agent_model_key_or_configuration(), test_provider_enum_capitalization_preserves_the_closed_reply_decision(), test_publication_topic_precedes_generic_welcome_even_outside_catalog(), test_unknown_decisions_are_still_rejected() (+2 more)

### Community 14 - "api.tsx"
Cohesion: 0.13
Nodes (13): ApiError, Call, Context, Contract, Document, FieldSpec, messages, request() (+5 more)

### Community 15 - "SiiePreicfes.tsx"
Cohesion: 0.14
Nodes (14): Job, labels, Policy, SiieAutomation(), ChoiceMessage, ExistingOrder, Flow, Installment (+6 more)

### Community 16 - "institutionWorkspace.test.tsx"
Cohesion: 0.12
Nodes (12): Risk, RiskSummary(), WorkspaceP3(), assessedRisk, calls, caps, config, conv (+4 more)

### Community 17 - "unavailable fallback()"
Cohesion: 0.18
Nodes (15): for_turn(), _normalized(), Reviewed payment orientation, without authority to settle or alter a payment., Only an unambiguous procedural question may recover a model's empty review., Safe orientation only; never overrides wait, human requests or financial tools., A truthful reply when financial tools are unavailable, without a takeover., review_fallback(), unavailable_fallback() (+7 more)

### Community 18 - "reply delivery.py"
Cohesion: 0.16
Nodes (15): chunks(), confirmed_meta_echo(), next_typing(), part_for(), pending_bot_history(), plan(), quote_reference(), Complete, ordered reply groups over the existing outbox, with no startup DDL. (+7 more)

### Community 19 - "capture()"
Cohesion: 0.22
Nodes (15): document_input(), identity_input(), number(), Deterministic document declarations, never extracted from media or model text., text(), type_input(), capture(), check_grant() (+7 more)

### Community 20 - "siie agent.py"
Cohesion: 0.20
Nodes (14): environment_name(), attach(), authorize_dispatch(), check_grant(), enrich(), enrich_service(), Bounded PRE-ICFES tools used by the real reply worker, never by the model…, A closed grant can explain its own pause, but cannot expose a record or run IO. (+6 more)

### Community 21 - "candidates()"
Cohesion: 0.30
Nodes (11): candidates(), eligible(), Reviewed recovery of a campaign button incorrectly handed off, never an IO…, parametrize, source(), test_candidate_query_requires_latest_unsent_button_and_verified_campaign(), test_mutation_candidate_read_is_bounded_by_selected_message_ids(), test_only_untouched_automatic_empty_handoff_can_restore_ai() (+3 more)

### Community 22 - "AgentFinance"
Cohesion: 0.22
Nodes (8): affirmative(), AgentFinance, store_pdf(), test_confirmation_query_checks_last_message_in_same_identity_account_and_is_portable(), test_fresh_explicit_copy_request_gets_its_own_attachment_without_overwriting_prior_send(), test_lease_loss_stops_tools_before_source_io(), test_repeated_document_is_not_queued_again_or_overwritten(), test_worker_tool_uses_same_human_optout_account_fences_before_source_io()

### Community 23 - "policy id()"
Cohesion: 0.20
Nodes (14): hint(), policy(), policy_id(), require_policy(), memory(), fixture, recovery_case(), test_challenge_is_sent_only_after_read_only_source_corroboration() (+6 more)

### Community 24 - "test transport service continuity.py"
Cohesion: 0.19
Nodes (5): parametrize, test_paused_pilot_explains_without_claiming_a_payment_or_issuing_pdf(), test_real_human_requests_exceptions_and_negations_do_not_get_paused_service_fallback(), test_unavailable_attachment_does_not_discard_legible_ad_context(), test_worker_replies_to_paused_pilot_without_handoff_or_tools()

### Community 25 - "useTask()"
Cohesion: 0.24
Nodes (8): operationFailure(), useTask(), Candidate, Recovery(), Identification, Response, SiieIdentification(), mock

### Community 26 - "useInstitution()"
Cohesion: 0.39
Nodes (12): useInstitution(), ContactEditor(), Conversation(), ManualAssessment(), MergePanel(), Notes(), SlaEditor(), TaskList() (+4 more)

### Community 28 - "diagnostics.py"
Cohesion: 0.31
Nodes (8): install(), install(), projection(), Read-only operational timeline. No prompt, credentials, payload or customer…, Only explicitly selected telemetry crosses the administrative boundary., read(), diagnose_meta_echoes(), Bounded flags for a scoped admin read, never source text or identifiers. This…

### Community 29 - "confirmation matches()"
Cohesion: 0.39
Nodes (9): assignment_question(), confirmation_matches(), Only our accepted tool question in the unchanged workflow can authorize a yes., confirmation_fixture(), test_accepted_clarification_can_be_confirmed_without_repeating_pdf_word(), test_ambiguous_or_quoted_yes_does_not_authorize_pdf(), test_real_finance_emits_once_after_bound_yes_and_rejects_unrelated_yes(), test_yes_cannot_confirm_a_different_or_unaccepted_question() (+1 more)

### Community 30 - "Strict"
Cohesion: 0.29
Nodes (7): Adopt, Configuration, AgentPermission, Strict, VoiceCheck, test_grant_requires_recent_operator_and_is_bound_to_one_existing_workflow(), BaseModel

### Community 31 - "edit identification()"
Cohesion: 0.50
Nodes (5): edit_identification(), identification_value(), IdentificationEdit, test_invalid_crm_identification_never_writes_a_record(), test_manual_identification_is_one_encrypted_declared_value_and_cannot_replace_verified()

## Knowledge Gaps
- **46 isolated node(s):** `Candidate`, `Row`, `Sla`, `Page`, `Detail` (+41 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `invoke()` connect `invoke()` to `siie preicfes client.py`, `HTTPException`, `test siie onboarding.py`, `unavailable fallback()`, `siie agent.py`, `AgentFinance`, `confirmation matches()`?**
  _High betweenness centrality (0.002) - this node is a cross-community bridge._
- **Why does `require()` connect `test siie environment finance.py` to `HTTPException`?**
  _High betweenness centrality (0.001) - this node is a cross-community bridge._
- **Why does `current()` connect `test siie environment finance.py` to `HTTPException`?**
  _High betweenness centrality (0.001) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `invoke()` (e.g. with `.automatic_voucher_choice()` and `.pdf_confirmation()`) actually correct?**
  _`invoke()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Candidate`, `Row`, `Sla` to the rest of the system?**
  _46 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test siie registration.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05308641975308642 - nodes in this community are weakly interconnected._
- **Should `test institutional voice.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05328005328005328 - nodes in this community are weakly interconnected._