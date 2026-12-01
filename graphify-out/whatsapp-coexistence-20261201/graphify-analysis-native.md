> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - RinovaPlus  (2026-12-01)

## Corpus Check
- 22 files · ~1,787 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 387 nodes · 766 edges · 19 communities (13 shown, 6 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 49 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- test whatsapp coexistence.py
- Coexistencia de WhatsApp: implementación, operación
- Eventos y recibos entrantes
- .transaction()
- workspace.py
- install()
- whatsapp gemini.py
- channel oauth.py
- test p4 channel operations.py
- test meta history.py
- channel recovery.py
- parametrize
- request()
- test oauth callback redirects back
- test webhook creation issues the
- channelErrors.ts
- test comment automation does not
- test meta debug token authenticates
- test saved app secret is

## God Nodes (most connected - your core abstractions)
1. `install()` - 27 edges
2. `Workspace` - 24 edges
3. `normalize()` - 20 edges
4. `Coexistencia de WhatsApp: implementación, operación y límites` - 20 edges
5. `valid_external()` - 14 edges
6. `item()` - 14 edges
7. `rows()` - 13 edges
8. `exchange()` - 11 edges
9. `project()` - 11 edges
10. `revision()` - 11 edges

## Surprising Connections (you probably didn't know these)
- `Coexistencia de WhatsApp: implementación, operación y límites` --records--> `Coexistencia de WhatsApp: evidencia agregada`  [EXTRACTED]
  docs/adaptation/WHATSAPP_COEXISTENCE_20261201.md → artifacts/live/whatsapp-coexistence-20261201.json
- `incoming()` --calls--> `select()`  [INFERRED]
  backend/app/institutional/channel_events.py → backend/app/institutional/channel_oauth.py
- `project()` --calls--> `rows()`  [INFERRED]
  backend/app/institutional/channel_events.py → backend/app/institutional/workspace.py
- `project()` --calls--> `select()`  [INFERRED]
  backend/app/institutional/meta_history.py → backend/app/institutional/channel_oauth.py
- `model_config()` --calls--> `stage()`  [INFERRED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/channel_events.py

## Import Cycles
- None detected.

## Communities (19 total, 6 thin omitted)

### Community 0 - "test whatsapp coexistence.py"
Cohesion: 0.07
Nodes (36): access_kind(), call_provider(), install(), provider_effect_key(), ProviderAction, ProviderOperations, Strict, One C10 provider intent before network IO; ambiguous effects are never retried. (+28 more)

### Community 1 - "Coexistencia de WhatsApp: implementación, operación"
Cohesion: 0.06
Nodes (33): Coexistencia de WhatsApp: evidencia agregada, main(), query(), Build/check an isolated offline coexistence graph without rewriting older…, report(), Coexistencia de WhatsApp: implementación, operación y límites, ChannelHistory(), ChannelOperations() (+25 more)

### Community 2 - "Eventos y recibos entrantes"
Cohesion: 0.10
Nodes (38): bounded_provider(), create_contact(), delivery(), event(), EventWorker, incoming(), normalize(), project() (+30 more)

### Community 3 - ".transaction()"
Cohesion: 0.12
Nodes (12): Native reads for the first PostgreSQL-backed CRM and Inbox routes., Workspace, active_user(), members(), page_changed(), primary(), read_contact(), revision() (+4 more)

### Community 4 - "workspace.py"
Cohesion: 0.13
Nodes (18): Command, ContactWrite, ControlWrite, ConversationRead, ConversationWrite, ManualWrite, MergeWrite, MessageWrite (+10 more)

### Community 6 - "whatsapp gemini.py"
Cohesion: 0.16
Nodes (19): context(), Bounded, versioned context shared by automatic and suggested social replies., redact(), request_body(), available(), configured_account(), dispatch_authorized(), finish() (+11 more)

### Community 7 - "channel oauth.py"
Cohesion: 0.13
Nodes (16): EmbeddedComplete, exchange(), graph_id(), graph_items(), http_json(), install(), embedded_complete(), select() (+8 more)

### Community 8 - "test p4 channel operations.py"
Cohesion: 0.11
Nodes (8): authorization_url(), test_business_login_uses_the_saved_configuration_instead_of_url_scopes(), test_comment_delete_is_normalized_and_never_promotes_provider_crm_state(), test_oauth_redirect_and_state_are_encoded_under_fixed_provider_host(), test_oauth_version_cannot_inject_an_endpoint(), test_whatsapp_business_scoped_sender_without_phone(), test_whatsapp_oauth_uses_configuration_selected_by_meta(), test_whatsapp_routes_on_phone_not_waba_or_channel_name()

### Community 9 - "test meta history.py"
Cohesion: 0.16
Nodes (13): conversation(), echo_race_database(), parametrize, test_early_echo_only_stops_being_a_new_turn_after_matching_acceptance_commits(), test_echo_deduplication_never_guesses_across_scope_content_direction_or_receipts(), test_echo_normalization_keeps_actual_recipient_and_does_not_schedule_incoming(), test_generated_social_names_are_candidates_for_background_resolution(), test_outgoing_projection_is_idempotent_and_never_opens_incoming_window() (+5 more)

### Community 10 - "channel recovery.py"
Cohesion: 0.13
Nodes (10): identity_review(), install(), maintenance(), Strict, Recovery preserves receipts and unknown effects; it never blindly resends., Recoveries, Recovery, meta_recovery() (+2 more)

### Community 11 - "parametrize"
Cohesion: 0.12
Nodes (14): parametrize, test_cancel_human_queue_only_before_any_provider_attempt(), test_followup_risk_uses_the_same_confirmed_activity(), test_gemini_resolves_the_agent_for_the_actual_channel(), test_inbox_reads_leave_room_for_user_actions_in_same_limit(), test_instagram_seen_receipt_normalizes_only_the_referenced_message(), test_meta_oauth_classifies_exchange_rejection_without_exposing_details(), test_meta_recovery_never_retries_a_failed_job_with_an_unresolved_provider_effect() (+6 more)

### Community 12 - "request()"
Cohesion: 0.14
Nodes (8): test_instagram_preview_includes_carousel_images_and_video(), request(), test_instagram_subscription_includes_actual_seen_receipts(), test_messenger_profile_falls_back_only_to_the_matching_conversation_participant(), test_page_oauth_does_not_request_instagram_fields(), test_page_subscription_preserves_comments_and_message_fields(), test_whatsapp_oauth_discovers_numbers_from_configured_waba(), test_whatsapp_oauth_lists_business_numbers_without_entering_a_waba()

### Community 13 - "test oauth callback redirects back"
Cohesion: 0.33
Nodes (6): test_oauth_callback_redirects_back_without_provider_credentials(), callback(), test_whatsapp_initial_route_omission_requires_positive_post_write_confirmation(), request(), test_whatsapp_subscription_checks_precedence_and_verifies_the_waba_override(), request()

## Knowledge Gaps
- **20 isolated node(s):** `Proof`, `HistoryStatus`, `Prepared`, `LoginResponse`, `FacebookSdk` (+15 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 134 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `install()` connect `install()` to `test meta history.py`, `.transaction()`?**
  _High betweenness centrality (0.001) - this node is a cross-community bridge._
- **What connects `Proof`, `HistoryStatus`, `Prepared` to the rest of the system?**
  _20 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test whatsapp coexistence.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06704260651629072 - nodes in this community are weakly interconnected._
- **Should `Coexistencia de WhatsApp: implementación, operación` be split into smaller, more focused modules?**
  _Cohesion score 0.06342494714587738 - nodes in this community are weakly interconnected._
- **Should `Eventos y recibos entrantes` be split into smaller, more focused modules?**
  _Cohesion score 0.09936575052854123 - nodes in this community are weakly interconnected._
- **Should `.transaction()` be split into smaller, more focused modules?**
  _Cohesion score 0.11666666666666667 - nodes in this community are weakly interconnected._
- **Should `workspace.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12666666666666668 - nodes in this community are weakly interconnected._