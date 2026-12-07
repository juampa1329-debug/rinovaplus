"""Exclusive activation preserves progress and cannot replay uncertain work."""

import json
from copy import deepcopy
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pglast import parse_sql

from app.institutional import campaign_replacement as f, campaign_runtime as runtime
from app.institutional.campaign_models import Flow, Trigger, Review, Conditions
from app.institutional.campaigns import matches
from app.institutional.campaign_policy import layout
from app.institutional.postgres_dialect import postgres_sql

actual_guard = runtime.guard


@pytest.fixture
def case(monkeypatch):
    source_id, target_id, source_trigger, target_trigger, account, template = [str(uuid4()) for _ in range(6)]
    moment = datetime(2026, 11, 28, 14)
    base = Flow(integration_id=account, followup_only=True, quiet_hours={"enabled": True},
                steps=[{"kind": kind, "name": "Paso revisado", "wait_minutes": wait,
                        **({"meta_template_id": template} if kind == "send" else {})}
                       for kind, wait in [("send", 0), ("wait", 1680), ("send", 0), ("wait", 1440), ("send", 0)]])
    target_doc = base.model_copy(update={"expires_local": "2026-12-17T23:59",
                                        "entry_conditions": Conditions(program_ids=[8, 9])})
    def record(id, kind, doc, state, version):
        return dict(RecordId=id, Kind=kind, Name="Seguimiento · No activar", Document=doc.model_dump_json(),
                    State=state, CurrentVersion=version, Revision=version + 2, Epoch=version + 3)
    source = record(source_id, "flow", base, "active", 5)
    target = record(target_id, "flow", target_doc, "draft", 2)
    st = record(source_trigger, "trigger", Trigger(flow_id=source_id, flow_version=5,
                event_type="inactivity", idle_minutes=480), "active", 5)
    tt = record(target_trigger, "trigger", Trigger(flow_id=target_id, flow_version=2,
                event_type="inactivity", idle_minutes=480, conditions={"program_ids": [8, 9]}), "draft", 2)
    records = {x["RecordId"]: deepcopy(x) for x in (source, target, st, tt)}
    body = Review(source_flow_id=source_id, source_revision=source["Revision"],
                  revision=target["Revision"], operation_id=uuid4(), preflight_id=uuid4(),
                  reason="Activación autorizada sin duplicar", confirmed=True)
    actor = dict(UserId="actor", AuthVersion=1, SessionId="session")
    def run(program):
        return dict(EnrollmentId=str(uuid4()), TriggerId=source_trigger, TriggerVersion=5,
                    FlowId=source_id, VersionNo=5, FlowEpoch=8, StepIndex=1, State="waiting",
                    DueAt=moment + timedelta(hours=20), Context=json.dumps({"program_id": program}),
                    IdentityId=str(uuid4()), CanonicalContactId=str(uuid4()))
    runs = [run(8), run(10)]
    c = Mock(rowcount=1)
    queries = []
    monkeypatch.setattr(f, "institution", lambda s: "inst")
    monkeypatch.setattr(f, "now", lambda: moment)
    monkeypatch.setattr(f, "get", lambda c, s, id, *a: deepcopy(records[str(id)]))
    monkeypatch.setattr(f, "authority", Mock())
    monkeypatch.setattr(f, "issues", lambda *a, **kw: [])
    monkeypatch.setattr(f, "public", lambda x: {"id": x["RecordId"], "version": x["CurrentVersion"]})
    monkeypatch.setattr(f, "event", Mock())
    def one(c, sql, *args):
        queries.append(sql)
        if "preflight" in sql:
            return dict(CreatedAt=moment, Document=json.dumps(dict(actor="actor", session="session", auth_version=1,
                        record_revision=target["Revision"], record_hash=f.key(target["Document"]), issues=[])))
        return None
    monkeypatch.setattr(f, "one", one)
    def rows(c, sql, *args):
        queries.append(sql)
        if "Kind='trigger'" in sql:
            return [st, tt]
        if "FROM crm_campaign8.Enrollment" in sql:
            return runs
        return [dict(StepId="past", StepIndex=0, State="completed", Kind="send"),
                dict(StepId="wait", StepIndex=1, State="waiting", Kind="wait")]
    monkeypatch.setattr(f, "rows", rows)
    original_version = f.version
    def version(c, s, record, doc, actor, body, **kwargs):
        original_version(c, s, record, doc, actor, body, **kwargs)
        records[record["RecordId"]].update(Document=json.dumps(doc), State="active",
            Revision=record["Revision"] + 1, CurrentVersion=record["CurrentVersion"] + 1,
            Epoch=record["Epoch"] + 1)
    monkeypatch.setattr(f, "version", version)
    monkeypatch.setattr(runtime, "guard", lambda *a, **kw: (source, {}, {}))
    monkeypatch.setattr(runtime, "stop", Mock())
    monkeypatch.setattr(f, "reasons", lambda *a: [])
    return SimpleNamespace(c=c, source=source, target=target, st=st, tt=tt, body=body, actor=actor,
                           runs=runs, records=records, queries=queries, moment=moment)


def test_atomic_handover_preserves_step_due_context_and_others(case):
    before = deepcopy(case.runs)
    result = f.replace(case.c, None, case.target, case.actor, case.body)
    assert result["replacement"] == dict(preserved=1, migrated=1, excluded=0, held=0, excluded_program_ids=[8, 9])
    assert case.runs == before
    updates = [v.args for v in case.c.execute.call_args_list if v.args[0].startswith("UPDATE crm_campaign8.Enrollment")]
    assert updates[0][1:6] == (case.target["RecordId"], 3, 6, case.tt["RecordId"], 3)
    assert updates[1][1:6] == (case.source["RecordId"], 6, 9, case.st["RecordId"], 6)
    assert all("DueAt=" not in v[0] and "StepIndex=" not in v[0].split("WHERE")[0] and "Context=" not in v[0] for v in updates)
    assert not any("SendJob" in v.args[0] or "UPDATE crm_campaign8.Step" in v.args[0] for v in case.c.execute.call_args_list)
    assert len({v.args[-1] for v in case.c.execute.call_args_list if v.args[0].startswith("INSERT crm_campaign8.Version")}) == 4
    src = json.loads(case.records[case.source["RecordId"]]["Document"])
    assert src["entry_conditions"]["excluded_program_ids"] == [8, 9]
    assert src["steps"] == json.loads(case.source["Document"])["steps"]
    runtime.stop.assert_not_called()


@pytest.mark.parametrize("problem", [None,"existing","trigger","overlap","expired","revoked","preflight"])
def test_explicit_delivery_mode_versions_only_unused_reviewed_program_flow_and_trigger(case, monkeypatch, problem):
    target, trigger = case.target, case.tt
    target["State"] = "active"
    trigger["State"] = "active"
    case.records[target["RecordId"]]["State"] = "active"
    case.records[trigger["RecordId"]]["State"] = "active"
    general = deepcopy(case.source)
    gd = json.loads(general["Document"])
    gd["entry_conditions"]["excluded_program_ids"] = [] if problem == "overlap" else [8,9]
    general["Document"] = json.dumps(gd)
    if problem == "trigger":
        td = json.loads(trigger["Document"])
        td["flow_version"] = 99
        trigger["Document"] = json.dumps(td)
    if problem == "expired":
        td = json.loads(target["Document"])
        td["expires_local"] = "2026-11-01T12:00"
        target["Document"] = json.dumps(td)
    def one(c, sql, *args):
        assert sql.count("?") == len(args)
        if "preflight" in sql:
            return dict(CreatedAt=case.moment-timedelta(hours=1) if problem == "preflight" else case.moment,
                        Document=json.dumps(dict(actor="actor",session="session",auth_version=1,
                          record_revision=target["Revision"],record_hash=f.key(target["Document"]),issues=[])))
        return {"EnrollmentId":"old"} if problem == "existing" else None
    monkeypatch.setattr(f,"one",one)
    monkeypatch.setattr(f,"rows",lambda c,sql,*args:[trigger] if "Kind='trigger'" in sql else [general])
    if problem == "revoked":
        monkeypatch.setattr(f,"authority",Mock(side_effect=HTTPException(403,"broadcast_authority_revoked")))
    if problem:
        with pytest.raises(HTTPException):
            f.enable_delivered_campaign(case.c,None,target,case.actor,case.body)
        assert not any(x.args[0].startswith("UPDATE") for x in case.c.execute.call_args_list)
    else:
        result=f.enable_delivered_campaign(case.c,None,target,case.actor,case.body)
        assert result["version"] == 3
        saved=json.loads(case.records[target["RecordId"]]["Document"])
        assert saved["followup_origin"] == "delivered_campaign" and saved["followup_only"]
        assert saved["steps"] == json.loads(target["Document"])["steps"]
        assert json.loads(case.records[trigger["RecordId"]]["Document"])["flow_version"] == 3
        assert len([x for x in case.c.execute.call_args_list if x.args[0].startswith("INSERT crm_campaign8.Version")]) == 2
        runtime.stop.assert_not_called()


def test_fresh_explicit_review_checks_real_current_actor_without_mutating_old_approval(case):
    before = deepcopy(case.source)
    current = f.reviewed(case.source, case.actor)
    assert current["ActorId"] == case.actor["UserId"]
    assert current["ActorSessionId"] == case.actor["SessionId"]
    assert current["ActorAuthVersion"] == case.actor["AuthVersion"]
    assert case.source == before
    f.replace(case.c, None, case.target, case.actor, case.body)
    assert len(f.authority.call_args_list) == 4
    assert all(call.args[2]["ActorSessionId"] == case.actor["SessionId"] for call in f.authority.call_args_list)


def test_normal_worker_still_checks_original_approver_and_revocation(case, monkeypatch):
    record = dict(case.source, ActorId="revoked", ActorSessionId="revoked-session", ActorAuthVersion=1)
    monkeypatch.setattr(runtime, "get", lambda *a: record)
    check = Mock(side_effect=HTTPException(403, "broadcast_authority_revoked"))
    monkeypatch.setattr(runtime, "authority", check)
    with pytest.raises(HTTPException, match="broadcast_authority_revoked"):
        actual_guard(case.c, None, case.runs[0])
    assert check.call_args.args[2]["ActorSessionId"] == "revoked-session"


@pytest.mark.parametrize("reason", ["no_contact", "campaign_response_received", "campaign_followup_case_changed", "marketing_consent_required"])
def test_current_exclusions_stop_instead_of_enabling(case, monkeypatch, reason):
    monkeypatch.setattr(runtime, "guard", Mock(side_effect=HTTPException(409, reason)))
    result = f.replace(case.c, None, case.target, case.actor, case.body)
    assert result["replacement"]["excluded"] == 1 and result["replacement"]["migrated"] == 0
    runtime.stop.assert_called_once_with(case.c, None, case.runs[0], reason, paused=False)


@pytest.mark.parametrize("state", ["queued", "uncertain", "paused"])
def test_started_or_uncertain_target_work_is_held_without_restart(case, state):
    case.runs[0]["State"] = state
    result = f.replace(case.c, None, case.target, case.actor, case.body)
    assert result["replacement"]["held"] == 1 and result["replacement"]["migrated"] == 0
    runtime.stop.assert_called_once_with(case.c, None, case.runs[0], "campaign_replacement_review", paused=True)


@pytest.mark.parametrize("index", [0, 2, 4])
@pytest.mark.parametrize("linked", [False, True])
def test_unstarted_send_transfers_only_if_no_native_or_linked_work(case, monkeypatch, index, linked):
    from app.institutional import campaign_chat
    case.runs[0]["StepIndex"] = index
    old_rows = f.rows
    def rows(c, sql, *args):
        if "FROM crm_campaign8.Step" in sql:
            return [dict(StepId=str(i), StepIndex=i, Kind="send" if i % 2 == 0 else "wait",
                         State="completed" if i < index else "waiting", NativeCampaignId=None)
                    for i in range(index + 1)]
        return old_rows(c, sql, *args)
    monkeypatch.setattr(f, "rows", rows)
    monkeypatch.setattr(campaign_chat, "links", lambda *a: [{"State": "queued"}] if linked else [])
    result = f.replace(case.c, None, case.target, case.actor, case.body)
    assert result["replacement"]["held"] == int(linked)
    assert result["replacement"]["migrated"] == int(not linked)
    assert not any("UPDATE crm_campaign8.Step" in call.args[0] for call in case.c.execute.call_args_list)


@pytest.mark.parametrize("change", ["expired", "different_account", "advanced", "wrong_wait", "empty_programs"])
def test_scope_rejections_happen_before_writes(case, change):
    doc = json.loads(case.target["Document"])
    if change == "expired":
        doc["expires_local"] = "2026-11-01T00:00"
    elif change == "different_account":
        doc["integration_id"] = str(uuid4())
    elif change == "advanced":
        doc["entry_conditions"]["followup_states"] = ["form_sent"]
    elif change == "wrong_wait":
        doc["steps"][1]["wait_minutes"] = 60
    else:
        doc["entry_conditions"]["program_ids"] = []
    case.target["Document"] = json.dumps(doc)
    with pytest.raises(HTTPException, match="campaign_replacement_scope_changed"):
        f.replace(case.c, None, case.target, case.actor, case.body)
    case.c.execute.assert_not_called()


def test_stale_review_and_cas_never_continue(case, monkeypatch):
    case.c.rowcount = 0
    with pytest.raises(HTTPException, match="revision_conflict"):
        f.replace(case.c, None, case.target, case.actor, case.body)
    assert len(case.c.execute.call_args_list) == 1


def test_stale_preflight_never_mutates(case, monkeypatch):
    monkeypatch.setattr(f, "one", lambda *a: dict(CreatedAt=case.moment - timedelta(minutes=11), Document="{}"))
    with pytest.raises(HTTPException, match="campaign_preflight_required"):
        f.replace(case.c, None, case.target, case.actor, case.body)
    case.c.execute.assert_not_called()


def test_used_target_does_not_reenroll_history(case, monkeypatch):
    original = f.one
    monkeypatch.setattr(f, "one", lambda c, sql, *a: {"EnrollmentId": "used"} if "TOP(1) EnrollmentId" in sql else original(c, sql, *a))
    with pytest.raises(HTTPException, match="campaign_replacement_target_used"):
        f.replace(case.c, None, case.target, case.actor, case.body)
    case.c.execute.assert_not_called()


def test_json_scalar_array_index_is_literal_and_preserves_null_semantics():
    sql = postgres_sql("SELECT JSON_VALUE(f.Document,'$.entry_conditions.followup_states[0]') FROM crm_campaign8.Record f", layout()["tables"])
    assert "'{entry_conditions,followup_states,0}'" in sql and "jsonb_typeof" in sql
    parse_sql(sql)


def test_exclusive_action_replay_requires_recent_auth_and_never_migrates_twice(case, monkeypatch):
    from contextlib import contextmanager
    from app.institutional import campaigns
    access = []
    @contextmanager
    def tx(auth, write=False, recent=False):
        access.append((write, recent))
        yield case.c, case.actor
    service = campaigns.Campaigns(None)
    monkeypatch.setattr(service, "tx", tx)
    monkeypatch.setattr(campaigns, "replay", lambda *a: ("digest", {"replacement": {"migrated": 1}}))
    perform = Mock(side_effect=AssertionError("cannot run twice"))
    monkeypatch.setattr(f, "replace", perform)
    assert service.action(None, case.target["RecordId"], "activate_exclusive_followup", case.body)["replacement"]["migrated"] == 1
    assert access == [(True, True)]
    perform.assert_not_called()


def test_plain_activation_cannot_bypass_general_exclusion(case, monkeypatch):
    from contextlib import contextmanager
    from app.institutional import campaigns
    @contextmanager
    def tx(*args, **kwargs):
        yield case.c, case.actor
    service = campaigns.Campaigns(None)
    monkeypatch.setattr(service, "tx", tx)
    monkeypatch.setattr(campaigns, "replay", lambda *a: ("digest", None))
    monkeypatch.setattr(campaigns, "get", lambda *a: case.target)
    monkeypatch.setattr(campaigns, "rows", lambda *a: [case.source])
    monkeypatch.setattr(campaigns, "institution", lambda *a: "inst")
    monkeypatch.setattr(campaigns, "authorize", Mock())
    with pytest.raises(HTTPException, match="campaign_exclusive_followup_required"):
        service.action(None, case.target["RecordId"], "activate", case.body)
    case.c.execute.assert_not_called()


def test_campaign_receipt_origin_is_distinct_but_still_requires_preflight(case, monkeypatch):
    from contextlib import contextmanager
    from app.institutional import campaigns
    @contextmanager
    def tx(*args, **kwargs):
        yield case.c, case.actor
    doc=json.loads(case.target["Document"])
    doc["followup_origin"]="delivered_campaign"
    case.target["Document"]=json.dumps(doc)
    service=campaigns.Campaigns(None)
    monkeypatch.setattr(service,"tx",tx)
    monkeypatch.setattr(campaigns,"replay",lambda *a:("digest",None))
    monkeypatch.setattr(campaigns,"get",lambda *a:case.target)
    monkeypatch.setattr(campaigns,"rows",lambda *a:[case.source])
    monkeypatch.setattr(campaigns,"one",lambda *a:None)
    monkeypatch.setattr(campaigns,"institution",lambda *a:"inst")
    monkeypatch.setattr(campaigns,"authorize",Mock())
    with pytest.raises(HTTPException,match="campaign_preflight_required"):
        service.action(None,case.target["RecordId"],"activate",case.body)
    case.c.execute.assert_not_called()


def test_expiry_is_checked_at_send_eligibility_without_changing_consent(case, monkeypatch):
    from app.institutional import campaigns, prospect_source_status, siie_classification, contact_preference
    from app.institutional.campaign_models import scheduled
    doc = json.loads(case.target["Document"])
    boundary = scheduled(doc["expires_local"], doc["timezone"])
    person = dict(CanonicalContactId="contact", ContactId="contact", IntegrationId=doc["integration_id"],
                  ControlMode="ai", ConversationState="open", IncomingCount=1, LastIncomingAt=case.moment)
    monkeypatch.setattr(prospect_source_status, "promotion_exclusion", lambda *a: None)
    monkeypatch.setattr(siie_classification, "blocked", lambda *a: False)
    monkeypatch.setattr(contact_preference, "blocked", lambda *a: False)
    monkeypatch.setattr(campaigns, "marketing_allowed", lambda *a: True)
    monkeypatch.setattr(campaigns, "filters_for", lambda *a: [])
    monkeypatch.setattr(campaigns, "now", lambda: boundary - timedelta(seconds=1))
    assert campaigns.reasons(None, SimpleNamespace(postgres_deployment=False), doc, person) == []
    monkeypatch.setattr(campaigns, "now", lambda: boundary)
    assert campaigns.reasons(None, SimpleNamespace(postgres_deployment=False), doc, person) == ["campaign_followup_expired"]


def test_negative_program_filter_and_no_advanced_group():
    assert not matches({"ProgramId": 8}, Conditions(excluded_program_ids=[8]).model_dump(mode="json"))
    assert matches({"ProgramId": 10}, {"excluded_program_ids": [8]})
    assert f.silence({"followup_only": True, "exit_on_response": True})
    assert not f.silence({"followup_only": True, "exit_on_response": True, "entry_conditions": {"followup_states": ["form_sent"]}})


def test_sql_translates_and_parses_for_deployed_postgres(case):
    f.replace(case.c, None, case.target, case.actor, case.body)
    for sql in case.queries + [v.args[0] for v in case.c.execute.call_args_list]:
        parse_sql(postgres_sql(sql, layout()["tables"]).replace("%s", "NULL"))


def test_cross_flow_enrollment_fence_prevents_new_work(monkeypatch):
    doc = Flow(integration_id=uuid4(), followup_only=True, quiet_hours={"enabled": True},
               steps=[{"kind": "wait", "wait_minutes": 1}]).model_dump(mode="json")
    record = dict(RecordId=str(uuid4()), Kind="flow", State="active", Document=json.dumps(doc))
    person = dict(CanonicalContactId=str(uuid4()))
    monkeypatch.setattr(runtime, "institution", lambda s: "inst")
    monkeypatch.setattr(runtime, "authority", lambda *a: None)
    monkeypatch.setattr(runtime, "person", lambda *a: person)
    monkeypatch.setattr(runtime, "reasons", lambda *a: [])
    captured = []
    def one(c, sql, *args):
        captured.append(sql)
        return {"EnrollmentId": str(uuid4())} if "e.FlowId<>?" in sql else None
    monkeypatch.setattr(runtime, "one", one)
    c = Mock()
    result = runtime.enroll(c, None, record, str(uuid4()), "new-signal")
    assert result["reason"] == "campaign_other_silence_followup" and not result["enrolled"]
    c.execute.assert_not_called()
    for sql in captured:
        from app.institutional.operations_policy import layout as all_layout
        parse_sql(postgres_sql(sql, all_layout()["tables"]).replace("%s", "NULL"))


def test_case_flow_prevents_duplicate_normal_and_meta_enrollments(monkeypatch):
    doc=Flow(integration_id=uuid4(),followup_only=True,entry_conditions={"followup_states":["form_sent"]},
             quiet_hours={"enabled":True},steps=[{"kind":"wait","wait_minutes":1}]).model_dump(mode="json")
    record=dict(RecordId=str(uuid4()),Kind="flow",State="active",Document=json.dumps(doc))
    p=dict(CanonicalContactId=str(uuid4()))
    monkeypatch.setattr(runtime,"institution",lambda _:"inst")
    monkeypatch.setattr(runtime,"authority",lambda *_:None)
    monkeypatch.setattr(runtime,"person",lambda *_:p)
    monkeypatch.setattr(runtime,"reasons",lambda *_:[])
    queries=[]
    def read(c,sql,*args):
        queries.append(sql)
        assert sql.count("?")==len(args)
        from app.institutional.operations_policy import layout as all_layout
        translated=postgres_sql(sql,all_layout()["tables"])
        parse_sql(translated.replace("%s","NULL"))
        if "e.FlowId<>?" in sql:
            assert "followup_states[0]" in sql and "followup_states[3]" in sql
            assert "uncertain" in sql and json.loads(args[4])==["form_sent"]
            return {"EnrollmentId":str(uuid4())}
        return None
    monkeypatch.setattr(runtime,"one",read)
    cursor=Mock()
    result=runtime.enroll(cursor,None,record,str(uuid4()),"event")
    assert result["reason"]=="campaign_other_case_followup"
    cursor.execute.assert_not_called()
