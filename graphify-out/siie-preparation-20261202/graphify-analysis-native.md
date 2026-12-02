> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-02)

## Corpus Check
- 15 files · ~1,967 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 249 nodes · 581 edges · 12 communities (11 shown, 1 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 13 edges (avg confidence: 0.71)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- test siie agent.py
- siie onboarding.py
- siie preicfes.py
- Worker
- whatsapp gemini.py
- siie webhook.py
- projection()
- SiieAutomation.tsx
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
- `source()` --calls--> `blocked()`  [INFERRED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/siie_classification.py
- `model_config()` --calls--> `policy()`  [INFERRED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/siie_onboarding.py
- `reply_context()` --calls--> `enrich()`  [EXTRACTED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/siie_agent.py
- `Workers` --uses--> `Worker`  [INFERRED]
  backend/app/institutional/channel_workers.py → backend/app/institutional/siie_onboarding.py
- `test_new_academic_classification_preserves_verified_identification()` --calls--> `mark()`  [EXTRACTED]
  backend/tests/test_siie_onboarding.py → backend/app/institutional/siie_classification.py

## Import Cycles
- None detected.

## Communities (12 total, 1 thin omitted)

### Community 0 - "test siie agent.py"
Cohesion: 0.07
Nodes (50): affirmative(), AgentFinance, assignment_question(), check_grant(), confirmation_matches(), deliver_voucher(), enrich(), explicit_mode() (+42 more)

### Community 1 - "siie onboarding.py"
Cohesion: 0.09
Nodes (42): authorize_dispatch(), capture(), check_grant(), document_input(), enqueue(), hint(), identity_input(), normalized() (+34 more)

### Community 2 - "siie preicfes.py"
Cohesion: 0.19
Nodes (15): install(), Finance, flow(), install(), live(), order_amount_matches(), payload(), Operator-reviewed Pre-ICFES journey with encrypted environment-bound intents. (+7 more)

### Community 3 - "Worker"
Cohesion: 0.14
Nodes (17): blocked(), mark(), phone_hash(), promotion_exclusions(), Source-backed SIIE classification, distinct from marketing consent and tags., registered_contacts(), chat(), PreparationFinance (+9 more)

### Community 4 - "whatsapp gemini.py"
Cohesion: 0.11
Nodes (16): Only the P4 C10 event/outbound consumers run in this application., Workers, authorize_dispatch(), available(), configured_account(), dispatch_authorized(), finish(), model_config() (+8 more)

### Community 5 - "siie webhook.py"
Cohesion: 0.10
Nodes (23): Adopt, Configuration, AgentPermission, Command, Prepare, auth_mode(), credentials_configured(), Event (+15 more)

### Community 6 - "projection()"
Cohesion: 0.40
Nodes (4): projection(), Read-only operational timeline. No prompt, credentials, payload or customer…, Only explicitly selected telemetry crosses the administrative boundary., read()

### Community 7 - "SiieAutomation.tsx"
Cohesion: 0.40
Nodes (3): Job, labels, Policy

## Knowledge Gaps
- **4 isolated node(s):** `Policy`, `Job`, `labels`, `Identification`
  These have ≤1 connection - possible missing edges or undocumented components.
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `invoke()` connect `test siie agent.py` to `siie webhook.py`?**
  _High betweenness centrality (0.005) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `invoke()` (e.g. with `.automatic_voucher_choice()` and `.pdf_confirmation()`) actually correct?**
  _`invoke()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Policy`, `Job`, `labels` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test siie agent.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0711864406779661 - nodes in this community are weakly interconnected._
- **Should `siie onboarding.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08985507246376812 - nodes in this community are weakly interconnected._
- **Should `Worker` be split into smaller, more focused modules?**
  _Cohesion score 0.1431451612903226 - nodes in this community are weakly interconnected._
- **Should `whatsapp gemini.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11182795698924732 - nodes in this community are weakly interconnected._