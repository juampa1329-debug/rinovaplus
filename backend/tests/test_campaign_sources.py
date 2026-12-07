"""Cross-account routing is explicit authority, never a copied chat or grant."""

from copy import deepcopy
from datetime import datetime, timedelta
import json
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from pglast import parse_sql

from app.institutional import campaign_sources as sources, campaigns, broadcasts, campaign_inactivity
from app.institutional.campaign_models import Flow
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


def fixture(monkeypatch):
    origin, target, a, b, contact, conversation = [str(uuid4()) for _ in range(6)]
    source = dict(IdentityId=a, IntegrationId=origin, ExternalId="573001234567", CanonicalContactId=contact,
                  ConversationId=conversation, ControlMode="ai", ControlEpoch=4, ConversationState="open",
                  IncomingCount=3, LastIncomingAt=datetime(2026,12,7), LastIncomingId="incoming", IncomingText="Cocina")
    destination = {**source, "IdentityId":b,"IntegrationId":target,"IncomingCount":0,"LastIncomingAt":None,"ControlEpoch":2}
    people = {a:source,b:destination}
    monkeypatch.setattr(campaigns,"person",lambda c,s,i:deepcopy(people[i]))
    monkeypatch.setattr(sources.db,"institution",lambda _:"inst")
    monkeypatch.setattr(sources.db,"one",lambda *_:{"IdentityId":b})
    monkeypatch.setattr(broadcasts,"consent",lambda *_:{"State":"granted"})
    doc = dict(integration_id=target,source_integration_ids=[origin],followup_only=True,exit_on_response=True,contact_basis="marketing",followup_origin="conversation")
    return doc,source,destination,people


def test_route_is_existing_exact_canonical_and_source_projection_does_not_mutate(monkeypatch):
    doc,source,destination,_ = fixture(monkeypatch)
    before = deepcopy((source,destination))
    queries=[]
    def read(c,sql,*args):
        queries.append(sql)
        assert "COALESCE(g.TargetContactId,i.ContactId)=?" in sql
        assert args[-2:]==("573001234567",source["CanonicalContactId"])
        return {"IdentityId":destination["IdentityId"]}
    monkeypatch.setattr(sources.db,"one",read)
    effective=sources.resolve(None,None,doc,source["IdentityId"])
    assert effective["IdentityId"]==destination["IdentityId"]
    assert effective["IncomingCount"]==3 and effective["TargetIncomingCount"]==0
    assert effective["SourceControlEpoch"]==4 and effective["ControlEpoch"]==2
    assert (source,destination)==before
    assert len(queries)==1 and all(sql.startswith("SELECT") for sql in queries)


@pytest.mark.parametrize("failure",["unreviewed","username","missing_route","source_human","target_human","closed","revoked","contact_changed","identity_changed"])
def test_unsafe_routes_cannot_be_enrolled(monkeypatch,failure):
    doc,source,destination,people=fixture(monkeypatch)
    if failure=="unreviewed":doc["source_integration_ids"]=[]
    if failure=="username":source["ExternalId"]="@someone"
    if failure=="missing_route":monkeypatch.setattr(sources.db,"one",lambda *_:None)
    if failure=="source_human":source["ControlMode"]="human"
    if failure=="target_human":destination["ControlMode"]="human"
    if failure=="closed":source["ConversationState"]="closed"
    if failure=="revoked":monkeypatch.setattr(broadcasts,"consent",lambda *_:{"State":"revoked"})
    if failure=="contact_changed":destination["CanonicalContactId"]=str(uuid4())
    with pytest.raises(HTTPException):
        sources.resolve(None,None,doc,str(uuid4()) if failure=="identity_changed" else destination["IdentityId"],source_identity=source["IdentityId"])


@pytest.mark.parametrize("changed",["source_control","target_reply","missing_anchor","later_output","sibling_reply","none"])
def test_live_fence_rechecks_controls_reply_and_original_output(monkeypatch,changed):
    doc,source,destination,_=fixture(monkeypatch)
    p=sources.resolve(None,None,doc,source["IdentityId"])
    frozen={**sources.context(p),"source_outgoing_queue_id":str(uuid4())}
    queries=[]
    def read(c,sql,*args):
        queries.append(sql)
        assert sql.count("?")==len(args)
        parse_sql(postgres_sql(sql,layout()["tables"]).replace("%s","NULL"))
        if "SELECT QueueId" in sql:return None if changed=="missing_anchor" else {"QueueId":frozen["source_outgoing_queue_id"]}
        if "r.ActorKind='external'" in sql:
            assert "COALESCE(g.TargetContactId,i.ContactId)=?" in sql and "wa_history_import" in sql
            return {"MessageId":"reply"} if changed=="sibling_reply" else None
        assert "wa_app_echo" in sql and "uncertain" in sql and "m.CreatedAt>original.CreatedAt" in sql
        return {"MessageId":"later"} if changed=="later_output" else None
    monkeypatch.setattr(sources.db,"one",read)
    if changed=="source_control":p["SourceControlEpoch"]+=1
    if changed=="target_reply":p["TargetIncomingCount"]+=1
    if changed=="none":sources.guard(None,None,p,frozen)
    else:
        with pytest.raises(HTTPException):sources.guard(None,None,p,frozen)
    assert all(sql.startswith("SELECT") for sql in queries)


def test_cross_account_discovery_sql_preserves_exact_bounded_receipts(monkeypatch):
    doc,source,destination,_=fixture(monkeypatch)
    monkeypatch.setattr(campaign_inactivity,"institution",lambda _:"inst")
    def read(c,sql,*args):
        assert sql.count("?")==len(args)
        parse_sql(postgres_sql(sql,layout()["tables"]).replace("%s","NULL"))
        assert json.loads(args[1])==[destination["IntegrationId"],source["IntegrationId"]]
        assert "q.QueueId IN" in sql and "receipt.Status='processed'" in sql
        assert "source_integration_ids[4]" in sql
        return None
    monkeypatch.setattr(campaign_inactivity,"one",read)
    campaign_inactivity.eligible_job(None,SimpleNamespace(postgres_profile=True),doc,{"RecordId":"trigger","idle_minutes":480},[str(uuid4())])


def test_model_cannot_borrow_service_window_or_use_wrong_template_contract():
    target,origin,template=[str(uuid4()) for _ in range(3)]
    value=dict(integration_id=target,source_integration_ids=[origin],followup_only=True,quiet_hours={"enabled":True},steps=[{"kind":"send","meta_template_id":template}])
    assert Flow(**value).model_dump(mode="json")["source_integration_ids"]==[origin]
    for changes in ({"contact_basis":"customer_request"},{"followup_only":False},{"source_integration_ids":[target]},
                    {"source_integration_ids":[origin,origin]}, {"steps":[{"kind":"send","crm_template_id":template}]}):
        with pytest.raises(ValidationError):Flow(**{**value,**changes})


def test_absolute_conversation_clock_keeps_36_and_60_from_the_original_output():
    stamp=datetime(2026,12,7,10)
    run={"Context":json.dumps({"source_outgoing_at":stamp.isoformat()})}
    assert campaign_inactivity.absolute_wait(run,1)==stamp+timedelta(hours=36)
    assert campaign_inactivity.absolute_wait(run,3)==stamp+timedelta(hours=60)
    with pytest.raises(ValidationError):Flow(integration_id=str(uuid4()),followup_clock="last_outgoing",steps=[{"kind":"wait"}])
