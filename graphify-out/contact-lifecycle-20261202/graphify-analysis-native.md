> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-04)

## Corpus Check
- 68 files · ~10,750 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 627 nodes · 1415 edges · 37 communities (34 shown, 3 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 75 edges (avg confidence: 0.76)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- test current interest prices.py
- service.py
- primary()
- authorize()
- test transport service continuity.py
- Eventos y recibos entrantes
- test contact lifecycle.py
- whatsapp gemini.py
- InstitutionApp.tsx
- Workspace
- InboxPresentation.tsx
- Agents
- phone handoff.py
- test ad program continuity.py
- ValueError
- workspace.py
- P24 INBOX PERFORMANCE 20261204.md
- inbox agents.py
- test inbox page boundary.py
- ContactDeletion.test.tsx
- ChatAdReferral.tsx
- PriceAudit.tsx
- AgentConversationPanel.tsx
- ContactPreference.test.tsx
- MissingReplies.tsx

## God Nodes (most connected - your core abstractions)
1. `authorize()` - 27 edges
2. `rows()` - 26 edges
3. `Workspace` - 26 edges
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
- `_transaction()` --indirect_call--> `stage()`  [INFERRED]
  backend/app/institutional/postgres_rehearsal.py → backend/app/institutional/channel_events.py
- `_transaction()` --indirect_call--> `source()`  [INFERRED]
  backend/app/institutional/postgres_rehearsal.py → backend/app/institutional/whatsapp_gemini.py
- `database()` --references--> `fixture()`  [EXTRACTED]
  backend/tests/test_p24_risk_postgres.py → backend/tests/test_service_resumption.py
- `test_manual_assignment_precedes_execution_and_metadata_is_batched()` --indirect_call--> `rows()`  [INFERRED]
  backend/tests/test_inbox_agents.py → backend/app/institutional/workspace.py

## Import Cycles
- None detected.

## Communities (37 total, 3 thin omitted)

### Community 0 - "test current interest prices.py"
Cohesion: 0.06
Nodes (47): AdmissionsPolicy, admission_question(), bounded_commercial_context(), compact_commercial_facts(), normalized(), preparatory_program(), Declared CRM program catalog; never impersonates an official SIIE record., A Saber score/document question is not a request to buy PRE-ICFES. (+39 more)

### Community 1 - "service.py"
Cohesion: 0.12
Nodes (33): Institutional authority and durable human-requested agent inference., Same approved facts in context, returned metadata and citation validation., reviewed_sources(), AgentPolicy, AgentsService, check_available_scope(), check_program(), context_row() (+25 more)

### Community 2 - "primary()"
Cohesion: 0.09
Nodes (42): Immediate canonical suppression from attributable customer input, without LLM…, Drain old authenticated opt-outs one at a time; one idle scan per minute., receive(), Reconciler, supported(), apply_no_contact(), blocked(), blocked_contacts() (+34 more)

### Community 3 - "authorize()"
Cohesion: 0.09
Nodes (27): consume(), Atomic PostgreSQL API counter, independent of CRM business writers., api_request_limit(), authorize(), factor_code(), Identity, rate(), SQL-backed human identity; every protected transaction rechecks revocation. (+19 more)

### Community 4 - "test transport service continuity.py"
Cohesion: 0.08
Nodes (30): followup_evidence(), followup_risk(), generic_social_name(), P4 transport extension of the accepted P3 human workspace., Read-only fallback for a routed chat without a current assessment., social_avatar_url(), Workspace, card() (+22 more)

### Community 5 - "Eventos y recibos entrantes"
Cohesion: 0.11
Nodes (34): bounded_provider(), create_contact(), delivery(), event(), EventWorker, incoming(), message_time(), normalize() (+26 more)

### Community 6 - "test contact lifecycle.py"
Cohesion: 0.11
Nodes (36): DeleteContact, fingerprint(), install(), now(), preview(), Strict, Recoverable CRM deletion, with a new channel identity on number reuse.…, remove() (+28 more)

### Community 7 - "whatsapp gemini.py"
Cohesion: 0.11
Nodes (25): candidates(), eligible(), install(), Reviewed recovery of a campaign button incorrectly handed off, never an IO…, actor_allowed(), Dispatcher, enqueue(), increment_reservation() (+17 more)

### Community 8 - "InstitutionApp.tsx"
Cohesion: 0.07
Nodes (24): DeferredPage, AcademicPrograms, accessRequest(), AdsWorkspace, AgentsWorkspace, BroadcastWorkspace, CampaignWorkspace, capabilities (+16 more)

### Community 9 - "Workspace"
Cohesion: 0.16
Nodes (10): active_user(), install(), members(), page_changed(), read_contact(), revision(), risk(), rows() (+2 more)

### Community 10 - "InboxPresentation.tsx"
Cohesion: 0.10
Nodes (24): AgentAttention, AgentOption, InboxAgent(), schoolKey(), ChannelLabel(), channels, ConversationRow(), genericSocialName() (+16 more)

### Community 11 - "Agents"
Cohesion: 0.14
Nodes (8): Catalog, Agents, ContextCommand, expire_requests(), invalidate(), catalog_data(), test_fresh_catalogue_read_checks_available_amounts_even_without_start_date(), ContextWrite

### Community 12 - "phone handoff.py"
Cohesion: 0.19
Nodes (17): human_requested(), now(), observe(), pause_state(), Expiring native-advisor pauses. Manual control and financial grants are…, Called only after a fresh native app echo was projected, never our own send., resume(), Worker (+9 more)

### Community 13 - "test ad program continuity.py"
Cohesion: 0.18
Nodes (18): Record what the fresh catalogue read actually checked, before the LLM., verify_price_context(), parametrize, A signed ad identifies catalogue facts; its copy never supplies prices., selection(), test_admin_ad_mapping_keeps_precedence_over_ad_copy(), test_body_is_checked_when_ad_headline_is_generic(), test_customer_change_or_clarification_wins_over_old_ad() (+10 more)

### Community 14 - "ValueError"
Cohesion: 0.16
Nodes (8): field_validator, NoContactWrite, field_validator, Strict, recent(), field_validator, model_validator, ValueError

### Community 15 - "workspace.py"
Cohesion: 0.25
Nodes (13): Command, ContactWrite, ControlWrite, ConversationRead, ConversationWrite, ManualWrite, MergeWrite, MessageWrite (+5 more)

### Community 16 - "P24 INBOX PERFORMANCE 20261204.md"
Cohesion: 0.22
Nodes (9): populate(), Page-scoped risk reads; the rule and evidence boundaries remain unchanged., A recorded rule result is usable only for the same current inputs and day., risk_projection(), database(), Opt-in real PostgreSQL equivalence/load test, synthetic localhost database only., read(), test_page_risk_matches_original_and_remains_bounded() (+1 more)

### Community 17 - "inbox agents.py"
Cohesion: 0.29
Nodes (9): available(), executions(), filter_membership(), populate(), Read-only agent attribution for Inbox pages; never resolve or run an agent., parametrize, test_agent_filter_materializes_once_before_count_without_parameter_explosion(), test_manual_assignment_precedes_execution_and_metadata_is_batched() (+1 more)

### Community 18 - "test inbox page boundary.py"
Cohesion: 0.31
Nodes (8): capture(), PageCaptured, parametrize, Expensive Inbox projections must run after the filtered page boundary., test_other_database_and_crm_reader_keep_their_existing_pagination(), test_postgres_list_disables_jit_only_in_its_read_transaction_before_count_and_page(), test_postgres_page_retains_all_membership_filters_before_enrichment(), Exception

### Community 19 - "ContactDeletion.test.tsx"
Cohesion: 0.32
Nodes (5): ContactDeletion(), DeletedContacts(), Review, mock, review

### Community 20 - "ChatAdReferral.tsx"
Cohesion: 0.60
Nodes (3): AdReferral, allowed(), ChatAdReferral()

### Community 21 - "PriceAudit.tsx"
Cohesion: 0.50
Nodes (3): local(), OpenPriceAudit(), Review

## Knowledge Gaps
- **33 isolated node(s):** `Comments`, `AgentsWorkspace`, `AcademicPrograms`, `CampaignWorkspace`, `AdsWorkspace` (+28 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Agents` connect `Agents` to `service.py`?**
  _High betweenness centrality (0.002) - this node is a cross-community bridge._
- **Why does `configure()` connect `whatsapp gemini.py` to `Workspace`, `Agents`, `test transport service continuity.py`?**
  _High betweenness centrality (0.002) - this node is a cross-community bridge._
- **What connects `Comments`, `AgentsWorkspace`, `AcademicPrograms` to the rest of the system?**
  _33 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test current interest prices.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06015037593984962 - nodes in this community are weakly interconnected._
- **Should `service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12 - nodes in this community are weakly interconnected._
- **Should `primary()` be split into smaller, more focused modules?**
  _Cohesion score 0.09438775510204081 - nodes in this community are weakly interconnected._
- **Should `authorize()` be split into smaller, more focused modules?**
  _Cohesion score 0.08527131782945736 - nodes in this community are weakly interconnected._