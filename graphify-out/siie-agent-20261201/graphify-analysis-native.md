> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-01)

## Corpus Check
- 16 files · ~1,242 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 242 nodes · 575 edges · 12 communities
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 56 edges (avg confidence: 0.79)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- test siie agent.py
- test siie environment finance.py
- HTTPException
- test grounded social replies.py
- siie preicfes client.py
- channel media.py
- whatsapp gemini.py
- siie preicfes.py
- SIIE AGENT AUTOMATION 20261201.md
- channel outbox.py
- siie agent graph.py

## God Nodes (most connected - your core abstractions)
1. `assigned()` - 24 edges
2. `Finance` - 19 edges
3. `invoke()` - 17 edges
4. `flow()` - 15 edges
5. `payload()` - 15 edges
6. `validate()` - 13 edges
7. `dispatch_authorized()` - 11 edges
8. `live()` - 10 edges
9. `request()` - 9 edges
10. `source()` - 9 edges

## Surprising Connections (you probably didn't know these)
- `reply_context()` --calls--> `enrich()`  [EXTRACTED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/siie_agent.py
- `test_snapshot_exposes_quote_facts_without_legal_identity_or_source_ids()` --calls--> `snapshot()`  [EXTRACTED]
  backend/tests/test_siie_agent.py → backend/app/institutional/siie_agent.py
- `test_real_reply_worker_uses_tool_result_and_queues_pdf_as_bot_then_human_fences_dispatch()` --indirect_call--> `invoke()`  [INFERRED]
  backend/tests/test_siie_agent.py → backend/app/institutional/siie_agent.py
- `pilot()` --indirect_call--> `put()`  [INFERRED]
  backend/tests/test_siie_environment_finance.py → backend/app/institutional/siie_records.py
- `test_sender_sql_is_bound_to_real_incoming_route_and_unique_identity()` --calls--> `sender()`  [EXTRACTED]
  backend/tests/test_siie_environment_finance.py → backend/app/institutional/siie_preicfes.py

## Import Cycles
- None detected.

## Communities (12 total, 0 thin omitted)

### Community 0 - "test siie agent.py"
Cohesion: 0.08
Nodes (35): AgentFinance, attach(), check_grant(), enrich(), explicit_mode(), granted_flows(), invoke(), Bounded PRE-ICFES tools used by the real reply worker, never by the model… (+27 more)

### Community 1 - "test siie environment finance.py"
Cohesion: 0.10
Nodes (32): payload(), assigned(), parametrize, Synthetic HTTP and durable-intent tests; no real people, keys or SIIE writes., test_assignment_rejects_invalid_or_missing_payment_confirmation(), test_bad_pdf_never_downloads_and_does_not_confirm_payment(), test_direct_order_and_recovery_validator_reject_invalid_scope_or_voucher_id(), test_existing_assignment_reports_payment_not_evaluated() (+24 more)

### Community 2 - "HTTPException"
Cohesion: 0.25
Nodes (12): Finance, flow(), live(), order_amount_matches(), One reviewed registration/chat grant, never a provider-wide permission., Read saved outcomes without a source request or POST replay., Query a rejected original order; never repeat its POST or change plans., Read an externally issued order with this flow's current binding. Never settle… (+4 more)

### Community 3 - "test grounded social replies.py"
Cohesion: 0.15
Nodes (17): context(), parse(), Bounded, versioned context shared by automatic and suggested social replies., redact(), request_body(), parametrize, result(), test_composed_global_prompt_is_not_duplicated_in_private_reply() (+9 more)

### Community 4 - "siie preicfes client.py"
Cohesion: 0.19
Nodes (20): descriptor(), existing_order_contract(), FinanceContractError, future(), installments(), parameters(), plan_readiness(), PlanConfigurationRequired (+12 more)

### Community 5 - "channel media.py"
Cohesion: 0.15
Nodes (14): attach(), file_for(), inspect_attachment(), inspect_sticker(), install(), mark_ready(), Media, MediaWorker (+6 more)

### Community 6 - "whatsapp gemini.py"
Cohesion: 0.21
Nodes (17): enqueue(), authorize_dispatch(), snapshot(), available(), configured_account(), dispatch_authorized(), finish(), model_config() (+9 more)

### Community 7 - "siie preicfes.py"
Cohesion: 0.16
Nodes (13): AgentPermission, Command, install(), Prepare, Strict, Operator-reviewed Pre-ICFES journey with encrypted environment-bound intents., get(), put() (+5 more)

### Community 8 - "SIIE AGENT AUTOMATION 20261201.md"
Cohesion: 0.19
Nodes (10): ChoiceMessage, ExistingOrder, Flow, Installment, money(), Option, SavedOperation, SiiePreicfes() (+2 more)

### Community 9 - "channel outbox.py"
Cohesion: 0.31
Nodes (7): actor_allowed(), Dispatcher, increment_reservation(), mark_sending(), Single operational outbox, exact account ownership and uncertain-effect fencing., ready(), reserve()

### Community 10 - "siie agent graph.py"
Cohesion: 0.60
Nodes (4): main(), query(), Scoped offline SIIE-agent graph; preserves all earlier snapshots., report()

## Knowledge Gaps
- **8 isolated node(s):** `Installment`, `Option`, `Flow`, `ChoiceMessage`, `SavedOperation` (+3 more)
  These have ≤1 connection - possible missing edges or undocumented components.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `dispatch_authorized()` connect `whatsapp gemini.py` to `HTTPException`?**
  _High betweenness centrality (0.002) - this node is a cross-community bridge._
- **Why does `flow()` connect `HTTPException` to `siie preicfes.py`?**
  _High betweenness centrality (0.002) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `invoke()` (e.g. with `HTTPException` and `ValueError`) actually correct?**
  _`invoke()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Installment`, `Option`, `Flow` to the rest of the system?**
  _8 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test siie agent.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08170731707317073 - nodes in this community are weakly interconnected._
- **Should `test siie environment finance.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10256410256410256 - nodes in this community are weakly interconnected._
- **Should `test grounded social replies.py` be split into smaller, more focused modules?**
  _Cohesion score 0.14624505928853754 - nodes in this community are weakly interconnected._