> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-02)

## Corpus Check
- 29 files · ~6,216 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 414 nodes · 924 edges · 19 communities (18 shown, 1 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 15 edges (avg confidence: 0.72)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- test siie agent.py
- test institutional voice.py
- test siie onboarding.py
- whatsapp gemini.py
- reply delivery.py
- siie preicfes.py
- test whatsapp coexistence.py
- Worker
- siie webhook.py
- SiieAutomation.tsx
- SiieIdentification.tsx

## God Nodes (most connected - your core abstractions)
1. `invoke()` - 22 edges
2. `Finance` - 18 edges
3. `Worker` - 17 edges
4. `generate()` - 17 edges
5. `enqueue()` - 15 edges
6. `item()` - 15 edges
7. `flow()` - 13 edges
8. `source()` - 13 edges
9. `Workers` - 13 edges
10. `chat()` - 12 edges

## Surprising Connections (you probably didn't know these)
- `source()` --calls--> `blocked()`  [INFERRED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/siie_classification.py
- `Workers` --uses--> `Worker`  [INFERRED]
  backend/app/institutional/channel_workers.py → backend/app/institutional/siie_onboarding.py
- `test_new_academic_classification_preserves_verified_identification()` --calls--> `mark()`  [EXTRACTED]
  backend/tests/test_siie_onboarding.py → backend/app/institutional/siie_classification.py
- `test_no_assignment_before_the_payment_options_are_accepted_by_the_channel()` --calls--> `invoke()`  [EXTRACTED]
  backend/tests/test_siie_onboarding.py → backend/app/institutional/siie_agent.py
- `test_grant_lookup_is_bounded_and_portable()` --calls--> `granted_flows()`  [EXTRACTED]
  backend/tests/test_siie_agent.py → backend/app/institutional/siie_agent.py

## Import Cycles
- None detected.

## Communities (19 total, 1 thin omitted)

### Community 0 - "test siie agent.py"
Cohesion: 0.06
Nodes (58): affirmative(), AgentFinance, assignment_question(), authorize_dispatch(), check_grant(), confirmation_matches(), deliver_voucher(), explicit_mode() (+50 more)

### Community 1 - "test institutional voice.py"
Cohesion: 0.07
Nodes (52): assignment_options(), attach(), authorize_dispatch(), catalog_for(), check_decision(), complete(), generate(), history_audio_url() (+44 more)

### Community 2 - "test siie onboarding.py"
Cohesion: 0.07
Nodes (51): Adopt, authorize_dispatch(), check_grant(), Configuration, document_input(), enqueue(), hint(), identity_input() (+43 more)

### Community 3 - "whatsapp gemini.py"
Cohesion: 0.06
Nodes (32): Only the P4 C10 event/outbound consumers run in this application., Workers, require_previous(), enrich(), capture(), Consume only a document replying to this job's accepted challenge., audio_fingerprint(), input_audio() (+24 more)

### Community 4 - "reply delivery.py"
Cohesion: 0.08
Nodes (35): projection(), Read-only operational timeline. No prompt, credentials, payload or customer…, Only explicitly selected telemetry crosses the administrative boundary., read(), chunks(), confirmed_meta_echo(), diagnose_meta_echoes(), next_typing() (+27 more)

### Community 5 - "siie preicfes.py"
Cohesion: 0.19
Nodes (16): granted_flows(), install(), Finance, flow(), install(), live(), order_amount_matches(), payload() (+8 more)

### Community 6 - "test whatsapp coexistence.py"
Cohesion: 0.14
Nodes (28): attach_media(), history_status(), normalize(), peer(), project(), WhatsApp Business app onboarding and passive, account-scoped synchronization., Never interpret app echoes or historical messages as live inbound turns., recent_onboarding() (+20 more)

### Community 7 - "Worker"
Cohesion: 0.14
Nodes (17): blocked(), mark(), phone_hash(), promotion_exclusions(), Source-backed SIIE classification, distinct from marketing consent and tags., registered_contacts(), chat(), PreparationFinance (+9 more)

### Community 8 - "siie webhook.py"
Cohesion: 0.15
Nodes (15): auth_mode(), credentials_configured(), Event, Ingress, install(), invalid_fields(), Person, SIIE -> CRM ingress: signed minimal snapshots, no messages or enrollment claims. (+7 more)

### Community 9 - "SiieAutomation.tsx"
Cohesion: 0.40
Nodes (3): Job, labels, Policy

## Knowledge Gaps
- **4 isolated node(s):** `Policy`, `Job`, `labels`, `Identification`
  These have ≤1 connection - possible missing edges or undocumented components.
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `source()` connect `reply delivery.py` to `whatsapp gemini.py`, `Worker`?**
  _High betweenness centrality (0.002) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `invoke()` (e.g. with `.automatic_voucher_choice()` and `.pdf_confirmation()`) actually correct?**
  _`invoke()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Policy`, `Job`, `labels` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test siie agent.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06277436347673397 - nodes in this community are weakly interconnected._
- **Should `test institutional voice.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07231638418079096 - nodes in this community are weakly interconnected._
- **Should `test siie onboarding.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06936026936026936 - nodes in this community are weakly interconnected._
- **Should `whatsapp gemini.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0593990216631726 - nodes in this community are weakly interconnected._