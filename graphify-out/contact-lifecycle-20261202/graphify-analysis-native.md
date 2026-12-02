> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-02)

## Corpus Check
- 24 files · ~2,970 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 258 nodes · 597 edges · 15 communities (14 shown, 1 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 34 edges (avg confidence: 0.8)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- test contact lifecycle.py
- whatsapp gemini.py
- primary()
- Eventos y recibos entrantes
- Workspace
- workspace.py
- test service resumption.py
- channel outbox.py
- ContactDeletion.test.tsx
- Preferencias y exclusiones
- ContactPreference.test.tsx

## God Nodes (most connected - your core abstractions)
1. `Workspace` - 24 edges
2. `remove()` - 19 edges
3. `rows()` - 19 edges
4. `primary()` - 18 edges
5. `receive()` - 15 edges
6. `incoming()` - 15 edges
7. `resume_pending()` - 11 edges
8. `valid_external()` - 11 edges
9. `canonical()` - 10 edges
10. `blocked()` - 10 edges

## Surprising Connections (you probably didn't know these)
- `history()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/sales_context.py → backend/app/institutional/workspace.py
- `catalog_data()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/sales_context.py → backend/app/institutional/workspace.py
- `recent()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/siie_records.py → backend/app/institutional/workspace.py
- `receive()` --calls--> `event()`  [INFERRED]
  backend/app/institutional/service_resumption.py → backend/app/institutional/channel_events.py
- `context()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/grounded_replies.py → backend/app/institutional/workspace.py

## Import Cycles
- None detected.

## Communities (15 total, 1 thin omitted)

### Community 0 - "test contact lifecycle.py"
Cohesion: 0.10
Nodes (41): administrator(), DeleteContact, fingerprint(), install(), now(), preview(), field_validator, Strict (+33 more)

### Community 1 - "whatsapp gemini.py"
Cohesion: 0.08
Nodes (27): stage(), enqueue(), context(), Bounded, versioned context shared by automatic and suggested social replies., redact(), catalog_data(), configure(), history() (+19 more)

### Community 2 - "primary()"
Cohesion: 0.12
Nodes (32): Immediate canonical suppression from attributable customer input, without LLM…, Drain old authenticated opt-outs one at a time; one idle scan per minute., receive(), Reconciler, supported(), apply_no_contact(), blocked(), blocked_contacts() (+24 more)

### Community 3 - "Eventos y recibos entrantes"
Cohesion: 0.12
Nodes (29): bounded_provider(), create_contact(), delivery(), event(), EventWorker, incoming(), message_time(), normalize() (+21 more)

### Community 4 - "Workspace"
Cohesion: 0.17
Nodes (8): members(), page_changed(), read_contact(), revision(), risk(), rows(), sla_join(), Workspace

### Community 5 - "workspace.py"
Cohesion: 0.12
Nodes (19): active_user(), Command, ContactWrite, ControlWrite, ConversationRead, ConversationWrite, install(), ManualWrite (+11 more)

### Community 6 - "test service resumption.py"
Cohesion: 0.29
Nodes (11): store(), fixture(), parametrize, test_historical_closure_preserves_resumed_sibling_and_uncertain_jobs(), test_ingress_reopens_before_schedule_only_for_new_request(), test_new_customer_message_reopens_once_preserving_consent_and_control(), test_operator_opening_does_not_restore_marketing_and_can_bind_new_customer_request(), test_pending_recovery_uses_only_fresh_unworked_native_request() (+3 more)

### Community 7 - "channel outbox.py"
Cohesion: 0.29
Nodes (8): actor_allowed(), Dispatcher, increment_reservation(), mark_sending(), Single operational outbox, exact account ownership and uncertain-effect fencing., ready(), reserve(), dispatch_authorized()

### Community 8 - "ContactDeletion.test.tsx"
Cohesion: 0.32
Nodes (5): ContactDeletion(), DeletedContacts(), Review, mock, review

### Community 9 - "Preferencias y exclusiones"
Cohesion: 0.50
Nodes (3): NoContactWrite, field_validator, Strict

## Knowledge Gaps
- **4 isolated node(s):** `mock`, `Review`, `mock`, `review`
  These have ≤1 connection - possible missing edges or undocumented components.
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `incoming()` connect `Eventos y recibos entrantes` to `test contact lifecycle.py`, `primary()`?**
  _High betweenness centrality (0.003) - this node is a cross-community bridge._
- **Why does `receive()` connect `primary()` to `Eventos y recibos entrantes`?**
  _High betweenness centrality (0.002) - this node is a cross-community bridge._
- **What connects `mock`, `Review`, `mock` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test contact lifecycle.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09696969696969697 - nodes in this community are weakly interconnected._
- **Should `whatsapp gemini.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08097165991902834 - nodes in this community are weakly interconnected._
- **Should `primary()` be split into smaller, more focused modules?**
  _Cohesion score 0.12312312312312312 - nodes in this community are weakly interconnected._
- **Should `Eventos y recibos entrantes` be split into smaller, more focused modules?**
  _Cohesion score 0.11764705882352941 - nodes in this community are weakly interconnected._