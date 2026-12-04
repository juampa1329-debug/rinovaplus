> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-04)

## Corpus Check
- 58 files · ~23,260 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 700 nodes · 1645 edges · 44 communities (42 shown, 2 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 92 edges (avg confidence: 0.79)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- siie agent.py
- invoke()
- test institutional voice.py
- siie webhook.py
- HTTPException
- test siie environment finance.py
- reply delivery.py
- test siie onboarding.py
- test whatsapp coexistence.py
- siie onboarding.py
- Espacio institucional
- siie preicfes client.py
- .advance()
- test grounded social replies.py
- api.tsx
- SiiePreicfes.tsx
- institutionWorkspace.test.tsx
- phone()
- policy id()
- useTask()
- useInstitution()
- Workers
- save identification()

## God Nodes (most connected - your core abstractions)
1. `invoke()` - 43 edges
2. `assigned()` - 24 edges
3. `useInstitution()` - 22 edges
4. `Finance` - 21 edges
5. `finance_event()` - 19 edges
6. `Worker` - 18 edges
7. `generate()` - 18 edges
8. `enqueue()` - 17 edges
9. `payload()` - 17 edges
10. `flow()` - 16 edges

## Surprising Connections (you probably didn't know these)
- `chat()` --calls--> `blocked()`  [INFERRED]
  backend/app/institutional/siie_onboarding.py → backend/app/institutional/siie_classification.py
- `source()` --calls--> `blocked()`  [INFERRED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/siie_classification.py
- `reply_context()` --calls--> `audio_fingerprint()`  [EXTRACTED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/voice_audio.py
- `Workers` --uses--> `Worker`  [INFERRED]
  backend/app/institutional/channel_workers.py → backend/app/institutional/siie_onboarding.py
- `Workers` --uses--> `Worker`  [INFERRED]
  backend/app/institutional/channel_workers.py → backend/app/institutional/whatsapp_gemini.py

## Import Cycles
- None detected.

## Communities (44 total, 2 thin omitted)

### Community 0 - "siie agent.py"
Cohesion: 0.05
Nodes (59): candidates(), eligible(), Reviewed recovery of a campaign button incorrectly handed off, never an IO…, Only the P4 C10 event/outbound consumers run in this application., for_turn(), _normalized(), Reviewed payment orientation, without authority to settle or alter a payment., Only an unambiguous procedural question may recover a model's empty review. (+51 more)

### Community 1 - "invoke()"
Cohesion: 0.05
Nodes (68): affirmative(), AgentFinance, assignment_question(), confirmation_matches(), deliver_voucher(), invoke(), Only our accepted tool question in the unchanged workflow can authorize a yes., State-based tools: never reassign an existing plan or re-POST an uncertain… (+60 more)

### Community 2 - "test institutional voice.py"
Cohesion: 0.07
Nodes (55): assignment_options(), attach(), audio_fingerprint(), authorize_dispatch(), catalog_for(), check_decision(), complete(), generate() (+47 more)

### Community 3 - "siie webhook.py"
Cohesion: 0.08
Nodes (34): Retain only a fixed code; never blame the source for a local preflight., tool_failure(), Adopt, Configuration, install(), AgentPermission, install(), configured_file_handler() (+26 more)

### Community 4 - "HTTPException"
Cohesion: 0.17
Nodes (22): accept_order(), Finance, flow(), live(), next_installment(), order_amount_matches(), payload(), Prepare (+14 more)

### Community 5 - "test siie environment finance.py"
Cohesion: 0.09
Nodes (34): assigned(), env(), fixture, parametrize, Synthetic HTTP and durable-intent tests; no real people, keys or SIIE writes., test_assignment_rejects_invalid_or_missing_payment_confirmation(), test_bad_pdf_never_downloads_and_does_not_confirm_payment(), test_direct_order_and_recovery_validator_reject_invalid_scope_or_voucher_id() (+26 more)

### Community 6 - "reply delivery.py"
Cohesion: 0.07
Nodes (37): install(), install(), projection(), Read-only operational timeline. No prompt, credentials, payload or customer…, Only explicitly selected telemetry crosses the administrative boundary., read(), chunks(), confirmed_meta_echo() (+29 more)

### Community 7 - "test siie onboarding.py"
Cohesion: 0.10
Nodes (29): enqueue(), IdentificationEdit, Local transaction only. No HTTP, message, grant or financial operation., parametrize, PRE-ICFES preparation invariants; synthetic stores and mock HTTP only., test_authenticated_event_creates_only_one_environment_pinned_local_intent(), test_challenge_is_sent_only_after_read_only_source_corroboration(), test_disabled_policy_never_creates_a_grant_or_job() (+21 more)

### Community 8 - "test whatsapp coexistence.py"
Cohesion: 0.14
Nodes (28): attach_media(), history_status(), normalize(), peer(), project(), WhatsApp Business app onboarding and passive, account-scoped synchronization., Never interpret app echoes or historical messages as live inbound turns., recent_onboarding() (+20 more)

### Community 9 - "siie onboarding.py"
Cohesion: 0.16
Nodes (25): granted_flows(), document_input(), identity_input(), number(), Deterministic document declarations, never extracted from media or model text., text(), type_input(), authorize_dispatch() (+17 more)

### Community 10 - "Espacio institucional"
Cohesion: 0.10
Nodes (22): Activity(), AssigneePicker(), CreateContact(), DateZone, Detail, DraftCache, Message, MessagePage (+14 more)

### Community 11 - "siie preicfes client.py"
Cohesion: 0.18
Nodes (21): descriptor(), existing_order_contract(), FinanceContractError, future(), installments(), parameters(), plan_readiness(), PlanConfigurationRequired (+13 more)

### Community 12 - ".advance()"
Cohesion: 0.29
Nodes (4): PreparationFinance, Persist one outbox intent atomically with its workflow checkpoint., stable(), Worker

### Community 13 - "test grounded social replies.py"
Cohesion: 0.16
Nodes (10): parametrize, result(), test_generated_array_is_a_contract_failure_not_an_unknown_result(), test_generated_replies_are_not_limited_to_greetings(), test_own_crm_projection_cannot_rebind_a_different_agent_model_key_or_configuration(), test_provider_enum_capitalization_preserves_the_closed_reply_decision(), test_publication_topic_precedes_generic_welcome_even_outside_catalog(), test_unknown_decisions_are_still_rejected() (+2 more)

### Community 14 - "api.tsx"
Cohesion: 0.13
Nodes (13): ApiError, Call, Context, Contract, Document, FieldSpec, messages, request() (+5 more)

### Community 15 - "SiiePreicfes.tsx"
Cohesion: 0.14
Nodes (14): Job, labels, Policy, SiieAutomation(), ChoiceMessage, ExistingOrder, Flow, Installment (+6 more)

### Community 16 - "institutionWorkspace.test.tsx"
Cohesion: 0.12
Nodes (12): Risk, RiskSummary(), WorkspaceP3(), assessedRisk, calls, caps, config, conv (+4 more)

### Community 17 - "phone()"
Cohesion: 0.20
Nodes (12): blocked(), mark(), phone_hash(), promotion_exclusions(), Source-backed SIIE classification, distinct from marketing consent and tags., registered_contacts(), receiver(), person_ref() (+4 more)

### Community 18 - "policy id()"
Cohesion: 0.26
Nodes (12): environment_name(), hint(), policy(), policy_id(), require_policy(), memory(), fixture, recovery_case() (+4 more)

### Community 19 - "useTask()"
Cohesion: 0.24
Nodes (8): operationFailure(), useTask(), Candidate, Recovery(), Identification, Response, SiieIdentification(), mock

### Community 20 - "useInstitution()"
Cohesion: 0.39
Nodes (12): useInstitution(), ContactEditor(), Conversation(), ManualAssessment(), MergePanel(), Notes(), SlaEditor(), TaskList() (+4 more)

## Knowledge Gaps
- **46 isolated node(s):** `Candidate`, `Row`, `Sla`, `Page`, `Detail` (+41 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **2 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `invoke()` connect `invoke()` to `siie agent.py`, `policy id()`, `siie preicfes client.py`, `HTTPException`?**
  _High betweenness centrality (0.002) - this node is a cross-community bridge._
- **Why does `source()` connect `siie agent.py` to `phone()`, `HTTPException`, `reply delivery.py`?**
  _High betweenness centrality (0.001) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `invoke()` (e.g. with `.automatic_voucher_choice()` and `.pdf_confirmation()`) actually correct?**
  _`invoke()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Candidate`, `Row`, `Sla` to the rest of the system?**
  _46 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `siie agent.py` be split into smaller, more focused modules?**
  _Cohesion score 0.051615051615051616 - nodes in this community are weakly interconnected._
- **Should `invoke()` be split into smaller, more focused modules?**
  _Cohesion score 0.05263157894736842 - nodes in this community are weakly interconnected._
- **Should `test institutional voice.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0670762928827445 - nodes in this community are weakly interconnected._