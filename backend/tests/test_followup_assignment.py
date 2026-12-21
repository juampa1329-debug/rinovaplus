"""Reviewed assignment preserves sender authority, original clocks and opt-outs."""
import json
from contextlib import nullcontext
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pglast import parse_sql

from app.institutional import followup_assignment as f
from app.institutional import campaigns, broadcasts, broadcast_templates as meta
from app.institutional import broadcast_prospects, campaign_inactivity, campaign_runtime, campaign_sources
from app.institutional import channel_operations, commercial_followup, contact_preference, followup_census
from app.institutional.campaign_policy import layout
from app.institutional.postgres_dialect import postgres_sql


@pytest.fixture
def case(monkeypatch):
    target, identity, contact, conversation, flow, message, queue, template = [str(uuid4()) for _ in range(8)]
    moment = datetime(2026,12,20,23)
    monkeypatch.setattr(f,"now",lambda:moment)
    monkeypatch.setattr(campaign_inactivity,"now",lambda:moment)
    p = dict(IdentityId=identity, IntegrationId=target, CanonicalContactId=contact, ContactId=contact,
             OriginalContactId=contact, ConversationId=conversation, Name="Ejemplo sintético", Stage="Seguimiento",
             ControlMode="ai", ControlEpoch=1, ConversationState="open", IncomingCount=1, CustomValues="{}", ProgramId=9, ExternalId="573001234567")
    outgoing = dict(QueueId=queue, MessageId=message, CreatedAt=moment-timedelta(hours=70), Sequence=2)
    incoming = dict(MessageId=str(uuid4()), CreatedAt=moment-timedelta(hours=80), Sequence=1)
    steps = [dict(kind="send", meta_template_id=template, crm_template_id=None),
             dict(kind="wait"), dict(kind="send",meta_template_id=template,crm_template_id=None),
             dict(kind="wait"), dict(kind="send",meta_template_id=template,crm_template_id=None)]
    doc = dict(followup_only=True,followup_origin="conversation",followup_clock="last_outgoing",steps=steps,entry_conditions={})
    record = dict(RecordId=flow, Name="Seguimiento de prueba", CurrentVersion=4, Epoch=4, Revision=8, Document=json.dumps(doc))
    grant = None
    queries = []
    def validate(sql,args):
        assert sql.count("?") == len(args), sql
        parse_sql(postgres_sql(sql,layout()["tables"]).replace("%s","NULL"))
        queries.append(sql)
    def one(c,sql,*args):
        validate(sql,args)
        return {"Type":"Preinscrito"} if "SELECT Type" in sql else None
    monkeypatch.setattr(f.db,"one",one)
    monkeypatch.setattr(f.db,"institution",lambda _:"institution")
    monkeypatch.setattr(campaigns,"person",lambda *_:dict(p))
    monkeypatch.setattr(campaign_sources,"resolve",lambda *_:dict(p))
    monkeypatch.setattr(campaign_sources,"observed",lambda *_:dict(ObservedAt=outgoing["CreatedAt"]))
    source_guard = Mock()
    monkeypatch.setattr(campaign_sources,"guard",source_guard)
    monkeypatch.setattr(channel_operations,"account",lambda *_:dict(Channel="whatsapp",RequestedStatus="connected",VerifiedStatus="verified"))
    monkeypatch.setattr(commercial_followup,"read",lambda *_:({},0))
    monkeypatch.setattr(contact_preference,"blocked",lambda *_:False)
    monkeypatch.setattr(followup_census,"latest",lambda *_:(incoming,outgoing,None))
    monkeypatch.setattr(broadcast_prospects,"prior_opt_out",lambda *_:False)
    monkeypatch.setattr(broadcasts,"consent",lambda *_:grant)
    monkeypatch.setattr(campaigns,"reasons",lambda *_:["marketing_consent_required"])
    monkeypatch.setattr(campaigns,"snapshot",lambda p:dict(stage=p["Stage"],canonical_contact=p["CanonicalContactId"]))
    monkeypatch.setattr(campaigns,"send_document",lambda *a,**kw:dict(template_id=template,template_version=1))
    monkeypatch.setattr(meta,"latest",lambda *_:dict(ProviderStatus="APPROVED",Paused=False,Origin="provider",Definition="[]"))
    monkeypatch.setattr(meta,"parameters",lambda *_:([],"Cierre revisado de prueba."))
    expires = moment+timedelta(days=10)
    available = [(record,doc)]
    return SimpleNamespace(**locals())


def test_assignment_uses_receipted_original_clock_and_existing_approved_flow(case):
    value, name, flow = f.plan(None,None,case.target,case.expires,case.identity,case.available)
    assert value["step"] == 4
    assert value["due_at"] == f.db.utc(case.outgoing["CreatedAt"]+timedelta(hours=60))
    assert value["source_queue"] == case.queue and value["version"] == 4
    assert value["identity_id"] == case.identity and value["canonical_contact"] == case.contact
    case.source_guard.assert_called_once()
    assert "Cierre" in value["message"] and name == "Ejemplo sintético"


def test_campaign_origin_lookup_executes_against_actual_attempt_columns(case, monkeypatch):
    import sqlite3
    connection = sqlite3.connect(":memory:")
    connection.execute("ATTACH DATABASE ':memory:' AS crm_broadcast7")
    connection.execute("CREATE TABLE crm_broadcast7.Attempt(InstitutionId TEXT, QueueId TEXT, RecipientId TEXT)")
    previous = f.db.one

    def query(c, sql, *args):
        if "FROM crm_broadcast7.Attempt a WHERE" in sql:
            return connection.execute(sql.replace("TOP(1)", "") + " LIMIT 1", args).fetchone()
        return previous(c, sql, *args)

    monkeypatch.setattr(f.db, "one", query)
    value, _, _ = f.plan(None, None, case.target, case.expires, case.identity, case.available)
    assert value["source_queue"] == case.queue
    connection.close()


def test_program_mismatch_skips_receipts_but_declared_projection_keeps_full_guards(case, monkeypatch):
    case.doc["entry_conditions"] = {"program_ids": [42]}
    receipt = Mock(return_value=dict(ObservedAt=case.outgoing["CreatedAt"]))
    reasons = Mock(return_value=["marketing_consent_required"])
    monkeypatch.setattr(campaign_sources, "observed", receipt)
    monkeypatch.setattr(campaigns, "reasons", reasons)
    with pytest.raises(HTTPException):
        f.plan(None, None, case.target, case.expires, case.identity, case.available)
    receipt.assert_not_called()
    reasons.assert_not_called()
    monkeypatch.setattr(campaign_inactivity, "project_program", lambda c,s,d,p:p.update(ProgramId=42))
    value, _, _ = f.plan(None, None, case.target, case.expires, case.identity, case.available)
    assert value["canonical_contact"] == case.contact
    reasons.assert_called_once()
    assert case.p["ProgramId"] == 9


def test_same_account_receipt_read_is_shared_only_within_one_plan(case, monkeypatch):
    receipt = Mock(return_value=dict(ObservedAt=case.outgoing["CreatedAt"]))
    monkeypatch.setattr(campaign_sources, "observed", receipt)
    case.available.append(case.available[0])
    with pytest.raises(HTTPException):
        f.plan(None, None, case.target, case.expires, case.identity, case.available)
    assert receipt.call_count == 1
    with pytest.raises(HTTPException):
        f.plan(None, None, case.target, case.expires, case.identity, case.available)
    assert receipt.call_count == 2


@pytest.mark.parametrize("different_scope", [False, True])
def test_cross_account_route_cache_keeps_reviewed_account_scopes_separate(case, monkeypatch, different_scope):
    case.p["IntegrationId"] = str(uuid4())
    case.doc.update(integration_id=case.target, source_integration_ids=[case.p["IntegrationId"]], contact_basis="marketing")
    other_doc = json.loads(json.dumps(case.doc))
    if different_scope:
        other_doc["source_integration_ids"].append(str(uuid4()))
    case.available.append((case.record, other_doc))
    resolver = Mock(return_value=dict(case.p, IntegrationId=case.target))
    monkeypatch.setattr(campaign_sources, "resolve", resolver)
    with pytest.raises(HTTPException):
        f.plan(None, None, case.target, case.expires, case.identity, case.available)
    assert resolver.call_count == (2 if different_scope else 1)


@pytest.mark.parametrize("reason",["identity_conflict","human","optout","revoked","unregistered","unregistered_sibling","response","uncertain","payment","deleted","multiple_interests","old_history","no_receipt","journey","sibling","ambiguous","unapproved","paused","no_flow","other_exclusion"])
def test_protected_or_ambiguous_cases_never_become_assignment_candidates(case,monkeypatch,reason):
    if reason=="identity_conflict":
        previous=f.db.one
        monkeypatch.setattr(f.db,"one",lambda c,sql,*a:{"IdentityId":case.identity} if "COALESCE(g.TargetContactId,i.ContactId)<>?" in sql else previous(c,sql,*a))
    if reason=="human":case.p["ControlMode"]="human"
    if reason=="optout":monkeypatch.setattr(contact_preference,"blocked",lambda *_:True)
    if reason=="revoked":monkeypatch.setattr(broadcasts,"consent",lambda *_:dict(State="revoked"))
    if reason=="unregistered":monkeypatch.setattr(broadcasts,"consent",lambda *_:dict(State="unregistered"))
    if reason=="unregistered_sibling":
        previous=f.db.one
        monkeypatch.setattr(f.db,"one",lambda c,sql,*a:{"ConsentId":case.identity} if "recent.Origin='administrative_unregistered_correction_v1'" in sql else previous(c,sql,*a))
    if reason=="response":case.source_guard.side_effect=HTTPException(409,"campaign_response_received")
    if reason=="uncertain":monkeypatch.setattr(followup_census,"latest",lambda *_:(case.incoming,case.outgoing,{"State":"uncertain"}))
    if reason=="payment":monkeypatch.setattr(commercial_followup,"read",lambda *_:({"state":"payment_reported"},1))
    if reason=="deleted":case.p["CustomValues"]='{"_rinovaDeleted":true}'
    if reason=="multiple_interests":case.p["CustomValues"]='{"pre_programas":"Cocina | Logística"}'
    if reason=="old_history":case.outgoing["CreatedAt"]=case.moment-timedelta(days=91)
    if reason=="no_receipt":case.outgoing["QueueId"]=None
    if reason=="journey":monkeypatch.setattr(f,"history",lambda *_:{"State":"completed"})
    if reason=="sibling":
        previous=f.db.one
        monkeypatch.setattr(f.db,"one",lambda c,sql,*a:{"IdentityId":case.identity} if "v.ControlMode='human'" in sql else previous(c,sql,*a))
    if reason=="ambiguous":case.available.append(case.available[0])
    if reason=="unapproved":monkeypatch.setattr(meta,"latest",lambda *_:dict(ProviderStatus="PENDING",Paused=False,Origin="provider"))
    if reason=="paused":monkeypatch.setattr(meta,"latest",lambda *_:dict(ProviderStatus="APPROVED",Paused=True,Origin="provider"))
    if reason=="no_flow":case.available.clear()
    if reason=="other_exclusion":monkeypatch.setattr(campaigns,"reasons",lambda *_:["marketing_consent_required","siie_registered_no_promotions"])
    with pytest.raises(HTTPException):f.plan(None,None,case.target,case.expires,case.identity,case.available)


def test_form_progress_requires_its_specific_flow_and_cannot_use_general(case,monkeypatch):
    monkeypatch.setattr(commercial_followup,"read",lambda *_:({"state":"form_sent"},1))
    with pytest.raises(HTTPException):f.plan(None,None,case.target,case.expires,case.identity,case.available)
    case.doc["entry_conditions"]={"followup_states":["form_sent"]}
    value,_,_=f.plan(None,None,case.target,case.expires,case.identity,case.available)
    assert value["canonical_contact"]==case.contact


@pytest.mark.parametrize("hours,step",[(7,0),(9,0),(40,2),(70,4)])
def test_assignment_milestone_moves_from_original_receipt_without_resetting_clock(case,hours,step):
    case.outgoing["CreatedAt"]=case.moment-timedelta(hours=hours)
    value,_,_=f.plan(None,None,case.target,case.expires,case.identity,case.available)
    # Existing entry_phase selects the due milestone; no clock starts over.
    assert value["step"]==step


def test_registration_queues_only_signed_reviews_and_replays_same_operation(case,monkeypatch):
    value,_,_=f.plan(None,None,case.target,case.expires,case.identity,case.available)
    cursor=Mock()
    monkeypatch.setattr(f,"transaction",lambda *a,**kw:nullcontext(cursor))
    monkeypatch.setattr(f,"authorize",lambda *a,**kw:dict(UserId="owner",SessionId="session",AuthVersion=1))
    monkeypatch.setattr(f,"flows",lambda *_:case.available)
    monkeypatch.setattr(f,"plan",lambda *_:(value,"Example","Flow"))
    monkeypatch.setattr(f,"proof",lambda *_:"a"*64)
    monkeypatch.setattr(f.db,"replay",lambda *_:("digest",None))
    monkeypatch.setattr(f.db,"record_operation",Mock())
    monkeypatch.setattr(f.db,"audit",Mock())
    monkeypatch.setattr(campaigns,"event",Mock())
    body=f.Register(operation_id=str(uuid4()),cohort=str(uuid4()),target=case.target,expires=f.db.utc(case.expires),evidence="Owner reviewed this synthetic set",confirmed=True,items=[dict(source_identity=case.identity,signature="a"*64)])
    result=f.register(None,body)
    assert result["registered"]==1 and result["consents_created"]==result["messages_created"]==0
    assert all("INSERT crm_broadcast7.Consent" not in c.args[0] for c in cursor.execute.call_args_list)
    calls=cursor.execute.call_count
    monkeypatch.setattr(f.db,"replay",lambda *_:("digest",result))
    assert f.register(None,body)==result and cursor.execute.call_count==calls


@pytest.mark.parametrize("outcome",["enrolled","forward_phase","rewind_phase","changed","revoked","rejected","busy","capacity"])
def test_worker_rechecks_before_grant_and_rolls_back_grant_on_rejected_enrollment(case,monkeypatch,outcome):
    frozen,_,_=f.plan(None,None,case.target,case.expires,case.identity,case.available)
    document=dict(items=[frozen],index=0,state="pending",cohort=str(uuid4()),target=case.target,evidence="Synthetic owner review",outcomes=[],held={},approval={})
    queued=dict(Section="fa-example",Document=json.dumps(document),Revision=1)
    cursor=Mock();cursor.execute.return_value=cursor;cursor.fetchval.return_value=500 if outcome=="capacity" else 0;cursor.rowcount=1
    # Validate every direct cursor statement, including transactional savepoints.
    cursor.execute.side_effect=lambda sql,*args:(case.validate(sql,args),cursor)[1]
    monkeypatch.setattr(f,"transaction",lambda *a,**kw:nullcontext(cursor))
    monkeypatch.setattr(f.db,"one",lambda *_:queued)
    monkeypatch.setattr(f,"flows",lambda *_:case.available)
    current = dict(frozen)
    if outcome=="changed":current["step_messages"]={"4":{"message":"changed"}}
    if outcome=="forward_phase":frozen["step"]=0;current["step"]=4
    if outcome=="rewind_phase":current["step"]=0
    queued["Document"]=json.dumps(document)
    monkeypatch.setattr(f,"plan",lambda *_:(current,"Example","Flow"))
    if outcome=="busy":monkeypatch.setattr(f,"plan",Mock(side_effect=HTTPException(503,"busy")))
    actions=["crm.write","inbox.write","campaigns.manage"] if outcome!="revoked" else []
    monkeypatch.setattr(broadcasts,"authority",lambda *_:dict(Actions=json.dumps(actions),UserId="owner"))
    monkeypatch.setattr(campaigns,"enabled",lambda *_:True)
    monkeypatch.setattr(campaigns,"get",lambda *_:case.record)
    enroll=Mock(return_value=dict(enrolled=outcome!="rejected",reason="no_contact",id=str(uuid4())))
    monkeypatch.setattr(campaign_runtime,"enroll",enroll)
    if outcome=="busy":
        with pytest.raises(HTTPException):f.process_one(None)
    else:assert f.process_one(None) is (outcome!="capacity")
    writes=[call.args[0] for call in cursor.execute.call_args_list]
    granted=any(sql.startswith("INSERT crm_broadcast7.Consent") for sql in writes)
    assert granted is (outcome in {"enrolled","forward_phase","rejected"})
    if outcome in {"changed","rewind_phase","revoked","rejected","busy"}:assert "ROLLBACK TRANSACTION followup_assignment_item" in writes
    if outcome=="enrolled":assert enroll.call_args.kwargs["source_queue_id"]==case.queue
    if outcome in {"capacity","busy"}:assert not any(sql.startswith("UPDATE crm_access.Setting") for sql in writes)


def test_preview_is_keyset_paged_read_only_and_sql_portable(case,monkeypatch):
    from fastapi import FastAPI
    app=FastAPI();f.install(app,None)
    endpoint=next(r.endpoint for r in app.routes if getattr(r,"path","").endswith("/preview"))
    cursor=Mock()
    monkeypatch.setattr(f,"transaction",lambda *a,**kw:nullcontext(cursor))
    monkeypatch.setattr(f,"authorize",Mock())
    monkeypatch.setattr(f,"flows",lambda *_:[])
    def rows(c,sql,*args):
        case.validate(sql,args)
        assert "TOP(12)" in sql and "i.IdentityId>?" in sql
        assert "q.ExternalId IS NOT NULL" in sql and "m.Body LIKE" not in sql
        return []
    monkeypatch.setattr(f.db,"rows",rows)
    result=endpoint(case.target,f.db.utc(case.expires),str(uuid4()))
    assert result["read_only"] and result["items"]==[] and result["next_cursor"] is None
    cursor.execute.assert_not_called()


def test_selected_review_uses_same_signed_plan_and_skips_registered_cohort(case, monkeypatch):
    from app.institutional import followup_assignment_audit as audit
    cursor = Mock()
    monkeypatch.setattr(f, "transaction", lambda *a, **kw: nullcontext(cursor))
    access = Mock()
    monkeypatch.setattr(f, "authorize", access)
    monkeypatch.setattr(f, "flows", lambda *_: case.available)
    monkeypatch.setattr(audit, "registered_sources", lambda *a: (set(), set()))
    settings = SimpleNamespace(connection={"database": "synthetic"}, review={"session_token": "synthetic"})
    body = f.SelectedReview(target=case.target, expires=f.db.utc(case.expires), cohort=str(uuid4()), identities=[case.identity])
    result = f.selected_preview(settings, body)
    value, _, _ = f.plan(None, settings, case.target, case.expires, case.identity, case.available)
    assert result["read_only"] and result["items"][0]["signature"] == f.proof(settings, value)
    assert [call.args[-1] for call in access.call_args_list] == ["crm.read", "inbox.read", "campaigns.manage"]
    monkeypatch.setattr(audit, "registered_sources", lambda *a: (set(), {case.contact}))
    result = f.selected_preview(settings, body)
    assert result["items"] == [] and result["held"] == {"followup_assignment_already_registered": 1}
    cursor.execute.assert_not_called()


@pytest.mark.parametrize("days",[-1,0,15])
def test_expiry_is_current_and_bounded(case,days):
    with pytest.raises(HTTPException):f.expiry(f.db.utc(case.moment+timedelta(days=days)))


@pytest.mark.parametrize("active", [499, 500])
def test_status_reports_existing_capacity_without_changing_it(case, monkeypatch, active):
    from fastapi import FastAPI
    app=FastAPI();f.install(app,None)
    endpoint=next(r.endpoint for r in app.routes if getattr(r,"path","").endswith("/status"))
    cursor=Mock();cursor.execute.return_value.fetchval.return_value=active
    monkeypatch.setattr(f,"transaction",lambda *a,**kw:nullcontext(cursor))
    monkeypatch.setattr(f,"authorize",Mock())
    def rows(c,sql,*args):
        case.validate(sql,args)
        return [dict(Document=json.dumps(dict(items=[{}],index=0,held={},outcomes=[],duplicates=0)))]
    monkeypatch.setattr(f.db,"rows",rows)
    result=endpoint(case.target,str(uuid4()))
    assert result["pending"]==1 and result["enrolled"]==0 and result["read_only"]
    assert result["capacity"]==dict(active=active,maximum=500)
    assert all(x.args[0].startswith("SELECT COUNT(*)") for x in cursor.execute.call_args_list)


def test_signature_scope_keeps_all_messages_and_source_when_clock_advances(case,monkeypatch):
    case.outgoing["CreatedAt"] = case.moment-timedelta(hours=35)
    before,_,_=f.plan(None,None,case.target,case.expires,case.identity,case.available)
    monkeypatch.setattr(campaign_inactivity,"now",lambda:case.moment+timedelta(hours=2))
    after,_,_=f.plan(None,None,case.target,case.expires,case.identity,case.available)
    assert before["step"]==0 and after["step"]==2
    assert f.immutable(before)==f.immutable(after)
    assert set(before["step_messages"])=={"0","2","4"}
    assert f.immutable(before)!=f.immutable(dict(after, canonical_contact=str(uuid4())))
    assert f.immutable(before)!=f.immutable(dict(after,step_messages={"2":{"message":"different"}}))


def test_hybrid_flow_is_preferred_for_later_meta_steps_over_manual_alternative(case):
    case.doc["steps"][0]["crm_template_id"] = str(uuid4())
    case.doc["steps"][0]["meta_template_id"] = None
    case.record["Document"] = json.dumps(case.doc)
    fallback = json.loads(json.dumps(case.doc))
    fallback["steps"][0].update(crm_template_id=None,meta_template_id=case.template)
    other={**case.record,"RecordId":str(uuid4()),"Document":json.dumps(fallback)}
    value,_,_=f.plan(None,None,case.target,case.expires,case.identity,[(case.record,case.doc),(other,fallback)])
    assert value["flow"] == case.flow
