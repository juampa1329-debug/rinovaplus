> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-04)

## Corpus Check
- 69 files · ~26,333 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 819 nodes · 1978 edges · 52 communities (51 shown, 1 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 112 edges (avg confidence: 0.79)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- test institutional voice.py
- HTTPException
- test siie registration.py
- test siie environment finance.py
- test siie temporal.py
- reply delivery.py
- test grounded social replies.py
- siie agent.py
- test siie onboarding.py
- invoke()
- test whatsapp coexistence.py
- Espacio institucional
- siie onboarding.py
- siie preicfes client.py
- test siie agent.py
- parametrize
- Worker
- api.tsx
- institutionWorkspace.test.tsx
- capture()
- policy id()
- AgentFinance
- useTask()
- useInstitution()
- SiiePreicfes.tsx
- Workers
- SiieAutomation.tsx

## God Nodes (most connected - your core abstractions)
1. `invoke()` - 43 edges
2. `assigned()` - 24 edges
3. `event()` - 23 edges
4. `useInstitution()` - 22 edges
5. `enqueue()` - 22 edges
6. `Finance` - 21 edges
7. `Worker` - 19 edges
8. `finance_event()` - 19 edges
9. `current()` - 18 edges
10. `project()` - 18 edges

## Surprising Connections (you probably didn't know these)
- `test_webhook_key_is_separate_from_existing_outbound_key()` --calls--> `verify()`  [EXTRACTED]
  backend/tests/test_siie_registration.py → backend/app/institutional/siie_webhook.py
- `chat()` --calls--> `blocked()`  [INFERRED]
  backend/app/institutional/siie_onboarding.py → backend/app/institutional/siie_classification.py
- `source()` --calls--> `blocked()`  [INFERRED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/siie_classification.py
- `reply_context()` --calls--> `audio_fingerprint()`  [EXTRACTED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/voice_audio.py
- `Workers` --uses--> `Worker`  [INFERRED]
  backend/app/institutional/channel_workers.py → backend/app/institutional/siie_onboarding.py

## Import Cycles
- None detected.

## Communities (52 total, 1 thin omitted)

### Community 0 - "test institutional voice.py"
Cohesion: 0.05
Nodes (69): plan_voice(), One note followed by clickable text, sharing the existing ordered outbox., assignment_options(), attach(), audio_fingerprint(), authorize_dispatch(), catalog_for(), check_decision() (+61 more)

### Community 1 - "HTTPException"
Cohesion: 0.07
Nodes (51): attach(), Adopt, Configuration, install(), accept_order(), AgentPermission, future(), Finance (+43 more)

### Community 2 - "test siie registration.py"
Cohesion: 0.07
Nodes (48): blocked(), promotion_exclusions(), Source-backed SIIE classification, distinct from marketing consent and tags., registered_contacts(), Ingress, install(), project(), A document-bound link is authority; a shared phone alone never is. (+40 more)

### Community 3 - "test siie environment finance.py"
Cohesion: 0.07
Nodes (41): current(), Environment, One runtime SIIE origin; durable work never migrates to another environment., request_context(), require(), assigned(), env(), fixture (+33 more)

### Community 4 - "test siie temporal.py"
Cohesion: 0.11
Nodes (38): configured(), credential(), _fresh(), install(), _invalid(), normalize(), parameters(), period_binding() (+30 more)

### Community 5 - "reply delivery.py"
Cohesion: 0.08
Nodes (34): candidates(), eligible(), install(), Reviewed recovery of a campaign button incorrectly handed off, never an IO…, install(), projection(), Read-only operational timeline. No prompt, credentials, payload or customer…, Only explicitly selected telemetry crosses the administrative boundary. (+26 more)

### Community 6 - "test grounded social replies.py"
Cohesion: 0.08
Nodes (22): for_turn(), _normalized(), Only an unambiguous procedural question may recover a model's empty review., A truthful reply when financial tools are unavailable, without a takeover., unavailable_fallback(), parametrize, result(), test_generated_array_is_a_contract_failure_not_an_unknown_result() (+14 more)

### Community 7 - "siie agent.py"
Cohesion: 0.11
Nodes (28): Only the P4 C10 event/outbound consumers run in this application., environment_name(), Reviewed payment orientation, without authority to settle or alter a payment., Safe orientation only; never overrides wait, human requests or financial tools., review_fallback(), authorize_dispatch(), check_grant(), enrich() (+20 more)

### Community 8 - "test siie onboarding.py"
Cohesion: 0.09
Nodes (31): edit_identification(), enqueue(), identification_value(), IdentificationEdit, Local transaction only. No HTTP, message, grant or financial operation., parametrize, PRE-ICFES preparation invariants; synthetic stores and mock HTTP only., test_arbitrary_first_message_cannot_resume_revoked_touched_or_other_registration() (+23 more)

### Community 9 - "invoke()"
Cohesion: 0.11
Nodes (34): deliver_voucher(), invoke(), next_voucher_request(), State-based tools: never reassign an existing plan or re-POST an uncertain…, require_confirmed(), Command, ExistingOrderReview, test_pdf_integrity_error_never_returns_a_document() (+26 more)

### Community 10 - "test whatsapp coexistence.py"
Cohesion: 0.14
Nodes (28): attach_media(), history_status(), normalize(), peer(), project(), WhatsApp Business app onboarding and passive, account-scoped synchronization., Never interpret app echoes or historical messages as live inbound turns., recent_onboarding() (+20 more)

### Community 11 - "Espacio institucional"
Cohesion: 0.10
Nodes (22): Activity(), AssigneePicker(), CreateContact(), DateZone, Detail, DraftCache, Message, MessagePage (+14 more)

### Community 12 - "siie onboarding.py"
Cohesion: 0.19
Nodes (20): granted_flows(), mark(), phone_hash(), begin_recovery(), chat(), normalized(), preicfes(), Durable, policy-authorized PRE-ICFES preparation. Never chooses a payment plan.… (+12 more)

### Community 13 - "siie preicfes client.py"
Cohesion: 0.19
Nodes (20): descriptor(), existing_order_contract(), FinanceContractError, installments(), parameters(), plan_readiness(), PlanConfigurationRequired, positive() (+12 more)

### Community 14 - "test siie agent.py"
Cohesion: 0.16
Nodes (18): assignment_question(), confirmation_matches(), Only our accepted tool question in the unchanged workflow can authorize a yes., confirmation_fixture(), fixture, Agent tools on the real finance journal/HTTP adapter; synthetic data only., test_accepted_clarification_can_be_confirmed_without_repeating_pdf_word(), test_ambiguous_or_quoted_yes_does_not_authorize_pdf() (+10 more)

### Community 15 - "parametrize"
Cohesion: 0.12
Nodes (19): explicit_mode(), forced_action(), A model label alone cannot authorize a financial choice or quoted input., Only a verified-media transcript may supply a voice request for a PDF.…, Retain only a fixed code; never blame the source for a local preflight., requested(), tool_failure(), tool_input() (+11 more)

### Community 16 - "Worker"
Cohesion: 0.20
Nodes (6): PreparationFinance, Persist one outbox intent atomically with its workflow checkpoint., Worker, test_preparation_corroborates_and_binds_before_grant_without_assigning_or_ordering(), test_reviewed_identity_resume_keeps_old_outputs_and_requires_new_challenge(), test_worker_waits_for_authentic_chat_without_review_task_or_retry_loop()

### Community 17 - "api.tsx"
Cohesion: 0.13
Nodes (13): ApiError, Call, Context, Contract, Document, FieldSpec, messages, request() (+5 more)

### Community 18 - "institutionWorkspace.test.tsx"
Cohesion: 0.12
Nodes (12): Risk, RiskSummary(), WorkspaceP3(), assessedRisk, calls, caps, config, conv (+4 more)

### Community 19 - "capture()"
Cohesion: 0.24
Nodes (14): document_input(), identity_input(), number(), Deterministic document declarations, never extracted from media or model text., text(), type_input(), capture(), prior_number() (+6 more)

### Community 20 - "policy id()"
Cohesion: 0.19
Nodes (15): authorize_dispatch(), hint(), policy(), policy_id(), require_policy(), memory(), fixture, recovery_case() (+7 more)

### Community 21 - "AgentFinance"
Cohesion: 0.22
Nodes (8): affirmative(), AgentFinance, store_pdf(), test_confirmation_query_checks_last_message_in_same_identity_account_and_is_portable(), test_fresh_explicit_copy_request_gets_its_own_attachment_without_overwriting_prior_send(), test_lease_loss_stops_tools_before_source_io(), test_repeated_document_is_not_queued_again_or_overwritten(), test_worker_tool_uses_same_human_optout_account_fences_before_source_io()

### Community 22 - "useTask()"
Cohesion: 0.24
Nodes (8): operationFailure(), useTask(), Candidate, Recovery(), Identification, Response, SiieIdentification(), mock

### Community 23 - "useInstitution()"
Cohesion: 0.39
Nodes (12): useInstitution(), ContactEditor(), Conversation(), ManualAssessment(), MergePanel(), Notes(), SlaEditor(), TaskList() (+4 more)

### Community 24 - "SiiePreicfes.tsx"
Cohesion: 0.20
Nodes (10): ChoiceMessage, ExistingOrder, Flow, Installment, money(), Option, SavedOperation, SiiePreicfes() (+2 more)

### Community 26 - "SiieAutomation.tsx"
Cohesion: 0.29
Nodes (6): Job, labels, Policy, SiieAutomation(), environment, mock

## Knowledge Gaps
- **48 isolated node(s):** `mock`, `environment`, `Candidate`, `Row`, `Sla` (+43 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `invoke()` connect `invoke()` to `HTTPException`, `siie agent.py`, `siie preicfes client.py`, `test siie agent.py`, `parametrize`, `AgentFinance`?**
  _High betweenness centrality (0.002) - this node is a cross-community bridge._
- **Why does `require()` connect `test siie environment finance.py` to `HTTPException`?**
  _High betweenness centrality (0.001) - this node is a cross-community bridge._
- **Why does `current()` connect `test siie environment finance.py` to `HTTPException`?**
  _High betweenness centrality (0.001) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `invoke()` (e.g. with `.automatic_voucher_choice()` and `.pdf_confirmation()`) actually correct?**
  _`invoke()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `mock`, `environment`, `Candidate` to the rest of the system?**
  _48 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test institutional voice.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05225576111652061 - nodes in this community are weakly interconnected._
- **Should `HTTPException` be split into smaller, more focused modules?**
  _Cohesion score 0.07075624797143784 - nodes in this community are weakly interconnected._