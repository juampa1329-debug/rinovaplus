> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-02)

## Corpus Check
- 15 files · ~2,305 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 256 nodes · 597 edges · 17 communities (16 shown, 1 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 13 edges (avg confidence: 0.71)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- siie webhook.py
- siie onboarding.py
- siie preicfes.py
- whatsapp gemini.py
- Worker
- test siie agent.py
- siie agent.py
- parametrize
- confirmation matches()
- projection()
- AgentFinance
- SiieAutomation.tsx
- test voice pdf request uses
- SiieIdentification.tsx

## God Nodes (most connected - your core abstractions)
1. `invoke()` - 22 edges
2. `Finance` - 18 edges
3. `Worker` - 16 edges
4. `enqueue()` - 13 edges
5. `flow()` - 13 edges
6. `Workers` - 13 edges
7. `chat()` - 12 edges
8. `policy_id()` - 11 edges
9. `confirmation_matches()` - 10 edges
10. `AgentFinance` - 10 edges

## Surprising Connections (you probably didn't know these)
- `chat()` --calls--> `blocked()`  [INFERRED]
  backend/app/institutional/siie_onboarding.py → backend/app/institutional/siie_classification.py
- `source()` --calls--> `blocked()`  [INFERRED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/siie_classification.py
- `model_config()` --calls--> `policy()`  [INFERRED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/siie_onboarding.py
- `Workers` --uses--> `Worker`  [INFERRED]
  backend/app/institutional/channel_workers.py → backend/app/institutional/siie_onboarding.py
- `test_real_reply_worker_uses_tool_result_and_queues_pdf_as_bot_then_human_fences_dispatch()` --indirect_call--> `invoke()`  [INFERRED]
  backend/tests/test_siie_agent.py → backend/app/institutional/siie_agent.py

## Import Cycles
- None detected.

## Communities (17 total, 1 thin omitted)

### Community 0 - "siie webhook.py"
Cohesion: 0.08
Nodes (33): blocked(), mark(), phone_hash(), promotion_exclusions(), Source-backed SIIE classification, distinct from marketing consent and tags., registered_contacts(), Adopt, Configuration (+25 more)

### Community 1 - "siie onboarding.py"
Cohesion: 0.10
Nodes (37): authorize_dispatch(), capture(), document_input(), enqueue(), identity_input(), normalized(), policy(), policy_id() (+29 more)

### Community 2 - "siie preicfes.py"
Cohesion: 0.20
Nodes (14): install(), Finance, flow(), install(), live(), order_amount_matches(), payload(), Operator-reviewed Pre-ICFES journey with encrypted environment-bound intents. (+6 more)

### Community 3 - "whatsapp gemini.py"
Cohesion: 0.11
Nodes (16): Only the P4 C10 event/outbound consumers run in this application., Workers, enrich(), hint(), available(), configured_account(), dispatch_authorized(), finish() (+8 more)

### Community 4 - "Worker"
Cohesion: 0.23
Nodes (8): chat(), PreparationFinance, Rechecked before remote requests and immediately before every send., Persist one outbox intent atomically with its workflow checkpoint., receiver(), stable(), Worker, sender()

### Community 5 - "test siie agent.py"
Cohesion: 0.15
Nodes (18): deliver_voucher(), invoke(), State-based tools: never reassign an existing plan or re-POST an uncertain…, require_confirmed(), Command, fixture, Agent tools on the real finance journal/HTTP adapter; synthetic data only., test_agent_chooses_assigns_emits_and_downloads_without_registration_or_payment() (+10 more)

### Community 6 - "siie agent.py"
Cohesion: 0.23
Nodes (10): authorize_dispatch(), check_grant(), granted_flows(), Bounded PRE-ICFES tools used by the real reply worker, never by the model…, snapshot(), store_pdf(), check_grant(), test_grant_lookup_is_bounded_and_portable() (+2 more)

### Community 7 - "parametrize"
Cohesion: 0.19
Nodes (13): explicit_mode(), forced_action(), pdf_request(), A model label alone cannot authorize a financial choice or quoted input., requested(), parametrize, test_clear_pdf_request_overrides_a_model_omission_only_with_verified_work(), test_explicit_financing_vocabulary() (+5 more)

### Community 8 - "confirmation matches()"
Cohesion: 0.29
Nodes (11): assignment_question(), confirmation_matches(), Only our accepted tool question in the unchanged workflow can authorize a yes., confirmation_fixture(), test_accepted_clarification_can_be_confirmed_without_repeating_pdf_word(), test_ambiguous_or_quoted_yes_does_not_authorize_pdf(), test_assignment_confirmation_names_the_selected_payment(), test_confirmation_query_checks_last_message_in_same_identity_account_and_is_portable() (+3 more)

### Community 9 - "projection()"
Cohesion: 0.25
Nodes (7): projection(), Read-only operational timeline. No prompt, credentials, payload or customer…, Only explicitly selected telemetry crosses the administrative boundary., read(), Retain only a fixed code; never blame the source for a local preflight., tool_failure(), test_local_preflight_error_is_retained_without_claiming_siie_rejected()

### Community 10 - "AgentFinance"
Cohesion: 0.31
Nodes (4): affirmative(), AgentFinance, test_lease_loss_stops_tools_before_source_io(), test_worker_tool_uses_same_human_optout_account_fences_before_source_io()

### Community 11 - "SiieAutomation.tsx"
Cohesion: 0.40
Nodes (3): Job, labels, Policy

### Community 12 - "test voice pdf request uses"
Cohesion: 0.67
Nodes (3): Only a verified-media transcript may supply a voice request for a PDF.…, tool_input(), test_voice_pdf_request_uses_only_attributable_transcript_and_cannot_choose_a_plan()

## Knowledge Gaps
- **4 isolated node(s):** `Policy`, `Job`, `labels`, `Identification`
  These have ≤1 connection - possible missing edges or undocumented components.
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `invoke()` connect `test siie agent.py` to `confirmation matches()`, `AgentFinance`, `parametrize`?**
  _High betweenness centrality (0.005) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `invoke()` (e.g. with `.automatic_voucher_choice()` and `.pdf_confirmation()`) actually correct?**
  _`invoke()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Policy`, `Job`, `labels` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `siie webhook.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07682926829268293 - nodes in this community are weakly interconnected._
- **Should `siie onboarding.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1 - nodes in this community are weakly interconnected._
- **Should `whatsapp gemini.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10967741935483871 - nodes in this community are weakly interconnected._