> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-02)

## Corpus Check
- 48 files · ~18,084 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 646 nodes · 1525 edges · 44 communities (43 shown, 1 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 91 edges (avg confidence: 0.79)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- HTTPException
- test institutional voice.py
- test siie environment finance.py
- siie preicfes client.py
- test siie onboarding.py
- test whatsapp coexistence.py
- invoke()
- siie onboarding.py
- Espacio institucional
- .advance()
- reply delivery.py
- test siie agent.py
- test grounded social replies.py
- SiiePreicfes.tsx
- institutionWorkspace.test.tsx
- api.tsx
- Workers
- whatsapp gemini.py
- policy id()
- siie agent.py
- AgentFinance
- test voice links.py
- parametrize
- useInstitution()
- phone()
- diagnose meta echoes()
- SiieIdentification.tsx
- financial guidance.py
- save identification()

## God Nodes (most connected - your core abstractions)
1. `invoke()` - 40 edges
2. `assigned()` - 24 edges
3. `useInstitution()` - 20 edges
4. `Finance` - 20 edges
5. `finance_event()` - 19 edges
6. `Worker` - 18 edges
7. `generate()` - 18 edges
8. `enqueue()` - 17 edges
9. `payload()` - 16 edges
10. `policy_id()` - 15 edges

## Surprising Connections (you probably didn't know these)
- `chat()` --calls--> `blocked()`  [INFERRED]
  backend/app/institutional/siie_onboarding.py → backend/app/institutional/siie_classification.py
- `source()` --calls--> `blocked()`  [INFERRED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/siie_classification.py
- `Workers` --uses--> `Worker`  [INFERRED]
  backend/app/institutional/channel_workers.py → backend/app/institutional/siie_onboarding.py
- `test_no_assignment_before_the_payment_options_are_accepted_by_the_channel()` --calls--> `invoke()`  [EXTRACTED]
  backend/tests/test_siie_onboarding.py → backend/app/institutional/siie_agent.py
- `test_rejected_order_does_not_automatically_repeat_post()` --calls--> `invoke()`  [EXTRACTED]
  backend/tests/test_siie_agent.py → backend/app/institutional/siie_agent.py

## Import Cycles
- None detected.

## Communities (44 total, 1 thin omitted)

### Community 0 - "HTTPException"
Cohesion: 0.08
Nodes (47): authorize_dispatch(), check_grant(), granted_flows(), snapshot(), install(), accept_order(), Finance, flow() (+39 more)

### Community 1 - "test institutional voice.py"
Cohesion: 0.07
Nodes (56): enrich(), assignment_options(), attach(), audio_fingerprint(), authorize_dispatch(), catalog_for(), check_decision(), complete() (+48 more)

### Community 2 - "test siie environment finance.py"
Cohesion: 0.10
Nodes (32): assigned(), parametrize, Synthetic HTTP and durable-intent tests; no real people, keys or SIIE writes., test_assignment_rejects_invalid_or_missing_payment_confirmation(), test_bad_pdf_never_downloads_and_does_not_confirm_payment(), test_direct_order_and_recovery_validator_reject_invalid_scope_or_voucher_id(), test_existing_assignment_reports_payment_not_evaluated(), test_existing_order_amount_accepts_exact_whole_json_numbers_without_rounding() (+24 more)

### Community 3 - "siie preicfes client.py"
Cohesion: 0.10
Nodes (31): Adopt, Configuration, AgentPermission, descriptor(), existing_order_contract(), FinanceContractError, future(), installments() (+23 more)

### Community 4 - "test siie onboarding.py"
Cohesion: 0.10
Nodes (28): enqueue(), IdentificationEdit, Local transaction only. No HTTP, message, grant or financial operation., parametrize, PRE-ICFES preparation invariants; synthetic stores and mock HTTP only., test_authenticated_event_creates_only_one_environment_pinned_local_intent(), test_challenge_is_sent_only_after_read_only_source_corroboration(), test_disabled_policy_never_creates_a_grant_or_job() (+20 more)

### Community 5 - "test whatsapp coexistence.py"
Cohesion: 0.14
Nodes (28): attach_media(), history_status(), normalize(), peer(), project(), WhatsApp Business app onboarding and passive, account-scoped synchronization., Never interpret app echoes or historical messages as live inbound turns., recent_onboarding() (+20 more)

### Community 6 - "invoke()"
Cohesion: 0.12
Nodes (28): invoke(), next_voucher_request(), State-based tools: never reassign an existing plan or re-POST an uncertain…, Command, test_existing_plan_cannot_be_changed_by_model_or_new_request(), test_expired_binding_requires_review_without_automatic_renewal(), test_pdf_integrity_error_never_returns_a_document(), test_real_reply_worker_uses_tool_result_and_queues_pdf_as_bot_then_human_fences_dispatch() (+20 more)

### Community 7 - "siie onboarding.py"
Cohesion: 0.17
Nodes (22): document_input(), identity_input(), number(), Deterministic document declarations, never extracted from media or model text., text(), type_input(), begin_recovery(), capture() (+14 more)

### Community 8 - "Espacio institucional"
Cohesion: 0.11
Nodes (21): Activity(), AssigneePicker(), CreateContact(), DateZone, Detail, DraftCache, Message, options() (+13 more)

### Community 9 - ".advance()"
Cohesion: 0.22
Nodes (8): chat(), PreparationFinance, Rechecked before remote requests and immediately before every send., Persist one outbox intent atomically with its workflow checkpoint., receiver(), stable(), Worker, person_ref()

### Community 10 - "reply delivery.py"
Cohesion: 0.12
Nodes (21): chunks(), confirmed_meta_echo(), next_typing(), part_for(), pending_bot_history(), plan(), plan_voice(), quote_reference() (+13 more)

### Community 11 - "test siie agent.py"
Cohesion: 0.15
Nodes (19): assignment_question(), confirmation_matches(), Only our accepted tool question in the unchanged workflow can authorize a yes., confirmation_fixture(), fixture, Agent tools on the real finance journal/HTTP adapter; synthetic data only., test_accepted_clarification_can_be_confirmed_without_repeating_pdf_word(), test_ambiguous_or_quoted_yes_does_not_authorize_pdf() (+11 more)

### Community 12 - "test grounded social replies.py"
Cohesion: 0.19
Nodes (10): parametrize, result(), test_generated_array_is_a_contract_failure_not_an_unknown_result(), test_generated_replies_are_not_limited_to_greetings(), test_message_worker_sends_generated_text_or_hands_off(), test_provider_enum_capitalization_preserves_the_closed_reply_decision(), test_publication_topic_precedes_generic_welcome_even_outside_catalog(), test_unknown_decisions_are_still_rejected() (+2 more)

### Community 13 - "SiiePreicfes.tsx"
Cohesion: 0.14
Nodes (14): Job, labels, Policy, SiieAutomation(), ChoiceMessage, ExistingOrder, Flow, Installment (+6 more)

### Community 14 - "institutionWorkspace.test.tsx"
Cohesion: 0.12
Nodes (12): Risk, RiskSummary(), WorkspaceP3(), assessedRisk, calls, caps, config, conv (+4 more)

### Community 15 - "api.tsx"
Cohesion: 0.14
Nodes (13): ApiError, Call, Context, Contract, Document, FieldSpec, messages, request() (+5 more)

### Community 16 - "Workers"
Cohesion: 0.16
Nodes (3): Only the P4 C10 event/outbound consumers run in this application., Workers, Worker

### Community 17 - "whatsapp gemini.py"
Cohesion: 0.22
Nodes (12): Safe orientation only; never overrides wait, human requests or financial tools., review_fallback(), available(), configured_account(), finish(), model_config(), projection_model_binding(), Messaging replies using the selected engines and institutional send queues.… (+4 more)

### Community 18 - "policy id()"
Cohesion: 0.21
Nodes (14): environment_name(), authorize_dispatch(), hint(), policy(), policy_id(), require_policy(), memory(), fixture (+6 more)

### Community 19 - "siie agent.py"
Cohesion: 0.17
Nodes (12): attach(), deliver_voucher(), Bounded PRE-ICFES tools used by the real reply worker, never by the model…, Only a verified-media transcript may supply a voice request for a PDF.…, Retain only a fixed code; never blame the source for a local preflight., requested(), require_confirmed(), tool_failure() (+4 more)

### Community 20 - "AgentFinance"
Cohesion: 0.24
Nodes (7): affirmative(), AgentFinance, store_pdf(), test_confirmation_query_checks_last_message_in_same_identity_account_and_is_portable(), test_lease_loss_stops_tools_before_source_io(), test_repeated_document_is_not_queued_again_or_overwritten(), test_worker_tool_uses_same_human_optout_account_fences_before_source_io()

### Community 21 - "test voice links.py"
Cohesion: 0.26
Nodes (11): Separate actionable links from speech without another model or network call., Return spoken information and an ordered, deduplicated text companion. Keep URL…, separate(), parametrize, test_actionable_addresses_are_kept_exact_in_text_and_never_spoken(), test_all_different_links_are_preserved_in_order(), test_dispatch_binds_media_to_the_trusted_part_and_preserves_legacy(), test_information_without_links_is_unchanged() (+3 more)

### Community 22 - "parametrize"
Cohesion: 0.21
Nodes (12): explicit_mode(), forced_action(), pdf_request(), A model label alone cannot authorize a financial choice or quoted input., parametrize, test_agent_chooses_assigns_emits_and_downloads_without_registration_or_payment(), test_clear_pdf_request_overrides_a_model_omission_only_with_verified_work(), test_explicit_financing_vocabulary() (+4 more)

### Community 23 - "useInstitution()"
Cohesion: 0.39
Nodes (12): useInstitution(), ContactEditor(), Conversation(), ManualAssessment(), MergePanel(), Notes(), SlaEditor(), TaskList() (+4 more)

### Community 24 - "phone()"
Cohesion: 0.25
Nodes (10): blocked(), mark(), phone_hash(), promotion_exclusions(), Source-backed SIIE classification, distinct from marketing consent and tags., registered_contacts(), phone(), project() (+2 more)

### Community 25 - "diagnose meta echoes()"
Cohesion: 0.32
Nodes (6): projection(), Read-only operational timeline. No prompt, credentials, payload or customer…, Only explicitly selected telemetry crosses the administrative boundary., read(), diagnose_meta_echoes(), Bounded flags for a scoped admin read, never source text or identifiers. This…

### Community 26 - "SiieIdentification.tsx"
Cohesion: 0.39
Nodes (6): operationFailure(), useTask(), Identification, Response, SiieIdentification(), mock

### Community 27 - "financial guidance.py"
Cohesion: 0.50
Nodes (4): for_turn(), _normalized(), Reviewed payment orientation, without authority to settle or alter a payment., Only an unambiguous procedural question may recover a model's empty review.

## Knowledge Gaps
- **44 isolated node(s):** `Row`, `Sla`, `Page`, `Detail`, `Message` (+39 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `invoke()` connect `invoke()` to `HTTPException`, `siie preicfes client.py`, `test siie agent.py`, `policy id()`, `siie agent.py`, `AgentFinance`, `parametrize`?**
  _High betweenness centrality (0.002) - this node is a cross-community bridge._
- **Why does `source()` connect `whatsapp gemini.py` to `phone()`, `HTTPException`, `reply delivery.py`?**
  _High betweenness centrality (0.001) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `invoke()` (e.g. with `.automatic_voucher_choice()` and `.pdf_confirmation()`) actually correct?**
  _`invoke()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Row`, `Sla`, `Page` to the rest of the system?**
  _44 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `HTTPException` be split into smaller, more focused modules?**
  _Cohesion score 0.0825508607198748 - nodes in this community are weakly interconnected._
- **Should `test institutional voice.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06696428571428571 - nodes in this community are weakly interconnected._
- **Should `test siie environment finance.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09615384615384616 - nodes in this community are weakly interconnected._