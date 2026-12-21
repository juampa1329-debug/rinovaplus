import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.institutional import broadcast_interest_selection as selection
from app.institutional.broadcast_models import CampaignWrite


def fixture():
    contact = str(uuid4())
    doc = dict(purpose=selection.PURPOSE, filters=dict(audience_mode="contacts", contact_ids=[contact]))
    template = dict(Name=selection.TEMPLATE, Category="MARKETING", Language="es")
    person = dict(ContactId=contact, Name="Camila", Stage="Seguimiento", CustomValues=json.dumps({"pre_programas": "Inglés | Turismo"}))
    return doc, template, person


def test_orientation_scope_keeps_current_stage_and_requires_explicit_people():
    doc, _, _ = fixture()
    base = dict(operation_id=uuid4(), reason="Orientación solicitada", name="Orientación", integration_id=uuid4(), template_id=uuid4(), template_version=1, **doc)
    assert CampaignWrite(**base).purpose == selection.PURPOSE
    for change in [dict(sent_stage="Seguimiento"), dict(filters=dict(audience_mode="segment")), dict(filters=dict(audience_mode="contacts", contact_ids=[str(uuid4()) for _ in range(501)]))]:
        with pytest.raises(ValidationError):
            CampaignWrite(**{**base, **change})


def test_only_joint_marketing_template_and_multiple_declared_interests_fit():
    doc, template, person = fixture()
    assert selection.exclusion(doc, template, person) is None
    for field, value in [("Name", "degree_offer"), ("Category", "UTILITY"), ("Language", "en")]:
        assert selection.exclusion(doc, {**template, field: value}, person) == "interest_selection_template_required"
    assert selection.exclusion(doc, template, {**person, "CustomValues": "{}", "Interests": "Inglés"}) == "interest_selection_multiple_interests_required"


@pytest.mark.parametrize("blocked", ["none", "no_contact", "human_control", "marketing_consent_required", "interest_selection_prior_effect", "commercial_progress_requires_case_followup", "siie_registered_no_promotions"])
def test_joint_invitation_does_not_relax_existing_guards_or_repeat_prior_effect(monkeypatch, blocked):
    from app.institutional import broadcasts, broadcast_registered_notice, campaigns, commercial_followup, contact_preference, siie_classification
    from app.modules.crm_configuration.application import service
    doc, template, person = fixture()
    channel = dict(IntegrationId=str(uuid4()), Channel="whatsapp", RequestedStatus="connected", VerifiedStatus="verified", ApplicationState="active")
    person.update(IdentityId=str(uuid4()), ConversationId=str(uuid4()), ExternalId="573000000000", ConversationState="open", ControlMode="human" if blocked == "human_control" else "ai", LastIncomingAt=None, Program="Inglés", Schedule="", Type="Preinscrito", City="")
    settings = SimpleNamespace(ticket={"version": "cbn-institutional-operations-p11-v1"}, postgres_deployment=True)
    called = []
    def previous(*args, **kwargs):
        called.append(kwargs)
        return {person["ContactId"]} if blocked == "interest_selection_prior_effect" else set()
    monkeypatch.setattr(broadcast_registered_notice, "prior_effects", previous)
    monkeypatch.setattr(service, "read_configuration", lambda *a, **k: (SimpleNamespace(fields=[]), None))
    monkeypatch.setattr(broadcasts, "account", lambda *a: channel)
    monkeypatch.setattr(broadcasts.templates, "approved", lambda *a, **k: template)
    monkeypatch.setattr(broadcasts.templates, "parameters", lambda *a, **k: ({}, "¿Qué programa deseas continuar?"))
    monkeypatch.setattr(broadcasts, "enabled", lambda *a: True)
    monkeypatch.setattr(broadcasts, "institution", lambda *a: "institution")
    monkeypatch.setattr(broadcasts, "rows", lambda *a: [])
    monkeypatch.setattr(broadcasts, "candidate_rows", lambda *a, **k: [person])
    grant = dict(IntegrationId=channel["IntegrationId"], State="granted", ExpiresAt=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=1))
    monkeypatch.setattr(broadcasts, "consent", lambda *a: None if blocked == "marketing_consent_required" else grant)
    monkeypatch.setattr(campaigns, "marketing_allowed", lambda *a: blocked != "marketing_consent_required")
    monkeypatch.setattr(siie_classification, "promotion_exclusions", lambda *a: ({person["ContactId"]} if blocked == "siie_registered_no_promotions" else set(), set()))
    monkeypatch.setattr(contact_preference, "blocked_contacts", lambda *a: {person["ContactId"]} if blocked == "no_contact" else set())
    monkeypatch.setattr(commercial_followup, "progress_map", lambda *a: {person["ContactId"]: {"state": "form_sent"}} if blocked == "commercial_progress_requires_case_followup" else {})
    campaign = dict(CampaignId=str(uuid4()), TemplateId=str(uuid4()), IntegrationId=channel["IntegrationId"], Name="Orientación", Document=json.dumps(doc))
    found, _ = broadcasts.audience(None, settings, campaign, sending_queue="own-reviewed-queue")
    assert found[0]["eligible"] == (blocked == "none")
    assert called == [dict(sending_queue="own-reviewed-queue")]
    if blocked != "none":
        assert blocked in found[0]["reasons"]


def test_a_comparison_is_not_an_original_degree_offer_for_automatic_silence_followups():
    from app.institutional.campaign_inactivity import delivery_sql
    from app.institutional.postgres_dialect import postgres_sql
    from pglast import parse_sql
    sql = "SELECT q.QueueId FROM crm_channels2.SendJob q WHERE 1=1 " + delivery_sql()
    assert "<>'interest_selection'" in sql
    assert "COALESCE(JSON_VALUE(b.Document,'$.purpose'),'promotion')" in sql
    tables = ["crm_channels2.SendJob", "crm_broadcast7.Attempt", "crm_broadcast7.Recipient", "crm_broadcast7.Campaign", "crm_campaign8.Step"]
    parse_sql(postgres_sql(sql, {name: "dbo." + name.split(".")[-1].lower() for name in tables}).replace("%s", "NULL"))
