> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-04)

## Corpus Check
- 56 files · ~8,246 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 540 nodes · 1230 edges · 29 communities (26 shown, 3 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 50 edges (avg confidence: 0.76)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- workspace.py
- primary()
- service.py
- test transport service continuity.py
- sales context.py
- test contact lifecycle.py
- Eventos y recibos entrantes
- whatsapp gemini.py
- Agents
- InboxPresentation.tsx
- phone handoff.py
- test ad program continuity.py
- test inbox page boundary.py
- ContactDeletion.test.tsx
- ChatAdReferral.tsx
- PriceAudit.tsx
- AgentConversationPanel.tsx
- ContactPreference.test.tsx
- MissingReplies.tsx

## God Nodes (most connected - your core abstractions)
1. `rows()` - 26 edges
2. `Workspace` - 26 edges
3. `primary()` - 20 edges
4. `Agents` - 19 edges
5. `remove()` - 19 edges
6. `incoming()` - 19 edges
7. `AgentsService` - 18 edges
8. `load()` - 17 edges
9. `Catalog` - 17 edges
10. `receive()` - 15 edges

## Surprising Connections (you probably didn't know these)
- `history()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/sales_context.py → backend/app/institutional/workspace.py
- `recent()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/siie_records.py → backend/app/institutional/workspace.py
- `test_audit_is_scoped_paginated_and_uses_one_bounded_history_read()` --indirect_call--> `rows()`  [INFERRED]
  backend/tests/test_price_audit.py → backend/app/institutional/workspace.py
- `ContextCommand` --uses--> `Catalog`  [INFERRED]
  backend/app/institutional/agents.py → backend/app/institutional/agent_catalog.py
- `Agents` --uses--> `Catalog`  [INFERRED]
  backend/app/institutional/agents.py → backend/app/institutional/agent_catalog.py

## Import Cycles
- None detected.

## Communities (29 total, 3 thin omitted)

### Community 0 - "workspace.py"
Cohesion: 0.07
Nodes (36): available(), executions(), filter_membership(), populate(), Read-only agent attribution for Inbox pages; never resolve or run an agent., active_user(), Command, ContactWrite (+28 more)

### Community 1 - "primary()"
Cohesion: 0.08
Nodes (46): Immediate canonical suppression from attributable customer input, without LLM…, Drain old authenticated opt-outs one at a time; one idle scan per minute., receive(), Reconciler, supported(), event(), apply_no_contact(), blocked() (+38 more)

### Community 2 - "service.py"
Cohesion: 0.11
Nodes (35): ContextCommand, Institutional authority and durable human-requested agent inference., Same approved facts in context, returned metadata and citation validation., reviewed_sources(), AgentPolicy, AgentsService, check_available_scope(), check_program() (+27 more)

### Community 3 - "test transport service continuity.py"
Cohesion: 0.06
Nodes (41): AdmissionsPolicy, facts_for(), Small editorial review of public institutional sources; never a financial…, context(), Bounded, versioned context shared by automatic and suggested social replies., redact(), card(), links() (+33 more)

### Community 4 - "sales context.py"
Cohesion: 0.08
Nodes (32): admission_question(), bounded_commercial_context(), Catalog, compact_commercial_facts(), normalized(), preparatory_program(), Declared CRM program catalog; never impersonates an official SIIE record., A Saber score/document question is not a request to buy PRE-ICFES. (+24 more)

### Community 5 - "test contact lifecycle.py"
Cohesion: 0.11
Nodes (35): administrator(), DeleteContact, fingerprint(), install(), now(), preview(), field_validator, Strict (+27 more)

### Community 6 - "Eventos y recibos entrantes"
Cohesion: 0.12
Nodes (29): bounded_provider(), create_contact(), delivery(), EventWorker, incoming(), message_time(), normalize(), project() (+21 more)

### Community 7 - "whatsapp gemini.py"
Cohesion: 0.11
Nodes (24): candidates(), eligible(), install(), Reviewed recovery of a campaign button incorrectly handed off, never an IO…, actor_allowed(), Dispatcher, increment_reservation(), mark_sending() (+16 more)

### Community 8 - "Agents"
Cohesion: 0.11
Nodes (13): Agents, expire_requests(), invalidate(), enqueue(), followup_evidence(), followup_risk(), generic_social_name(), P4 transport extension of the accepted P3 human workspace. (+5 more)

### Community 9 - "InboxPresentation.tsx"
Cohesion: 0.10
Nodes (24): AgentAttention, AgentOption, InboxAgent(), schoolKey(), ChannelLabel(), channels, ConversationRow(), genericSocialName() (+16 more)

### Community 10 - "phone handoff.py"
Cohesion: 0.15
Nodes (23): cancel(), human_requested(), now(), observe(), pause_state(), Expiring native-advisor pauses. Manual control and financial grants are…, Called only after a fresh native app echo was projected, never our own send., resume() (+15 more)

### Community 11 - "test ad program continuity.py"
Cohesion: 0.18
Nodes (18): Record what the fresh catalogue read actually checked, before the LLM., verify_price_context(), parametrize, A signed ad identifies catalogue facts; its copy never supplies prices., selection(), test_admin_ad_mapping_keeps_precedence_over_ad_copy(), test_body_is_checked_when_ad_headline_is_generic(), test_customer_change_or_clarification_wins_over_old_ad() (+10 more)

### Community 12 - "test inbox page boundary.py"
Cohesion: 0.31
Nodes (7): capture(), PageCaptured, parametrize, Expensive Inbox projections must run after the filtered page boundary., test_other_database_and_crm_reader_keep_their_existing_pagination(), test_postgres_page_retains_all_membership_filters_before_enrichment(), Exception

### Community 13 - "ContactDeletion.test.tsx"
Cohesion: 0.32
Nodes (5): ContactDeletion(), DeletedContacts(), Review, mock, review

### Community 14 - "ChatAdReferral.tsx"
Cohesion: 0.60
Nodes (3): AdReferral, allowed(), ChatAdReferral()

### Community 15 - "PriceAudit.tsx"
Cohesion: 0.50
Nodes (3): local(), OpenPriceAudit(), Review

## Knowledge Gaps
- **16 isolated node(s):** `channels`, `temperatures`, `riskLevels`, `states`, `programJoiners` (+11 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Agents` connect `Agents` to `service.py`, `sales context.py`, `whatsapp gemini.py`?**
  _High betweenness centrality (0.003) - this node is a cross-community bridge._
- **Why does `configure()` connect `whatsapp gemini.py` to `workspace.py`, `test transport service continuity.py`, `sales context.py`?**
  _High betweenness centrality (0.002) - this node is a cross-community bridge._
- **What connects `channels`, `temperatures`, `riskLevels` to the rest of the system?**
  _16 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `workspace.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0673903211216644 - nodes in this community are weakly interconnected._
- **Should `primary()` be split into smaller, more focused modules?**
  _Cohesion score 0.08148148148148149 - nodes in this community are weakly interconnected._
- **Should `service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10957910014513789 - nodes in this community are weakly interconnected._
- **Should `test transport service continuity.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06334841628959276 - nodes in this community are weakly interconnected._