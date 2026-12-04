from datetime import datetime
from types import SimpleNamespace
from uuid import uuid4

import json
import pytest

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


@pytest.mark.parametrize("dialect", ["postgresql", None])
@pytest.mark.parametrize("size", [0, 2101])
def test_agent_filter_materializes_once_before_count_without_parameter_explosion(monkeypatch, dialect, size):
    ids=[str(uuid4()) for _ in range(size)]
    agent=str(uuid4())
    seen=[]
    monkeypatch.setattr(subject.db,"institution",lambda _: "institution")
    def rows(_c, sql, *params):
        seen.append(sql)
        assert params==("institution",agent,agent)
        if dialect=="postgresql":
            parse_sql(postgres_sql(sql,layout()["tables"]).replace("%s","NULL"))
            assert sql.startswith("WITH base AS MATERIALIZED")
            before, after = sql.split(") SELECT v.ConversationId", 1)
            assert "DISTINCT ON (m.ConversationId)" in before
            assert "m.Sequence DESC,op.OperationId DESC" in before
            assert "#>>'{modelBinding,agent}'" in after
            assert "#>>'{modelBinding,agent}'" not in before
            assert "JSON_VALUE" not in sql
            assert "pg_input_is_valid(j.Payload::jsonb->>'automationId','uuid')" in sql
        else:
            assert "MATERIALIZED" not in sql
            assert "latest.rn=1" in sql and "e.Sequence DESC,e.RequestId DESC" in sql
            assert "JSON_VALUE(j.Payload,'$.automationId')" in sql
        assert "ma.Mode='manual' AND ia.AiAgentId=?" in sql
        assert "(ma.Mode IS NULL OR ma.Mode<>'manual')" in sql
        assert "r.MessageId=m.MessageId" in sql
        assert "op.OperationId=j.OperationId" not in sql
        assert "$.conversation" not in sql and "crm_agents.Execution" not in sql
        return [{"ConversationId":i} for i in ids+ids[:1]]
    monkeypatch.setattr(subject.db,"rows",rows)
    predicate, members=subject.filter_membership(SimpleNamespace(dialect=dialect),None,agent)
    assert len(seen)==1
    assert json.loads(members)==sorted(ids)
    # Neither count nor page can expand the journal join per conversation.
    assert predicate.count("?")==1 and "ProviderOperation" not in predicate
    parse_sql(postgres_sql("SELECT v.ConversationId FROM crm.Conversation v WHERE "+predicate,
                           layout()["tables"]).replace("%s","NULL"))


def test_uninstalled_agent_module_does_not_add_queries(monkeypatch):
    monkeypatch.setattr(subject.db,"rows",lambda *_: (_ for _ in ()).throw(AssertionError("unexpected query")))
    assert subject.populate(None,SimpleNamespace(ticket={"table_map":{}}),[{"conversationId":str(uuid4())}])==[]
