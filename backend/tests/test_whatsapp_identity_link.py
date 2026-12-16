from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from pglast import parse_sql

from app.institutional import whatsapp_identity_link as link
from app.institutional import broadcasts, commercial_followup, contact_preference, siie_classification
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


@pytest.fixture
def case(monkeypatch):
    a,b = [str(uuid4()) for _ in range(2)]
    aliases = [dict(IdentityId=str(uuid4()), ContactId=id, CanonicalContactId=id,
                    ConversationId=str(uuid4()), ExternalId=external, ConversationState="open",ControlMode="ai")
               for id,external in [(a,"573001234567"),(b,"scoped-id")]]
    people = [dict(ContactId=id,Name="María Ejemplo",Phone="+57 300 1234567",Stage="Seguimiento",Type="Preinscrito",CustomValues="{}") for id in (a,b)]
    effect = {"author":"573001234567","whatsapp_user_id":"scoped-id"}
    def read(c,sql,*args):
        assert sql.count("?") == len(args)
        parse_sql(postgres_sql(sql,layout()["tables"]).replace("%s","NULL"))
        return people
    monkeypatch.setattr(link.db,"rows",read)
    monkeypatch.setattr(link.db,"one",lambda *_:None)
    monkeypatch.setattr(link.db,"audit",Mock())
    monkeypatch.setattr(contact_preference,"blocked",lambda *_:False)
    monkeypatch.setattr(siie_classification,"blocked",lambda *_:False)
    monkeypatch.setattr(broadcasts,"consent",lambda *_:None)
    monkeypatch.setattr(commercial_followup,"read",lambda *_:({},0))
    return SimpleNamespace(aliases=aliases,people=people,effect=effect,c=Mock())


def test_exact_authenticated_aliases_group_reversibly_without_moving_request(case):
    assert link.link_exact_person(case.c,None,case.aliases,case.effect)
    calls = case.c.execute.call_args_list
    assert len(calls)==2
    assert calls[0].args[0].startswith("INSERT crm_workspace.Merge")
    assert calls[0].args[-2:]==(case.aliases[1]["ContactId"],case.aliases[0]["ContactId"])
    assert "UPDATE crm_workspace.State" in calls[1].args[0]
    assert all("UPDATE crm.Contact" not in call.args[0] and "ExternalIdentity" not in call.args[0] for call in calls)
    for call in calls:
        parse_sql(postgres_sql(call.args[0],layout()["tables"]).replace("%s","NULL"))


@pytest.mark.parametrize("reason",["different_name","partial_name","generic_name","different_phone","missing_phone","username","human","closed","advanced","student","deleted","optout","registered","progress","revoked","grouped","third"])
def test_unclear_or_protected_identities_stay_unmodified(case,monkeypatch,reason):
    p=case.people[1]
    if reason=="different_name":p["Name"]="Otra Persona"
    if reason=="partial_name":p["Name"]="María"
    if reason=="generic_name":
        for person in case.people:person["Name"]="NO TIENE NOMBRE"
    if reason=="different_phone":p["Phone"]="573009999999"
    if reason=="missing_phone":p["Phone"]=""
    if reason=="username":case.effect["author"]="@example"
    if reason=="human":case.aliases[1]["ControlMode"]="human"
    if reason=="closed":case.aliases[1]["ConversationState"]="closed"
    if reason=="advanced":p["Stage"]="Inscripción"
    if reason=="student":p["Type"]="Estudiante actual"
    if reason=="deleted":p["CustomValues"]='{"_rinovaDeleted":true}'
    if reason=="optout":monkeypatch.setattr(contact_preference,"blocked",lambda *_:True)
    if reason=="registered":monkeypatch.setattr(siie_classification,"blocked",lambda *_:True)
    if reason=="progress":monkeypatch.setattr(commercial_followup,"read",lambda *_:({"state":"form_sent"},1))
    if reason=="revoked":monkeypatch.setattr(broadcasts,"consent",lambda *_:{"State":"revoked"})
    if reason=="grouped":monkeypatch.setattr(link.db,"one",lambda *_:{"MergeId":"existing"})
    if reason=="third":case.aliases.append({**case.aliases[0],"ContactId":str(uuid4()),"ConversationId":str(uuid4())})
    assert not link.link_exact_person(case.c,None,case.aliases,case.effect)
    case.c.execute.assert_not_called()


def test_case_and_spacing_normalization_is_exact_without_fuzzy_names():
    assert link.full_name(" María  EJEMPLO ")==link.full_name("María Ejemplo")
    assert link.full_name("Maria Ejemplo")!=link.full_name("María Ejemplo")
    assert link.full_name("@Maria.ejemplo")==""


@pytest.mark.parametrize("risk", [None, "historical_alias", "other_sender", "different_phone", "stored_fields", "reported_payment", "human"])
def test_blank_profile_is_linked_only_for_live_exact_meta_pair(case, monkeypatch, risk):
    alias = case.aliases[1]
    alias["ExternalId"] = "CO.scoped123"
    case.effect.update(
        whatsapp_user_id=alias["ExternalId"], kind="message", normalizer_version=3,
        provider={"from": case.effect["author"]},
    )
    placeholder = case.people[1]
    placeholder.update(Name=".", Phone="", Type="")
    state = "payment_reported" if risk == "reported_payment" else "form_sent"
    monkeypatch.setattr(commercial_followup, "read", lambda _, __, contact: (
        {"state": state} if contact == alias["ContactId"] else {}, 0,
    ))
    if risk == "historical_alias":
        case.effect["whatsapp_user_id"] = "CO.other123"
    if risk == "other_sender":
        case.effect["provider"]["from"] = "573009999999"
    if risk == "different_phone":
        placeholder["Phone"] = "573009999999"
    if risk == "stored_fields":
        placeholder["CustomValues"] = '{"externalId":"unrelated"}'
    if risk == "human":
        alias["ControlMode"] = "human"

    assert link.link_exact_person(case.c, None, case.aliases, case.effect) is (risk is None)
    if risk is None:
        assert case.c.execute.call_args_list[0].args[-2:] == (alias["ContactId"], case.aliases[0]["ContactId"])
        assert not any("UPDATE crm.Contact" in c.args[0] for c in case.c.execute.call_args_list)
    else:
        case.c.execute.assert_not_called()
