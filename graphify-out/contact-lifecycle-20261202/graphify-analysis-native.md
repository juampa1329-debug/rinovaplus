> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-04)

## Corpus Check
- 75 files · ~12,606 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 675 nodes · 1530 edges · 39 communities (36 shown, 3 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 81 edges (avg confidence: 0.77)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- P24 COUNTS LOAD 20261204.md
- Eventos y recibos entrantes
- primary()
- service.py
- sales context.py
- test contact lifecycle.py
- whatsapp gemini.py
- InstitutionApp.tsx
- rows()
- InboxPresentation.tsx
- authorize()
- phone handoff.py
- campaign inactivity.py
- test ad program continuity.py
- ValueError
- workspace.py
- P24 INBOX PERFORMANCE 20261204.md
- channel outbox.py
- inbox agents.py
- test inbox page boundary.py
- ContactDeletion.test.tsx
- ChatAdReferral.tsx
- PriceAudit.tsx
- AgentConversationPanel.tsx
- ContactPreference.test.tsx
- MissingReplies.tsx

## God Nodes (most connected - your core abstractions)
1. `rows()` - 28 edges
2. `authorize()` - 27 edges
3. `Workspace` - 27 edges
4. `primary()` - 20 edges
5. `Agents` - 19 edges
6. `remove()` - 19 edges
7. `incoming()` - 19 edges
8. `AgentsService` - 18 edges
9. `load()` - 17 edges
10. `Catalog` - 17 edges

## Surprising Connections (you probably didn't know these)
- `history()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/sales_context.py → backend/app/institutional/workspace.py
- `catalog_programs()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/campaign_inactivity.py → backend/app/institutional/workspace.py
- `project_program()` --calls--> `normalized()`  [INFERRED]
  backend/app/institutional/campaign_inactivity.py → backend/app/institutional/agent_catalog.py
- `offered_program()` --calls--> `normalized()`  [INFERRED]
  backend/app/institutional/campaign_inactivity.py → backend/app/institutional/agent_catalog.py
- `frontier()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/campaign_inactivity.py → backend/app/institutional/workspace.py

## Import Cycles
- None detected.

## Communities (39 total, 3 thin omitted)

### Community 0 - "P24 COUNTS LOAD 20261204.md"
Cohesion: 0.06
Nodes (46): consume(), Atomic PostgreSQL API counter, independent of CRM business writers., api_request_limit(), cookie_name(), factor_code(), Identity, rate(), SQL-backed human identity; every protected transaction rechecks revocation. (+38 more)

### Community 1 - "Eventos y recibos entrantes"
Cohesion: 0.06
Nodes (47): bounded_provider(), create_contact(), delivery(), EventWorker, normalize(), project(), Pure provider normalization and transactional C10-to-CRM projections., Provider button titles are customer text, never executable payloads. (+39 more)

### Community 2 - "primary()"
Cohesion: 0.07
Nodes (53): candidates(), eligible(), install(), Reviewed recovery of a campaign button incorrectly handed off, never an IO…, Immediate canonical suppression from attributable customer input, without LLM…, Drain old authenticated opt-outs one at a time; one idle scan per minute., receive(), Reconciler (+45 more)

### Community 3 - "service.py"
Cohesion: 0.12
Nodes (32): Same approved facts in context, returned metadata and citation validation., reviewed_sources(), AgentPolicy, AgentsService, check_available_scope(), check_program(), context_row(), history() (+24 more)

### Community 4 - "sales context.py"
Cohesion: 0.07
Nodes (35): admission_question(), bounded_commercial_context(), Catalog, compact_commercial_facts(), normalized(), preparatory_program(), Declared CRM program catalog; never impersonates an official SIIE record., A Saber score/document question is not a request to buy PRE-ICFES. (+27 more)

### Community 5 - "test contact lifecycle.py"
Cohesion: 0.10
Nodes (41): incoming(), administrator(), DeleteContact, fingerprint(), install(), now(), preview(), Strict (+33 more)

### Community 6 - "whatsapp gemini.py"
Cohesion: 0.08
Nodes (33): AdmissionsPolicy, facts_for(), Small editorial review of public institutional sources; never a financial…, enqueue(), context(), parse(), Bounded, versioned context shared by automatic and suggested social replies., redact() (+25 more)

### Community 7 - "InstitutionApp.tsx"
Cohesion: 0.07
Nodes (24): DeferredPage, AcademicPrograms, accessRequest(), AdsWorkspace, AgentsWorkspace, BroadcastWorkspace, CampaignWorkspace, capabilities (+16 more)

### Community 8 - "rows()"
Cohesion: 0.16
Nodes (10): active_user(), install(), members(), page_changed(), read_contact(), revision(), risk(), rows() (+2 more)

### Community 9 - "InboxPresentation.tsx"
Cohesion: 0.10
Nodes (24): AgentAttention, AgentOption, InboxAgent(), schoolKey(), ChannelLabel(), channels, ConversationRow(), genericSocialName() (+16 more)

### Community 10 - "authorize()"
Cohesion: 0.19
Nodes (8): Agents, ContextCommand, expire_requests(), invalidate(), Institutional authority and durable human-requested agent inference., authorize(), guidance(), ContextWrite

### Community 11 - "phone handoff.py"
Cohesion: 0.19
Nodes (17): human_requested(), now(), observe(), pause_state(), Expiring native-advisor pauses. Manual control and financial grants are…, Called only after a fresh native app echo was projected, never our own send., resume(), Worker (+9 more)

### Community 12 - "campaign inactivity.py"
Cohesion: 0.18
Nodes (18): anchor(), campaign_origin(), catalog_programs(), delivery_sql(), eligible_job(), frontier(), labels(), needs_inbound() (+10 more)

### Community 13 - "test ad program continuity.py"
Cohesion: 0.18
Nodes (18): Record what the fresh catalogue read actually checked, before the LLM., verify_price_context(), parametrize, A signed ad identifies catalogue facts; its copy never supplies prices., selection(), test_admin_ad_mapping_keeps_precedence_over_ad_copy(), test_body_is_checked_when_ad_headline_is_generic(), test_customer_change_or_clarification_wins_over_old_ad() (+10 more)

### Community 14 - "ValueError"
Cohesion: 0.15
Nodes (9): message_time(), field_validator, NoContactWrite, field_validator, Strict, recent(), field_validator, model_validator (+1 more)

### Community 15 - "workspace.py"
Cohesion: 0.25
Nodes (13): Command, ContactWrite, ControlWrite, ConversationRead, ConversationWrite, ManualWrite, MergeWrite, MessageWrite (+5 more)

### Community 16 - "P24 INBOX PERFORMANCE 20261204.md"
Cohesion: 0.22
Nodes (9): populate(), Page-scoped risk reads; the rule and evidence boundaries remain unchanged., A recorded rule result is usable only for the same current inputs and day., risk_projection(), database(), Opt-in real PostgreSQL equivalence/load test, synthetic localhost database only., read(), test_page_risk_matches_original_and_remains_bounded() (+1 more)

### Community 17 - "channel outbox.py"
Cohesion: 0.29
Nodes (8): actor_allowed(), Dispatcher, increment_reservation(), mark_sending(), Single operational outbox, exact account ownership and uncertain-effect fencing., ready(), reserve(), private_accepted()

### Community 18 - "inbox agents.py"
Cohesion: 0.29
Nodes (9): available(), executions(), filter_membership(), populate(), Read-only agent attribution for Inbox pages; never resolve or run an agent., parametrize, test_agent_filter_materializes_once_before_count_without_parameter_explosion(), test_manual_assignment_precedes_execution_and_metadata_is_batched() (+1 more)

### Community 19 - "test inbox page boundary.py"
Cohesion: 0.31
Nodes (8): capture(), PageCaptured, parametrize, Expensive Inbox projections must run after the filtered page boundary., test_other_database_and_crm_reader_keep_their_existing_pagination(), test_postgres_list_disables_jit_only_in_its_read_transaction_before_count_and_page(), test_postgres_page_retains_all_membership_filters_before_enrichment(), Exception

### Community 20 - "ContactDeletion.test.tsx"
Cohesion: 0.32
Nodes (5): ContactDeletion(), DeletedContacts(), Review, mock, review

### Community 21 - "ChatAdReferral.tsx"
Cohesion: 0.60
Nodes (3): AdReferral, allowed(), ChatAdReferral()

### Community 22 - "PriceAudit.tsx"
Cohesion: 0.50
Nodes (3): local(), OpenPriceAudit(), Review

## Knowledge Gaps
- **33 isolated node(s):** `Comments`, `AgentsWorkspace`, `AcademicPrograms`, `CampaignWorkspace`, `AdsWorkspace` (+28 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Agents` connect `authorize()` to `service.py`, `sales context.py`, `whatsapp gemini.py`?**
  _High betweenness centrality (0.003) - this node is a cross-community bridge._
- **What connects `Comments`, `AgentsWorkspace`, `AcademicPrograms` to the rest of the system?**
  _33 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `P24 COUNTS LOAD 20261204.md` be split into smaller, more focused modules?**
  _Cohesion score 0.06057692307692308 - nodes in this community are weakly interconnected._
- **Should `Eventos y recibos entrantes` be split into smaller, more focused modules?**
  _Cohesion score 0.055811571940604196 - nodes in this community are weakly interconnected._
- **Should `primary()` be split into smaller, more focused modules?**
  _Cohesion score 0.07244843997884717 - nodes in this community are weakly interconnected._
- **Should `service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.125 - nodes in this community are weakly interconnected._
- **Should `sales context.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07474747474747474 - nodes in this community are weakly interconnected._