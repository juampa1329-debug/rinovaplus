> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-03)

## Corpus Check
- 52 files · ~19,831 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 680 nodes · 1610 edges · 46 communities
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 92 edges (avg confidence: 0.79)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- HTTPException
- test institutional voice.py
- reply delivery.py
- test siie environment finance.py
- siie preicfes client.py
- invoke()
- test whatsapp coexistence.py
- test siie onboarding.py
- siie onboarding.py
- Espacio institucional
- .advance()
- test siie agent.py
- whatsapp gemini.py
- test grounded social replies.py
- SiiePreicfes.tsx
- institutionWorkspace.test.tsx
- test transport service continuity.py
- api.tsx
- Workers
- AgentFinance
- policy id()
- unavailable fallback()
- siie agent.py
- useInstitution()
- parametrize
- project()
- SiieIdentification.tsx
- reply context()
- edit identification()

## God Nodes (most connected - your core abstractions)
1. `invoke()` - 43 edges
2. `assigned()` - 24 edges
3. `Finance` - 21 edges
4. `useInstitution()` - 20 edges
5. `finance_event()` - 19 edges
6. `Worker` - 18 edges
7. `generate()` - 18 edges
8. `enqueue()` - 17 edges
9. `payload()` - 17 edges
10. `flow()` - 16 edges

## Surprising Connections (you probably didn't know these)
- `chat()` --calls--> `blocked()`  [INFERRED]
  backend/app/institutional/siie_onboarding.py → backend/app/institutional/siie_classification.py
- `phone_hash()` --calls--> `phone()`  [INFERRED]
  backend/app/institutional/siie_classification.py → backend/app/institutional/siie_webhook.py
- `source()` --calls--> `blocked()`  [INFERRED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/siie_classification.py
- `Workers` --uses--> `Worker`  [INFERRED]
  backend/app/institutional/channel_workers.py → backend/app/institutional/siie_onboarding.py
- `test_number_then_type_captures_two_authenticated_messages_without_guessing_type()` --calls--> `capture()`  [EXTRACTED]
  backend/tests/test_siie_onboarding.py → backend/app/institutional/siie_onboarding.py

## Import Cycles
- None detected.

## Communities (46 total, 0 thin omitted)

### Community 0 - "HTTPException"
Cohesion: 0.09
Nodes (42): install(), accept_order(), Finance, flow(), install(), live(), configured_file_handler(), finance_event() (+34 more)

### Community 1 - "test institutional voice.py"
Cohesion: 0.07
Nodes (52): assignment_options(), attach(), authorize_dispatch(), catalog_for(), check_decision(), complete(), generate(), history_audio_url() (+44 more)

### Community 2 - "reply delivery.py"
Cohesion: 0.07
Nodes (37): install(), install(), projection(), Read-only operational timeline. No prompt, credentials, payload or customer…, Only explicitly selected telemetry crosses the administrative boundary., read(), chunks(), confirmed_meta_echo() (+29 more)

### Community 3 - "test siie environment finance.py"
Cohesion: 0.10
Nodes (32): assigned(), parametrize, Synthetic HTTP and durable-intent tests; no real people, keys or SIIE writes., test_assignment_rejects_invalid_or_missing_payment_confirmation(), test_bad_pdf_never_downloads_and_does_not_confirm_payment(), test_direct_order_and_recovery_validator_reject_invalid_scope_or_voucher_id(), test_existing_assignment_reports_payment_not_evaluated(), test_existing_order_amount_accepts_exact_whole_json_numbers_without_rounding() (+24 more)

### Community 4 - "siie preicfes client.py"
Cohesion: 0.10
Nodes (32): Adopt, Configuration, AgentPermission, descriptor(), existing_order_contract(), FinanceContractError, future(), installments() (+24 more)

### Community 5 - "invoke()"
Cohesion: 0.11
Nodes (32): invoke(), next_voucher_request(), State-based tools: never reassign an existing plan or re-POST an uncertain…, Command, ExistingOrderReview, test_existing_plan_cannot_be_changed_by_model_or_new_request(), test_pdf_integrity_error_never_returns_a_document(), test_rejected_order_does_not_automatically_repeat_post() (+24 more)

### Community 6 - "test whatsapp coexistence.py"
Cohesion: 0.14
Nodes (28): attach_media(), history_status(), normalize(), peer(), project(), WhatsApp Business app onboarding and passive, account-scoped synchronization., Never interpret app echoes or historical messages as live inbound turns., recent_onboarding() (+20 more)

### Community 7 - "test siie onboarding.py"
Cohesion: 0.10
Nodes (26): enqueue(), Local transaction only. No HTTP, message, grant or financial operation., parametrize, PRE-ICFES preparation invariants; synthetic stores and mock HTTP only., test_authenticated_event_creates_only_one_environment_pinned_local_intent(), test_document_proof_requires_unambiguous_plain_text(), test_document_type_can_arrive_in_its_own_answer(), test_financial_choice_aliases_are_explicit() (+18 more)

### Community 8 - "siie onboarding.py"
Cohesion: 0.16
Nodes (26): environment_name(), granted_flows(), snapshot(), document_input(), identity_input(), number(), Deterministic document declarations, never extracted from media or model text., text() (+18 more)

### Community 9 - "Espacio institucional"
Cohesion: 0.11
Nodes (21): Activity(), AssigneePicker(), CreateContact(), DateZone, Detail, DraftCache, Message, options() (+13 more)

### Community 10 - ".advance()"
Cohesion: 0.22
Nodes (7): PreparationFinance, Persist one outbox intent atomically with its workflow checkpoint., save_identification(), stable(), Worker, person_ref(), test_identification_is_saved_encrypted_and_conflicts_require_review()

### Community 11 - "test siie agent.py"
Cohesion: 0.15
Nodes (19): assignment_question(), confirmation_matches(), Only our accepted tool question in the unchanged workflow can authorize a yes., confirmation_fixture(), fixture, Agent tools on the real finance journal/HTTP adapter; synthetic data only., test_accepted_clarification_can_be_confirmed_without_repeating_pdf_word(), test_ambiguous_or_quoted_yes_does_not_authorize_pdf() (+11 more)

### Community 12 - "whatsapp gemini.py"
Cohesion: 0.19
Nodes (16): Safe orientation only; never overrides wait, human requests or financial tools., review_fallback(), authorize_dispatch(), available(), configured_account(), dispatch_authorized(), finish(), model_config() (+8 more)

### Community 13 - "test grounded social replies.py"
Cohesion: 0.19
Nodes (10): parametrize, result(), test_generated_array_is_a_contract_failure_not_an_unknown_result(), test_generated_replies_are_not_limited_to_greetings(), test_message_worker_sends_generated_text_or_hands_off(), test_provider_enum_capitalization_preserves_the_closed_reply_decision(), test_publication_topic_precedes_generic_welcome_even_outside_catalog(), test_unknown_decisions_are_still_rejected() (+2 more)

### Community 14 - "SiiePreicfes.tsx"
Cohesion: 0.14
Nodes (14): Job, labels, Policy, SiieAutomation(), ChoiceMessage, ExistingOrder, Flow, Installment (+6 more)

### Community 15 - "institutionWorkspace.test.tsx"
Cohesion: 0.12
Nodes (12): Risk, RiskSummary(), WorkspaceP3(), assessedRisk, calls, caps, config, conv (+4 more)

### Community 16 - "test transport service continuity.py"
Cohesion: 0.16
Nodes (8): A closed grant can explain its own pause, but cannot expose a record or run IO., service_scope(), parametrize, test_closed_service_context_is_scoped_and_has_no_financial_details(), test_paused_pilot_explains_without_claiming_a_payment_or_issuing_pdf(), test_real_human_requests_exceptions_and_negations_do_not_get_paused_service_fallback(), test_unavailable_attachment_does_not_discard_legible_ad_context(), test_worker_replies_to_paused_pilot_without_handoff_or_tools()

### Community 17 - "api.tsx"
Cohesion: 0.14
Nodes (13): ApiError, Call, Context, Contract, Document, FieldSpec, messages, request() (+5 more)

### Community 18 - "Workers"
Cohesion: 0.16
Nodes (3): Only the P4 C10 event/outbound consumers run in this application., Workers, Worker

### Community 19 - "AgentFinance"
Cohesion: 0.22
Nodes (8): affirmative(), AgentFinance, check_grant(), store_pdf(), test_confirmation_query_checks_last_message_in_same_identity_account_and_is_portable(), test_lease_loss_stops_tools_before_source_io(), test_repeated_document_is_not_queued_again_or_overwritten(), test_worker_tool_uses_same_human_optout_account_fences_before_source_io()

### Community 20 - "policy id()"
Cohesion: 0.20
Nodes (14): hint(), policy(), policy_id(), require_policy(), memory(), fixture, recovery_case(), test_challenge_is_sent_only_after_read_only_source_corroboration() (+6 more)

### Community 21 - "unavailable fallback()"
Cohesion: 0.22
Nodes (10): candidates(), eligible(), Reviewed recovery of a campaign button incorrectly handed off, never an IO…, for_turn(), _normalized(), Reviewed payment orientation, without authority to settle or alter a payment., Only an unambiguous procedural question may recover a model's empty review., A truthful reply when financial tools are unavailable, without a takeover. (+2 more)

### Community 22 - "siie agent.py"
Cohesion: 0.17
Nodes (12): attach(), deliver_voucher(), Bounded PRE-ICFES tools used by the real reply worker, never by the model…, Only a verified-media transcript may supply a voice request for a PDF.…, Retain only a fixed code; never blame the source for a local preflight., requested(), require_confirmed(), tool_failure() (+4 more)

### Community 23 - "useInstitution()"
Cohesion: 0.39
Nodes (12): useInstitution(), ContactEditor(), Conversation(), ManualAssessment(), MergePanel(), Notes(), SlaEditor(), TaskList() (+4 more)

### Community 24 - "parametrize"
Cohesion: 0.24
Nodes (11): explicit_mode(), forced_action(), A model label alone cannot authorize a financial choice or quoted input., parametrize, test_agent_chooses_assigns_emits_and_downloads_without_registration_or_payment(), test_assignment_confirmation_names_the_selected_payment(), test_clear_pdf_request_overrides_a_model_omission_only_with_verified_work(), test_explicit_financing_vocabulary() (+3 more)

### Community 25 - "project()"
Cohesion: 0.27
Nodes (9): blocked(), mark(), phone_hash(), promotion_exclusions(), Source-backed SIIE classification, distinct from marketing consent and tags., registered_contacts(), project(), A document-bound link is authority; a shared phone alone never is. (+1 more)

### Community 26 - "SiieIdentification.tsx"
Cohesion: 0.39
Nodes (6): operationFailure(), useTask(), Identification, Response, SiieIdentification(), mock

### Community 27 - "reply context()"
Cohesion: 0.33
Nodes (6): enrich(), enrich_service(), audio_fingerprint(), input_audio(), Only the bound provider asset; no caller URLs or user supplied audio flags., reply_context()

### Community 28 - "edit identification()"
Cohesion: 0.50
Nodes (5): edit_identification(), identification_value(), IdentificationEdit, test_invalid_crm_identification_never_writes_a_record(), test_manual_identification_is_one_encrypted_declared_value_and_cannot_replace_verified()

## Knowledge Gaps
- **44 isolated node(s):** `Row`, `Sla`, `Page`, `Detail`, `Message` (+39 more)
  These have ≤1 connection - possible missing edges or undocumented components.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `invoke()` connect `invoke()` to `HTTPException`, `siie preicfes client.py`, `siie onboarding.py`, `test siie agent.py`, `AgentFinance`, `siie agent.py`, `parametrize`?**
  _High betweenness centrality (0.002) - this node is a cross-community bridge._
- **Why does `source()` connect `whatsapp gemini.py` to `HTTPException`, `project()`, `reply delivery.py`?**
  _High betweenness centrality (0.001) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `invoke()` (e.g. with `.automatic_voucher_choice()` and `.pdf_confirmation()`) actually correct?**
  _`invoke()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Row`, `Sla`, `Page` to the rest of the system?**
  _44 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `HTTPException` be split into smaller, more focused modules?**
  _Cohesion score 0.09262510974539069 - nodes in this community are weakly interconnected._
- **Should `test institutional voice.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07231638418079096 - nodes in this community are weakly interconnected._
- **Should `reply delivery.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07195121951219512 - nodes in this community are weakly interconnected._