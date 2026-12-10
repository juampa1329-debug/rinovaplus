"""Synthetic intake replay, environment fencing and CRM transaction checks."""

import copy
import json
from contextlib import contextmanager
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.institutional import siie_applicant_crm as crm
from app.institutional import siie_records as records
from app.institutional.db import audit as audit_contract
import test_siie_registration as fixtures

settings = fixtures.settings
projection_db = fixtures.projection_db


def incoming(index=1, **changes):
    return {
        "metadata": {
            "environment": "production",
            "event_id": str(uuid4()),
            "applicant_id": index,
        },
        "private": {
            "occurred_at": "2026-12-09T15:39:00Z",
            "data": {
                "Id_Aspirante": index,
                "TipoId": 6,
                "Id_DocAspirante": f"SYNTHETIC{index}",
                "NombreAspirante": "PERSONA DE ENSAYO",
                "PrimerApellido": None,
                "SegundoApellido": "",
                "Celular": f"300000{index:04}",
                "Telefono": None,
                "Mail": "synthetic@example.invalid",
                "Id_Periodo": 9,
                "Id_PrgOfrecido": 21,
                **changes,
            },
        },
    }


@pytest.fixture
def local(settings, projection_db, monkeypatch):
    from app.institutional import (
        db,
        siie_webhook,
        workspace,
        campaigns,
        campaign_runtime,
        contact_preference,
    )
    from app.institutional import broadcast_prospects, commercial_followup

    monkeypatch.setattr(commercial_followup, "read", lambda *a: ({}, 0))
    from app.modules.crm_configuration.application import service

    database, cursor = projection_db
    database.executescript("""
      ATTACH ':memory:' AS crm_channels2; ATTACH ':memory:' AS crm_channels;
      ATTACH ':memory:' AS crm_campaign8; ATTACH ':memory:' AS crm_broadcast7;
      CREATE TABLE crm_channels2.ExternalIdentity(InstitutionId TEXT,IdentityId TEXT PRIMARY KEY,IntegrationId TEXT,ExternalId TEXT,ContactId TEXT,ConversationId TEXT,CreatedAt TEXT);
      CREATE TABLE crm.Message(MessageId TEXT,ConversationId TEXT);
      CREATE TABLE crm_channels.ConversationControl(ConversationId TEXT,Epoch INT);
      CREATE TABLE crm_campaign8.Enrollment(InstitutionId TEXT,EnrollmentId TEXT,EntryKey TEXT,CanonicalContactId TEXT,ContactId TEXT,State TEXT,CreatedAt TEXT);
      CREATE TABLE crm_channels2.SendJob(InstitutionId TEXT,QueueId TEXT,State TEXT);
      CREATE TABLE crm_broadcast7.Campaign(InstitutionId TEXT,CampaignId TEXT,State TEXT);
      CREATE TABLE crm_broadcast7.Recipient(InstitutionId TEXT,RecipientId TEXT,CampaignId TEXT,ContactId TEXT,CurrentQueueId TEXT);
      CREATE TABLE crm_broadcast7.Consent(InstitutionId TEXT,ConsentId TEXT,IntegrationId TEXT,IdentityId TEXT,VersionNo INT,State TEXT,Evidence TEXT,Origin TEXT,ExpiresAt TIMESTAMP,ActorId TEXT,OperationId TEXT,CreatedAt TEXT);
    """)
    monkeypatch.setenv("SIIE_BASE_URL", "https://siieplus.online/SIIEWEBPLUS/")
    monkeypatch.setenv("SIIE_API_HOSTS", "siieplus.online")
    monkeypatch.setattr(db, "audit", lambda *a, **k: None)
    monkeypatch.setattr(siie_webhook, "config", lambda *a: {"stage_key": "nuevo"})
    config = SimpleNamespace(
        stages=[SimpleNamespace(key="nuevo", label="Nuevo", active=True)],
        fields=[
            SimpleNamespace(key=k, active=True)
            for k in (
                "pre_import_ref",
                "pre_programas",
                "pre_canal",
                "pre_origen",
                "pre_estado",
                "correo_preinscripcion",
            )
        ],
    )
    monkeypatch.setattr(service, "read_configuration", lambda *a, **k: (config, 1))
    catalog = [{"program_id": 1, "name": "PROGRAMA DE ENSAYO", "schedule": "DIURNA"}]
    monkeypatch.setattr(crm, "programs", lambda *a: copy.deepcopy(catalog))
    source = {
        "program": "PROGRAMA DE ENSAYO",
        "native_program_id": 200,
        "schedule": "DIURNA",
    }
    monkeypatch.setattr(crm, "source_applicant", lambda *a: dict(source))

    def read_contact(c, contact):
        row = db.one(c, "SELECT * FROM crm.Contact WHERE ContactId=?", contact)
        if not row:
            raise HTTPException(404, "client_not_found")
        custom = json.loads(row["CustomValues"])
        if custom.get("_rinovaDeleted"):
            raise HTTPException(410, "contact_deleted")
        return {
            "id": contact,
            "phone": row["Phone"],
            "city": row["City"],
            "programId": row["ProgramId"],
            "program": row["Program"],
            "schedule": row["Schedule"],
            "stage": row["Stage"],
            "tags": row["Tags"],
            "notes": row["Notes"],
            "type": row["Type"],
            "name": row["Name"],
            "interests": row["Interests"],
            "customValues": custom,
        }

    monkeypatch.setattr(workspace, "read_contact", read_contact)
    monkeypatch.setattr(broadcast_prospects, "change_control", lambda *a: None)
    monkeypatch.setattr(contact_preference, "blocked", lambda *a: False)
    monkeypatch.setattr(broadcast_prospects, "prior_opt_out", lambda *a: False)
    flow = {
        "RecordId": str(uuid4()),
        "Document": json.dumps({"integration_id": str(uuid4())}),
    }
    monkeypatch.setattr(campaigns, "get", lambda *a: flow)

    def enroll(c, s, record, iid, key):
        run = str(uuid4())
        c.execute(
            "INSERT crm_campaign8.Enrollment(InstitutionId,EnrollmentId,EntryKey) VALUES(?,?,?)",
            db.institution(s),
            run,
            key,
        )
        return {"enrolled": True, "id": run}

    monkeypatch.setattr(campaign_runtime, "enroll", enroll)
    approved = {
        "revision": 1,
        "private": {
            "enabled": True,
            "flows": {"1": flow["RecordId"], "0": flow["RecordId"]},
            "evidence": "Declaración sintética del permiso de formulario",
            "actor": {"ActorId": str(uuid4())},
        },
    }
    monkeypatch.setattr(crm, "approved_policy", lambda *a: approved)

    @contextmanager
    def transaction(*args, **kwargs):
        try:
            yield cursor
            database.commit()
        except BaseException:
            database.rollback()
            raise

    monkeypatch.setattr(crm, "transaction", transaction)
    return database, cursor, source, approved, catalog


def save(cursor, settings, value):
    ref = str(uuid4())
    records.put(cursor, settings, "al", ref, value["metadata"], value["private"])
    return ref, records.get(cursor, settings, "al", ref)


def test_backfill_five_then_restart_does_not_recreate_people_or_journeys(
    settings, local
):
    database, c, _, _, _ = local
    refs = [save(c, settings, incoming(i))[0] for i in range(1, 6)]
    database.commit()
    assert crm.Worker(settings).once()
    assert database.execute("SELECT COUNT(*) FROM crm.Contact").fetchone()[0] == 5
    assert database.execute("SELECT COUNT(*) FROM crm.Conversation").fetchone()[0] == 5
    assert (
        database.execute("SELECT COUNT(*) FROM crm_campaign8.Enrollment").fetchone()[0]
        == 5
    )
    assert (
        database.execute("SELECT COUNT(*) FROM crm_broadcast7.Consent").fetchone()[0]
        == 5
    )
    assert database.execute("SELECT COUNT(*) FROM crm.Message").fetchone()[0] == 0
    assert all(
        records.get(c, settings, "al", ref)["metadata"]["intake_state"] == "completed"
        for ref in refs
    )
    assert not crm.Worker(settings).once()


def test_different_event_and_applicant_same_person_has_one_ficha_and_initial(
    settings, local
):
    database, c, source, approved, _ = local
    first = incoming()
    r1, link = save(c, settings, first)
    crm.project(c, settings, r1, link, source)
    crm.prepare_reply(c, settings, r1, records.get(c, settings, "al", r1), approved)
    second = incoming(
        2,
        Id_DocAspirante=first["private"]["data"]["Id_DocAspirante"],
        Celular="3000000001",
    )
    r2, link2 = save(c, settings, second)
    crm.project(c, settings, r2, link2, source)
    crm.prepare_reply(c, settings, r2, records.get(c, settings, "al", r2), approved)
    assert database.execute("SELECT COUNT(*) FROM crm.Contact").fetchone()[0] == 1
    assert (
        database.execute("SELECT COUNT(*) FROM crm_campaign8.Enrollment").fetchone()[0]
        == 1
    )


def test_second_program_keeps_one_ficha_and_preserves_human_name(settings, local):
    database, c, source, _, _ = local
    ref, link = save(c, settings, incoming())
    contact = crm.project(c, settings, ref, link, source)
    database.execute("UPDATE crm.Contact SET Name='NOMBRE HUMANO REVISADO'")
    other = incoming(2, Id_DocAspirante="SYNTHETIC1", Celular="3000000001")
    ref2, link2 = save(c, settings, other)
    crm.project(c, settings, ref2, link2, {**source, "program": "OTRO PROGRAMA"})
    assert database.execute(
        "SELECT Name,Interests FROM crm.Contact WHERE ContactId=?", (contact,)
    ).fetchone() == ("NOMBRE HUMANO REVISADO", "PROGRAMA DE ENSAYO | OTRO PROGRAMA")
    assert database.execute("SELECT COUNT(*) FROM crm.Contact").fetchone()[0] == 1


@pytest.mark.parametrize(
    "formatted", ["+57 300 0000001", "3000000001", "+573000000001"]
)
def test_shared_phone_never_silently_creates_second_profile(settings, local, formatted):
    database, c, source, _, _ = local
    database.execute(
        "INSERT INTO crm.Contact(ContactId,Name,Phone) VALUES(?,?,?)",
        (str(uuid4()), "OTRA PERSONA", formatted),
    )
    ref, link = save(c, settings, incoming())
    with pytest.raises(HTTPException, match="siie_applicant_existing_contact_review"):
        crm.project(c, settings, ref, link, source)
    assert database.execute("SELECT COUNT(*) FROM crm.Contact").fetchone()[0] == 1


def test_deleted_binding_cannot_be_reanimated(settings, local):
    database, c, source, _, _ = local
    ref, link = save(c, settings, incoming())
    crm.project(c, settings, ref, link, source)
    database.execute(
        "UPDATE crm.Contact SET CustomValues=?", (json.dumps({"_rinovaDeleted": True}),)
    )
    with pytest.raises(HTTPException, match="contact_deleted"):
        crm.project(c, settings, ref, records.get(c, settings, "al", ref), source)


def test_unknown_program_still_creates_ficha_and_uses_approved_general_reply(
    settings, local
):
    database, c, source, approved, _ = local
    ref, link = save(c, settings, incoming())
    crm.project(c, settings, ref, link, {**source, "program": "MASTERCLASS SINTETICA"})
    crm.prepare_reply(c, settings, ref, records.get(c, settings, "al", ref), approved)
    assert database.execute("SELECT ProgramId,Type FROM crm.Contact").fetchone() == (
        None,
        "Preinscrito",
    )
    assert (
        records.get(c, settings, "al", ref)["metadata"]["intake_state"] == "completed"
    )


@pytest.mark.parametrize("guard", ["revoked", "opt_out", "human"])
def test_permission_and_human_guards_stop_initial(settings, local, monkeypatch, guard):
    from app.institutional import broadcasts, broadcast_prospects, campaign_runtime

    database, c, source, approved, _ = local
    ref, link = save(c, settings, incoming())
    crm.project(c, settings, ref, link, source)
    if guard == "revoked":
        monkeypatch.setattr(broadcasts, "consent", lambda *a: {"State": "revoked"})
    elif guard == "opt_out":
        monkeypatch.setattr(broadcast_prospects, "prior_opt_out", lambda *a: True)
    else:
        monkeypatch.setattr(
            campaign_runtime,
            "enroll",
            lambda *a: {"enrolled": False, "reason": "human_control"},
        )
    database.commit()
    with pytest.raises(HTTPException):
        with crm.transaction(settings, True) as cursor:
            crm.prepare_reply(
                cursor,
                settings,
                ref,
                records.get(cursor, settings, "al", ref),
                approved,
            )
    assert (
        database.execute("SELECT COUNT(*) FROM crm_campaign8.Enrollment").fetchone()[0]
        == 0
    )
    assert (
        database.execute("SELECT COUNT(*) FROM crm_broadcast7.Consent").fetchone()[0]
        == 0
    )


def test_person_binding_is_scoped_by_environment(settings, monkeypatch):
    data = incoming()["private"]["data"]
    monkeypatch.setenv("SIIE_BASE_URL", "https://siie.test/SIIEWebPlusTest/")
    test = crm.person_id(settings, data)
    monkeypatch.setenv("SIIE_BASE_URL", "https://siie.test/SIIEWebPlus/")
    assert test != crm.person_id(settings, data)


def test_source_mismatched_offer_is_rejected(settings, monkeypatch):
    from app.institutional import siie_api

    monkeypatch.setattr(
        siie_api,
        "read",
        lambda *a: {
            "data": {
                "aspirante": {
                    "idOferta": 99,
                    "idPeriodoOferta": 9,
                    "programa": "ENSAYO",
                }
            }
        },
    )
    with pytest.raises(HTTPException, match="siie_applicant_source_mismatch"):
        crm.source_applicant(incoming()["private"]["data"])


def test_duplicate_catalog_names_require_unique_schedule(settings, local):
    _, _, _, _, catalog = local
    catalog.extend(
        [{"program_id": 2, "name": "PROGRAMA DE ENSAYO", "schedule": "NOCTURNA"}]
    )
    assert (
        crm.matched_program(
            None, settings, {"program": "PROGRAMA DE ENSAYO", "schedule": "NOCTURNA"}
        )["program_id"]
        == 2
    )
    assert (
        crm.matched_program(
            None, settings, {"program": "PROGRAMA DE ENSAYO", "schedule": ""}
        )
        is None
    )


def test_disabled_or_test_policy_never_processes(settings, monkeypatch):
    from app.institutional import siie_applicant_webhook

    monkeypatch.setattr(crm, "policy", lambda *a: {"private": {"enabled": False}})
    monkeypatch.setattr(
        siie_applicant_webhook, "active_environment", lambda: "production"
    )
    with pytest.raises(HTTPException, match="siie_applicant_intake_disabled"):
        crm.approved_policy(None, settings)
    monkeypatch.setattr(crm, "policy", lambda *a: {"private": {"enabled": True}})
    monkeypatch.setattr(siie_applicant_webhook, "active_environment", lambda: "test")
    with pytest.raises(HTTPException, match="siie_applicant_intake_disabled"):
        crm.approved_policy(None, settings)


def test_policy_change_fences_already_prepared_flow(settings, local, monkeypatch):
    _, _, _, approved, _ = local
    monkeypatch.setattr(crm, "approved_policy", lambda *a: approved)
    unrelated = {
        "RecordId": str(uuid4()),
        "Document": json.dumps({"description": crm.VERSION + ":scope"}),
    }
    with pytest.raises(HTTPException, match="siie_applicant_intake_policy_changed"):
        crm.guard_flow(None, settings, unrelated)
    crm.guard_flow(None, settings, {"RecordId": str(uuid4()), "Document": "{}"})


def test_activation_creates_scoped_active_flows_once_with_real_versions(
    settings, local, monkeypatch
):
    from app.institutional import campaigns, db, siie_environment

    database, c, _, _, _ = local
    database.executescript("""
      CREATE TABLE crm_campaign8.Record(InstitutionId TEXT,RecordId TEXT,Kind TEXT,Name TEXT,State TEXT,Revision INT,CurrentVersion INT,Epoch INT,Document TEXT,ActorId TEXT,ActorAuthVersion INT,ActorSessionId TEXT,ApprovedAt TEXT,UpdatedAt TEXT);
      CREATE TABLE crm_campaign8.Version(InstitutionId TEXT,RecordId TEXT,VersionNo INT,Kind TEXT,Name TEXT,Document TEXT,Reason TEXT,ActorId TEXT,OperationId TEXT);
    """)
    prior = {}
    monkeypatch.setattr(
        db, "replay", lambda c, s, actor, op, *a: ("synthetic-digest", prior.get(op))
    )
    monkeypatch.setattr(
        db,
        "record_operation",
        lambda c, s, actor, op, action, resource, digest, result: prior.update(
            {op: result}
        ),
    )
    monkeypatch.setattr(campaigns, "audit", lambda *a, **k: None)
    monkeypatch.setattr(
        campaigns,
        "get",
        lambda c, s, key: db.one(
            c,
            "SELECT * FROM crm_campaign8.Record WHERE InstitutionId=? AND RecordId=?",
            db.institution(s),
            key,
        ),
    )
    monkeypatch.setattr(campaigns, "issues", lambda *a, **k: [])
    source = {"id": "synthetic-preset", "revision": 7}
    monkeypatch.setattr(crm, "presets", lambda *a: [source])
    native = {
        "IntegrationId": str(uuid4()),
        "TemplateId": str(uuid4()),
        "TemplateVersion": 7,
        "Document": json.dumps(
            {
                "variables": {
                    "body.1": {"source": "customer_first_name"},
                    "body.2": {"source": "program"},
                }
            }
        ),
    }
    monkeypatch.setattr(crm, "preset_source", lambda *a: native)
    actor = {"UserId": str(uuid4()), "SessionId": str(uuid4()), "AuthVersion": 2}
    body = crm.Configuration(
        operation_id=str(uuid4()),
        reason="Activación sintética autorizada",
        enabled=True,
        reviewed=True,
        form_permission_confirmed=True,
        evidence="Permiso de formulario declarado",
        environment=siie_environment.current().document(),
        bindings=[
            {"program_id": p, "campaign_id": source["id"], "campaign_revision": 7}
            for p in (0, 1)
        ],
    )
    first = crm.configure(c, settings, body, actor)
    assert first == crm.configure(c, settings, body, actor)
    assert (
        database.execute(
            "SELECT COUNT(*) FROM crm_campaign8.Record WHERE State='active'"
        ).fetchone()[0]
        == 4
    )
    assert (
        database.execute("SELECT COUNT(*) FROM crm_campaign8.Version").fetchone()[0]
        == 4
    )
    docs = [
        json.loads(v[0])
        for v in database.execute("SELECT Document FROM crm_campaign8.Record")
    ]
    assert {d["steps"][0]["variables"]["body.2"]["source"] for d in docs} == {
        "literal",
        "program",
    }
    assert sum(d["followup_only"] for d in docs) == 2
    assert all(
        d["entry_conditions"]["followup_states"] == ["information_requested"]
        for d in docs
        if d["followup_only"]
    )
    saved = records.get(c, settings, "ac", crm.policy_id(settings))
    assert saved["private"]["actor"]["ActorSessionId"] == actor["SessionId"]
    assert saved["private"]["evidence"] == body.evidence
    stale = body.model_copy(update={"operation_id": str(uuid4())})
    with pytest.raises(HTTPException, match="revision_conflict"):
        crm.configure(c, settings, stale, actor)


def test_general_template_uses_form_interests_without_changing_primary_program():
    from app.institutional.campaign_models import Flow, Step
    from app.institutional.campaigns import send_document

    doc = Flow(
        integration_id=str(uuid4()),
        description=crm.VERSION + ":scope",
        steps=[
            Step(
                kind="send",
                meta_template_id=str(uuid4()),
                variables={"body.2": {"source": "program"}},
            )
        ],
    ).model_dump(mode="json")
    person = {
        "Program": "PROGRAMA PRINCIPAL",
        "CustomValues": json.dumps({"pre_programas": "MASTERCLASS SINTETICA"}),
    }
    result = send_document(doc, doc["steps"][0], "A", person=person)
    assert result["variables"]["body.2"]["value"] == "MASTERCLASS SINTETICA"
    assert doc["steps"][0]["variables"]["body.2"]["source"] == "program"
    assert person["Program"] == "PROGRAMA PRINCIPAL"


def test_confirmed_link_reuses_contact_without_overwriting_name_or_repeating_reply(
    settings, local, monkeypatch
):
    from app.institutional import db

    database, c, source, approved, _ = local
    ref, link = save(c, settings, incoming())
    contact = crm.project(c, settings, ref, link, source)
    crm.prepare_reply(c, settings, ref, records.get(c, settings, "al", ref), approved)
    database.execute("UPDATE crm.Contact SET Name='NOMBRE HUMANO REVISADO'")
    ref2, link2 = save(c, settings, incoming(2, Celular="3000000001"))
    monkeypatch.setattr(db, "replay", lambda *a: ("digest", None))
    monkeypatch.setattr(db, "record_operation", lambda *a: None)
    database.execute(
        "CREATE TABLE crm_access.Audit(InstitutionId TEXT,ActorId TEXT,Action TEXT,ResourceRef TEXT,Outcome TEXT,Metadata TEXT)"
    )
    monkeypatch.setattr(db, "audit", audit_contract)
    body = crm.LinkReview(
        operation_id=str(uuid4()),
        revision=link2["revision"],
        reason="Identidad confirmada por el titular",
        contact_id=contact,
        reviewed=True,
    )
    assert (
        crm.link_review(c, settings, ref2, body, {"UserId": str(uuid4())}, source)[
            "contact_id"
        ]
        == contact
    )
    crm.prepare_reply(c, settings, ref2, records.get(c, settings, "al", ref2), approved)
    assert database.execute("SELECT COUNT(*) FROM crm.Contact").fetchone()[0] == 1
    assert (
        database.execute("SELECT COUNT(*) FROM crm_campaign8.Enrollment").fetchone()[0]
        == 1
    )
    assert (
        database.execute("SELECT Name FROM crm.Contact").fetchone()[0]
        == "NOMBRE HUMANO REVISADO"
    )
    stale = body.model_copy(update={"operation_id": uuid4()})
    with pytest.raises(HTTPException, match="revision_conflict"):
        crm.link_review(c, settings, ref2, stale, {"UserId": str(uuid4())}, source)


def test_changed_form_phone_cannot_send_to_the_old_crm_destination(settings, local):
    database, c, source, approved, _ = local
    ref, link = save(c, settings, incoming())
    crm.project(c, settings, ref, link, source)
    second, other = save(
        c, settings, incoming(2, Id_DocAspirante="SYNTHETIC1", Celular="3000000002")
    )
    crm.project(c, settings, second, other, source)
    with pytest.raises(HTTPException, match="siie_applicant_source_phone_changed"):
        crm.prepare_reply(
            c, settings, second, records.get(c, settings, "al", second), approved
        )
    assert (
        database.execute("SELECT COUNT(*) FROM crm_campaign8.Enrollment").fetchone()[0]
        == 0
    )
    assert (
        database.execute("SELECT Phone FROM crm.Contact").fetchone()[0]
        == "+573000000001"
    )


@pytest.mark.parametrize(
    "native,expected",
    [
        ("PRE ICFES SABADO G1", 27),
        ("PRE-ICFES SABADO G2", 27),
        ("BARISMO", 24),
        ("BARTENDER", 24),
        ("ADUANAS, PROCESOS LOGISTICOS Y AUTOMATIZACION", 26),
        ("MASTERCLASS BARISMO", None),
        ("MASTERCLASS PRE ICFES", None),
    ],
)
def test_native_program_names_resolve_without_confusing_masterclasses(
    settings, local, native, expected
):
    _, c, _, _, catalog = local
    catalog[:] = [
        {
            "program_id": 27,
            "name": "PRE-ICFES CBN · Alta Competencia",
            "schedule": "Sábados",
        },
        {
            "program_id": 24,
            "name": "BARISMO Y BARTENDER",
            "schedule": "DIURNA Y NOCTURNA",
        },
        {
            "program_id": 26,
            "name": "ADUANAS Y PROCESOS LOGÍSTICOS Y AUTOMATIZACIÓN",
            "schedule": "NOCTURNA",
        },
    ]
    value = crm.matched_program(c, settings, {"program": native, "schedule": ""})
    assert (value["program_id"] if value else None) == expected


def test_two_native_barismo_bartender_forms_share_one_combined_welcome(settings, local):
    database, c, source, approved, catalog = local
    catalog[:] = [
        {"program_id": 24, "name": "BARISMO Y BARTENDER", "schedule": "DIURNA"}
    ]
    for i, label in enumerate(["BARISMO", "BARTENDER"], 1):
        ref, link = save(
            c, settings, incoming(i, Id_DocAspirante="SYNTHETIC1", Celular="3000000001")
        )
        crm.project(c, settings, ref, link, {**source, "program": label})
        crm.prepare_reply(
            c, settings, ref, records.get(c, settings, "al", ref), approved
        )
    assert database.execute("SELECT COUNT(*) FROM crm.Contact").fetchone()[0] == 1
    assert (
        database.execute("SELECT COUNT(*) FROM crm_campaign8.Enrollment").fetchone()[0]
        == 1
    )
    assert (
        database.execute("SELECT Interests FROM crm.Contact").fetchone()[0]
        == "BARISMO | BARTENDER"
    )


def linked_request(c, settings, source):
    ref, link = save(c, settings, incoming())
    contact = crm.project(c, settings, ref, link, source)
    current = records.get(c, settings, "al", ref)
    records.put(
        c,
        settings,
        "al",
        ref,
        {**current["metadata"], "crm_state": "linked"},
        {**current["private"], "existing_contact": True, "followup_requested": True},
        current,
    )
    return ref, contact


@pytest.mark.parametrize("state", ["waiting", "queued"])
def test_existing_followup_is_kept_without_consent_or_second_campaign(
    settings, local, state
):
    from app.institutional import db

    database, c, source, approved, _ = local
    ref, contact = linked_request(c, settings, source)
    prior = str(uuid4())
    database.execute(
        "INSERT INTO crm_campaign8.Enrollment(InstitutionId,EnrollmentId,CanonicalContactId,State) VALUES(?,?,?,?)",
        (db.institution(settings), prior, contact, state),
    )
    crm.prepare_reply(c, settings, ref, records.get(c, settings, "al", ref), approved)
    receipt = records.get(c, settings, "al", ref)
    assert receipt["metadata"]["reply_state"] == "existing_campaign"
    assert receipt["private"]["existing_followup"] == prior
    assert (
        database.execute("SELECT COUNT(*) FROM crm_campaign8.Enrollment").fetchone()[0]
        == 1
    )
    assert (
        database.execute("SELECT COUNT(*) FROM crm_broadcast7.Consent").fetchone()[0]
        == 0
    )


@pytest.mark.parametrize("state", ["paused", "uncertain"])
def test_paused_or_uncertain_followup_is_not_reactivated(settings, local, state):
    from app.institutional import db

    database, c, source, approved, _ = local
    ref, contact = linked_request(c, settings, source)
    database.execute(
        "INSERT INTO crm_campaign8.Enrollment(InstitutionId,EnrollmentId,CanonicalContactId,State) VALUES(?,?,?,?)",
        (db.institution(settings), str(uuid4()), contact, state),
    )
    with pytest.raises(HTTPException, match="siie_applicant_existing_campaign_review"):
        crm.prepare_reply(
            c, settings, ref, records.get(c, settings, "al", ref), approved
        )
    assert (
        database.execute("SELECT COUNT(*) FROM crm_broadcast7.Consent").fetchone()[0]
        == 0
    )


def test_queued_direct_campaign_on_merged_identity_is_kept(settings, local):
    from app.institutional import db

    database, c, source, approved, _ = local
    ref, contact = linked_request(c, settings, source)
    alias, campaign, queue = str(uuid4()), str(uuid4()), str(uuid4())
    database.execute("INSERT INTO crm_workspace.Merge VALUES(?,?,1)", (alias, contact))
    institution = db.institution(settings)
    database.execute(
        "INSERT INTO crm_broadcast7.Campaign VALUES(?,?,?)",
        (institution, campaign, "running"),
    )
    database.execute(
        "INSERT INTO crm_channels2.SendJob VALUES(?,?,?)",
        (institution, queue, "queued"),
    )
    database.execute(
        "INSERT INTO crm_broadcast7.Recipient VALUES(?,?,?,?,?)",
        (institution, str(uuid4()), campaign, alias, queue),
    )
    crm.prepare_reply(c, settings, ref, records.get(c, settings, "al", ref), approved)
    assert (
        records.get(c, settings, "al", ref)["metadata"]["reply_state"]
        == "existing_campaign"
    )
    assert (
        database.execute("SELECT COUNT(*) FROM crm_campaign8.Enrollment").fetchone()[0]
        == 0
    )


def test_pending_inquiry_uses_approved_case_route_not_generic_marketing(
    settings, local, monkeypatch
):
    from app.institutional import campaigns, commercial_followup

    database, c, source, approved, _ = local
    ref, _ = linked_request(c, settings, source)
    case = str(uuid4())
    approved["private"]["case_flows"] = {"1": case}
    original = campaigns.get
    chosen = []
    monkeypatch.setattr(
        campaigns, "get", lambda c, s, key: chosen.append(key) or original(c, s, key)
    )
    monkeypatch.setattr(
        commercial_followup, "read", lambda *a: ({"state": "information_requested"}, 3)
    )
    crm.prepare_reply(c, settings, ref, records.get(c, settings, "al", ref), approved)
    assert chosen == [case]
    assert (
        records.get(c, settings, "al", ref)["metadata"]["intake_state"] == "completed"
    )
    assert (
        commercial_followup.exclusion(
            {"state": "payment_reported"},
            "Seguimiento",
            {
                "followup_only": True,
                "entry_conditions": {"followup_states": ["information_requested"]},
            },
        )
        == "commercial_progress_requires_case_followup"
    )


def test_reviewed_merge_commits_identity_but_rolls_back_failed_reply_side_effects(
    settings, local, monkeypatch
):
    from app.institutional import db, campaign_runtime

    database, c, source, approved, _ = local
    first, first_link = save(c, settings, incoming())
    contact = crm.project(c, settings, first, first_link, source)
    ref, link = save(c, settings, incoming(2, Celular="3000000001"))
    monkeypatch.setattr(db, "replay", lambda *a: ("digest", None))
    monkeypatch.setattr(db, "record_operation", lambda *a: None)
    monkeypatch.setattr(
        campaign_runtime,
        "enroll",
        lambda *a: {"enrolled": False, "reason": "human_control"},
    )
    body = crm.LinkReview(
        operation_id=uuid4(),
        revision=link["revision"],
        reason="Identity reviewed",
        contact_id=contact,
        reviewed=True,
        prepare_followup=True,
    )
    result = crm.link_review(c, settings, ref, body, {"UserId": str(uuid4())}, source)
    assert result["linked"] and result["followup_state"] == "review_required"
    receipt = records.get(c, settings, "al", ref)
    assert receipt["private"]["contact_id"] == contact
    assert receipt["metadata"]["code"] == "human_control"
    assert database.execute("SELECT COUNT(*) FROM crm.Contact").fetchone()[0] == 1
    assert (
        database.execute("SELECT COUNT(*) FROM crm_broadcast7.Consent").fetchone()[0]
        == 0
    )
    assert (
        database.execute("SELECT COUNT(*) FROM crm_campaign8.Enrollment").fetchone()[0]
        == 0
    )


def test_review_queue_finds_held_case_beyond_first_unfiltered_page(
    settings, local, monkeypatch
):
    from app.institutional import db

    original_utc = db.utc
    monkeypatch.setattr(
        db,
        "utc",
        lambda value: value if isinstance(value, str) else original_utc(value),
    )
    database, c, _, _, _ = local
    for i in range(31):
        item = incoming(i + 1)
        item["metadata"]["intake_state"] = "review_required" if i == 0 else "completed"
        save(c, settings, item)
    page = records.recent(c, settings, "al", environment="production", review_only=True)
    assert [x["applicant_id"] for x in page["items"]] == [1]
    assert page["has_more"] is False
    assert (
        len(records.recent(c, settings, "al", environment="production")["items"]) == 25
    )


def test_information_requested_route_requires_explicit_case_and_keeps_model_guards():
    from pydantic import ValidationError
    from app.institutional.campaign_models import Flow

    case = Flow(
        integration_id=uuid4(),
        followup_only=True,
        steps=[{"kind": "wait", "wait_minutes": 1}],
        entry_conditions={"followup_states": ["information_requested"]},
        quiet_hours={"enabled": True},
    )
    assert case.entry_conditions.followup_states == ["information_requested"]
    with pytest.raises(ValidationError):
        Flow(
            integration_id=uuid4(),
            followup_only=True,
            steps=[{"kind": "wait", "wait_minutes": 1}],
            quiet_hours={"enabled": False},
        )


def test_aduanas_short_native_name_is_exact_alias_but_masterclass_is_not(
    settings, local
):
    _, c, _, _, catalog = local
    catalog[:] = [
        {
            "program_id": 26,
            "name": "ADUANAS Y PROCESOS LOGÍSTICOS Y AUTOMATIZACIÓN",
            "schedule": "",
        }
    ]
    assert (
        crm.matched_program(c, settings, {"program": "ADUANAS Y PROCESOS LOGÍSTICOS"})[
            "program_id"
        ]
        == 26
    )
    assert (
        crm.matched_program(
            c, settings, {"program": "MASTERCLASS ADUANAS Y PROCESOS LOGÍSTICOS"}
        )
        is None
    )
