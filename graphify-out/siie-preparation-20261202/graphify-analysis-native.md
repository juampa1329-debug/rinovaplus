> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-02)

## Corpus Check
- 40 files · ~16,387 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 534 nodes · 1272 edges · 29 communities (27 shown, 2 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 89 edges (avg confidence: 0.79)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- test siie agent.py
- test siie onboarding.py
- test institutional voice.py
- siie webhook.py
- HTTPException
- test siie environment finance.py
- test whatsapp coexistence.py
- whatsapp gemini.py
- test grounded social replies.py
- SiiePreicfes.tsx
- test voice links.py
- reply delivery.py
- Workers
- projection()
- dispatch authorized()
- SiieIdentification.tsx

## God Nodes (most connected - your core abstractions)
1. `invoke()` - 39 edges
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
- `Workers` --uses--> `Worker`  [INFERRED]
  backend/app/institutional/channel_workers.py → backend/app/institutional/whatsapp_gemini.py
- `test_no_assignment_before_the_payment_options_are_accepted_by_the_channel()` --calls--> `invoke()`  [EXTRACTED]
  backend/tests/test_siie_onboarding.py → backend/app/institutional/siie_agent.py
- `test_real_reply_worker_uses_tool_result_and_queues_pdf_as_bot_then_human_fences_dispatch()` --indirect_call--> `finish()`  [INFERRED]
  backend/tests/test_siie_agent.py → backend/app/institutional/whatsapp_gemini.py

## Import Cycles
- None detected.

## Communities (29 total, 2 thin omitted)

### Community 0 - "test siie agent.py"
Cohesion: 0.05
Nodes (76): affirmative(), AgentFinance, assignment_question(), attach(), confirmation_matches(), deliver_voucher(), explicit_mode(), forced_action() (+68 more)

### Community 1 - "test siie onboarding.py"
Cohesion: 0.06
Nodes (63): blocked(), mark(), phone_hash(), promotion_exclusions(), Source-backed SIIE classification, distinct from marketing consent and tags., registered_contacts(), authorize_dispatch(), capture() (+55 more)

### Community 2 - "test institutional voice.py"
Cohesion: 0.07
Nodes (57): enrich(), assignment_options(), attach(), audio_fingerprint(), authorize_dispatch(), catalog_for(), check_decision(), complete() (+49 more)

### Community 3 - "siie webhook.py"
Cohesion: 0.06
Nodes (51): Adopt, Configuration, AgentPermission, descriptor(), existing_order_contract(), FinanceContractError, future(), installments() (+43 more)

### Community 4 - "HTTPException"
Cohesion: 0.15
Nodes (27): authorize_dispatch(), check_grant(), granted_flows(), snapshot(), accept_order(), Finance, flow(), live() (+19 more)

### Community 5 - "test siie environment finance.py"
Cohesion: 0.10
Nodes (32): assigned(), parametrize, Synthetic HTTP and durable-intent tests; no real people, keys or SIIE writes., test_assignment_rejects_invalid_or_missing_payment_confirmation(), test_bad_pdf_never_downloads_and_does_not_confirm_payment(), test_direct_order_and_recovery_validator_reject_invalid_scope_or_voucher_id(), test_existing_assignment_reports_payment_not_evaluated(), test_existing_order_amount_accepts_exact_whole_json_numbers_without_rounding() (+24 more)

### Community 6 - "test whatsapp coexistence.py"
Cohesion: 0.14
Nodes (28): attach_media(), history_status(), normalize(), peer(), project(), WhatsApp Business app onboarding and passive, account-scoped synchronization., Never interpret app echoes or historical messages as live inbound turns., recent_onboarding() (+20 more)

### Community 7 - "whatsapp gemini.py"
Cohesion: 0.18
Nodes (12): Only the P4 C10 event/outbound consumers run in this application., available(), configured_account(), finish(), model_config(), projection_model_binding(), Messaging replies using the selected engines and institutional send queues.…, Refresh only our CRM routing evidence under the same write transaction. Saving… (+4 more)

### Community 8 - "test grounded social replies.py"
Cohesion: 0.19
Nodes (10): parametrize, result(), test_generated_array_is_a_contract_failure_not_an_unknown_result(), test_generated_replies_are_not_limited_to_greetings(), test_message_worker_sends_generated_text_or_hands_off(), test_provider_enum_capitalization_preserves_the_closed_reply_decision(), test_publication_topic_precedes_generic_welcome_even_outside_catalog(), test_unknown_decisions_are_still_rejected() (+2 more)

### Community 9 - "SiiePreicfes.tsx"
Cohesion: 0.14
Nodes (14): Job, labels, Policy, SiieAutomation(), ChoiceMessage, ExistingOrder, Flow, Installment (+6 more)

### Community 10 - "test voice links.py"
Cohesion: 0.20
Nodes (14): plan_voice(), One note followed by clickable text, sharing the existing ordered outbox., Separate actionable links from speech without another model or network call., Return spoken information and an ordered, deduplicated text companion. Keep URL…, separate(), parametrize, test_actionable_addresses_are_kept_exact_in_text_and_never_spoken(), test_all_different_links_are_preserved_in_order() (+6 more)

### Community 11 - "reply delivery.py"
Cohesion: 0.18
Nodes (14): chunks(), confirmed_meta_echo(), diagnose_meta_echoes(), next_typing(), part_for(), pending_bot_history(), plan(), Complete, ordered reply groups over the existing outbox, with no startup DDL. (+6 more)

### Community 13 - "projection()"
Cohesion: 0.40
Nodes (4): projection(), Read-only operational timeline. No prompt, credentials, payload or customer…, Only explicitly selected telemetry crosses the administrative boundary., read()

### Community 14 - "dispatch authorized()"
Cohesion: 0.40
Nodes (5): quote_reference(), Quote the oldest pending input once; the newest input still fences dispatch., require_previous(), dispatch_authorized(), test_generated_dm_cannot_dispatch_with_changed_text_or_changed_context()

## Knowledge Gaps
- **12 isolated node(s):** `Policy`, `Job`, `labels`, `Identification`, `Installment` (+7 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **2 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `invoke()` connect `test siie agent.py` to `siie webhook.py`, `HTTPException`?**
  _High betweenness centrality (0.003) - this node is a cross-community bridge._
- **Why does `source()` connect `whatsapp gemini.py` to `test siie onboarding.py`, `reply delivery.py`, `HTTPException`?**
  _High betweenness centrality (0.001) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `invoke()` (e.g. with `.automatic_voucher_choice()` and `.pdf_confirmation()`) actually correct?**
  _`invoke()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Policy`, `Job`, `labels` to the rest of the system?**
  _12 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test siie agent.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05006839945280438 - nodes in this community are weakly interconnected._
- **Should `test siie onboarding.py` be split into smaller, more focused modules?**
  _Cohesion score 0.058416139716952725 - nodes in this community are weakly interconnected._
- **Should `test institutional voice.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06538461538461539 - nodes in this community are weakly interconnected._