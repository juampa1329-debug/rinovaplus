from datetime import datetime
from types import SimpleNamespace
from uuid import uuid4

from pglast import parse_sql

from app.institutional import inbox_agents as subject
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


def test_manual_assignment_precedes_execution_and_metadata_is_batched(monkeypatch):
    manual, latest, one, two = (str(uuid4()) for _ in range(4))
    settings = SimpleNamespace(ticket={"table_map": {k:{} for k in ("crm_agents.Profile", "crm_channels2.ProviderOperation", "crm_agents5.Program")}})
    monkeypatch.setattr(subject.db, "institution", lambda _: "institution")
    queries=[]
    def rows(_c, sql, *params):
        assert len(params)==sql.count("?")
        parse_sql(postgres_sql(sql,layout()["tables"]).replace("%s","NULL"))
        queries.append(sql)
        return ([{"AgentId":manual,"Name":"Manual","School":"ESCUELA DE TURISMO","State":"active"},
                 {"AgentId":latest,"Name":"Last","School":"CENTRO DE IDIOMAS","State":"active"}]
                if len(queries)==1 else [
                    {"ConversationId":one,"Mode":"manual","AiAgentId":manual,"LastAgentId":latest,"LastAgentAt":datetime(2026,12,4)},
                    {"ConversationId":two,"Mode":"automatic","AiAgentId":manual,"LastAgentId":latest,"LastAgentAt":datetime(2026,12,4)}])
    monkeypatch.setattr(subject.db,"rows",rows)
    items=[{"conversationId":one},{"conversationId":two}]
    options=subject.populate(None,settings,items)
    assert len(queries)==2 and len(options)==2
    assert items[0]["agentAttention"]["id"]==manual
    assert items[0]["agentAttention"]["source"]=="manual"
    assert items[1]["agentAttention"]["id"]==latest
    assert items[1]["agentAttention"]["source"]=="last_execution"
    assert all("configuration" not in v for v in options)


def test_agent_filter_has_the_same_precedence_and_deterministic_last_execution():
    sql="SELECT v.ConversationId FROM crm.Conversation v WHERE "+subject.predicate()
    parse_sql(postgres_sql(sql,layout()["tables"]).replace("%s","NULL"))
    assert sql.count("?")==3
    assert "ma.Mode='manual'" in sql and "NOT EXISTS" in sql
    assert "e.Sequence DESC,e.RequestId DESC" in sql and "SELECT TOP(1) e.AgentId" in sql
    assert "e.ConversationId=v.ConversationId" in sql and "ROW_NUMBER" not in sql
    assert "$.modelBinding.agent" in sql and "crm_channels2.ProviderOperation" in sql
    assert "InstitutionId=?" in sql and "ActorRef='system:gemini-whatsapp'" in sql
    assert "JSON_VALUE(j.Payload,'$.automationId')" in sql and "r.MessageId=m.MessageId" in sql
    assert "op.OperationId=j.OperationId" not in sql
    assert "$.conversation" not in sql and "crm_agents.Execution" not in sql


def test_uninstalled_agent_module_does_not_add_queries(monkeypatch):
    monkeypatch.setattr(subject.db,"rows",lambda *_: (_ for _ in ()).throw(AssertionError("unexpected query")))
    assert subject.populate(None,SimpleNamespace(ticket={"table_map":{}}),[{"conversationId":str(uuid4())}])==[]
