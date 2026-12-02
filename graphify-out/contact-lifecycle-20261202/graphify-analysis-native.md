> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-02)

## Corpus Check
- 12 files · ~1,043 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 161 nodes · 354 edges · 12 communities
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 13 edges (avg confidence: 0.8)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Eventos y recibos entrantes
- Workspace
- workspace.py
- test contact lifecycle.py
- channel outbox.py
- contact lifecycle.py
- RestoreContact
- restore()
- ContactDeletion.test.tsx
- retired identity()

## God Nodes (most connected - your core abstractions)
1. `Workspace` - 24 edges
2. `remove()` - 19 edges
3. `rows()` - 15 edges
4. `valid_external()` - 11 edges
5. `retired_identity()` - 10 edges
6. `incoming()` - 10 edges
7. `Command` - 10 edges
8. `project()` - 9 edges
9. `matches()` - 8 edges
10. `revision()` - 8 edges

## Surprising Connections (you probably didn't know these)
- `project()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/channel_events.py → backend/app/institutional/workspace.py
- `reserve()` --calls--> `restore()`  [INFERRED]
  backend/app/institutional/channel_outbox.py → backend/app/institutional/contact_lifecycle.py
- `matches()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/whatsapp_aliases.py → backend/app/institutional/workspace.py
- `recent()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/siie_records.py → backend/app/institutional/workspace.py
- `store()` --indirect_call--> `rows()`  [INFERRED]
  backend/tests/test_contact_lifecycle.py → backend/app/institutional/workspace.py

## Import Cycles
- None detected.

## Communities (12 total, 0 thin omitted)

### Community 0 - "Eventos y recibos entrantes"
Cohesion: 0.12
Nodes (30): bounded_provider(), create_contact(), delivery(), event(), EventWorker, incoming(), message_time(), normalize() (+22 more)

### Community 1 - "Workspace"
Cohesion: 0.15
Nodes (12): recent(), active_user(), install(), members(), page_changed(), primary(), read_contact(), revision() (+4 more)

### Community 2 - "workspace.py"
Cohesion: 0.13
Nodes (17): Command, ContactWrite, ControlWrite, ConversationRead, ConversationWrite, ManualWrite, MergeWrite, MessageWrite (+9 more)

### Community 3 - "test contact lifecycle.py"
Cohesion: 0.27
Nodes (12): administrator(), remove(), Lifecycle scenarios on an isolated store; no channel or SIIE requests., test_active_transport_or_unreconciled_finance_blocks_deletion(), test_api_rejects_non_admin_even_with_crm_write(), test_authenticated_whatsapp_alias_sql_excludes_retired_routes_but_preserves_optout(), test_no_contact_is_hidden_without_releasing_number_or_erasing_optout(), test_real_ingress_after_deletion_separates_fresh_chat_from_delayed_input() (+4 more)

### Community 4 - "channel outbox.py"
Cohesion: 0.27
Nodes (7): actor_allowed(), Dispatcher, increment_reservation(), mark_sending(), Single operational outbox, exact account ownership and uncertain-effect fencing., ready(), reserve()

### Community 5 - "contact lifecycle.py"
Cohesion: 0.36
Nodes (8): fingerprint(), install(), now(), preview(), Recoverable CRM deletion, with a new channel identity on number reuse.…, snapshot(), validate_review(), test_deployed_routes_are_registered_and_require_admin()

### Community 6 - "RestoreContact"
Cohesion: 0.25
Nodes (8): DeleteContact, field_validator, Strict, RestoreContact, test_explicit_confirmation_cannot_be_coerced(), test_preexisting_recent_login_does_not_replace_password_after_this_review(), test_restoration_never_merges_a_new_contact_using_same_number(), test_restore_returns_original_identity_without_reactivating_ai_or_finance()

### Community 7 - "restore()"
Cohesion: 0.33
Nodes (8): restore(), stop_work(), get(), put(), Private SIIE drafts/receipts on the existing institutional settings store. Only…, section(), store(), fixture

### Community 8 - "ContactDeletion.test.tsx"
Cohesion: 0.32
Nodes (5): ContactDeletion(), DeletedContacts(), Review, mock, review

### Community 9 - "retired identity()"
Cohesion: 0.50
Nodes (5): A delayed event/import belongs to the retired thread, never the new one., retired_identity(), route_key(), test_delayed_events_and_aliases_use_old_thread_while_fresh_input_can_create_new(), test_repeated_number_reuse_keeps_each_older_generation_in_its_original_thread()

## Knowledge Gaps
- **3 isolated node(s):** `Review`, `mock`, `review`
  These have ≤1 connection - possible missing edges or undocumented components.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `remove()` connect `test contact lifecycle.py` to `retired identity()`, `contact lifecycle.py`, `restore()`?**
  _High betweenness centrality (0.004) - this node is a cross-community bridge._
- **Why does `project()` connect `Eventos y recibos entrantes` to `retired identity()`, `Workspace`?**
  _High betweenness centrality (0.003) - this node is a cross-community bridge._
- **What connects `Review`, `mock`, `review` to the rest of the system?**
  _3 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Eventos y recibos entrantes` be split into smaller, more focused modules?**
  _Cohesion score 0.11746031746031746 - nodes in this community are weakly interconnected._
- **Should `Workspace` be split into smaller, more focused modules?**
  _Cohesion score 0.14795008912655971 - nodes in this community are weakly interconnected._
- **Should `workspace.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13405797101449277 - nodes in this community are weakly interconnected._