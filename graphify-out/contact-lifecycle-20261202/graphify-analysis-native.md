> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-04)

## Corpus Check
- 100 files · ~19,746 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 831 nodes · 2039 edges · 52 communities (50 shown, 2 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 115 edges (avg confidence: 0.76)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- whatsapp gemini.py
- P24 INBOX PERFORMANCE 20261204.md
- service.py
- Eventos y recibos entrantes
- test contact lifecycle.py
- InboxPresentation.tsx
- authorize()
- test transport service continuity.py
- InstitutionApp.tsx
- test current interest prices.py
- campaign inactivity.py
- useInstitution()
- test ad program continuity.py
- P24 REMAINING SOAK 20261204.md
- postgres sql()
- test price audit.py
- create app()
- api.tsx
- Workspace
- test p24 query equivalence postgres.py
- Cursor
- sales context.py
- postgres rehearsal.py
- Detalle de conversación
- p24Measurement.ts
- selected()
- channel outbox.py
- test performance measurement.py
- test inbox page boundary.py
- test p24 membership postgres.py
- Catalog
- Preferencias y exclusiones
- ChatAdReferral.tsx
- DeferredPage
- PriceAudit.tsx
- AgentConversationPanel.tsx

## God Nodes (most connected - your core abstractions)
1. `Cursor` - 47 edges
2. `postgres_sql()` - 31 edges
3. `rows()` - 30 edges
4. `Workspace` - 29 edges
5. `authorize()` - 27 edges
6. `create_app()` - 21 edges
7. `Workspace` - 21 edges
8. `incoming()` - 21 edges
9. `primary()` - 20 edges
10. `Agents` - 19 edges

## Surprising Connections (you probably didn't know these)
- `test_worker_revalidation_sees_edit_appearing_after_prior_preparation()` --indirect_call--> `prepare()`  [INFERRED]
  backend/tests/test_context_edit_reads.py → backend/tools/p24_load_rehearsal.py
- `test_exact_membership_guards_and_inbound_transition()` --calls--> `selected()`  [INFERRED]
  backend/tests/test_p24_membership_postgres.py → backend/app/institutional/selection_reads.py
- `targets()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/channel_edits.py → backend/app/institutional/workspace.py
- `project()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/channel_edits.py → backend/app/institutional/workspace.py
- `run()` --indirect_call--> `observe()`  [INFERRED]
  backend/tools/p24_soak_rehearsal.py → backend/app/institutional/phone_handoff.py

## Import Cycles
- None detected.

## Communities (52 total, 2 thin omitted)

### Community 0 - "whatsapp gemini.py"
Cohesion: 0.05
Nodes (75): candidates(), eligible(), install(), Reviewed recovery of a campaign button incorrectly handed off, never an IO…, Immediate canonical suppression from attributable customer input, without LLM…, Drain old authenticated opt-outs one at a time; one idle scan per minute., receive(), Reconciler (+67 more)

### Community 1 - "P24 INBOX PERFORMANCE 20261204.md"
Cohesion: 0.05
Nodes (48): available(), executions(), filter_membership(), populate(), Read-only agent attribution for Inbox pages; never resolve or run an agent., populate(), populate_contacts(), Page-scoped risk reads; the rule and evidence boundaries remain unchanged. (+40 more)

### Community 2 - "service.py"
Cohesion: 0.09
Nodes (36): Agents, ContextCommand, expire_requests(), invalidate(), Institutional authority and durable human-requested agent inference., Same approved facts in context, returned metadata and citation validation., reviewed_sources(), AgentPolicy (+28 more)

### Community 3 - "Eventos y recibos entrantes"
Cohesion: 0.07
Nodes (53): context_reads(), history(), _MissingEdits, project(), Attributable incoming edits. Keep originals and never replay old provider IO., Only negative lookups, scoped to one pure context preparation., Do not carry absent-edit results to a new turn or final revalidation., recovered_provider() (+45 more)

### Community 4 - "test contact lifecycle.py"
Cohesion: 0.11
Nodes (38): DeleteContact, fingerprint(), now(), preview(), Strict, Recoverable CRM deletion, with a new channel identity on number reuse.…, A delayed event/import belongs to the retired thread, never the new one., remove() (+30 more)

### Community 5 - "InboxPresentation.tsx"
Cohesion: 0.10
Nodes (24): AgentAttention, AgentOption, InboxAgent(), schoolKey(), ChannelLabel(), channels, ConversationRow(), genericSocialName() (+16 more)

### Community 6 - "authorize()"
Cohesion: 0.12
Nodes (16): consume(), Atomic PostgreSQL API counter, independent of CRM business writers., api_request_limit(), authorize(), factor_code(), Identity, rate(), SQL-backed human identity; every protected transaction rechecks revocation. (+8 more)

### Community 7 - "test transport service continuity.py"
Cohesion: 0.12
Nodes (25): core_permission(), card(), links(), origin(), Signed inbound Click-to-WhatsApp attribution; local ad-to-program bindings., Display only authenticated referral fields; never infer an absent ad., sanitize(), diagnostic_code() (+17 more)

### Community 8 - "InstitutionApp.tsx"
Cohesion: 0.09
Nodes (23): AcademicPrograms, accessRequest(), AdsWorkspace, AgentsWorkspace, BroadcastWorkspace, CampaignWorkspace, capabilities, Comments (+15 more)

### Community 9 - "test current interest prices.py"
Cohesion: 0.15
Nodes (20): AdmissionsPolicy, advisor_entry(), entry_turn(), facts_for(), context(), parse(), Bounded, versioned context shared by automatic and suggested social replies., redact() (+12 more)

### Community 10 - "campaign inactivity.py"
Cohesion: 0.18
Nodes (18): anchor(), campaign_origin(), catalog_programs(), delivery_sql(), eligible_job(), frontier(), labels(), needs_inbound() (+10 more)

### Community 11 - "useInstitution()"
Cohesion: 0.18
Nodes (15): operationFailure(), useInstitution(), useIntent(), useTask(), ContactDeletion(), DeletedContacts(), Review, mock (+7 more)

### Community 12 - "test ad program continuity.py"
Cohesion: 0.18
Nodes (18): Record what the fresh catalogue read actually checked, before the LLM., verify_price_context(), parametrize, A signed ad identifies catalogue facts; its copy never supplies prices., selection(), test_admin_ad_mapping_keeps_precedence_over_ad_copy(), test_body_is_checked_when_ad_headline_is_generic(), test_customer_change_or_clarification_wins_over_old_ad() (+10 more)

### Community 13 - "P24 REMAINING SOAK 20261204.md"
Cohesion: 0.21
Nodes (15): user(), database(), Exact positive/negative projection equivalence on disposable PostgreSQL., connect_admin(), main(), physical(), prepare(), P24 HTTP/SQL load rehearsal. Only disposable localhost:55425 is permitted. (+7 more)

### Community 14 - "postgres sql()"
Cohesion: 0.19
Nodes (14): field_validator, date_column(), evidence_array(), joined_update(), json_cast(), json_scalar(), postgres_sql(), Compatibility for legacy statements used by the PostgreSQL rehearsal flows. (+6 more)

### Community 15 - "test price audit.py"
Cohesion: 0.15
Nodes (15): bounded_commercial_context(), compact_commercial_facts(), Remove derived prompt repetition, never amounts or plan conditions., Keep whole financial facts; never cut a quote or payment condition midway.…, read(), summarize(), window(), parametrize (+7 more)

### Community 16 - "create app()"
Cohesion: 0.23
Nodes (14): create_app(), Institutional HTTP boundary. No owner-preview cookie, startup DDL or provider…, cookie_name(), general_instructions(), Small editorial review of public institutional sources; never a financial…, recommended_delivery(), install(), install() (+6 more)

### Community 17 - "api.tsx"
Cohesion: 0.13
Nodes (14): ApiError, Call, Context, Contract, Document, FieldSpec, messages, request() (+6 more)

### Community 18 - "Workspace"
Cohesion: 0.19
Nodes (8): followup_evidence(), followup_risk(), P4 transport extension of the accepted P3 human workspace., Read-only fallback for a routed chat without a current assessment., social_avatar_url(), Workspace, display(), Parent

### Community 19 - "test p24 query equivalence postgres.py"
Cohesion: 0.22
Nodes (12): Global unread badges in one set read, preserving channel precedence., unread_counts(), unread_query(), parametrize, Badges keep their global scope and one identity per conversation., test_counts_return_same_public_shape_without_caching(), test_unread_count_is_one_set_query_without_changing_scope(), database() (+4 more)

### Community 20 - "Cursor"
Cohesion: 0.21
Nodes (3): Cursor, parametrize, test_assignment_write_is_portable_and_keeps_existing_human_owner()

### Community 21 - "sales context.py"
Cohesion: 0.33
Nodes (11): admission_question(), normalized(), preparatory_program(), Declared CRM program catalog; never impersonates an official SIIE record., A Saber score/document question is not a request to buy PRE-ICFES., relevant_programs(), ad_catalogue_candidates(), interest() (+3 more)

### Community 22 - "postgres rehearsal.py"
Cohesion: 0.23
Nodes (11): application(), api_authentication_transaction(), apply_environment(), load(), open_connection(), ProfileError, PostgreSQL connection and transaction guards for RinovaPlus CRM., Wait only at the pre-work lock frontier; never rerun yielded mutations. (+3 more)

### Community 23 - "Detalle de conversación"
Cohesion: 0.22
Nodes (11): contextual_entry(), enrich(), origin(), A signed reply to accepted campaign outreach can start a commercial AI turn., The verified button also applies to confirmed or manually assigned agents., history(), database(), parametrize (+3 more)

### Community 24 - "p24Measurement.ts"
Cohesion: 0.24
Nodes (9): installP24Measurement(), measureRequest(), Probe, RequestMeasurement, RequestSample, resourceFamily(), serverDurations(), timingNames (+1 more)

### Community 25 - "selected()"
Cohesion: 0.39
Nodes (10): Reuse agent selection only inside an explicit scope and before any write., selected(), selection_reads(), parametrize, test_any_mutation_or_rollback_invalidates_selection(), test_failed_resolution_never_becomes_cached_authority(), test_legacy_or_mock_cursor_keeps_live_selection(), test_nested_failure_restores_scope_but_cannot_restore_old_write_generation() (+2 more)

### Community 26 - "channel outbox.py"
Cohesion: 0.31
Nodes (7): actor_allowed(), Dispatcher, increment_reservation(), mark_sending(), Single operational outbox, exact account ownership and uncertain-effect fencing., ready(), reserve()

### Community 27 - "test performance measurement.py"
Cohesion: 0.24
Nodes (8): capture(), Opt-in, request-local durations. Never collect SQL, parameters or identities., record(), test_risk_query_plan_reads_message_index_for_only_the_selected_page(), test_cursor_totals_and_write_serial_preserve_results_and_failures(), test_request_local_trace_crosses_threadpool_but_not_next_request(), test_trace_is_bounded_nested_and_contains_only_numeric_allowlist(), test_transaction_parts_are_numeric_and_do_not_relax_authority_or_writer()

### Community 28 - "test inbox page boundary.py"
Cohesion: 0.31
Nodes (9): capture(), PageCaptured, parametrize, Expensive Inbox projections must run after the filtered page boundary., test_other_database_and_crm_reader_keep_their_existing_pagination(), test_permission_rejection_occurs_before_reading_any_candidates(), test_postgres_list_disables_jit_only_in_its_read_transaction_before_count_and_page(), test_postgres_page_retains_all_membership_filters_before_enrichment() (+1 more)

### Community 29 - "test p24 membership postgres.py"
Cohesion: 0.36
Nodes (6): filters(), Read comment/broadcast membership once per authorized listing snapshot., parametrize, Exact pending/origin membership on disposable PostgreSQL, never live data., test_complete_authorized_inbox_response_is_unchanged(), test_exact_membership_guards_and_inbound_transition()

### Community 30 - "Catalog"
Cohesion: 0.33
Nodes (3): Catalog, catalog_data(), test_fresh_catalogue_read_checks_available_amounts_even_without_start_date()

### Community 31 - "Preferencias y exclusiones"
Cohesion: 0.50
Nodes (3): NoContactWrite, field_validator, Strict

### Community 32 - "ChatAdReferral.tsx"
Cohesion: 0.60
Nodes (3): AdReferral, allowed(), ChatAdReferral()

### Community 34 - "PriceAudit.tsx"
Cohesion: 0.50
Nodes (3): local(), OpenPriceAudit(), Review

## Knowledge Gaps
- **44 isolated node(s):** `timingNames`, `RequestSample`, `ViewSample`, `Probe`, `User` (+39 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **2 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Agents` connect `service.py` to `Catalog`?**
  _High betweenness centrality (0.003) - this node is a cross-community bridge._
- **Are the 5 inferred relationships involving `postgres_sql()` (e.g. with `date_column()` and `evidence_array()`) actually correct?**
  _`postgres_sql()` has 5 INFERRED edges - model-reasoned connections that need verification._
- **What connects `timingNames`, `RequestSample`, `ViewSample` to the rest of the system?**
  _44 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `whatsapp gemini.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05136168179646441 - nodes in this community are weakly interconnected._
- **Should `P24 INBOX PERFORMANCE 20261204.md` be split into smaller, more focused modules?**
  _Cohesion score 0.05465765501028504 - nodes in this community are weakly interconnected._
- **Should `service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09324009324009325 - nodes in this community are weakly interconnected._
- **Should `Eventos y recibos entrantes` be split into smaller, more focused modules?**
  _Cohesion score 0.06874669487043893 - nodes in this community are weakly interconnected._