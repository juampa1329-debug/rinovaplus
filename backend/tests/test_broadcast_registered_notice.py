import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.institutional import broadcast_registered_notice as notice
from app.institutional.broadcast_models import CampaignWrite


def fixture():
    contact = str(uuid4())
    doc = {"purpose": notice.PURPOSE, "filters": {"audience_mode": "contacts", "contact_ids": [contact]}}
    template = {"Name": notice.TEMPLATE, "Category": "MARKETING", "Language": "es"}
    person = {"ContactId": contact, "Name": "Camila", "Stage": "Inscripción", "CustomValues": json.dumps({
        "pre_estado": "Pendiente de calificación | Inscrito según origen",
        "pre_origen": "Anterior.xlsx | Inscritos Pre icfes.xlsx", "pre_programas": "PRE-ICFES Alta Competencia",
    })}
    return doc, template, person


def test_only_registered_source_and_dated_template_fit_the_notice():
    doc, template, person = fixture()
    assert notice.exclusion(doc, template, person, {}, now=datetime(2026, 12, 17, 23, tzinfo=timezone.utc)) is None
    assert notice.exclusion(doc, template, person, {}, now=notice.EXPIRES) == "registered_notice_expired"
    for field, value in [("Name", "cbn_preicfes_promocion_juan_pablo_v1"), ("Category", "UTILITY"), ("Language", "en")]:
        assert notice.exclusion(doc, {**template, field: value}, person, {}) == "registered_notice_template_required"
    assert notice.exclusion(doc, None, person, {}) == "registered_notice_template_required"


@pytest.mark.parametrize("change", [
    {"Stage": "Matriculado"},
    {"CustomValues": '{"pre_estado":"Matriculado según origen | Inscrito según origen"}'},
])
def test_confirmed_enrollment_and_reported_payment_stay_out(change):
    doc, template, person = fixture()
    assert notice.exclusion(doc, template, {**person, **change}, {}, now=datetime(2026, 12, 16, tzinfo=timezone.utc)) == "registered_notice_payment_review_or_enrolled"
    assert notice.exclusion(doc, template, person, {"state": "payment_reported"}, now=datetime(2026, 12, 16, tzinfo=timezone.utc)) == "registered_notice_payment_review_or_enrolled"


def test_scope_cannot_become_a_segment_or_change_registered_stage():
    doc, _, _ = fixture()
    body = dict(operation_id=uuid4(), reason="Aviso autorizado", name="Volante", integration_id=uuid4(), template_id=uuid4(), template_version=1, **doc)
    assert CampaignWrite(**body).purpose == notice.PURPOSE
    for change in [{"filters": {"audience_mode": "segment"}}, {"sent_stage": "Seguimiento"}, {"filters": {"audience_mode": "contacts", "contact_ids": [str(uuid4()) for _ in range(101)]}}]:
        with pytest.raises(ValidationError):
            CampaignWrite(**{**body, **change})


@pytest.mark.parametrize("state", ["Pendiente de calificación", "Inscrito según origen | Negociación no aceptada"])
def test_acquisition_and_declined_sources_are_not_registration_notices(state):
    doc, template, person = fixture()
    values = json.loads(person["CustomValues"])
    values["pre_estado"] = state
    person["CustomValues"] = json.dumps(values)
    assert notice.exclusion(doc, template, person, {}, now=datetime(2026, 12, 16, tzinfo=timezone.utc)) == "registered_notice_source_required"


@pytest.mark.parametrize("blocked", ["no_contact", "human_control", "marketing_consent_required", "registered_notice_prior_effect", "registered_notice_payment_review_or_enrolled", "none"])
def test_live_audience_keeps_optout_human_consent_payment_and_cross_campaign_dedupe(monkeypatch, blocked):
    from app.institutional import broadcasts, campaigns, commercial_followup, contact_preference, siie_classification
    from app.modules.crm_configuration.application import service

    doc, template, person = fixture()
    account = dict(IntegrationId=str(uuid4()), Channel="whatsapp", RequestedStatus="connected", VerifiedStatus="verified", ApplicationState="active")
    person.update(IdentityId=str(uuid4()), ConversationId=str(uuid4()), ExternalId="573000000000", ConversationState="open", ControlMode="human" if blocked == "human_control" else "ai", LastIncomingAt=None, Program="PRE-ICFES", Schedule="", Type="Preinscrito", City="")
    settings = SimpleNamespace(ticket={"version": "cbn-institutional-operations-p11-v1"}, postgres_deployment=True)
    monkeypatch.setattr(notice, "EXPIRES", datetime(2100, 1, 1, tzinfo=timezone.utc))
    monkeypatch.setattr(notice, "prior_effects", lambda *a: {person["ContactId"]} if blocked == "registered_notice_prior_effect" else set())
    monkeypatch.setattr(service, "read_configuration", lambda *a, **k: (SimpleNamespace(fields=[]), None))
    monkeypatch.setattr(broadcasts, "account", lambda *a: account)
    monkeypatch.setattr(broadcasts.templates, "approved", lambda *a, **k: template)
    monkeypatch.setattr(broadcasts.templates, "parameters", lambda *a, **k: ({}, "Aviso del volante"))
    monkeypatch.setattr(broadcasts, "enabled", lambda *a: True)
    monkeypatch.setattr(broadcasts, "institution", lambda *a: "institution")
    monkeypatch.setattr(broadcasts, "rows", lambda *a: [])
    monkeypatch.setattr(broadcasts, "candidate_rows", lambda *a: [person])
    grant = dict(IntegrationId=account["IntegrationId"], State="granted", ExpiresAt=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=1))
    monkeypatch.setattr(broadcasts, "consent", lambda *a: None if blocked == "marketing_consent_required" else grant)
    monkeypatch.setattr(campaigns, "marketing_allowed", lambda *a: blocked != "marketing_consent_required")
    monkeypatch.setattr(siie_classification, "promotion_exclusions", lambda *a: ({person["ContactId"]}, set()))
    monkeypatch.setattr(contact_preference, "blocked_contacts", lambda *a: {person["ContactId"]} if blocked == "no_contact" else set())
    monkeypatch.setattr(commercial_followup, "progress_map", lambda *a: {person["ContactId"]: {"state": "payment_reported" if blocked == "registered_notice_payment_review_or_enrolled" else "form_reported_complete"}})
    campaign = dict(CampaignId=str(uuid4()), TemplateId=str(uuid4()), IntegrationId=account["IntegrationId"], Name="Volante", Document=json.dumps(doc))
    result = broadcasts.preview(None, settings, campaign)
    assert result["counts"]["eligible"] == int(blocked == "none")
    if blocked != "none":
        assert blocked in result["items"][0]["reasons"]
    campaign["Document"] = json.dumps({**doc, "purpose": "promotion"})
    result = broadcasts.preview(None, settings, campaign)
    assert result["counts"]["eligible"] == 0
    assert "source_enrolled_no_promotions" in result["items"][0]["reasons"]
    assert "siie_registered_no_promotions" in result["items"][0]["reasons"]


def test_prior_effect_query_is_scoped_portable_and_keeps_uncertain_work(monkeypatch):
    from app.institutional import db
    from app.institutional.postgres_dialect import postgres_sql
    from pglast import parse_sql

    contact, template_id = str(uuid4()), str(uuid4())
    captured = []
    monkeypatch.setattr(db, "institution", lambda s: "institution")
    monkeypatch.setattr(db, "rows", lambda c, sql, *args: captured.append((sql, args)) or [{"ContactId": contact}])
    assert notice.prior_effects(None, None, template_id, [contact]) == {contact}
    sql, args = captured[0]
    assert args == ("institution", template_id, json.dumps([contact]))
    assert "q.ExternalId IS NOT NULL" in sql and "'sending','uncertain'" in sql
    translated = postgres_sql(sql, {name: "dbo." + name.split(".")[-1].lower() for name in ["crm_broadcast7.Recipient", "crm_broadcast7.Campaign", "crm_broadcast7.Attempt", "crm_channels2.SendJob", "crm_workspace.Merge"]})
    parse_sql(translated.replace("%s", "NULL"))


def test_dispatch_excludes_only_its_own_unaccepted_sending_job_from_prior_effects(monkeypatch):
    from app.institutional import db
    from app.institutional.postgres_dialect import postgres_sql
    from pglast import parse_sql
    captured = []
    monkeypatch.setattr(db, "institution", lambda _: "institution")
    monkeypatch.setattr(db, "rows", lambda c, sql, *args: captured.append((sql, args)) or [])
    own = str(uuid4())
    notice.prior_effects(None, None, "template", ["contact"], sending_queue=own)
    sql, args = captured.pop()
    assert args == ("institution", "template", json.dumps(["contact"]), own)
    assert "q.QueueId<>? OR q.ExternalId IS NOT NULL OR q.State<>'sending'" in sql
    assert "q.State IN('sending','uncertain')" in sql
    parse_sql(postgres_sql(sql, {name:"dbo."+name.split('.')[-1].lower() for name in ["crm_broadcast7.Recipient","crm_broadcast7.Campaign","crm_broadcast7.Attempt","crm_channels2.SendJob","crm_workspace.Merge"]}).replace("%s","NULL"))


def test_dispatch_rejects_foreign_queue_before_relaxing_own_sending_guard(monkeypatch):
    from fastapi import HTTPException
    from app.institutional import broadcast_dispatch as dispatch
    campaign = dict(CampaignId="campaign", State="running", ScheduledAt=None, Epoch=1, Revision=1, IntegrationId="account")
    monkeypatch.setattr(dispatch, "current", lambda *a: campaign)
    monkeypatch.setattr(dispatch, "authority", lambda *a: {})
    monkeypatch.setattr(dispatch, "audience", lambda *a, **k: pytest.fail("foreign queue must never reach audience"))
    recipient = dict(CampaignId="campaign", CampaignEpoch=1, CampaignRevision=1, IdentityId="identity", CurrentQueueId="own")
    with pytest.raises(HTTPException) as error:
        dispatch.check(None, SimpleNamespace(ticket={}), recipient, queue=dict(QueueId="foreign",IdentityId="identity",IntegrationId="account"))
    assert error.value.detail == "broadcast_queue_identity_mismatch"
