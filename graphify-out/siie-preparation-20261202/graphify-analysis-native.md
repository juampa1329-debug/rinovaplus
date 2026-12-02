> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-02)

## Corpus Check
- 20 files · ~5,538 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 295 nodes · 679 edges · 17 communities (16 shown, 1 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 13 edges (avg confidence: 0.71)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- test siie agent.py
- test siie onboarding.py
- siie preicfes.py
- test whatsapp coexistence.py
- whatsapp gemini.py
- siie webhook.py
- Worker
- Strict
- projection()
- SiieAutomation.tsx
- SiieIdentification.tsx

## God Nodes (most connected - your core abstractions)
1. `invoke()` - 22 edges
2. `Finance` - 18 edges
3. `Worker` - 17 edges
4. `enqueue()` - 15 edges
5. `item()` - 15 edges
6. `flow()` - 13 edges
7. `Workers` - 13 edges
8. `chat()` - 12 edges
9. `policy_id()` - 11 edges
10. `confirmation_matches()` - 10 edges

## Surprising Connections (you probably didn't know these)
- `chat()` --calls--> `blocked()`  [INFERRED]
  backend/app/institutional/siie_onboarding.py → backend/app/institutional/siie_classification.py
- `source()` --calls--> `blocked()`  [INFERRED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/siie_classification.py
- `model_config()` --calls--> `policy()`  [INFERRED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/siie_onboarding.py
- `reply_context()` --calls--> `enrich()`  [EXTRACTED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/siie_agent.py
- `Workers` --uses--> `Worker`  [INFERRED]
  backend/app/institutional/channel_workers.py → backend/app/institutional/siie_onboarding.py

## Import Cycles
- None detected.

## Communities (17 total, 1 thin omitted)

### Community 0 - "test siie agent.py"
Cohesion: 0.06
Nodes (58): affirmative(), AgentFinance, assignment_question(), check_grant(), confirmation_matches(), deliver_voucher(), enrich(), explicit_mode() (+50 more)

### Community 1 - "test siie onboarding.py"
Cohesion: 0.09
Nodes (44): authorize_dispatch(), capture(), chat(), check_grant(), document_input(), enqueue(), hint(), identity_input() (+36 more)

### Community 2 - "siie preicfes.py"
Cohesion: 0.19
Nodes (15): install(), Finance, flow(), install(), live(), order_amount_matches(), payload(), Operator-reviewed Pre-ICFES journey with encrypted environment-bound intents. (+7 more)

### Community 3 - "test whatsapp coexistence.py"
Cohesion: 0.14
Nodes (28): attach_media(), history_status(), normalize(), peer(), project(), WhatsApp Business app onboarding and passive, account-scoped synchronization., Never interpret app echoes or historical messages as live inbound turns., recent_onboarding() (+20 more)

### Community 4 - "whatsapp gemini.py"
Cohesion: 0.11
Nodes (16): Only the P4 C10 event/outbound consumers run in this application., Workers, authorize_dispatch(), available(), configured_account(), dispatch_authorized(), finish(), model_config() (+8 more)

### Community 5 - "siie webhook.py"
Cohesion: 0.12
Nodes (23): blocked(), mark(), phone_hash(), promotion_exclusions(), Source-backed SIIE classification, distinct from marketing consent and tags., registered_contacts(), receiver(), auth_mode() (+15 more)

### Community 6 - "Worker"
Cohesion: 0.24
Nodes (6): PreparationFinance, Persist one outbox intent atomically with its workflow checkpoint., save_identification(), stable(), Worker, test_identification_is_saved_encrypted_and_conflicts_require_review()

### Community 7 - "Strict"
Cohesion: 0.16
Nodes (11): Adopt, Configuration, AgentPermission, Prepare, Event, Person, Strict, test_grant_requires_recent_operator_and_is_bound_to_one_existing_workflow() (+3 more)

### Community 8 - "projection()"
Cohesion: 0.40
Nodes (4): projection(), Read-only operational timeline. No prompt, credentials, payload or customer…, Only explicitly selected telemetry crosses the administrative boundary., read()

### Community 9 - "SiieAutomation.tsx"
Cohesion: 0.40
Nodes (3): Job, labels, Policy

## Knowledge Gaps
- **4 isolated node(s):** `Policy`, `Job`, `labels`, `Identification`
  These have ≤1 connection - possible missing edges or undocumented components.
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Are the 2 inferred relationships involving `invoke()` (e.g. with `.automatic_voucher_choice()` and `.pdf_confirmation()`) actually correct?**
  _`invoke()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Policy`, `Job`, `labels` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test siie agent.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06277436347673397 - nodes in this community are weakly interconnected._
- **Should `test siie onboarding.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08865248226950355 - nodes in this community are weakly interconnected._
- **Should `test whatsapp coexistence.py` be split into smaller, more focused modules?**
  _Cohesion score 0.14015151515151514 - nodes in this community are weakly interconnected._
- **Should `whatsapp gemini.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11182795698924732 - nodes in this community are weakly interconnected._
- **Should `siie webhook.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12433862433862433 - nodes in this community are weakly interconnected._