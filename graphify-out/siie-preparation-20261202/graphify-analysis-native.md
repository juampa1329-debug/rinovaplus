> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-04)

## Corpus Check
- 58 files · ~23,260 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 699 nodes · 1647 edges · 51 communities (50 shown, 1 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 92 edges (avg confidence: 0.79)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- HTTPException
- test institutional voice.py
- reply delivery.py
- test siie environment finance.py
- test siie onboarding.py
- test whatsapp coexistence.py
- invoke()
- siie preicfes client.py
- Espacio institucional
- siie onboarding.py
- test transport service continuity.py
- .advance()
- siie agent.py
- test siie agent.py
- test grounded social replies.py
- SiiePreicfes.tsx
- institutionWorkspace.test.tsx
- whatsapp gemini.py
- policy id()
- api.tsx
- candidates()
- phone()
- confirmation matches()
- AgentFinance
- useTask()
- useInstitution()
- Strict
- Workers
- available()
- edit identification()

## God Nodes (most connected - your core abstractions)
1. `invoke()` - 43 edges
2. `assigned()` - 24 edges
3. `useInstitution()` - 22 edges
4. `Finance` - 21 edges
5. `finance_event()` - 19 edges
6. `Worker` - 18 edges
7. `generate()` - 18 edges
8. `enqueue()` - 17 edges
9. `payload()` - 17 edges
10. `flow()` - 16 edges

## Surprising Connections (you probably didn't know these)
- `chat()` --calls--> `blocked()`  [INFERRED]
  backend/app/institutional/siie_onboarding.py → backend/app/institutional/siie_classification.py
- `source()` --calls--> `blocked()`  [INFERRED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/siie_classification.py
- `reply_context()` --calls--> `audio_fingerprint()`  [EXTRACTED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/voice_audio.py
- `Workers` --uses--> `Worker`  [INFERRED]
  backend/app/institutional/channel_workers.py → backend/app/institutional/siie_onboarding.py
- `Workers` --uses--> `Worker`  [INFERRED]
  backend/app/institutional/channel_workers.py → backend/app/institutional/whatsapp_gemini.py

## Import Cycles
- None detected.

## Communities (51 total, 1 thin omitted)

### Community 0 - "HTTPException"
Cohesion: 0.09
Nodes (44): install(), accept_order(), future(), Finance, flow(), install(), live(), configured_file_handler() (+36 more)

### Community 1 - "test institutional voice.py"
Cohesion: 0.07
Nodes (55): assignment_options(), attach(), audio_fingerprint(), authorize_dispatch(), catalog_for(), check_decision(), complete(), generate() (+47 more)

### Community 2 - "reply delivery.py"
Cohesion: 0.07
Nodes (40): install(), install(), projection(), Read-only operational timeline. No prompt, credentials, payload or customer…, Only explicitly selected telemetry crosses the administrative boundary., read(), chunks(), confirmed_meta_echo() (+32 more)

### Community 3 - "test siie environment finance.py"
Cohesion: 0.10
Nodes (32): assigned(), parametrize, Synthetic HTTP and durable-intent tests; no real people, keys or SIIE writes., test_assignment_rejects_invalid_or_missing_payment_confirmation(), test_bad_pdf_never_downloads_and_does_not_confirm_payment(), test_direct_order_and_recovery_validator_reject_invalid_scope_or_voucher_id(), test_existing_assignment_reports_payment_not_evaluated(), test_existing_order_amount_accepts_exact_whole_json_numbers_without_rounding() (+24 more)

### Community 4 - "test siie onboarding.py"
Cohesion: 0.09
Nodes (29): explicit_mode(), A model label alone cannot authorize a financial choice or quoted input., enqueue(), Local transaction only. No HTTP, message, grant or financial operation., save_identification(), test_explicit_financing_vocabulary(), test_natural_cash_choices_are_unambiguous(), parametrize (+21 more)

### Community 5 - "test whatsapp coexistence.py"
Cohesion: 0.14
Nodes (28): attach_media(), history_status(), normalize(), peer(), project(), WhatsApp Business app onboarding and passive, account-scoped synchronization., Never interpret app echoes or historical messages as live inbound turns., recent_onboarding() (+20 more)

### Community 6 - "invoke()"
Cohesion: 0.12
Nodes (29): deliver_voucher(), invoke(), State-based tools: never reassign an existing plan or re-POST an uncertain…, require_confirmed(), Command, test_existing_plan_cannot_be_changed_by_model_or_new_request(), test_pdf_integrity_error_never_returns_a_document(), test_uncertain_assignment_queries_original_instead_of_posting_again() (+21 more)

### Community 7 - "siie preicfes client.py"
Cohesion: 0.14
Nodes (23): descriptor(), existing_order_contract(), FinanceContractError, installments(), parameters(), plan_readiness(), PlanConfigurationRequired, positive() (+15 more)

### Community 8 - "Espacio institucional"
Cohesion: 0.10
Nodes (22): Activity(), AssigneePicker(), CreateContact(), DateZone, Detail, DraftCache, Message, MessagePage (+14 more)

### Community 9 - "siie onboarding.py"
Cohesion: 0.18
Nodes (21): granted_flows(), document_input(), identity_input(), number(), Deterministic document declarations, never extracted from media or model text., text(), type_input(), begin_recovery() (+13 more)

### Community 10 - "test transport service continuity.py"
Cohesion: 0.14
Nodes (11): for_turn(), _normalized(), Reviewed payment orientation, without authority to settle or alter a payment., Only an unambiguous procedural question may recover a model's empty review., A truthful reply when financial tools are unavailable, without a takeover., unavailable_fallback(), parametrize, test_paused_pilot_explains_without_claiming_a_payment_or_issuing_pdf() (+3 more)

### Community 11 - ".advance()"
Cohesion: 0.26
Nodes (6): chat(), PreparationFinance, Rechecked before remote requests and immediately before every send., Persist one outbox intent atomically with its workflow checkpoint., stable(), Worker

### Community 12 - "siie agent.py"
Cohesion: 0.16
Nodes (18): environment_name(), attach(), check_grant(), enrich(), enrich_service(), forced_action(), next_voucher_request(), pdf_request() (+10 more)

### Community 13 - "test siie agent.py"
Cohesion: 0.14
Nodes (16): requested(), fixture, parametrize, Agent tools on the real finance journal/HTTP adapter; synthetic data only., test_agent_chooses_assigns_emits_and_downloads_without_registration_or_payment(), test_clear_pdf_request_overrides_a_model_omission_only_with_verified_work(), test_expired_binding_requires_review_without_automatic_renewal(), test_grant_lookup_is_bounded_and_portable() (+8 more)

### Community 14 - "test grounded social replies.py"
Cohesion: 0.16
Nodes (11): parametrize, result(), test_generated_array_is_a_contract_failure_not_an_unknown_result(), test_generated_dm_cannot_dispatch_with_changed_text_or_changed_context(), test_generated_replies_are_not_limited_to_greetings(), test_own_crm_projection_cannot_rebind_a_different_agent_model_key_or_configuration(), test_provider_enum_capitalization_preserves_the_closed_reply_decision(), test_publication_topic_precedes_generic_welcome_even_outside_catalog() (+3 more)

### Community 15 - "SiiePreicfes.tsx"
Cohesion: 0.14
Nodes (14): Job, labels, Policy, SiieAutomation(), ChoiceMessage, ExistingOrder, Flow, Installment (+6 more)

### Community 16 - "institutionWorkspace.test.tsx"
Cohesion: 0.12
Nodes (12): Risk, RiskSummary(), WorkspaceP3(), assessedRisk, calls, caps, config, conv (+4 more)

### Community 17 - "whatsapp gemini.py"
Cohesion: 0.26
Nodes (13): Safe orientation only; never overrides wait, human requests or financial tools., review_fallback(), authorize_dispatch(), dispatch_authorized(), finish(), model_config(), projection_model_binding(), Messaging replies using the selected engines and institutional send queues.… (+5 more)

### Community 18 - "policy id()"
Cohesion: 0.17
Nodes (16): authorize_dispatch(), hint(), policy(), policy_id(), require_policy(), memory(), fixture, recovery_case() (+8 more)

### Community 19 - "api.tsx"
Cohesion: 0.14
Nodes (13): ApiError, Call, Context, Contract, Document, FieldSpec, messages, request() (+5 more)

### Community 20 - "candidates()"
Cohesion: 0.27
Nodes (12): candidates(), eligible(), Reviewed recovery of a campaign button incorrectly handed off, never an IO…, schedule(), parametrize, source(), test_candidate_query_requires_latest_unsent_button_and_verified_campaign(), test_mutation_candidate_read_is_bounded_by_selected_message_ids() (+4 more)

### Community 21 - "phone()"
Cohesion: 0.20
Nodes (12): blocked(), mark(), phone_hash(), promotion_exclusions(), Source-backed SIIE classification, distinct from marketing consent and tags., registered_contacts(), receiver(), person_ref() (+4 more)

### Community 22 - "confirmation matches()"
Cohesion: 0.27
Nodes (11): affirmative(), assignment_question(), confirmation_matches(), Only our accepted tool question in the unchanged workflow can authorize a yes., confirmation_fixture(), test_accepted_clarification_can_be_confirmed_without_repeating_pdf_word(), test_ambiguous_or_quoted_yes_does_not_authorize_pdf(), test_assignment_confirmation_names_the_selected_payment() (+3 more)

### Community 23 - "AgentFinance"
Cohesion: 0.24
Nodes (7): AgentFinance, store_pdf(), test_confirmation_query_checks_last_message_in_same_identity_account_and_is_portable(), test_fresh_explicit_copy_request_gets_its_own_attachment_without_overwriting_prior_send(), test_lease_loss_stops_tools_before_source_io(), test_repeated_document_is_not_queued_again_or_overwritten(), test_worker_tool_uses_same_human_optout_account_fences_before_source_io()

### Community 24 - "useTask()"
Cohesion: 0.24
Nodes (8): operationFailure(), useTask(), Candidate, Recovery(), Identification, Response, SiieIdentification(), mock

### Community 25 - "useInstitution()"
Cohesion: 0.39
Nodes (12): useInstitution(), ContactEditor(), Conversation(), ManualAssessment(), MergePanel(), Notes(), SlaEditor(), TaskList() (+4 more)

### Community 26 - "Strict"
Cohesion: 0.20
Nodes (11): Adopt, Configuration, AgentPermission, ExistingOrderReview, Strict, VoiceCheck, test_grant_requires_recent_operator_and_is_bound_to_one_existing_workflow(), external_installment() (+3 more)

### Community 28 - "available()"
Cohesion: 0.40
Nodes (3): Only the P4 C10 event/outbound consumers run in this application., available(), configured_account()

### Community 29 - "edit identification()"
Cohesion: 0.50
Nodes (5): edit_identification(), identification_value(), IdentificationEdit, test_invalid_crm_identification_never_writes_a_record(), test_manual_identification_is_one_encrypted_declared_value_and_cannot_replace_verified()

## Knowledge Gaps
- **46 isolated node(s):** `Candidate`, `Row`, `Sla`, `Page`, `Detail` (+41 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `invoke()` connect `invoke()` to `HTTPException`, `test siie onboarding.py`, `siie preicfes client.py`, `siie agent.py`, `confirmation matches()`, `AgentFinance`?**
  _High betweenness centrality (0.002) - this node is a cross-community bridge._
- **Why does `source()` connect `whatsapp gemini.py` to `HTTPException`, `reply delivery.py`, `available()`, `phone()`?**
  _High betweenness centrality (0.001) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `invoke()` (e.g. with `.automatic_voucher_choice()` and `.pdf_confirmation()`) actually correct?**
  _`invoke()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Candidate`, `Row`, `Sla` to the rest of the system?**
  _46 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `HTTPException` be split into smaller, more focused modules?**
  _Cohesion score 0.08902691511387163 - nodes in this community are weakly interconnected._
- **Should `test institutional voice.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0670762928827445 - nodes in this community are weakly interconnected._
- **Should `reply delivery.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06553911205073996 - nodes in this community are weakly interconnected._