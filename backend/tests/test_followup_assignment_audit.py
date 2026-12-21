"""Diagnosis must expose real reasons without changing any eligibility or writes."""
import json
from contextlib import nullcontext
from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi import FastAPI, HTTPException
from app.institutional import followup_assignment as assignment, followup_assignment_audit as audit
from app.institutional import broadcast_templates as meta, campaign_sources
from test_followup_assignment import case as case


def test_diagnostics_preserve_frozen_approval_and_explain_valid_flow(case):
    plain, _, _ = assignment.plan(None, None, case.target, case.expires, case.identity, case.available)
    trace = {}
    explained, _, _ = assignment.plan(None, None, case.target, case.expires, case.identity, case.available, diagnostics=trace)
    assert plain == explained
    assert trace["eligible_flows"] == 1 and trace["flows"][0]["reason"] == "eligible"
    assert trace["incoming"] == case.incoming and trace["outgoing"] == case.outgoing
    assert "flows" not in explained and "source" not in explained


@pytest.mark.parametrize("blocked", ["sender_scope", "meta"])
def test_no_unique_flow_explains_actual_rejection_without_loosening_it(case, monkeypatch, blocked):
    trace = {}
    if blocked == "sender_scope":
        case.p["IntegrationId"] = str(uuid4())
        monkeypatch.setattr(campaign_sources, "resolve", Mock(side_effect=HTTPException(409, "campaign_source_account_not_reviewed")))
        expected = "campaign_source_account_not_reviewed"
    else:
        monkeypatch.setattr(meta, "latest", lambda *_: dict(ProviderStatus="PENDING", Paused=False, Origin="provider"))
        expected = "meta_template_not_ready"
    with pytest.raises(HTTPException) as error:
        assignment.plan(None, None, case.target, case.expires, case.identity, case.available, diagnostics=trace)
    assert error.value.detail == "followup_assignment_unique_approved_flow_required"
    assert trace["eligible_flows"] == 0 and trace["flows"][0]["reason"] == expected


@pytest.mark.parametrize("state,step,phase", [("waiting",0,"8h"),("waiting",1,"36h"),("queued",2,"36h"),("paused",3,"60h"),("uncertain",4,"60h"),("completed",5,None),("cancelled",0,None),("failed",2,None)])
def test_journey_uses_immutable_version_and_separates_finished_from_due_lists(case, monkeypatch, state, step, phase):
    def rows(c, sql, *args):
        case.validate(sql, args)
        assert "v.VersionNo=e.VersionNo" in sql and "v.Kind IN('flow','campaign')" in sql
        return [dict(EnrollmentId=str(uuid4()), State=state, StepIndex=step, DueAt=case.moment,
                     LastReason=None, VersionNo=3, Name="Synthetic follow-up", Document=json.dumps(case.doc))]
    monkeypatch.setattr(audit.db, "rows", rows)
    values, truncated = audit.journeys(None, None, case.contact)
    assert values[0]["phase"] == phase and not truncated
    assert bool(values[0]["next_due_at"]) is (phase is not None)


def test_registered_scope_excludes_same_original_identity_even_if_latest_output_changes(case, monkeypatch):
    def rows(c, sql, *args):
        case.validate(sql, args)
        assert "JSON_VALUE(Document,'$.cohort')=?" in sql
        return [dict(Document=json.dumps(dict(items=[dict(source_identity=case.identity, canonical_contact=case.contact)])))]
    monkeypatch.setattr(audit.db, "rows", rows)
    assert audit.registered_sources(None, None, case.target, str(uuid4())) == ({case.identity}, {case.contact})


def test_inspection_returns_only_bounded_message_quotes_and_current_business_context(case, monkeypatch):
    monkeypatch.setattr(audit, "journeys", lambda *_: ([], False))
    case.incoming["Body"] = "¿Qué horarios tienen?" + "x" * 700
    row = audit.inspect(None, None, case.target, case.expires, case.identity, case.available)
    assert row["reason"] == "eligible" and row["contact_id"] == case.contact
    assert len(row["incoming"]["text"]) == 500 and not row["no_contact"]
    assert row["proposed"]["step"] == 4 and row["eligible_flows"] == 1


def test_audit_page_excludes_registered_routes_and_never_calls_a_writer(case, monkeypatch):
    other = str(uuid4()); cursor = Mock()
    monkeypatch.setattr(audit, "transaction", lambda *args, **kwargs: nullcontext(cursor))
    authorize = Mock(); monkeypatch.setattr(audit, "authorize", authorize)
    monkeypatch.setattr(audit, "registered_sources", lambda *_: ({case.identity}, {case.contact}))
    monkeypatch.setattr(assignment, "candidates", lambda *_: [dict(IdentityId=case.identity,CanonicalContactId=case.contact), dict(IdentityId=str(uuid4()),CanonicalContactId=case.contact), dict(IdentityId=other,CanonicalContactId=str(uuid4()))])
    monkeypatch.setattr(assignment, "flows", lambda *_: [])
    inspect = Mock(return_value=dict(identity_id=other, reason="followup_assignment_reply_pending"))
    monkeypatch.setattr(audit, "inspect", inspect)
    app = FastAPI(); audit.install(app, None)
    endpoint = next(r.endpoint for r in app.routes if getattr(r,"path","").endswith("/audit"))
    page = endpoint(case.target, assignment.db.utc(case.expires), str(uuid4()))
    assert page["read_only"] and page["scanned"] == 3 and page["skipped_registered"] == 2
    assert page["items"][0]["identity_id"] == other and page["next_cursor"] is None
    inspect.assert_called_once(); cursor.execute.assert_not_called()
    assert [c.args[-1] for c in authorize.call_args_list] == ["crm.read", "inbox.read", "campaigns.manage"]


def test_inbox_permission_is_required_before_loading_any_message(case, monkeypatch):
    cursor = Mock(); monkeypatch.setattr(audit,"transaction",lambda *a,**kw:nullcontext(cursor))
    def authorize(c, s, actor, action):
        if action == "inbox.read": raise HTTPException(403,"forbidden")
    monkeypatch.setattr(audit,"authorize",authorize)
    read = Mock();monkeypatch.setattr(audit,"registered_sources",read)
    app=FastAPI();audit.install(app,None)
    endpoint=next(r.endpoint for r in app.routes if getattr(r,"path","").endswith("/audit"))
    with pytest.raises(HTTPException):endpoint(case.target,assignment.db.utc(case.expires))
    read.assert_not_called();cursor.execute.assert_not_called()


@pytest.mark.parametrize("text,kind",[("Buenos días","saludo"),("Muchas gracias","agradecimiento_confirmacion"),("¿Cuánto es la cuota?","costos_pago"),("Ya diligencié el formulario","formulario_inscripcion"),("¿Qué horarios tienen?","programa_horarios"),("","sin_texto")])
def test_message_categories_are_descriptive_not_progress_writes(text,kind):
    assert audit.message_type(text)==kind
