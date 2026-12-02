> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-02)

## Corpus Check
- 35 files · ~6,971 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 513 nodes · 1238 edges · 32 communities (29 shown, 3 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 88 edges (avg confidence: 0.79)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- test siie onboarding.py
- HTTPException
- test institutional voice.py
- test siie environment finance.py
- test whatsapp coexistence.py
- invoke()
- test siie agent.py
- siie preicfes client.py
- reply delivery.py
- test grounded social replies.py
- whatsapp gemini.py
- Strict
- siie agent.py
- test voice links.py
- confirmation matches()
- Workers
- AgentFinance
- diagnose meta echoes()
- dispatch authorized()
- SiieAutomation.tsx
- SiieIdentification.tsx
- env()

## God Nodes (most connected - your core abstractions)
1. `invoke()` - 36 edges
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
- `reply_context()` --calls--> `enrich()`  [EXTRACTED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/siie_agent.py
- `Workers` --uses--> `Worker`  [INFERRED]
  backend/app/institutional/channel_workers.py → backend/app/institutional/siie_onboarding.py
- `Workers` --uses--> `Worker`  [INFERRED]
  backend/app/institutional/channel_workers.py → backend/app/institutional/whatsapp_gemini.py
- `test_uncertain_assignment_queries_original_instead_of_posting_again()` --calls--> `invoke()`  [EXTRACTED]
  backend/tests/test_siie_agent.py → backend/app/institutional/siie_agent.py

## Import Cycles
- None detected.

## Communities (32 total, 3 thin omitted)

### Community 0 - "test siie onboarding.py"
Cohesion: 0.06
Nodes (61): explicit_mode(), A model label alone cannot authorize a financial choice or quoted input., blocked(), mark(), phone_hash(), promotion_exclusions(), Source-backed SIIE classification, distinct from marketing consent and tags., registered_contacts() (+53 more)

### Community 1 - "HTTPException"
Cohesion: 0.09
Nodes (43): authorize_dispatch(), install(), future(), Finance, flow(), install(), live(), configured_file_handler() (+35 more)

### Community 2 - "test institutional voice.py"
Cohesion: 0.07
Nodes (55): assignment_options(), attach(), audio_fingerprint(), authorize_dispatch(), catalog_for(), check_decision(), complete(), generate() (+47 more)

### Community 3 - "test siie environment finance.py"
Cohesion: 0.10
Nodes (32): assigned(), parametrize, Synthetic HTTP and durable-intent tests; no real people, keys or SIIE writes., test_assignment_rejects_invalid_or_missing_payment_confirmation(), test_bad_pdf_never_downloads_and_does_not_confirm_payment(), test_direct_order_and_recovery_validator_reject_invalid_scope_or_voucher_id(), test_existing_assignment_reports_payment_not_evaluated(), test_existing_order_amount_accepts_exact_whole_json_numbers_without_rounding() (+24 more)

### Community 4 - "test whatsapp coexistence.py"
Cohesion: 0.14
Nodes (28): attach_media(), history_status(), normalize(), peer(), project(), WhatsApp Business app onboarding and passive, account-scoped synchronization., Never interpret app echoes or historical messages as live inbound turns., recent_onboarding() (+20 more)

### Community 5 - "invoke()"
Cohesion: 0.11
Nodes (27): invoke(), next_voucher_request(), State-based tools: never reassign an existing plan or re-POST an uncertain…, Command, test_existing_plan_cannot_be_changed_by_model_or_new_request(), test_pdf_integrity_error_never_returns_a_document(), test_real_reply_worker_uses_tool_result_and_queues_pdf_as_bot_then_human_fences_dispatch(), test_rejected_order_does_not_automatically_repeat_post() (+19 more)

### Community 6 - "test siie agent.py"
Cohesion: 0.12
Nodes (23): projection(), Only explicitly selected telemetry crosses the administrative boundary., forced_action(), pdf_request(), Only a verified-media transcript may supply a voice request for a PDF.…, requested(), tool_input(), fixture (+15 more)

### Community 7 - "siie preicfes client.py"
Cohesion: 0.20
Nodes (19): descriptor(), existing_order_contract(), FinanceContractError, installments(), parameters(), plan_readiness(), PlanConfigurationRequired, positive() (+11 more)

### Community 8 - "reply delivery.py"
Cohesion: 0.16
Nodes (17): chunks(), confirmed_meta_echo(), next_typing(), part_for(), pending_bot_history(), plan(), plan_voice(), Complete, ordered reply groups over the existing outbox, with no startup DDL. (+9 more)

### Community 9 - "test grounded social replies.py"
Cohesion: 0.18
Nodes (11): parametrize, result(), test_generated_array_is_a_contract_failure_not_an_unknown_result(), test_generated_replies_are_not_limited_to_greetings(), test_message_worker_sends_generated_text_or_hands_off(), test_own_crm_projection_cannot_rebind_a_different_agent_model_key_or_configuration(), test_provider_enum_capitalization_preserves_the_closed_reply_decision(), test_publication_topic_precedes_generic_welcome_even_outside_catalog() (+3 more)

### Community 10 - "whatsapp gemini.py"
Cohesion: 0.19
Nodes (10): Only the P4 C10 event/outbound consumers run in this application., available(), configured_account(), finish(), model_config(), projection_model_binding(), Messaging replies using the selected engines and institutional send queues.…, Refresh only our CRM routing evidence under the same write transaction. Saving… (+2 more)

### Community 11 - "Strict"
Cohesion: 0.16
Nodes (11): Adopt, Configuration, AgentPermission, Event, Person, Strict, VoiceCheck, test_grant_requires_recent_operator_and_is_bound_to_one_existing_workflow() (+3 more)

### Community 12 - "siie agent.py"
Cohesion: 0.19
Nodes (12): attach(), check_grant(), deliver_voucher(), enrich(), granted_flows(), Bounded PRE-ICFES tools used by the real reply worker, never by the model…, Retain only a fixed code; never blame the source for a local preflight., require_confirmed() (+4 more)

### Community 13 - "test voice links.py"
Cohesion: 0.26
Nodes (11): Separate actionable links from speech without another model or network call., Return spoken information and an ordered, deduplicated text companion. Keep URL…, separate(), parametrize, test_actionable_addresses_are_kept_exact_in_text_and_never_spoken(), test_all_different_links_are_preserved_in_order(), test_dispatch_binds_media_to_the_trusted_part_and_preserves_legacy(), test_information_without_links_is_unchanged() (+3 more)

### Community 14 - "confirmation matches()"
Cohesion: 0.26
Nodes (12): affirmative(), assignment_question(), confirmation_matches(), Only our accepted tool question in the unchanged workflow can authorize a yes., confirmation_fixture(), test_accepted_clarification_can_be_confirmed_without_repeating_pdf_word(), test_ambiguous_or_quoted_yes_does_not_authorize_pdf(), test_assignment_confirmation_names_the_selected_payment() (+4 more)

### Community 16 - "AgentFinance"
Cohesion: 0.36
Nodes (4): AgentFinance, store_pdf(), test_lease_loss_stops_tools_before_source_io(), test_repeated_document_is_not_queued_again_or_overwritten()

### Community 17 - "diagnose meta echoes()"
Cohesion: 0.40
Nodes (4): Read-only operational timeline. No prompt, credentials, payload or customer…, read(), diagnose_meta_echoes(), Bounded flags for a scoped admin read, never source text or identifiers. This…

### Community 18 - "dispatch authorized()"
Cohesion: 0.40
Nodes (5): quote_reference(), Quote the oldest pending input once; the newest input still fences dispatch., require_previous(), dispatch_authorized(), test_generated_dm_cannot_dispatch_with_changed_text_or_changed_context()

### Community 19 - "SiieAutomation.tsx"
Cohesion: 0.40
Nodes (3): Job, labels, Policy

## Knowledge Gaps
- **4 isolated node(s):** `Policy`, `Job`, `labels`, `Identification`
  These have ≤1 connection - possible missing edges or undocumented components.
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `invoke()` connect `invoke()` to `test siie onboarding.py`, `HTTPException`, `siie preicfes client.py`, `siie agent.py`, `confirmation matches()`, `AgentFinance`?**
  _High betweenness centrality (0.002) - this node is a cross-community bridge._
- **Why does `source()` connect `reply delivery.py` to `test siie onboarding.py`, `HTTPException`, `whatsapp gemini.py`?**
  _High betweenness centrality (0.001) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `invoke()` (e.g. with `.automatic_voucher_choice()` and `.pdf_confirmation()`) actually correct?**
  _`invoke()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Policy`, `Job`, `labels` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test siie onboarding.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06044303797468355 - nodes in this community are weakly interconnected._
- **Should `HTTPException` be split into smaller, more focused modules?**
  _Cohesion score 0.08864767073722297 - nodes in this community are weakly interconnected._
- **Should `test institutional voice.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06861239119303636 - nodes in this community are weakly interconnected._