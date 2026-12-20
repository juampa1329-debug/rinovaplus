"""Sender preparation cannot create consent, profiles, messages or merged people."""

from contextlib import nullcontext
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pglast import parse_sql

from app.institutional import followup_routes as routes
from app.institutional import broadcasts, campaigns, channel_operations, commercial_followup, contact_preference, followup_census, siie_classification
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


@pytest.fixture
def setup(monkeypatch):
    source,target,identity,contact,conversation,incoming,outgoing=[str(uuid4()) for _ in range(7)]
    p=dict(IntegrationId=source,ExternalId="573001234567",IdentityId=identity,CanonicalContactId=contact,
           OriginalContactId=contact,ConversationId=conversation,Stage="Seguimiento",ControlMode="ai",ControlEpoch=2,ConversationState="open",CustomValues="{}")
    monkeypatch.setattr(campaigns,"person",lambda *_:p)
    monkeypatch.setattr(channel_operations,"account",lambda *_:{"Channel":"whatsapp","RequestedStatus":"connected","VerifiedStatus":"verified"})
    monkeypatch.setattr(contact_preference,"blocked",lambda *_:False)
    monkeypatch.setattr(siie_classification,"blocked",lambda *_:False)
    monkeypatch.setattr(broadcasts,"consent",lambda *_:{"State":"granted"})
    monkeypatch.setattr(commercial_followup,"read",lambda *_:({},0))
    monkeypatch.setattr(followup_census,"latest",lambda *_:({"MessageId":incoming,"CreatedAt":datetime(2026,12,5),"Sequence":1},
                                                          {"MessageId":outgoing,"CreatedAt":datetime(2026,12,6),"Sequence":2},None))
    monkeypatch.setattr(routes.db,"institution",lambda _:"inst")
    def read(c,sql,*args):
        assert sql.count("?")==len(args)
        parse_sql(postgres_sql(sql,layout()["tables"]).replace("%s","NULL"))
        return {"Type":"Preinscrito"} if "SELECT Type" in sql else None
    monkeypatch.setattr(routes.db,"one",read)
    return target,identity,p


@pytest.mark.parametrize("reason",["human","student","optout","revoked","advanced","reply_pending","uncertain","exists","username","none"])
def test_review_uses_current_source_and_rejects_protected_cases(setup,monkeypatch,reason):
    target,identity,p=setup
    if reason=="human":p["ControlMode"]="human"
    if reason=="student":monkeypatch.setattr(routes.db,"one",lambda *a:{"Type":"Estudiante actual"})
    if reason=="optout":monkeypatch.setattr(contact_preference,"blocked",lambda *_:True)
    if reason=="revoked":monkeypatch.setattr(broadcasts,"consent",lambda *_:{"State":"revoked"})
    if reason=="advanced":monkeypatch.setattr(commercial_followup,"read",lambda *_:({"state":"payment_reported"},1))
    if reason=="username":p["ExternalId"]="@someone"
    if reason=="exists":monkeypatch.setattr(routes.db,"one",lambda *a:{"IdentityId":str(uuid4())} if "ExternalIdentity" in a[1] else {"Type":"Preinscrito"})
    if reason in {"reply_pending","uncertain"}:
        monkeypatch.setattr(followup_census,"latest",lambda *_:({"MessageId":str(uuid4()),"CreatedAt":datetime(2026,12,7),"Sequence":2},None,{"State":"uncertain"} if reason=="uncertain" else None))
    value=routes.review(None,None,target,identity)
    assert bool(value) is (reason=="none")
    if value:assert value["original_contact_id"]==p["CanonicalContactId"] and value["conversation_id"]==p["ConversationId"]


def test_preparation_is_same_contact_and_does_not_enable_sending(setup,monkeypatch):
    target,identity,_=setup
    value=routes.review(None,None,target,identity)
    cursor=Mock()
    monkeypatch.setattr(routes,"transaction",lambda *a,**k:nullcontext(cursor))
    monkeypatch.setattr(routes,"authorize",lambda *a,**k:{"UserId":"owner"})
    monkeypatch.setattr(routes,"review",lambda *a:value)
    monkeypatch.setattr(routes,"proof",lambda *a:"a"*64)
    monkeypatch.setattr(routes.db,"replay",lambda *a:("digest",None))
    monkeypatch.setattr(routes.db,"record_operation",Mock())
    monkeypatch.setattr(routes.db,"audit",Mock())
    body=routes.Prepare(operation_id=str(uuid4()),target=target,items=[{"identity_id":identity,"signature":"a"*64}],confirmed=True)
    result=routes.prepare(SimpleNamespace(),body)
    assert result["contacts_created"]==result["messages_created"]==result["consents_created"]==0
    args=cursor.execute.call_args.args
    assert args[0].startswith("INSERT crm_channels2.ExternalIdentity")
    assert args[-2:]==(value["original_contact_id"],value["conversation_id"])
    assert cursor.execute.call_count==1
    routes.db.replay=lambda *a:("digest",result)
    assert routes.prepare(SimpleNamespace(),body)==result
    assert cursor.execute.call_count==1


@pytest.mark.parametrize("state",["interest_confirmed","form_sent","form_reported_complete"])
def test_case_followup_can_prepare_same_profile_route_without_becoming_general(setup,monkeypatch,state):
    target,identity,_=setup
    monkeypatch.setattr(commercial_followup,"read",lambda *_:({"state":state},1))
    value=routes.review(None,None,target,identity)
    assert value and value["progress"]["state"]==state


def test_changed_review_is_held_before_any_route_write(setup,monkeypatch):
    target,identity,_=setup
    cursor=Mock()
    monkeypatch.setattr(routes,"transaction",lambda *a,**k:nullcontext(cursor))
    monkeypatch.setattr(routes,"authorize",lambda *a,**k:{"UserId":"owner"})
    monkeypatch.setattr(routes.db,"replay",lambda *a:("digest",None))
    monkeypatch.setattr(routes,"review",lambda *a:None)
    monkeypatch.setattr(routes.db,"record_operation",Mock())
    monkeypatch.setattr(routes.db,"audit",Mock())
    body=routes.Prepare(operation_id=str(uuid4()),target=target,items=[{"identity_id":identity,"signature":"a"*64}],confirmed=True)
    result = routes.prepare(None,body)
    assert result["held"] == 1 and result["routes_created"] == 0
    cursor.execute.assert_not_called()


@pytest.mark.parametrize("same_person",[True,False])
def test_two_source_accounts_never_create_two_target_routes_for_one_phone(setup,monkeypatch,same_person):
    target,identity,_=setup
    first=routes.review(None,None,target,identity)
    other=str(uuid4())
    second={**first,"source_identity_id":other,"contact_id":first["contact_id"] if same_person else str(uuid4())}
    cursor=Mock()
    monkeypatch.setattr(routes,"transaction",lambda *a,**k:nullcontext(cursor))
    monkeypatch.setattr(routes,"authorize",lambda *a,**k:{"UserId":"owner"})
    monkeypatch.setattr(routes,"review",lambda c,s,t,i:first if i==identity else second)
    monkeypatch.setattr(routes,"proof",lambda *a:"a"*64)
    monkeypatch.setattr(routes.db,"replay",lambda *a:("digest",None))
    monkeypatch.setattr(routes.db,"record_operation",Mock())
    monkeypatch.setattr(routes.db,"audit",Mock())
    body=routes.Prepare(operation_id=str(uuid4()),target=target,items=[{"identity_id":i,"signature":"a"*64} for i in (identity,other)],confirmed=True)
    if same_person:
        result=routes.prepare(None,body)
        assert result["routes_created"]==1 and cursor.execute.call_count==1
        assert len({i["target_identity_id"] for i in result["created"]})==1
    else:
        with pytest.raises(HTTPException,match="followup_route_identity_conflict"):routes.prepare(None,body)
        cursor.execute.assert_not_called()
