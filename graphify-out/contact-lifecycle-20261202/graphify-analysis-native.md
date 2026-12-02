> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-02)

## Corpus Check
- 11 files · ~689 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 159 nodes · 350 edges · 11 communities
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 13 edges (avg confidence: 0.8)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Eventos y recibos entrantes
- Workspace
- workspace.py
- channel outbox.py
- test contact lifecycle.py
- restore()
- contact lifecycle.py
- put()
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
9. `revision()` - 8 edges
10. `risk()` - 8 edges

## Surprising Connections (you probably didn't know these)
- `recent()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/siie_records.py → backend/app/institutional/workspace.py
- `project()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/channel_events.py → backend/app/institutional/workspace.py
- `reserve()` --calls--> `restore()`  [INFERRED]
  backend/app/institutional/channel_outbox.py → backend/app/institutional/contact_lifecycle.py
- `matches()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/whatsapp_aliases.py → backend/app/institutional/workspace.py
- `store()` --indirect_call--> `rows()`  [INFERRED]
  backend/tests/test_contact_lifecycle.py → backend/app/institutional/workspace.py

## Import Cycles
- None detected.

## Communities (11 total, 0 thin omitted)

### Community 0 - "Eventos y recibos entrantes"
Cohesion: 0.12
Nodes (30): bounded_provider(), create_contact(), delivery(), event(), EventWorker, incoming(), message_time(), normalize() (+22 more)

### Community 1 - "Workspace"
Cohesion: 0.17
Nodes (9): members(), page_changed(), primary(), read_contact(), revision(), risk(), rows(), sla_join() (+1 more)

### Community 2 - "workspace.py"
Cohesion: 0.12
Nodes (19): active_user(), Command, ContactWrite, ControlWrite, ConversationRead, ConversationWrite, install(), ManualWrite (+11 more)

### Community 3 - "channel outbox.py"
Cohesion: 0.27
Nodes (7): actor_allowed(), Dispatcher, increment_reservation(), mark_sending(), Single operational outbox, exact account ownership and uncertain-effect fencing., ready(), reserve()

### Community 4 - "test contact lifecycle.py"
Cohesion: 0.29
Nodes (11): administrator(), remove(), Lifecycle scenarios on an isolated store; no channel or SIIE requests., test_active_transport_or_unreconciled_finance_blocks_deletion(), test_api_rejects_non_admin_even_with_crm_write(), test_no_contact_is_hidden_without_releasing_number_or_erasing_optout(), test_real_ingress_after_deletion_separates_fresh_chat_from_delayed_input(), test_removal_releases_route_and_phone_but_preserves_finance_and_receipts() (+3 more)

### Community 5 - "restore()"
Cohesion: 0.24
Nodes (9): DeleteContact, field_validator, Strict, restore(), RestoreContact, test_explicit_confirmation_cannot_be_coerced(), test_preexisting_recent_login_does_not_replace_password_after_this_review(), test_restoration_never_merges_a_new_contact_using_same_number() (+1 more)

### Community 6 - "contact lifecycle.py"
Cohesion: 0.36
Nodes (8): fingerprint(), install(), now(), preview(), Recoverable CRM deletion, with a new channel identity on number reuse.…, snapshot(), validate_review(), test_deployed_routes_are_registered_and_require_admin()

### Community 7 - "put()"
Cohesion: 0.31
Nodes (8): stop_work(), get(), put(), Private SIIE drafts/receipts on the existing institutional settings store. Only…, recent(), section(), store(), fixture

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

- **Why does `remove()` connect `test contact lifecycle.py` to `retired identity()`, `contact lifecycle.py`, `put()`?**
  _High betweenness centrality (0.004) - this node is a cross-community bridge._
- **Why does `project()` connect `Eventos y recibos entrantes` to `retired identity()`, `Workspace`?**
  _High betweenness centrality (0.003) - this node is a cross-community bridge._
- **What connects `Review`, `mock`, `review` to the rest of the system?**
  _3 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Eventos y recibos entrantes` be split into smaller, more focused modules?**
  _Cohesion score 0.11746031746031746 - nodes in this community are weakly interconnected._
- **Should `workspace.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12 - nodes in this community are weakly interconnected._