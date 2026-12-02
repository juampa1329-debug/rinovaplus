> Tokens del host/subagentes no medidos; los ceros siguientes son placeholders.

# Graph Report - .  (2026-12-02)

## Corpus Check
- 11 files · ~1,517 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 134 nodes · 318 edges · 11 communities (10 shown, 1 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 4 edges (avg confidence: 0.73)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- test financial guidance.py
- siie agent.py
- grounded replies.py
- AgentsService
- whatsapp gemini.py
- service.py
- load()
- source proof()

## God Nodes (most connected - your core abstractions)
1. `AgentsService` - 15 edges
2. `load()` - 14 edges
3. `identifier()` - 13 edges
4. `resolve_conversation()` - 11 edges
5. `for_turn()` - 10 edges
6. `context()` - 9 edges
7. `history()` - 9 edges
8. `check_program()` - 8 edges
9. `replay()` - 8 edges
10. `invalidate()` - 8 edges

## Surprising Connections (you probably didn't know these)
- `reply_context()` --calls--> `enrich()`  [EXTRACTED]
  backend/app/institutional/whatsapp_gemini.py → backend/app/institutional/siie_agent.py
- `test_general_and_specialist_prompts_inherit_reviewed_bank_and_same_procedure()` --calls--> `instructions()`  [INFERRED]
  backend/tests/test_financial_guidance.py → backend/app/modules/agents/skill_policy.py
- `context()` --calls--> `facts_for()`  [EXTRACTED]
  backend/app/institutional/grounded_replies.py → backend/app/institutional/cbn_profile.py
- `context()` --calls--> `for_turn()`  [EXTRACTED]
  backend/app/institutional/grounded_replies.py → backend/app/institutional/financial_guidance.py
- `snapshot()` --calls--> `environment_name()`  [EXTRACTED]
  backend/app/institutional/siie_agent.py → backend/app/institutional/financial_guidance.py

## Import Cycles
- None detected.

## Communities (11 total, 1 thin omitted)

### Community 0 - "test financial guidance.py"
Cohesion: 0.12
Nodes (24): facts_for(), Small editorial review of public institutional sources; never a financial…, Same approved facts in context, returned metadata and citation validation., reviewed_sources(), environment_name(), for_turn(), _normalized(), Reviewed payment orientation, without authority to settle or alter a payment. (+16 more)

### Community 1 - "siie agent.py"
Cohesion: 0.15
Nodes (16): affirmative(), AgentFinance, assignment_question(), check_grant(), confirmation_matches(), enrich(), explicit_mode(), granted_flows() (+8 more)

### Community 2 - "grounded replies.py"
Cohesion: 0.17
Nodes (15): context(), Bounded, versioned context shared by automatic and suggested social replies., redact(), for_turn(), from_messages(), instructions(), project_facts(), prompt_trace() (+7 more)

### Community 3 - "AgentsService"
Cohesion: 0.29
Nodes (8): AgentsService, check_available_scope(), check_program(), history(), invalidate(), packed(), Direct availability controls; profile approval is no longer required., replay()

### Community 4 - "whatsapp gemini.py"
Cohesion: 0.23
Nodes (13): authorize_dispatch(), available(), configured_account(), dispatch_authorized(), finish(), model_config(), projection_model_binding(), Messaging replies using the selected engines and institutional send queues.… (+5 more)

### Community 5 - "service.py"
Cohesion: 0.22
Nodes (13): AdmissionsPolicy, AgentPolicy, installed(), managed_conversation(), policy_for(), preflight(), programs(), public_sources() (+5 more)

### Community 6 - "load()"
Cohesion: 0.57
Nodes (5): context_row(), identifier(), load(), resolve_conversation(), runtime_context()

## Knowledge Gaps
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `resolve_conversation()` connect `load()` to `service.py`?**
  _High betweenness centrality (0.006) - this node is a cross-community bridge._
- **Why does `preflight()` connect `service.py` to `AgentsService`?**
  _High betweenness centrality (0.004) - this node is a cross-community bridge._
- **Why does `AgentsService` connect `AgentsService` to `service.py`, `load()`?**
  _High betweenness centrality (0.003) - this node is a cross-community bridge._
- **Should `test financial guidance.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11822660098522167 - nodes in this community are weakly interconnected._
- **Should `siie agent.py` be split into smaller, more focused modules?**
  _Cohesion score 0.14855072463768115 - nodes in this community are weakly interconnected._