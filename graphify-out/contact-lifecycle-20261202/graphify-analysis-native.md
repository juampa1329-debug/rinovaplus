> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-02)

## Corpus Check
- 29 files · ~4,393 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 306 nodes · 703 edges · 18 communities (17 shown, 1 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 37 edges (avg confidence: 0.79)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- test current interest prices.py
- test contact lifecycle.py
- primary()
- Workspace
- Eventos y recibos entrantes
- workspace.py
- whatsapp gemini.py
- test ad program continuity.py
- test service resumption.py
- ContactDeletion.test.tsx
- Preferencias y exclusiones
- ContactPreference.test.tsx

## God Nodes (most connected - your core abstractions)
1. `Workspace` - 24 edges
2. `rows()` - 21 edges
3. `remove()` - 19 edges
4. `primary()` - 18 edges
5. `receive()` - 15 edges
6. `incoming()` - 15 edges
7. `Catalog` - 13 edges
8. `selection()` - 12 edges
9. `resume_pending()` - 11 edges
10. `valid_external()` - 11 edges

## Surprising Connections (you probably didn't know these)
- `recent()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/siie_records.py → backend/app/institutional/workspace.py
- `receive()` --calls--> `event()`  [INFERRED]
  backend/app/institutional/service_resumption.py → backend/app/institutional/channel_events.py
- `history()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/sales_context.py → backend/app/institutional/workspace.py
- `catalog_data()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/sales_context.py → backend/app/institutional/workspace.py
- `context()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/grounded_replies.py → backend/app/institutional/workspace.py

## Import Cycles
- None detected.

## Communities (18 total, 1 thin omitted)

### Community 0 - "test current interest prices.py"
Cohesion: 0.07
Nodes (38): admission_question(), bounded_commercial_context(), Catalog, compact_commercial_facts(), normalized(), preparatory_program(), Declared CRM program catalog; never impersonates an official SIIE record., A Saber score/document question is not a request to buy PRE-ICFES. (+30 more)

### Community 1 - "test contact lifecycle.py"
Cohesion: 0.10
Nodes (40): administrator(), DeleteContact, fingerprint(), install(), now(), preview(), field_validator, Strict (+32 more)

### Community 2 - "primary()"
Cohesion: 0.12
Nodes (32): Immediate canonical suppression from attributable customer input, without LLM…, Drain old authenticated opt-outs one at a time; one idle scan per minute., receive(), Reconciler, supported(), apply_no_contact(), blocked(), blocked_contacts() (+24 more)

### Community 3 - "Workspace"
Cohesion: 0.13
Nodes (11): Dispatcher, private_accepted(), history(), active_user(), members(), read_contact(), revision(), risk() (+3 more)

### Community 4 - "Eventos y recibos entrantes"
Cohesion: 0.14
Nodes (26): bounded_provider(), create_contact(), delivery(), event(), EventWorker, incoming(), message_time(), normalize() (+18 more)

### Community 5 - "workspace.py"
Cohesion: 0.12
Nodes (19): Command, ContactWrite, ControlWrite, ConversationRead, ConversationWrite, install(), ManualWrite, MergeWrite (+11 more)

### Community 6 - "whatsapp gemini.py"
Cohesion: 0.13
Nodes (19): stage(), actor_allowed(), enqueue(), increment_reservation(), mark_sending(), Single operational outbox, exact account ownership and uncertain-effect fencing., ready(), reserve() (+11 more)

### Community 7 - "test ad program continuity.py"
Cohesion: 0.18
Nodes (18): Record what the fresh catalogue read actually checked, before the LLM., verify_price_context(), parametrize, A signed ad identifies catalogue facts; its copy never supplies prices., selection(), test_admin_ad_mapping_keeps_precedence_over_ad_copy(), test_body_is_checked_when_ad_headline_is_generic(), test_customer_change_or_clarification_wins_over_old_ad() (+10 more)

### Community 8 - "test service resumption.py"
Cohesion: 0.29
Nodes (11): store(), fixture(), parametrize, test_historical_closure_preserves_resumed_sibling_and_uncertain_jobs(), test_ingress_reopens_before_schedule_only_for_new_request(), test_new_customer_message_reopens_once_preserving_consent_and_control(), test_operator_opening_does_not_restore_marketing_and_can_bind_new_customer_request(), test_pending_recovery_uses_only_fresh_unworked_native_request() (+3 more)

### Community 9 - "ContactDeletion.test.tsx"
Cohesion: 0.32
Nodes (5): ContactDeletion(), DeletedContacts(), Review, mock, review

### Community 10 - "Preferencias y exclusiones"
Cohesion: 0.50
Nodes (3): NoContactWrite, field_validator, Strict

## Knowledge Gaps
- **4 isolated node(s):** `mock`, `Review`, `mock`, `review`
  These have ≤1 connection - possible missing edges or undocumented components.
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Catalog` connect `test current interest prices.py` to `Workspace`?**
  _High betweenness centrality (0.004) - this node is a cross-community bridge._
- **Why does `configure()` connect `whatsapp gemini.py` to `test current interest prices.py`?**
  _High betweenness centrality (0.003) - this node is a cross-community bridge._
- **Why does `incoming()` connect `Eventos y recibos entrantes` to `test contact lifecycle.py`, `primary()`?**
  _High betweenness centrality (0.002) - this node is a cross-community bridge._
- **What connects `mock`, `Review`, `mock` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test current interest prices.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07020408163265306 - nodes in this community are weakly interconnected._
- **Should `test contact lifecycle.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09936575052854123 - nodes in this community are weakly interconnected._
- **Should `primary()` be split into smaller, more focused modules?**
  _Cohesion score 0.12312312312312312 - nodes in this community are weakly interconnected._