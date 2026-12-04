from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pglast import parse_sql

from app.institutional import price_audit as audit, sales_context
from app.institutional.agent_catalog import bounded_commercial_context
from app.modules.agents.skill_policy import for_turn
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


def test_window_requires_a_bounded_aware_interval():
    end=datetime.now(timezone.utc)
    assert audit.window(end-timedelta(hours=20),end)[0].tzinfo is None
    for since,until in [(end,end), (end-timedelta(days=4),end), (end.replace(tzinfo=None),end), (end,end+timedelta(days=1))]:
        with pytest.raises(HTTPException): audit.window(since,until)


def test_audit_keeps_accepted_price_offer_and_unsent_draft_distinct():
    at=datetime.now(timezone.utc).replace(tzinfo=None)
    def message(n,direction,body,**kw):
        return {"MessageId":str(uuid4()),"Sequence":n,"Direction":direction,"Body":body,"CreatedAt":at,**kw}
    history=[message(1,"outgoing","¿Quieres conocer precios y financiación?",SendState="delivered"),
             message(2,"incoming","Sí"), message(3,"outgoing","Cuesta $800.000",SendState="cancelled"),
             message(4,"outgoing","Te confirmaré el valor",SendState="delivered")]
    row={"ConversationId":uuid4(),"Name":"Fixture","Channel":"whatsapp","DisplayName":"Account","ControlMode":"ai","State":"open"}
    value=audit.summarize(row,history,at-timedelta(hours=1))
    assert len(value["questions"])==1 and value["requires_review"] is True
    assert [v["state"] for v in value["answers"]]==["cancelled","delivered"]
    assert audit.summarize(row,[message(1,"incoming","Gracias")],at-timedelta(hours=1)) is None


def test_audit_is_scoped_paginated_and_uses_one_bounded_history_read(monkeypatch):
    queries=[]
    def rows(_c,sql,*params):
        queries.append(sql)
        assert len(params)==sql.count("?")
        parse_sql(postgres_sql(sql,layout()["tables"]).replace("%s","NULL"))
        assert sql.lstrip().startswith("SELECT")
        return [{"ConversationId":uuid4(),"Name":"Fixture","ControlMode":"ai","State":"open","Channel":"whatsapp","DisplayName":"Account"}] if len(queries)==1 else []
    monkeypatch.setattr(audit.db,"rows",rows)
    monkeypatch.setattr(audit.db,"institution",lambda *_:"institution")
    end=datetime.now(timezone.utc)
    value=audit.read(None,None,end-timedelta(hours=20),end,0)
    assert value["read_only"] and not value["has_more"]
    assert "r.InstitutionId=?" in queries[0] and "m.CreatedAt>=?" in queries[0]
    assert "FETCH NEXT 26" in queries[0]
    assert len(queries)==2 and "HistoryRank<=40" in queries[1]


@pytest.mark.parametrize("text", ["¿Cuánto cuestan inglés y turismo?", "Turismo e inglés, precios de ambos"])
def test_explicit_second_program_is_not_discarded_by_alias_score(text):
    programs=[{"program_id":1,"name":"PROEFICIENCIA EN INGLES","schedule":"DIURNA"},
              {"program_id":2,"name":"SERVICIOS HOTELEROS Y AGENCIAS TURISTICAS","schedule":"DIURNA"}]
    profiles={1:{"aliases":"Inglés"},2:{"aliases":"Turismo"}}
    assert {v["program_id"] for v in sales_context.matches(programs,profiles,text)}=={1,2}


def test_two_program_requests_in_one_incoming_burst_are_kept_but_a_change_wins():
    programs=[{"program_id":1,"name":"Inglés"},{"program_id":2,"name":"Turismo"}]
    def msg(body,seq,direction="incoming"):
        return {"MessageId":str(uuid4()),"Body":body,"Sequence":seq,"Direction":direction}
    history=[msg("Inglés",1),msg("Y turismo",2),msg("¿Los precios?",3)]
    value=sales_context.interest(programs,{},history)
    assert value["status"]=="multiple_program_inquiry" and {v["program_id"] for v in value["candidates"]}=={1,2}
    assert sales_context.interest(programs,{},history+[msg("Ahora turismo",4)])["program_id"]==2
    assert sales_context.interest(programs,{},[msg("Inglés",1),msg("Respuesta",2,"outgoing"),msg("Turismo",3)])["program_id"]==2


def test_two_english_schedules_and_tourism_keep_all_prices_without_repeated_guidance():
    items=[{"program_id":i,"name":"Inglés" if i<3 else "Turismo", "commercial":{
        "price_cop":100000*i,"financial_guidance":"repeated guidance "*400,
        "financial_plans":[{"initial_payment_cop":10000*i,"conditions":"Source condition","installments":[{"amount_cop":20000*i}]}],
    }} for i in (1,2,3)]
    _,bounded=bounded_commercial_context(None,items)
    assert [v["commercial"]["price_cop"] for v in bounded]==[100000,200000,300000]
    assert all(v["commercial"]["financial_plans"][0]["conditions"]=="Source condition" for v in bounded)


def test_elongated_yes_keeps_the_price_offer_instead_of_omitting_financial_facts():
    policy=for_turn("Sii",history=[{"direction":"outgoing","text":"¿Quieres conocer las opciones de financiación y requisitos?"}])
    assert policy["turn_plan"]["money_relevant"] is True


def test_bounded_history_without_recognized_question_is_not_silently_excluded():
    at=datetime.now(timezone.utc).replace(tzinfo=None)
    row={"ConversationId":uuid4(),"Name":"Fixture","Channel":"whatsapp","DisplayName":"Account","ControlMode":"human","State":"open"}
    history=[{"MessageId":uuid4(),"Sequence":i,"Direction":"outgoing","Body":"Gracias","CreatedAt":at} for i in range(40)]
    result=audit.summarize(row,history,at-timedelta(hours=1))
    assert result["questions"]==[] and result["history_truncated"] is True
    assert result["mode"]=="human" and result["requires_review"] is True
