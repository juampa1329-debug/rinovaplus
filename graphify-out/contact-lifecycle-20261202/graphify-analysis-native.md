> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-02)

## Corpus Check
- 29 files · ~3,956 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 304 nodes · 699 edges · 18 communities (17 shown, 1 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 37 edges (avg confidence: 0.79)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- primary()
- test contact lifecycle.py
- Eventos y recibos entrantes
- Workspace
- whatsapp gemini.py
- test current interest prices.py
- sales context.py
- workspace.py
- test ad program continuity.py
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
8. `resume_pending()` - 11 edges
9. `valid_external()` - 11 edges
10. `selection()` - 10 edges

## Surprising Connections (you probably didn't know these)
- `history()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/sales_context.py → backend/app/institutional/workspace.py
- `receive()` --calls--> `event()`  [INFERRED]
  backend/app/institutional/service_resumption.py → backend/app/institutional/channel_events.py
- `catalog_data()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/sales_context.py → backend/app/institutional/workspace.py
- `context()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/grounded_replies.py → backend/app/institutional/workspace.py
- `receive()` --calls--> `event()`  [INFERRED]
  backend/app/institutional/automatic_optout.py → backend/app/institutional/channel_events.py

## Import Cycles
- None detected.

## Communities (18 total, 1 thin omitted)

### Community 0 - "primary()"
Cohesion: 0.09
Nodes (43): Immediate canonical suppression from attributable customer input, without LLM…, Drain old authenticated opt-outs one at a time; one idle scan per minute., receive(), Reconciler, supported(), apply_no_contact(), blocked(), blocked_contacts() (+35 more)

### Community 1 - "test contact lifecycle.py"
Cohesion: 0.10
Nodes (39): administrator(), DeleteContact, fingerprint(), install(), now(), preview(), field_validator, Strict (+31 more)

### Community 2 - "Eventos y recibos entrantes"
Cohesion: 0.12
Nodes (30): bounded_provider(), create_contact(), delivery(), event(), EventWorker, incoming(), message_time(), normalize() (+22 more)

### Community 3 - "Workspace"
Cohesion: 0.15
Nodes (11): recent(), active_user(), install(), members(), page_changed(), read_contact(), revision(), risk() (+3 more)

### Community 4 - "whatsapp gemini.py"
Cohesion: 0.13
Nodes (19): actor_allowed(), Dispatcher, enqueue(), increment_reservation(), mark_sending(), Single operational outbox, exact account ownership and uncertain-effect fencing., ready(), reserve() (+11 more)

### Community 5 - "test current interest prices.py"
Cohesion: 0.12
Nodes (17): facts_for(), Small editorial review of public institutional sources; never a financial…, Same approved facts in context, returned metadata and citation validation., reviewed_sources(), context(), Bounded, versioned context shared by automatic and suggested social replies., redact(), test_catalogue_price_check_reaches_generation_before_model() (+9 more)

### Community 6 - "sales context.py"
Cohesion: 0.15
Nodes (20): admission_question(), bounded_commercial_context(), Catalog, compact_commercial_facts(), normalized(), preparatory_program(), Declared CRM program catalog; never impersonates an official SIIE record., A Saber score/document question is not a request to buy PRE-ICFES. (+12 more)

### Community 7 - "workspace.py"
Cohesion: 0.13
Nodes (17): Command, ContactWrite, ControlWrite, ConversationRead, ConversationWrite, ManualWrite, MergeWrite, MessageWrite (+9 more)

### Community 8 - "test ad program continuity.py"
Cohesion: 0.20
Nodes (16): Record what the fresh catalogue read actually checked, before the LLM., verify_price_context(), parametrize, A signed ad identifies catalogue facts; its copy never supplies prices., selection(), test_admin_ad_mapping_keeps_precedence_over_ad_copy(), test_customer_change_or_clarification_wins_over_old_ad(), test_generic_ad_price_question_keeps_customs_catalogue() (+8 more)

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

- **Why does `configure()` connect `whatsapp gemini.py` to `Workspace`, `sales context.py`?**
  _High betweenness centrality (0.003) - this node is a cross-community bridge._
- **Why does `incoming()` connect `Eventos y recibos entrantes` to `primary()`, `test contact lifecycle.py`?**
  _High betweenness centrality (0.002) - this node is a cross-community bridge._
- **What connects `mock`, `Review`, `mock` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `primary()` be split into smaller, more focused modules?**
  _Cohesion score 0.09387755102040816 - nodes in this community are weakly interconnected._
- **Should `test contact lifecycle.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10299003322259136 - nodes in this community are weakly interconnected._
- **Should `Eventos y recibos entrantes` be split into smaller, more focused modules?**
  _Cohesion score 0.11904761904761904 - nodes in this community are weakly interconnected._
- **Should `whatsapp gemini.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13105413105413105 - nodes in this community are weakly interconnected._