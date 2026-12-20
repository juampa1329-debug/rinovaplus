"""Expired recovery preserves history, current exclusions and the serialized sender."""
import json
from contextlib import nullcontext
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pglast import parse_sql

from app.institutional import followup_recovery as f
from app.institutional import campaigns, campaign_runtime as runtime, broadcasts, broadcast_templates as meta
from app.institutional import broadcast_prospects, campaign_inactivity, channel_operations, commercial_followup, followup_census
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


@pytest.fixture
def case(monkeypatch):
    ids=[str(uuid4()) for _ in range(10)]
    target,identity,contact,conversation,flow,run_id,newflow,consent_id,message,queue=ids
    moment=datetime(2026,12,7,21)
    monkeypatch.setattr(f,"now",lambda:moment)
    p=dict(IdentityId=identity,IntegrationId=target,CanonicalContactId=contact,ConversationId=conversation,
           Stage="Seguimiento",ProgramId="9",IncomingCount=1,ControlEpoch=2,Name="Ejemplo")
    snapshot=campaigns.snapshot(p)
    run=dict(EnrollmentId=run_id,FlowId=flow,VersionNo=1,FlowEpoch=1,State="cancelled",StepIndex=2,
             LastReason="marketing_consent_required",UpdatedAt=moment-timedelta(days=1),CreatedAt=moment-timedelta(days=5),
             Context=json.dumps(dict(snapshot,source_outgoing_at=(moment-timedelta(days=4)).isoformat())),Variant="A")
    doc=dict(followup_only=True,exit_on_response=True,contact_basis="marketing",channel="whatsapp",integration_id=target,
             quiet_hours={},steps=[{"kind":"send"},{"kind":"wait","wait_minutes":1680},{"kind":"send"},
                                   {"kind":"wait","wait_minutes":1440},{"kind":"send","meta_template_id":str(uuid4())}])
    dst=dict(RecordId=newflow,Name="Cierre Logística",Document=json.dumps(doc),CurrentVersion=1,Epoch=1,Revision=2)
    old=dict(CurrentVersion=1,Document=json.dumps(doc))
    grant=dict(ConsentId=consent_id,State="granted",ExpiresAt=moment-timedelta(days=1),VersionNo=1)
    queries=[]
    def validate(sql,args):
        assert sql.count("?")==len(args),sql
        parse_sql(postgres_sql(sql,layout()["tables"]).replace("%s","NULL"))
        queries.append(sql)
    def one(c,sql,*args):
        validate(sql,args)
        if "SELECT Type" in sql:return {"Type":"Preinscrito"}
        return None
    def rows(c,sql,*args):
        validate(sql,args)
        if "SELECT TOP(2) e.*" in sql:return [run]
        if "crm_campaign8.Step" in sql:return []
        return []
    monkeypatch.setattr(f.db,"one",one);monkeypatch.setattr(f.db,"rows",rows)
    monkeypatch.setattr(f.db,"institution",lambda _:"institution")
    monkeypatch.setattr(campaigns,"person",lambda *_:dict(p))
    monkeypatch.setattr(campaigns,"get",lambda *_:old)
    monkeypatch.setattr(campaigns,"reasons",lambda *_:["marketing_consent_required"])
    monkeypatch.setattr(campaigns,"send_document",lambda *_ ,**kw:{"template_id":str(uuid4())})
    monkeypatch.setattr(channel_operations,"account",lambda *_:dict(Channel="whatsapp",RequestedStatus="connected",VerifiedStatus="verified"))
    monkeypatch.setattr(commercial_followup,"read",lambda *_:({},0))
    monkeypatch.setattr(followup_census,"latest",lambda *_:(None,dict(QueueId=queue,MessageId=message,CreatedAt=moment-timedelta(days=2),Sequence=2),None))
    monkeypatch.setattr(broadcasts,"consent",lambda *_:grant)
    monkeypatch.setattr(broadcast_prospects,"prior_opt_out",lambda *_:False)
    monkeypatch.setattr(campaign_inactivity,"project_program",lambda *_:None)
    monkeypatch.setattr(runtime,"guard",Mock(side_effect=HTTPException(409,"marketing_consent_required")))
    monkeypatch.setattr(meta,"latest",lambda *_:dict(ProviderStatus="APPROVED",Paused=False,Origin="provider"))
    monkeypatch.setattr(meta,"parameters",lambda *_:([],"Hola, ejemplo. Cerramos por ahora."))
    scope=f.Scope(target,moment-timedelta(hours=1),moment+timedelta(days=10),str(uuid4()))
    return SimpleNamespace(**locals())


def test_review_is_read_only_and_parses_deployed_sql(case):
    value,name,flow=f.plan(None,None,case.scope,case.identity,[case.dst])
    assert value["enrollment_id"]==case.run_id and value["source_step"]==2
    assert value["context"]==json.loads(case.run["Context"])
    assert name=="Ejemplo" and flow=="Cierre Logística"
    assert value["original_closure_due"]==(case.moment-timedelta(hours=36)).isoformat()


def test_candidate_scope_query_is_bounded_read_only_and_ported(case,monkeypatch):
    from fastapi import FastAPI
    app=FastAPI()
    f.install(app,None)
    endpoint=next(r.endpoint for r in app.routes if getattr(r,"path","").endswith("/candidates"))
    cursor=Mock()
    monkeypatch.setattr(f,"transaction",lambda *a,**kw:nullcontext(cursor))
    monkeypatch.setattr(f,"authorize",Mock())
    result=endpoint(case.target,case.scope.cutoff.isoformat())
    assert result==dict(identities=[],read_only=True)
    assert any("TOP(1001)" in sql and "i.IntegrationId=?" in sql for sql in case.queries)
    cursor.execute.assert_not_called()


def test_history_survives_browser_state_loss_without_returning_recipient_data(case,monkeypatch):
    from fastapi import FastAPI
    app=FastAPI();f.install(app,None)
    endpoint=next(r.endpoint for r in app.routes if getattr(r,"path","").endswith("/history"))
    document=dict(cohort=case.scope.cohort,expires=case.scope.expires.isoformat(),items=[{"identity_id":case.identity}],
                  index=1,outcomes=[dict(outcome="resumed_closure",reason=None)])
    def rows(c,sql,*args):
        case.validate(sql,args)
        return [dict(Document=json.dumps(document),UpdatedAt=case.moment,CreatedAt=case.moment)]
    monkeypatch.setattr(f.db,"rows",rows)
    cursor=Mock()
    monkeypatch.setattr(f,"transaction",lambda *a,**kw:nullcontext(cursor))
    monkeypatch.setattr(f,"authorize",Mock())
    result=endpoint(case.target)
    assert result["read_only"] and result["items"][0]["scheduled"]==1
    assert result["items"][0]["resumed_closure"]==1 and case.identity not in json.dumps(result)
    cursor.execute.assert_not_called()


def test_another_recovery_cohort_cannot_schedule_the_same_execution_again(case,monkeypatch):
    read=f.db.one
    def query(c,sql,*args):
        result=read(c,sql,*args)
        return {"EventId":str(uuid4())} if "Kind='recovery_scheduled'" in sql else result
    monkeypatch.setattr(f.db,"one",query)
    with pytest.raises(HTTPException,match="recovery_already_scheduled"):
        f.plan(None,None,case.scope,case.identity,[case.dst])


def test_corrected_flow_version_uses_immutable_source_and_current_destination(case, monkeypatch):
    case.old["CurrentVersion"] = 2
    read = f.db.one

    def query(c, sql, *args):
        if "FROM crm_campaign8.Version" in sql:
            case.validate(sql, args)
            assert args == ("institution", case.flow, 1)
            return {"Document": json.dumps(case.doc)}
        return read(c, sql, *args)

    monkeypatch.setattr(f.db, "one", query)
    value, _, _ = f.plan(None, None, case.scope, case.identity, [case.dst])
    assert value["source_version"] == 1
    assert value["target_version"] == case.dst["CurrentVersion"]
    runtime.guard.assert_called_once()
    assert value["original_closure_due"] == (case.moment - timedelta(hours=36)).isoformat()


@pytest.mark.parametrize("protection",["advanced","revoked","optout","new_reply","uncertain","old_version","context","step_finished","unapproved","another_flow","no_route","deleted"])
def test_review_holds_protected_or_ambiguous_work(case,monkeypatch,protection):
    if protection=="advanced":monkeypatch.setattr(commercial_followup,"read",lambda *_:({"state":"form_sent"},1))
    if protection=="revoked":case.grant["State"]="revoked"
    if protection=="optout":monkeypatch.setattr(broadcast_prospects,"prior_opt_out",lambda *_:True)
    if protection in {"new_reply","uncertain"}:monkeypatch.setattr(followup_census,"latest",lambda *_:(dict(CreatedAt=case.moment,Sequence=3),dict(QueueId=case.queue,CreatedAt=case.moment-timedelta(days=2),Sequence=2),{} if protection=="new_reply" else {"State":"uncertain"}))
    if protection=="old_version":case.old["CurrentVersion"]=2
    if protection=="context":case.p["ControlEpoch"]=3
    if protection=="step_finished":case.run["StepIndex"]=5
    if protection=="unapproved":monkeypatch.setattr(meta,"latest",lambda *_:dict(ProviderStatus="PENDING",Paused=False,Origin="provider"))
    if protection=="another_flow":monkeypatch.setattr(campaigns,"reasons",lambda *_:["marketing_consent_required","no_contact"])
    if protection=="no_route":case.p["IntegrationId"]=str(uuid4())
    if protection=="deleted":case.p["CustomValues"]='{"_rinovaDeleted":true}'
    with pytest.raises(HTTPException):f.plan(None,None,case.scope,case.identity,[case.dst])


@pytest.mark.parametrize("step,hours",[(1,24),(2,24),(3,0),(4,0)])
def test_original_persisted_schedule_is_used_without_fabricating_contact_date(step,hours):
    due=datetime(2026,12,5)
    assert f.closure_due(dict(Context="{}",StepIndex=step),[{"StepIndex":step,"DueAt":due}])==due+timedelta(hours=hours)
    with pytest.raises(HTTPException):f.closure_due(dict(Context="{}",StepIndex=step),[])


@pytest.mark.parametrize("step",[1,2,3,4])
def test_not_yet_due_followups_keep_the_original_next_milestone(case,step):
    case.run["StepIndex"]=step
    case.run["Context"]=json.dumps(dict(campaigns.snapshot(case.p),source_outgoing_at=case.moment.isoformat()))
    value,_,_=f.plan(None,None,case.scope,case.identity,[case.dst])
    assert value["original_closure_due"]==(case.moment+timedelta(hours=60)).isoformat()
    if step<3:
        assert value["recovery_step"]==2 and value["recovery_due"]==(case.moment+timedelta(hours=36)).isoformat()
    else:
        assert "recovery_step" not in value and "recovery_due" not in value


def test_recovered_late_36h_message_does_not_reset_the_original_60h_deadline():
    deadline=datetime(2026,12,8,2,15)
    run=dict(Context=json.dumps({"recovery_original_closure_at":deadline.isoformat()}))
    assert campaign_inactivity.absolute_wait(run,3)==deadline
    assert campaign_inactivity.absolute_wait(run,1) is None


@pytest.mark.parametrize("changed",[False,True])
def test_registration_is_idempotent_and_never_grants_or_dispatches(case,monkeypatch,changed):
    cursor=Mock();cursor.rowcount=1
    monkeypatch.setattr(f,"transaction",lambda *a,**kw:nullcontext(cursor))
    monkeypatch.setattr(f,"authorize",lambda *a,**kw:dict(UserId="owner",SessionId="session",AuthVersion=1))
    monkeypatch.setattr(f,"signature",lambda *_:"a"*64)
    monkeypatch.setattr(f.db,"replay",lambda *_:("digest",None))
    monkeypatch.setattr(f.db,"record_operation",Mock());monkeypatch.setattr(f.db,"audit",Mock())
    monkeypatch.setattr(campaigns,"event",Mock())
    monkeypatch.setattr(f,"targets",lambda *_:[case.dst])
    body=f.Register(operation_id=str(uuid4()),target=case.target,cohort=case.scope.cohort,cutoff=case.scope.cutoff.isoformat(),
                    expires=case.scope.expires.isoformat(),evidence="Autorización del titular y políticas",items=[dict(identity_id=case.identity,signature="a"*64)],confirmed=True)
    if changed:
        body.items.append(dict(identity_id=str(uuid4()),signature="b"*64))
    result=f.register(None,body)
    assert result["scheduled"]==1 and result["consents_created"]==result["messages_created"]==0
    assert result["held"]==int(changed)
    document=json.loads(next(v.args[3] for v in cursor.execute.call_args_list if v.args[0].startswith("INSERT crm_access.Setting(")))
    assert len(document["items"])==1 and len(document["registration_held"])==int(changed)
    assert all("Consent" not in v.args[0] and "Enrollment" not in v.args[0] for v in cursor.execute.call_args_list)
    for v in cursor.execute.call_args_list:case.validate(v.args[0],v.args[1:])
    previous=cursor.execute.call_count
    monkeypatch.setattr(f.db,"replay",lambda *_:("digest",result))
    assert f.register(None,body)==result and cursor.execute.call_count==previous


@pytest.mark.parametrize("capacity,changed,guard_failure",[(500,False,False),(0,True,False),(0,False,True),(0,False,False)])
def test_worker_capacity_fresh_review_and_atomic_renewal(case,monkeypatch,capacity,changed,guard_failure):
    frozen,_,_=f.plan(None,None,case.scope,case.identity,[case.dst])
    document=dict(items=[frozen],index=0,outcomes=[],approval={},evidence="Owner authorization",state="pending")
    section="fr-"+uuid4().hex
    monkeypatch.setattr(f,"transaction",lambda *a,**kw:nullcontext(cursor))
    monkeypatch.setattr(campaigns,"enabled",lambda *_:True)
    monkeypatch.setattr(campaigns,"event",Mock())
    monkeypatch.setattr(broadcasts,"authority",lambda *_:dict(UserId="owner",Actions='["crm.write"]'))
    monkeypatch.setattr(f,"targets",lambda *_:[case.dst])
    monkeypatch.setattr(f,"plan",lambda *_:(dict(frozen,source_step=3) if changed else frozen,"Name","Flow"))
    monkeypatch.setattr(f,"next_allowed",lambda v,_:v)
    monkeypatch.setattr(runtime,"guard",Mock(side_effect=HTTPException(409,"no_contact") if guard_failure else None))
    def one(c,sql,*args):
        case.validate(sql,args)
        if "Section,Document,Revision" in sql:return dict(Section=section,Document=json.dumps(document),Revision=1)
        if "SELECT Document" in sql:return {"Document":case.dst["Document"]}
        return case.run
    monkeypatch.setattr(f.db,"one",one)
    cursor=Mock();cursor.rowcount=1
    cursor.execute.return_value.fetchval.return_value=capacity
    assert f.process_one(None) is (capacity<500)
    queries=[v.args[0] for v in cursor.execute.call_args_list]
    for v in cursor.execute.call_args_list:case.validate(v.args[0],v.args[1:])
    assert not any("SendJob" in sql or "crm_broadcast7.Campaign" in sql for sql in queries)
    if capacity==500:assert not any(sql.startswith("INSERT") or sql.startswith("UPDATE") for sql in queries)
    else:
        state=json.loads(next(v.args[1] for v in cursor.execute.call_args_list if v.args[0].startswith("UPDATE crm_access.Setting")))
        assert state["state"]=="complete"
        assert state["outcomes"][0]["outcome"]==("held" if changed or guard_failure else "resumed_closure")
        assert ("ROLLBACK TRANSACTION recovery_item" in queries)==(changed or guard_failure)
        if not changed:
            migration=next(v for v in cursor.execute.call_args_list if v.args[0].startswith("UPDATE crm_campaign8.Enrollment"))
            assert "StepIndex=?" in migration.args[0] and migration.args[4]==4 and migration.args[8]==case.run_id
            assert json.loads(migration.args[6])["incoming_count"]==frozen["context"]["incoming_count"]
