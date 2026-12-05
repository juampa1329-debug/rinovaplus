> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-04)

## Corpus Check
- 71 files · ~27,603 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 834 nodes · 2013 edges · 59 communities
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 113 edges (avg confidence: 0.79)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- test institutional voice.py
- test siie registration.py
- HTTPException
- test siie environment finance.py
- test siie temporal.py
- siie preicfes client.py
- test siie agent.py
- test siie onboarding.py
- test whatsapp coexistence.py
- invoke()
- Espacio institucional
- reply delivery.py
- siie onboarding.py
- siie agent.py
- whatsapp gemini.py
- .advance()
- test grounded social replies.py
- test transport service continuity.py
- Workers
- api.tsx
- institutionWorkspace.test.tsx
- capture()
- candidates()
- AgentFinance
- policy id()
- useTask()
- useInstitution()
- SiiePreicfes.tsx
- diagnostics.py
- confirmation matches()
- SiieAutomation.tsx
- edit identification()

## God Nodes (most connected - your core abstractions)
1. `invoke()` - 47 edges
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
- `Workers` --uses--> `Worker`  [INFERRED]
  backend/app/institutional/channel_workers.py → backend/app/institutional/siie_onboarding.py
- `Workers` --uses--> `Worker`  [INFERRED]
  backend/app/institutional/channel_workers.py → backend/app/institutional/whatsapp_gemini.py

## Import Cycles
- None detected.

## Communities (59 total, 0 thin omitted)

### Community 0 - "test institutional voice.py"
Cohesion: 0.06
Nodes (62): assignment_options(), attach(), authorize_dispatch(), catalog_for(), check_decision(), complete(), generate(), history_audio_url() (+54 more)

### Community 1 - "test siie registration.py"
Cohesion: 0.06
Nodes (54): blocked(), promotion_exclusions(), Source-backed SIIE classification, distinct from marketing consent and tags., registered_contacts(), auth_mode(), credentials_configured(), Ingress, install() (+46 more)

### Community 2 - "HTTPException"
Cohesion: 0.12
Nodes (32): install(), accept_order(), Finance, flow(), install(), live(), configured_file_handler(), finance_event() (+24 more)

### Community 3 - "test siie environment finance.py"
Cohesion: 0.07
Nodes (42): current(), Environment, One runtime SIIE origin; durable work never migrates to another environment., request_context(), require(), assigned(), env(), fixture (+34 more)

### Community 4 - "test siie temporal.py"
Cohesion: 0.11
Nodes (38): configured(), credential(), _fresh(), install(), _invalid(), normalize(), parameters(), period_binding() (+30 more)

### Community 5 - "siie preicfes client.py"
Cohesion: 0.10
Nodes (32): Adopt, Configuration, AgentPermission, descriptor(), existing_order_contract(), FinanceContractError, future(), installments() (+24 more)

### Community 6 - "test siie agent.py"
Cohesion: 0.09
Nodes (35): explicit_mode(), forced_action(), option_mode(), A model label alone cannot authorize a financial choice or quoted input., A short selection still needs its accepted, numbered quote before IO., Only a verified-media transcript may supply a voice request for a PDF.…, Retain only a fixed code; never blame the source for a local preflight., requested() (+27 more)

### Community 7 - "test siie onboarding.py"
Cohesion: 0.10
Nodes (31): enqueue(), Local transaction only. No HTTP, message, grant or financial operation., parametrize, PRE-ICFES preparation invariants; synthetic stores and mock HTTP only., test_arbitrary_first_message_cannot_resume_revoked_touched_or_other_registration(), test_authenticated_event_creates_only_one_environment_pinned_local_intent(), test_challenge_is_sent_only_after_read_only_source_corroboration(), test_disabled_policy_never_creates_a_grant_or_job() (+23 more)

### Community 8 - "test whatsapp coexistence.py"
Cohesion: 0.14
Nodes (28): attach_media(), history_status(), normalize(), peer(), project(), WhatsApp Business app onboarding and passive, account-scoped synchronization., Never interpret app echoes or historical messages as live inbound turns., recent_onboarding() (+20 more)

### Community 9 - "invoke()"
Cohesion: 0.12
Nodes (30): invoke(), State-based tools: never reassign an existing plan or re-POST an uncertain…, Command, ExistingOrderReview, test_expired_binding_requires_review_without_automatic_renewal(), test_unadvertised_number_does_not_assign_even_when_the_model_selects_financing(), test_unknown_operation_stays_pending_without_any_new_write(), test_write_switch_remains_mandatory_but_existing_pdf_can_be_read_with_it_off() (+22 more)

### Community 10 - "Espacio institucional"
Cohesion: 0.10
Nodes (22): Activity(), AssigneePicker(), CreateContact(), DateZone, Detail, DraftCache, Message, MessagePage (+14 more)

### Community 11 - "reply delivery.py"
Cohesion: 0.12
Nodes (21): chunks(), confirmed_meta_echo(), next_typing(), part_for(), pending_bot_history(), plan(), plan_document(), plan_voice() (+13 more)

### Community 12 - "siie onboarding.py"
Cohesion: 0.17
Nodes (19): granted_flows(), mark(), phone_hash(), begin_recovery(), normalized(), preicfes(), Durable, policy-authorized PRE-ICFES preparation. Never chooses a payment plan.…, A different WhatsApp can request verification, never acquire a grant by phone… (+11 more)

### Community 13 - "siie agent.py"
Cohesion: 0.14
Nodes (18): environment_name(), for_turn(), _normalized(), Reviewed payment orientation, without authority to settle or alter a payment., Only an unambiguous procedural question may recover a model's empty review., attach(), check_grant(), deliver_voucher() (+10 more)

### Community 14 - "whatsapp gemini.py"
Cohesion: 0.16
Nodes (17): Safe orientation only; never overrides wait, human requests or financial tools., review_fallback(), authorize_dispatch(), enrich(), enrich_service(), audio_fingerprint(), input_audio(), Only the bound provider asset; no caller URLs or user supplied audio flags. (+9 more)

### Community 15 - ".advance()"
Cohesion: 0.26
Nodes (6): chat(), PreparationFinance, Rechecked before remote requests and immediately before every send., Persist one outbox intent atomically with its workflow checkpoint., stable(), Worker

### Community 16 - "test grounded social replies.py"
Cohesion: 0.17
Nodes (11): parametrize, result(), test_generated_array_is_a_contract_failure_not_an_unknown_result(), test_generated_replies_are_not_limited_to_greetings(), test_message_worker_sends_generated_text_or_hands_off(), test_own_crm_projection_cannot_rebind_a_different_agent_model_key_or_configuration(), test_provider_enum_capitalization_preserves_the_closed_reply_decision(), test_publication_topic_precedes_generic_welcome_even_outside_catalog() (+3 more)

### Community 17 - "test transport service continuity.py"
Cohesion: 0.14
Nodes (10): A truthful reply when financial tools are unavailable, without a takeover., unavailable_fallback(), A closed grant can explain its own pause, but cannot expose a record or run IO., service_scope(), parametrize, test_closed_service_context_is_scoped_and_has_no_financial_details(), test_paused_pilot_explains_without_claiming_a_payment_or_issuing_pdf(), test_real_human_requests_exceptions_and_negations_do_not_get_paused_service_fallback() (+2 more)

### Community 18 - "Workers"
Cohesion: 0.15
Nodes (5): Only the P4 C10 event/outbound consumers run in this application., Workers, configured(), available(), configured_account()

### Community 19 - "api.tsx"
Cohesion: 0.13
Nodes (13): ApiError, Call, Context, Contract, Document, FieldSpec, messages, request() (+5 more)

### Community 20 - "institutionWorkspace.test.tsx"
Cohesion: 0.12
Nodes (12): Risk, RiskSummary(), WorkspaceP3(), assessedRisk, calls, caps, config, conv (+4 more)

### Community 21 - "capture()"
Cohesion: 0.22
Nodes (14): document_input(), identity_input(), number(), Deterministic document declarations, never extracted from media or model text., text(), type_input(), authorize_dispatch(), capture() (+6 more)

### Community 22 - "candidates()"
Cohesion: 0.27
Nodes (12): candidates(), eligible(), Reviewed recovery of a campaign button incorrectly handed off, never an IO…, schedule(), parametrize, source(), test_candidate_query_requires_latest_unsent_button_and_verified_campaign(), test_mutation_candidate_read_is_bounded_by_selected_message_ids() (+4 more)

### Community 23 - "AgentFinance"
Cohesion: 0.24
Nodes (7): affirmative(), AgentFinance, store_pdf(), test_confirmation_query_checks_last_message_in_same_identity_account_and_is_portable(), test_fresh_explicit_copy_request_gets_its_own_attachment_without_overwriting_prior_send(), test_lease_loss_stops_tools_before_source_io(), test_repeated_document_is_not_queued_again_or_overwritten()

### Community 24 - "policy id()"
Cohesion: 0.24
Nodes (12): hint(), policy(), policy_id(), require_policy(), memory(), fixture, recovery_case(), test_different_phone_never_gets_plans_or_a_grant_if_siie_rejects_the_binding() (+4 more)

### Community 25 - "useTask()"
Cohesion: 0.24
Nodes (8): operationFailure(), useTask(), Candidate, Recovery(), Identification, Response, SiieIdentification(), mock

### Community 26 - "useInstitution()"
Cohesion: 0.39
Nodes (12): useInstitution(), ContactEditor(), Conversation(), ManualAssessment(), MergePanel(), Notes(), SlaEditor(), TaskList() (+4 more)

### Community 27 - "SiiePreicfes.tsx"
Cohesion: 0.20
Nodes (10): ChoiceMessage, ExistingOrder, Flow, Installment, money(), Option, SavedOperation, SiiePreicfes() (+2 more)

### Community 28 - "diagnostics.py"
Cohesion: 0.31
Nodes (8): install(), install(), projection(), Read-only operational timeline. No prompt, credentials, payload or customer…, Only explicitly selected telemetry crosses the administrative boundary., read(), diagnose_meta_echoes(), Bounded flags for a scoped admin read, never source text or identifiers. This…

### Community 29 - "confirmation matches()"
Cohesion: 0.39
Nodes (9): assignment_question(), confirmation_matches(), Only our accepted tool question in the unchanged workflow can authorize a yes., confirmation_fixture(), test_accepted_clarification_can_be_confirmed_without_repeating_pdf_word(), test_ambiguous_or_quoted_yes_does_not_authorize_pdf(), test_real_finance_emits_once_after_bound_yes_and_rejects_unrelated_yes(), test_yes_cannot_confirm_a_different_or_unaccepted_question() (+1 more)

### Community 30 - "SiieAutomation.tsx"
Cohesion: 0.29
Nodes (6): Job, labels, Policy, SiieAutomation(), environment, mock

### Community 31 - "edit identification()"
Cohesion: 0.50
Nodes (5): edit_identification(), identification_value(), IdentificationEdit, test_invalid_crm_identification_never_writes_a_record(), test_manual_identification_is_one_encrypted_declared_value_and_cannot_replace_verified()

## Knowledge Gaps
- **48 isolated node(s):** `mock`, `environment`, `Candidate`, `Row`, `Sla` (+43 more)
  These have ≤1 connection - possible missing edges or undocumented components.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `invoke()` connect `invoke()` to `HTTPException`, `siie preicfes client.py`, `test siie agent.py`, `siie agent.py`, `AgentFinance`, `confirmation matches()`?**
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
  _Cohesion score 0.05985915492957746 - nodes in this community are weakly interconnected._
- **Should `test siie registration.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06128364389233954 - nodes in this community are weakly interconnected._