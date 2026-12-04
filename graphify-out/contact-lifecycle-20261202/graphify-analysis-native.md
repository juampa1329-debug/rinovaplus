> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-04)

## Corpus Check
- 84 files · ~15,771 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 725 nodes · 1665 edges · 43 communities (40 shown, 3 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 86 edges (avg confidence: 0.77)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Eventos y recibos entrantes
- service.py
- test ad program continuity.py
- test transport service continuity.py
- test contact lifecycle.py
- campaign inactivity.py
- InstitutionApp.tsx
- InboxPresentation.tsx
- rows()
- workspace.py
- meta history.py
- authorize()
- phone handoff.py
- P24 REMAINING SOAK 20261204.md
- channel workspace.py
- test context edit reads.py
- Detalle de conversación
- P24 INBOX PERFORMANCE 20261204.md
- P24 COUNTS LOAD 20261204.md
- postgres rehearsal.py
- inbox agents.py
- test inbox page boundary.py
- ContactDeletion.test.tsx
- Preferencias y exclusiones
- ChatAdReferral.tsx
- PriceAudit.tsx
- AgentConversationPanel.tsx
- ContactPreference.test.tsx
- MissingReplies.tsx

## God Nodes (most connected - your core abstractions)
1. `rows()` - 30 edges
2. `authorize()` - 27 edges
3. `Workspace` - 27 edges
4. `incoming()` - 21 edges
5. `primary()` - 20 edges
6. `Agents` - 19 edges
7. `remove()` - 19 edges
8. `AgentsService` - 18 edges
9. `load()` - 17 edges
10. `Catalog` - 17 edges

## Surprising Connections (you probably didn't know these)
- `test_worker_revalidation_sees_edit_appearing_after_prior_preparation()` --indirect_call--> `prepare()`  [INFERRED]
  backend/tests/test_context_edit_reads.py → backend/tools/p24_load_rehearsal.py
- `targets()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/channel_edits.py → backend/app/institutional/workspace.py
- `project()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/channel_edits.py → backend/app/institutional/workspace.py
- `run()` --indirect_call--> `observe()`  [INFERRED]
  backend/tools/p24_soak_rehearsal.py → backend/app/institutional/phone_handoff.py
- `catalog_programs()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/campaign_inactivity.py → backend/app/institutional/workspace.py

## Import Cycles
- None detected.

## Communities (43 total, 3 thin omitted)

### Community 0 - "Eventos y recibos entrantes"
Cohesion: 0.06
Nodes (74): install(), Immediate canonical suppression from attributable customer input, without LLM…, Drain old authenticated opt-outs one at a time; one idle scan per minute., receive(), Reconciler, supported(), project(), Attributable incoming edits. Keep originals and never replay old provider IO. (+66 more)

### Community 1 - "service.py"
Cohesion: 0.08
Nodes (38): Agents, ContextCommand, expire_requests(), invalidate(), Institutional authority and durable human-requested agent inference., Same approved facts in context, returned metadata and citation validation., reviewed_sources(), AgentPolicy (+30 more)

### Community 2 - "test ad program continuity.py"
Cohesion: 0.06
Nodes (48): admission_question(), bounded_commercial_context(), Catalog, compact_commercial_facts(), normalized(), preparatory_program(), Declared CRM program catalog; never impersonates an official SIIE record., Record what the fresh catalogue read actually checked, before the LLM. (+40 more)

### Community 3 - "test transport service continuity.py"
Cohesion: 0.06
Nodes (45): AdmissionsPolicy, advisor_entry(), entry_turn(), facts_for(), Small editorial review of public institutional sources; never a financial…, context(), parse(), Bounded, versioned context shared by automatic and suggested social replies. (+37 more)

### Community 4 - "test contact lifecycle.py"
Cohesion: 0.11
Nodes (39): administrator(), DeleteContact, fingerprint(), install(), now(), preview(), Strict, Recoverable CRM deletion, with a new channel identity on number reuse.… (+31 more)

### Community 5 - "campaign inactivity.py"
Cohesion: 0.09
Nodes (32): anchor(), campaign_origin(), catalog_programs(), delivery_sql(), eligible_job(), frontier(), labels(), needs_inbound() (+24 more)

### Community 6 - "InstitutionApp.tsx"
Cohesion: 0.07
Nodes (24): DeferredPage, AcademicPrograms, accessRequest(), AdsWorkspace, AgentsWorkspace, BroadcastWorkspace, CampaignWorkspace, capabilities (+16 more)

### Community 7 - "InboxPresentation.tsx"
Cohesion: 0.10
Nodes (24): AgentAttention, AgentOption, InboxAgent(), schoolKey(), ChannelLabel(), channels, ConversationRow(), genericSocialName() (+16 more)

### Community 8 - "rows()"
Cohesion: 0.16
Nodes (7): configure(), active_user(), read_contact(), revision(), risk(), rows(), Workspace

### Community 9 - "workspace.py"
Cohesion: 0.12
Nodes (21): field_validator, recent(), Command, ContactWrite, ControlWrite, ConversationRead, ConversationWrite, install() (+13 more)

### Community 10 - "meta history.py"
Cohesion: 0.13
Nodes (21): create_contact(), actor_allowed(), Dispatcher, increment_reservation(), mark_sending(), Single operational outbox, exact account ownership and uncertain-effect fencing., ready(), reserve() (+13 more)

### Community 11 - "authorize()"
Cohesion: 0.14
Nodes (14): consume(), Atomic PostgreSQL API counter, independent of CRM business writers., api_request_limit(), authorize(), factor_code(), Identity, rate(), SQL-backed human identity; every protected transaction rechecks revocation. (+6 more)

### Community 12 - "phone handoff.py"
Cohesion: 0.19
Nodes (17): human_requested(), now(), observe(), pause_state(), Expiring native-advisor pauses. Manual control and financial grants are…, Called only after a fresh native app echo was projected, never our own send., resume(), Worker (+9 more)

### Community 13 - "P24 REMAINING SOAK 20261204.md"
Cohesion: 0.17
Nodes (16): cookie_name(), parametrize, Real authorized CRM responses against the old empty-search predicate., test_empty_search_preserves_full_crm_results_and_metadata(), database(), database(), parametrize, Range-first plans must preserve page boundaries and authenticated origins. (+8 more)

### Community 14 - "channel workspace.py"
Cohesion: 0.16
Nodes (10): enqueue(), followup_evidence(), followup_risk(), generic_social_name(), P4 transport extension of the accepted P3 human workspace., Read-only fallback for a routed chat without a current assessment., social_avatar_url(), Workspace (+2 more)

### Community 15 - "test context edit reads.py"
Cohesion: 0.24
Nodes (13): context_reads(), history(), _MissingEdits, Do not carry absent-edit results to a new turn or final revalidation., Only negative lookups, scoped to one pure context preparation., message(), parametrize, Absent edits may be reused within preparation, never across revalidation. (+5 more)

### Community 16 - "Detalle de conversación"
Cohesion: 0.21
Nodes (11): candidates(), eligible(), Reviewed recovery of a campaign button incorrectly handed off, never an IO…, contextual_entry(), enrich(), origin(), A signed reply to accepted campaign outreach can start a commercial AI turn., The verified button also applies to confirmed or manually assigned agents. (+3 more)

### Community 17 - "P24 INBOX PERFORMANCE 20261204.md"
Cohesion: 0.22
Nodes (9): populate(), Page-scoped risk reads; the rule and evidence boundaries remain unchanged., A recorded rule result is usable only for the same current inputs and day., risk_projection(), database(), Opt-in real PostgreSQL equivalence/load test, synthetic localhost database only., read(), test_page_risk_matches_original_and_remains_bounded() (+1 more)

### Community 18 - "P24 COUNTS LOAD 20261204.md"
Cohesion: 0.32
Nodes (8): start_session(), user(), main(), physical(), prepare(), P24 HTTP/SQL load rehearsal. Only disposable localhost:55425 is permitted., run_load(), seed()

### Community 19 - "postgres rehearsal.py"
Cohesion: 0.24
Nodes (10): api_authentication_transaction(), apply_environment(), load(), open_connection(), ProfileError, PostgreSQL connection and transaction guards for RinovaPlus CRM., Wait only at the pre-work lock frontier; never rerun yielded mutations., Only authenticate() may use this counter transaction, never CRM writes. The… (+2 more)

### Community 20 - "inbox agents.py"
Cohesion: 0.29
Nodes (9): available(), executions(), filter_membership(), populate(), Read-only agent attribution for Inbox pages; never resolve or run an agent., parametrize, test_agent_filter_materializes_once_before_count_without_parameter_explosion(), test_manual_assignment_precedes_execution_and_metadata_is_batched() (+1 more)

### Community 21 - "test inbox page boundary.py"
Cohesion: 0.31
Nodes (8): capture(), PageCaptured, parametrize, Expensive Inbox projections must run after the filtered page boundary., test_other_database_and_crm_reader_keep_their_existing_pagination(), test_postgres_list_disables_jit_only_in_its_read_transaction_before_count_and_page(), test_postgres_page_retains_all_membership_filters_before_enrichment(), Exception

### Community 22 - "ContactDeletion.test.tsx"
Cohesion: 0.32
Nodes (5): ContactDeletion(), DeletedContacts(), Review, mock, review

### Community 23 - "Preferencias y exclusiones"
Cohesion: 0.50
Nodes (3): NoContactWrite, field_validator, Strict

### Community 24 - "ChatAdReferral.tsx"
Cohesion: 0.60
Nodes (3): AdReferral, allowed(), ChatAdReferral()

### Community 25 - "PriceAudit.tsx"
Cohesion: 0.50
Nodes (3): local(), OpenPriceAudit(), Review

## Knowledge Gaps
- **33 isolated node(s):** `Comments`, `AgentsWorkspace`, `AcademicPrograms`, `CampaignWorkspace`, `AdsWorkspace` (+28 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Agents` connect `service.py` to `rows()`, `test ad program continuity.py`?**
  _High betweenness centrality (0.003) - this node is a cross-community bridge._
- **What connects `Comments`, `AgentsWorkspace`, `AcademicPrograms` to the rest of the system?**
  _33 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Eventos y recibos entrantes` be split into smaller, more focused modules?**
  _Cohesion score 0.05643513789581205 - nodes in this community are weakly interconnected._
- **Should `service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08428446005267778 - nodes in this community are weakly interconnected._
- **Should `test ad program continuity.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06412583182093164 - nodes in this community are weakly interconnected._
- **Should `test transport service continuity.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06127946127946128 - nodes in this community are weakly interconnected._
- **Should `test contact lifecycle.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10801393728222997 - nodes in this community are weakly interconnected._