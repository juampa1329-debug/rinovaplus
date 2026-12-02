> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-02)

## Corpus Check
- 36 files · ~7,509 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 515 nodes · 1241 edges · 31 communities (30 shown, 1 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 88 edges (avg confidence: 0.79)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- test siie onboarding.py
- test institutional voice.py
- HTTPException
- test siie environment finance.py
- test whatsapp coexistence.py
- invoke()
- test siie agent.py
- siie preicfes client.py
- reply delivery.py
- test grounded social replies.py
- Workers
- siie agent.py
- Strict
- whatsapp gemini.py
- dispatch authorized()
- AgentFinance
- diagnose meta echoes()
- forced action()
- SiieAutomation.tsx
- SiieIdentification.tsx

## God Nodes (most connected - your core abstractions)
1. `invoke()` - 37 edges
2. `assigned()` - 24 edges
3. `Finance` - 19 edges
4. `finance_event()` - 19 edges
5. `generate()` - 18 edges
6. `Worker` - 17 edges
7. `enqueue()` - 16 edges
8. `payload()` - 16 edges
9. `item()` - 15 edges
10. `flow()` - 14 edges

## Surprising Connections (you probably didn't know these)
- `source()` --calls--> `blocked()`  [INFERRED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/siie_classification.py
- `Workers` --uses--> `Worker`  [INFERRED]
  backend/app/institutional/channel_workers.py → backend/app/institutional/siie_onboarding.py
- `test_real_reply_worker_uses_tool_result_and_queues_pdf_as_bot_then_human_fences_dispatch()` --indirect_call--> `finish()`  [INFERRED]
  backend/tests/test_siie_agent.py → backend/app/institutional/whatsapp_gemini.py
- `test_real_reply_worker_uses_tool_result_and_queues_pdf_as_bot_then_human_fences_dispatch()` --indirect_call--> `source()`  [INFERRED]
  backend/tests/test_siie_agent.py → backend/app/institutional/whatsapp_gemini.py
- `test_message_worker_sends_generated_text_or_hands_off()` --indirect_call--> `generate()`  [INFERRED]
  backend/tests/test_grounded_social_replies.py → backend/app/institutional/voice_audio.py

## Import Cycles
- None detected.

## Communities (31 total, 1 thin omitted)

### Community 0 - "test siie onboarding.py"
Cohesion: 0.06
Nodes (61): explicit_mode(), A model label alone cannot authorize a financial choice or quoted input., blocked(), mark(), phone_hash(), promotion_exclusions(), Source-backed SIIE classification, distinct from marketing consent and tags., registered_contacts() (+53 more)

### Community 1 - "test institutional voice.py"
Cohesion: 0.06
Nodes (62): assignment_options(), attach(), authorize_dispatch(), catalog_for(), check_decision(), complete(), generate(), history_audio_url() (+54 more)

### Community 2 - "HTTPException"
Cohesion: 0.09
Nodes (41): install(), Finance, flow(), install(), live(), configured_file_handler(), finance_event(), finance_scope() (+33 more)

### Community 3 - "test siie environment finance.py"
Cohesion: 0.10
Nodes (32): assigned(), parametrize, Synthetic HTTP and durable-intent tests; no real people, keys or SIIE writes., test_assignment_rejects_invalid_or_missing_payment_confirmation(), test_bad_pdf_never_downloads_and_does_not_confirm_payment(), test_direct_order_and_recovery_validator_reject_invalid_scope_or_voucher_id(), test_existing_assignment_reports_payment_not_evaluated(), test_existing_order_amount_accepts_exact_whole_json_numbers_without_rounding() (+24 more)

### Community 4 - "test whatsapp coexistence.py"
Cohesion: 0.14
Nodes (28): attach_media(), history_status(), normalize(), peer(), project(), WhatsApp Business app onboarding and passive, account-scoped synchronization., Never interpret app echoes or historical messages as live inbound turns., recent_onboarding() (+20 more)

### Community 5 - "invoke()"
Cohesion: 0.10
Nodes (31): invoke(), next_voucher_request(), State-based tools: never reassign an existing plan or re-POST an uncertain…, Command, test_existing_plan_cannot_be_changed_by_model_or_new_request(), test_expired_binding_requires_review_without_automatic_renewal(), test_pdf_integrity_error_never_returns_a_document(), test_real_reply_worker_uses_tool_result_and_queues_pdf_as_bot_then_human_fences_dispatch() (+23 more)

### Community 6 - "test siie agent.py"
Cohesion: 0.16
Nodes (22): assignment_question(), confirmation_matches(), Only our accepted tool question in the unchanged workflow can authorize a yes., requested(), confirmation_fixture(), fixture, parametrize, Agent tools on the real finance journal/HTTP adapter; synthetic data only. (+14 more)

### Community 7 - "siie preicfes client.py"
Cohesion: 0.19
Nodes (20): descriptor(), existing_order_contract(), FinanceContractError, future(), installments(), parameters(), plan_readiness(), PlanConfigurationRequired (+12 more)

### Community 8 - "reply delivery.py"
Cohesion: 0.16
Nodes (17): chunks(), confirmed_meta_echo(), next_typing(), part_for(), pending_bot_history(), plan(), plan_voice(), Complete, ordered reply groups over the existing outbox, with no startup DDL. (+9 more)

### Community 9 - "test grounded social replies.py"
Cohesion: 0.19
Nodes (10): parametrize, result(), test_generated_array_is_a_contract_failure_not_an_unknown_result(), test_generated_replies_are_not_limited_to_greetings(), test_message_worker_sends_generated_text_or_hands_off(), test_provider_enum_capitalization_preserves_the_closed_reply_decision(), test_publication_topic_precedes_generic_welcome_even_outside_catalog(), test_unknown_decisions_are_still_rejected() (+2 more)

### Community 10 - "Workers"
Cohesion: 0.16
Nodes (3): Only the P4 C10 event/outbound consumers run in this application., Workers, Worker

### Community 11 - "siie agent.py"
Cohesion: 0.17
Nodes (14): affirmative(), attach(), authorize_dispatch(), check_grant(), deliver_voucher(), granted_flows(), Bounded PRE-ICFES tools used by the real reply worker, never by the model…, Retain only a fixed code; never blame the source for a local preflight. (+6 more)

### Community 12 - "Strict"
Cohesion: 0.16
Nodes (11): Adopt, Configuration, AgentPermission, Event, Person, Strict, VoiceCheck, test_grant_requires_recent_operator_and_is_bound_to_one_existing_workflow() (+3 more)

### Community 13 - "whatsapp gemini.py"
Cohesion: 0.26
Nodes (9): available(), configured_account(), finish(), model_config(), projection_model_binding(), Messaging replies using the selected engines and institutional send queues.…, Refresh only our CRM routing evidence under the same write transaction. Saving…, schedule() (+1 more)

### Community 14 - "dispatch authorized()"
Cohesion: 0.20
Nodes (10): quote_reference(), Quote the oldest pending input once; the newest input still fences dispatch., require_previous(), enrich(), audio_fingerprint(), input_audio(), Only the bound provider asset; no caller URLs or user supplied audio flags., dispatch_authorized() (+2 more)

### Community 15 - "AgentFinance"
Cohesion: 0.36
Nodes (4): AgentFinance, store_pdf(), test_lease_loss_stops_tools_before_source_io(), test_repeated_document_is_not_queued_again_or_overwritten()

### Community 16 - "diagnose meta echoes()"
Cohesion: 0.32
Nodes (6): projection(), Read-only operational timeline. No prompt, credentials, payload or customer…, Only explicitly selected telemetry crosses the administrative boundary., read(), diagnose_meta_echoes(), Bounded flags for a scoped admin read, never source text or identifiers. This…

### Community 17 - "forced action()"
Cohesion: 0.25
Nodes (8): forced_action(), pdf_request(), Only a verified-media transcript may supply a voice request for a PDF.…, tool_input(), test_clear_pdf_request_overrides_a_model_omission_only_with_verified_work(), test_non_requests_do_not_force_a_financial_tool(), test_voice_pdf_request_uses_only_attributable_transcript_and_cannot_choose_a_plan(), test_clear_request_overrides_an_omitted_model_action()

### Community 18 - "SiieAutomation.tsx"
Cohesion: 0.40
Nodes (3): Job, labels, Policy

## Knowledge Gaps
- **4 isolated node(s):** `Policy`, `Job`, `labels`, `Identification`
  These have ≤1 connection - possible missing edges or undocumented components.
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `invoke()` connect `invoke()` to `test siie onboarding.py`, `HTTPException`, `test siie agent.py`, `siie preicfes client.py`, `siie agent.py`, `AgentFinance`?**
  _High betweenness centrality (0.003) - this node is a cross-community bridge._
- **Why does `source()` connect `reply delivery.py` to `test siie onboarding.py`, `HTTPException`, `whatsapp gemini.py`?**
  _High betweenness centrality (0.001) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `invoke()` (e.g. with `.automatic_voucher_choice()` and `.pdf_confirmation()`) actually correct?**
  _`invoke()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Policy`, `Job`, `labels` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test siie onboarding.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06044303797468355 - nodes in this community are weakly interconnected._
- **Should `test institutional voice.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05985915492957746 - nodes in this community are weakly interconnected._
- **Should `HTTPException` be split into smaller, more focused modules?**
  _Cohesion score 0.09230769230769231 - nodes in this community are weakly interconnected._