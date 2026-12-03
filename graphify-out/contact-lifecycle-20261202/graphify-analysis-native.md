> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-03)

## Corpus Check
- 42 files · ~6,140 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 414 nodes · 949 edges · 24 communities (22 shown, 2 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 44 edges (avg confidence: 0.77)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- workspace.py
- primary()
- test current interest prices.py
- test contact lifecycle.py
- whatsapp gemini.py
- Eventos y recibos entrantes
- test transport service continuity.py
- phone handoff.py
- Agents
- test ad program continuity.py
- channel workspace.py
- ContactDeletion.test.tsx
- Preferencias y exclusiones
- ChatAdReferral.tsx
- ContactPreference.test.tsx
- MissingReplies.tsx

## God Nodes (most connected - your core abstractions)
1. `Workspace` - 26 edges
2. `rows()` - 23 edges
3. `primary()` - 20 edges
4. `Agents` - 19 edges
5. `remove()` - 19 edges
6. `incoming()` - 19 edges
7. `Catalog` - 17 edges
8. `receive()` - 15 edges
9. `resume()` - 13 edges
10. `selection()` - 13 edges

## Surprising Connections (you probably didn't know these)
- `history()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/sales_context.py → backend/app/institutional/workspace.py
- `recent()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/siie_records.py → backend/app/institutional/workspace.py
- `ContextCommand` --uses--> `Catalog`  [INFERRED]
  backend/app/institutional/agents.py → backend/app/institutional/agent_catalog.py
- `Agents` --uses--> `Catalog`  [INFERRED]
  backend/app/institutional/agents.py → backend/app/institutional/agent_catalog.py
- `Workspace` --uses--> `Workspace`  [INFERRED]
  backend/app/institutional/channel_workspace.py → backend/app/institutional/workspace.py

## Import Cycles
- None detected.

## Communities (24 total, 2 thin omitted)

### Community 0 - "workspace.py"
Cohesion: 0.08
Nodes (27): active_user(), Command, ContactWrite, ControlWrite, ConversationRead, ConversationWrite, install(), ManualWrite (+19 more)

### Community 1 - "primary()"
Cohesion: 0.08
Nodes (48): Immediate canonical suppression from attributable customer input, without LLM…, Drain old authenticated opt-outs one at a time; one idle scan per minute., receive(), Reconciler, supported(), bounded_provider(), event(), Schedule inspected audio as well as text; the worker waits for download. This… (+40 more)

### Community 2 - "test current interest prices.py"
Cohesion: 0.07
Nodes (38): admission_question(), bounded_commercial_context(), Catalog, compact_commercial_facts(), normalized(), preparatory_program(), Declared CRM program catalog; never impersonates an official SIIE record., A Saber score/document question is not a request to buy PRE-ICFES. (+30 more)

### Community 3 - "test contact lifecycle.py"
Cohesion: 0.09
Nodes (42): administrator(), DeleteContact, fingerprint(), install(), now(), preview(), field_validator, Strict (+34 more)

### Community 4 - "whatsapp gemini.py"
Cohesion: 0.10
Nodes (23): candidates(), eligible(), install(), Reviewed recovery of a campaign button incorrectly handed off, never an IO…, actor_allowed(), Dispatcher, increment_reservation(), mark_sending() (+15 more)

### Community 5 - "Eventos y recibos entrantes"
Cohesion: 0.12
Nodes (25): create_contact(), delivery(), EventWorker, incoming(), message_time(), normalize(), project(), Pure provider normalization and transactional C10-to-CRM projections. (+17 more)

### Community 6 - "test transport service continuity.py"
Cohesion: 0.13
Nodes (22): card(), links(), origin(), Signed inbound Click-to-WhatsApp attribution; local ad-to-program bindings., Display only authenticated referral fields; never infer an absent ad., sanitize(), diagnostic_code(), diagnostics() (+14 more)

### Community 7 - "phone handoff.py"
Cohesion: 0.19
Nodes (17): human_requested(), now(), observe(), pause_state(), Expiring native-advisor pauses. Manual control and financial grants are…, Called only after a fresh native app echo was projected, never our own send., resume(), Worker (+9 more)

### Community 8 - "Agents"
Cohesion: 0.20
Nodes (7): AgentsService, Agents, ContextCommand, expire_requests(), invalidate(), Institutional authority and durable human-requested agent inference., ContextWrite

### Community 9 - "test ad program continuity.py"
Cohesion: 0.18
Nodes (18): Record what the fresh catalogue read actually checked, before the LLM., verify_price_context(), parametrize, A signed ad identifies catalogue facts; its copy never supplies prices., selection(), test_admin_ad_mapping_keeps_precedence_over_ad_copy(), test_body_is_checked_when_ad_headline_is_generic(), test_customer_change_or_clarification_wins_over_old_ad() (+10 more)

### Community 10 - "channel workspace.py"
Cohesion: 0.17
Nodes (10): enqueue(), followup_evidence(), followup_risk(), generic_social_name(), P4 transport extension of the accepted P3 human workspace., Read-only fallback for a routed chat without a current assessment., social_avatar_url(), Workspace (+2 more)

### Community 11 - "ContactDeletion.test.tsx"
Cohesion: 0.32
Nodes (5): ContactDeletion(), DeletedContacts(), Review, mock, review

### Community 12 - "Preferencias y exclusiones"
Cohesion: 0.50
Nodes (3): NoContactWrite, field_validator, Strict

### Community 13 - "ChatAdReferral.tsx"
Cohesion: 0.60
Nodes (3): AdReferral, allowed(), ChatAdReferral()

## Knowledge Gaps
- **6 isolated node(s):** `AdReferral`, `Candidate`, `mock`, `Review`, `mock` (+1 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **2 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `configure()` connect `whatsapp gemini.py` to `workspace.py`, `test current interest prices.py`, `test transport service continuity.py`?**
  _High betweenness centrality (0.004) - this node is a cross-community bridge._
- **Why does `Agents` connect `Agents` to `test current interest prices.py`, `whatsapp gemini.py`?**
  _High betweenness centrality (0.002) - this node is a cross-community bridge._
- **What connects `AdReferral`, `Candidate`, `mock` to the rest of the system?**
  _6 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `workspace.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08181818181818182 - nodes in this community are weakly interconnected._
- **Should `primary()` be split into smaller, more focused modules?**
  _Cohesion score 0.08417508417508418 - nodes in this community are weakly interconnected._
- **Should `test current interest prices.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06862745098039216 - nodes in this community are weakly interconnected._
- **Should `test contact lifecycle.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09468599033816426 - nodes in this community are weakly interconnected._