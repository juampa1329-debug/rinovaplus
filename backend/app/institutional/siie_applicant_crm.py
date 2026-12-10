"""Production form intake, local CRM projection and existing campaign outbox.

No applicant writes, academic proof, inbound messages or customer windows are
created here. A recent human approves the standing form policy and template
bindings; the existing dispatcher rechecks its durable authority on every send.
"""

import json
import re
import time
from datetime import timedelta
from uuid import UUID, uuid5

from fastapi import HTTPException
from pydantic import Field

from app.institutional import db, siie_environment, siie_records as records
from app.institutional.auth import authorize
from app.institutional.broadcast_models import Command
from app.institutional.models import Strict
from app.institutional.campaign_models import Flow, Quiet, Save, Step, now
from app.institutional.policy import request_authority
from app.institutional.prospect_import import normalize, phone
from app.institutional.store import transaction

VERSION = "siie-applicant-intake-v1"
PATH = "/api/institution/siie-registration/applicant-webhook/automation"
GENERAL_TEMPLATES = frozenset(
    {
        "cbn_informacion_programas_20261117",
        "cbn_orientacion_varios_intereses_juan_pablo_v1",
    }
)


def identity(s, *parts):
    return str(
        uuid5(UUID(db.institution(s)), VERSION + ":" + ":".join(map(str, parts)))
    )


def policy_id(s):
    return identity(s, "policy", siie_environment.current().fingerprint)


def policy(c, s):
    return records.get(c, s, "ac", policy_id(s))


def approved_policy(c, s):
    from app.institutional.broadcasts import authority
    from app.institutional.siie_applicant_webhook import active_environment

    value = policy(c, s)
    if (
        active_environment() != "production"
        or not value
        or not value["private"].get("enabled")
    ):
        raise HTTPException(409, "siie_applicant_intake_disabled")
    siie_environment.require(value["private"]["environment"])
    authority(c, s, value["private"]["actor"])
    return value


def guard_flow(c, s, record):
    doc = json.loads(record["Document"])
    if not doc.get("description", "").startswith(VERSION + ":"):
        return
    value = approved_policy(c, s)
    if str(record["RecordId"]).lower() not in {
        *value["private"]["flows"].values(),
        *value["private"].get("case_flows", {}).values(),
    }:
        raise HTTPException(409, "siie_applicant_intake_policy_changed")


class Binding(Strict):
    program_id: int = Field(ge=0)
    campaign_id: str
    campaign_revision: int = Field(ge=1)


class Configuration(Command):
    enabled: bool
    reviewed: bool = False
    form_permission_confirmed: bool = False
    evidence: str = Field(min_length=1, max_length=800)
    environment: dict[str, str]
    bindings: list[Binding] = Field(default_factory=list, max_length=100)


class LinkReview(Command):
    contact_id: str
    reviewed: bool = False
    prepare_followup: bool = False


class FollowupReview(Command):
    reviewed: bool = False


def candidates(c, s, data):
    number = phone(data.get("Celular") or "") or phone(data.get("Telefono") or "")
    if not number:
        return []
    return db.rows(
        c,
        "SELECT TOP(6) p.ContactId,p.Name FROM crm.Contact p WHERE "
        "REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(p.Phone COLLATE Latin1_General_100_BIN2,"
        "'+',''),' ',''),'-',''),'(',''),')','') IN(?,?) OR EXISTS(SELECT 1 FROM "
        "crm_channels2.ExternalIdentity x WHERE x.ContactId=p.ContactId AND "
        "x.InstitutionId=? AND x.ExternalId=?)",
        number[1:],
        number[3:],
        db.institution(s),
        number[1:],
    )


def link_review(c, s, ref, body, actor, source):
    from app.institutional.workspace import primary, read_contact
    from app.modules.crm_configuration.application.service import (
        read_configuration,
        validate_contact,
    )
    from app.institutional.siie_classification import mark
    from app.sql_workspace import Contact

    if not body.reviewed:
        raise HTTPException(422, "siie_applicant_identity_review_required")
    digest, replay = db.replay(
        c,
        s,
        actor["UserId"],
        str(body.operation_id),
        "siie.applicant_intake.link",
        ref,
        body.model_dump(mode="json"),
    )
    if replay:
        return replay
    saved = approved_policy(c, s)
    link = records.get(c, s, "al", ref)
    if not link or link["revision"] != body.revision:
        raise HTTPException(409, "revision_conflict")
    contact = primary(c, db.uid(body.contact_id))
    if contact not in {
        primary(c, str(v["ContactId"]))
        for v in candidates(c, s, link["private"]["data"])
    }:
        raise HTTPException(409, "siie_applicant_candidate_changed")
    p = dict(link["private"])
    pid = person_id(s, p["data"])
    old = records.get(c, s, "ap", pid)
    if (
        old
        and primary(c, old["private"]["contact_id"]) != contact
        or p.get("contact_id")
        and primary(c, p["contact_id"]) != contact
    ):
        raise HTTPException(409, "siie_applicant_person_binding_conflict")
    current = read_contact(c, contact)
    supplied_phone = phone(link["private"]["data"].get("Celular") or "") or phone(
        link["private"]["data"].get("Telefono") or ""
    )
    if not supplied_phone or phone(current["phone"]) != supplied_phone:
        raise HTTPException(409, "siie_applicant_source_phone_changed")
    classification = records.get(c, s, "sg", contact)
    identification = (
        classification["private"].get("identification", {}) if classification else {}
    )
    if (
        identification.get("number_status") == "matched_siie"
        and identification.get("number") != p["data"]["Id_DocAspirante"]
    ):
        raise HTTPException(409, "siie_applicant_document_binding_conflict")
    custom = dict(current["customValues"])
    values = [
        v.strip()
        for v in custom.get("pre_programas", current["interests"]).split("|")
        if v.strip()
    ]
    if normalize(source["program"]) not in {normalize(v) for v in values}:
        values.append(source["program"])
    combined = " | ".join(values)
    if len(combined) > 300:
        raise HTTPException(409, "siie_applicant_interests_review_required")
    config, _ = read_configuration(c, foundation=True)
    active = {v.key for v in config.fields if v.active}
    additions = {
        "pre_programas": combined,
        "pre_import_ref": custom.get("pre_import_ref") or "SIIE-" + UUID(pid).hex,
        "pre_canal": custom.get("pre_canal") or "SIIE",
        "pre_origen": custom.get("pre_origen") or "SIIE · Formulario · Webhook",
    }
    custom.update({k: v for k, v in additions.items() if k in active})
    proposed = Contact(
        **{
            **current,
            "type": current["type"] or "Preinscrito",
            "interests": combined,
            "customValues": custom,
        }
    )
    validate_contact(c, proposed, current, foundation=True)
    c.execute(
        "UPDATE crm.Contact SET Type=?,Interests=?,CustomValues=? WHERE ContactId=?",
        proposed.type,
        combined,
        json.dumps(custom, ensure_ascii=False),
        contact,
    )
    if not old:
        records.put(c, s, "ap", pid, {}, {"contact_id": contact})
    program = matched_program(c, s, source)
    p.update(
        contact_id=contact,
        person_ref=pid,
        source=source,
        program_id=program["program_id"] if program else 0,
        crm_program_name=program["name"] if program else "",
        existing_contact=True,
        followup_requested=body.prepare_followup,
        permission_reviewed_at=db.utc(now()),
        reviewed_by=actor["UserId"],
    )
    mark(c, s, contact, False, link["metadata"]["event_id"])
    meta = {k: v for k, v in link["metadata"].items() if k not in {"code", "retry_at"}}
    records.put(
        c,
        s,
        "al",
        ref,
        {**meta, "crm_state": "linked", "intake_state": "pending"},
        p,
        link,
    )
    c.execute("UPDATE crm_workspace.State SET Revision=Revision+1 WHERE StateId=1")
    followup = reviewed_reply(c, s, ref, saved) if body.prepare_followup else "pending"
    result = {"linked": True, "contact_id": contact, "followup_state": followup}
    db.record_operation(
        c,
        s,
        actor["UserId"],
        str(body.operation_id),
        "siie.applicant_intake.link",
        ref,
        digest,
        result,
    )
    db.audit(
        c,
        s,
        actor["UserId"],
        "siie.applicant_intake.linked",
        ref,
        revision=saved["revision"],
    )
    return result


def programs(c, s):
    from app.institutional.agent_catalog import Catalog

    return Catalog(s).programs(c, 0, 300)["items"]


def preset_source(c, s, key):
    from app.institutional.broadcast_templates import latest

    if key.startswith("template:"):
        template = latest(c, s, str(UUID(key.removeprefix("template:"))))
        if template["Name"] not in GENERAL_TEMPLATES:
            raise HTTPException(409, "siie_applicant_binding_changed")
        return {
            "IntegrationId": template["IntegrationId"],
            "TemplateId": template["TemplateId"],
            "TemplateVersion": template["VersionNo"],
            "Document": json.dumps(
                {
                    "variables": {
                        "body.1": {"source": "customer_first_name"},
                        "body.2": {"source": "program"},
                    }
                }
            ),
        }
    value = db.one(
        c,
        "SELECT * FROM crm_broadcast7.Campaign WHERE InstitutionId=? AND CampaignId=?",
        db.institution(s),
        key,
    )
    if not value:
        raise HTTPException(409, "siie_applicant_binding_changed")
    return value


def presets(c, s):
    """Reuse reviewed variable bindings, never a campaign's private audience."""
    from app.institutional.broadcast_templates import latest

    found, seen = [], set()
    for v in db.rows(
        c,
        "SELECT TOP(1000) b.* FROM crm_broadcast7.Campaign b "
        "WHERE b.InstitutionId=? AND NOT EXISTS(SELECT 1 FROM crm_campaign8.Step x "
        "WHERE x.InstitutionId=b.InstitutionId AND x.NativeCampaignId=b.CampaignId) "
        "ORDER BY b.UpdatedAt DESC,b.CampaignId",
        db.institution(s),
    ):
        doc = json.loads(v["Document"])
        t = latest(c, s, str(v["TemplateId"]))
        if (
            t["ProviderStatus"] != "APPROVED"
            or t["Paused"]
            or t["Origin"] != "provider"
        ):
            continue
        if json.loads(t["ProviderMetadata"]).get("library_removed"):
            continue
        # A known binding is reusable only with the same material definition.
        pinned = latest(c, s, str(v["TemplateId"]), v["TemplateVersion"])
        if json.loads(t["ProviderMetadata"]).get("material_revision") != json.loads(
            pinned["ProviderMetadata"]
        ).get("material_revision"):
            continue
        signature = (
            str(v["IntegrationId"]),
            str(v["TemplateId"]),
            json.dumps(doc.get("variables", {}), sort_keys=True),
        )
        if signature in seen:
            continue
        seen.add(signature)
        filters = doc.get("filters", {})
        labels = [
            x
            for f in filters.get("custom_fields", [])
            if f.get("field_key") == "pre_programas"
            for x in f.get("values", [])
        ]
        found.append(
            {
                "id": str(v["CampaignId"]),
                "revision": v["Revision"],
                "integration_id": str(v["IntegrationId"]),
                "name": t["Name"],
                "program_ids": filters.get("program_ids", []),
                "program_labels": labels,
                "body": json.loads(t["Definition"]),
            }
        )
    from app.institutional.broadcasts import catalog

    for t in catalog(c, s):
        if (
            t["Name"] in GENERAL_TEMPLATES
            and t["ProviderStatus"] == "APPROVED"
            and not t["Paused"]
            and t["Origin"] == "provider"
            and not json.loads(t["ProviderMetadata"]).get("library_removed")
        ):
            found.append(
                {
                    "id": "template:" + str(t["TemplateId"]),
                    "revision": t["VersionNo"],
                    "integration_id": str(t["IntegrationId"]),
                    "name": t["Name"],
                    "program_ids": [0],
                    "program_labels": [],
                    "body": json.loads(t["Definition"]),
                }
            )
    return found


def metadata(c, s):
    value = policy(c, s)
    sources = presets(c, s)
    catalog = programs(c, s)
    catalog.append(
        {"program_id": 0, "name": "Otros programas y formularios", "schedule": ""}
    )
    for p in catalog:
        matches = [
            x
            for x in sources
            if p["program_id"] in x["program_ids"]
            or normalize(p["name"]) in {normalize(n) for n in x["program_labels"]}
        ]
        p["suggested_campaign_id"] = matches[0]["id"] if matches else ""
    accounts = db.rows(
        c,
        "SELECT IntegrationId,DisplayName FROM crm_channels2.Integration "
        "WHERE InstitutionId=? AND Channel='whatsapp' AND RequestedStatus='connected' "
        "AND VerifiedStatus='verified' ORDER BY DisplayName",
        db.institution(s),
    )
    return {
        "revision": value["revision"] if value else 0,
        "enabled": bool(value and value["private"].get("enabled")),
        "environment": siie_environment.current().document(),
        "programs": catalog,
        "presets": sources,
        "accounts": [
            {"id": str(v["IntegrationId"]), "name": v["DisplayName"]} for v in accounts
        ],
        "poll_seconds": 30,
        "bindings": value["private"].get("bindings", []) if value else [],
    }


def configure(c, s, body, actor):
    from app.institutional import campaigns
    from app.institutional.siie_applicant_webhook import active_environment

    siie_environment.require(body.environment)
    if (
        active_environment() != "production"
        or not body.reviewed
        or (body.enabled and not body.form_permission_confirmed)
    ):
        raise HTTPException(422, "siie_applicant_policy_review_required")
    digest, prior = db.replay(
        c,
        s,
        actor["UserId"],
        str(body.operation_id),
        "siie.applicant_intake.configure",
        policy_id(s),
        body.model_dump(mode="json"),
    )
    if prior:
        return prior
    old = policy(c, s)
    if body.revision != (old["revision"] if old else 0):
        raise HTTPException(409, "revision_conflict")
    if len({v.program_id for v in body.bindings}) != len(body.bindings):
        raise HTTPException(422, "siie_applicant_duplicate_program_binding")
    catalog = {v["program_id"]: v for v in programs(c, s)}
    catalog[0] = {"name": "Otros programas y formularios"}
    approved = {v["id"]: v for v in presets(c, s)}
    flows = {}
    case_flows = {}
    saved_actor = {k: actor[k] for k in ("UserId", "SessionId", "AuthVersion")}
    saved_actor = {
        "ActorId": saved_actor["UserId"],
        "ActorSessionId": saved_actor["SessionId"],
        "ActorAuthVersion": saved_actor["AuthVersion"],
    }
    if body.enabled:
        if not body.bindings:
            raise HTTPException(422, "siie_applicant_templates_required")
        for binding in body.bindings:
            source = approved.get(binding.campaign_id)
            if (
                binding.program_id not in catalog
                or not source
                or source["revision"] != binding.campaign_revision
            ):
                raise HTTPException(409, "siie_applicant_binding_changed")
            native = preset_source(c, s, binding.campaign_id)
            doc = json.loads(native["Document"])
            flow = Flow(
                integration_id=str(native["IntegrationId"]),
                description=VERSION + ":" + body.environment["fingerprint"],
                objective="Información del programa solicitado en formulario SIIE",
                quiet_hours=Quiet(enabled=True),
                steps=[
                    Step(
                        kind="send",
                        name="Información solicitada",
                        meta_template_id=str(native["TemplateId"]),
                        meta_template_version=native["TemplateVersion"],
                        variables={
                            k: (
                                {
                                    "source": "literal",
                                    "value": catalog[binding.program_id]["name"],
                                }
                                if v.get("source") == "program" and binding.program_id
                                else v
                            )
                            for k, v in doc.get("variables", {}).items()
                        },
                        header_media_url=doc.get("header_media_url", ""),
                    )
                ],
            )
            for case in (False, True):
                selected = flow.model_copy(deep=True)
                if case:
                    selected.followup_only = True
                    selected.objective = (
                        "Seguimiento de la información solicitada en SIIE"
                    )
                    selected.entry_conditions.followup_states = [
                        "information_requested"
                    ]
                suffix = ("case-" if case else "") + str(binding.program_id)
                fid = identity(s, "flow", body.operation_id, suffix)
                command = Save(
                    operation_id=uuid5(UUID(str(body.operation_id)), suffix),
                    kind="flow",
                    name=("SIIE · Seguimiento · " if case else "SIIE · Información · ")
                    + catalog[binding.program_id]["name"][:125],
                    reason=body.reason,
                    document=selected.model_dump(mode="json"),
                )
                campaigns.Campaigns(s).write_record(c, actor, fid, command)
                record = campaigns.get(c, s, fid)
                issues = campaigns.issues(c, s, record)
                if issues:
                    raise HTTPException(409, issues[0])
                c.execute(
                    "UPDATE crm_campaign8.Record SET State='active',Revision=Revision+1,ActorId=?,"
                    "ActorAuthVersion=?,ActorSessionId=?,ApprovedAt=SYSUTCDATETIME() WHERE InstitutionId=? AND RecordId=?",
                    actor["UserId"],
                    actor["AuthVersion"],
                    actor["SessionId"],
                    db.institution(s),
                    fid,
                )
                (case_flows if case else flows)[str(binding.program_id)] = fid
    records.put(
        c,
        s,
        "ac",
        policy_id(s),
        {"enabled": body.enabled},
        {
            "enabled": body.enabled,
            "environment": body.environment,
            "actor": saved_actor,
            "evidence": body.evidence,
            "bindings": [v.model_dump(mode="json") for v in body.bindings],
            "flows": flows,
            "case_flows": case_flows,
        },
        old,
    )
    result = {
        "saved": True,
        "enabled": body.enabled,
        "revision": body.revision + 1,
        "programs_configured": len(flows),
        "poll_seconds": 30,
    }
    db.record_operation(
        c,
        s,
        actor["UserId"],
        str(body.operation_id),
        "siie.applicant_intake.configure",
        policy_id(s),
        digest,
        result,
    )
    db.audit(
        c,
        s,
        actor["UserId"],
        "siie.applicant_intake.configured",
        policy_id(s),
        count=len(flows),
    )
    return result


def source_applicant(data):
    """HTTP runs outside local transactions; bind all native source coordinates."""
    from app.institutional.siie_api import read

    source = read(
        "applicant",
        {
            "idAspirante": str(data["Id_Aspirante"]),
            "idPeriodo": str(data["Id_Periodo"]),
        },
    )
    item = source["data"]["aspirante"]
    if (
        str(item.get("idOferta")) != str(data["Id_PrgOfrecido"])
        or str(item.get("idPeriodoOferta")) != str(data["Id_Periodo"])
        or not str(item.get("programa", "")).strip()
    ):
        raise HTTPException(409, "siie_applicant_source_mismatch")
    return {
        "program": item["programa"],
        "native_program_id": item.get("idPrograma"),
        "schedule": item.get("jornadaPrograma", "") or "",
    }


def matched_program(c, s, source):
    def equivalent(left, right):
        a, b = normalize(left), normalize(right)
        if a == b:
            return True
        # Native forms offer G1/G2/G3 separately; the CRM has one PRE-ICFES
        # program. A masterclass mentioning an area is never its full course.
        if re.match(r"^pre[ -]*icfes\b", a) and re.match(r"^pre[ -]*icfes\b", b):
            return True
        if (
            a == "aduanas y procesos logisticos"
            and b == "aduanas y procesos logisticos y automatizacion"
        ):
            return True
        words_a, words_b = re.findall(r"[a-z0-9]+", a), re.findall(r"[a-z0-9]+", b)
        if words_a in (["barismo"], ["bartender"]) and words_b == [
            "barismo",
            "y",
            "bartender",
        ]:
            return True
        return [v for v in words_a if v != "y"] == [v for v in words_b if v != "y"]

    matches = [v for v in programs(c, s) if equivalent(source["program"], v["name"])]
    if len(matches) > 1 and source.get("schedule"):
        matches = [
            v
            for v in matches
            if normalize(source["schedule"]) in normalize(v["schedule"])
        ]
    return matches[0] if len(matches) == 1 else None


def person_id(s, data):
    document = str(data["TipoId"]) + ":" + data["Id_DocAspirante"].strip().upper()
    digest = db.bound_hash(s, document, VERSION + ":document").hex()
    return identity(s, "person", siie_environment.current().fingerprint, digest)


def project(c, s, ref, link, source):
    from app.institutional.siie_classification import mark
    from app.institutional.workspace import primary, read_contact
    from app.modules.crm_configuration.application.service import (
        read_configuration,
        validate_contact,
    )
    from app.sql_workspace import Contact

    p = dict(link["private"])
    if p.get("contact_id"):
        contact = primary(c, p["contact_id"])
        read_contact(c, contact)
        return contact
    data = p["data"]
    pid = person_id(s, data)
    person = records.get(c, s, "ap", pid)
    program = matched_program(c, s, source)
    number = phone(data.get("Celular") or "") or phone(data.get("Telefono") or "")
    if person:
        contact = primary(c, person["private"]["contact_id"])
        current = read_contact(c, contact)
        custom = dict(current["customValues"])
        interests = [
            v.strip()
            for v in custom.get("pre_programas", current.get("interests", "")).split(
                "|"
            )
            if v.strip()
        ]
        if normalize(source["program"]) not in {normalize(v) for v in interests}:
            interests.append(source["program"])
            combined = " | ".join(interests)
            if len(combined) <= 300:
                custom["pre_programas"] = combined
                c.execute(
                    "UPDATE crm.Contact SET Interests=?,CustomValues=? WHERE ContactId=?",
                    combined,
                    json.dumps(custom, ensure_ascii=False),
                    contact,
                )
    else:
        if number and db.one(
            c,
            "SELECT TOP(1) p.ContactId FROM crm.Contact p WHERE "
            "REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(p.Phone COLLATE Latin1_General_100_BIN2,"
            "'+',''),' ',''),'-',''),'(',''),')','') IN(?,?) OR EXISTS(SELECT 1 FROM "
            "crm_channels2.ExternalIdentity x WHERE x.ContactId=p.ContactId AND "
            "x.InstitutionId=? AND x.ExternalId=?)",
            number[1:],
            number[3:],
            db.institution(s),
            number[1:],
        ):
            raise HTTPException(409, "siie_applicant_existing_contact_review")
        from app.institutional.siie_webhook import config

        cfg = config(c, s)
        crm, _ = read_configuration(c, foundation=True)
        stage = next(
            (v for v in crm.stages if v.active and v.key == cfg["stage_key"]), None
        )
        if not stage:
            raise HTTPException(409, "siie_webhook_stage_review_required")
        active = {v.key for v in crm.fields if v.active}
        fields = {
            "pre_import_ref": "SIIE-" + UUID(pid).hex,
            "pre_programas": source["program"],
            "pre_canal": "SIIE",
            "pre_origen": "SIIE · Formulario · Webhook",
            "pre_estado": "Preinscrito según SIIE",
            "correo_preinscripcion": data.get("Mail") or "",
            "pre_fecha": p["occurred_at"][:10],
            "pre_ultima_fecha": p["occurred_at"][:10],
        }
        contact = identity(s, "contact", pid)
        name = " ".join(
            v.strip()
            for v in [
                data["NombreAspirante"],
                data.get("PrimerApellido"),
                data.get("SegundoApellido"),
            ]
            if v and v.strip()
        )[:100]
        value = Contact(
            id=contact,
            name=name,
            phone=number,
            city="",
            programId=program["program_id"] if program else None,
            program=program["name"] if program else "",
            schedule=source["schedule"][:100],
            stage=stage.label,
            tags="",
            notes="RinovaPlus · Solicitud recibida desde formulario SIIE.",
            type="Preinscrito",
            interests=source["program"][:300],
            customValues={k: v for k, v in fields.items() if k in active},
        )
        validate_contact(c, value, foundation=True)
        c.execute(
            "INSERT crm.Contact(ContactId,Name,Phone,City,ProgramId,Program,Schedule,Stage,Tags,Notes,Type,Interests,CustomValues) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
            contact,
            value.name,
            value.phone,
            value.city,
            value.programId,
            value.program,
            value.schedule,
            value.stage,
            value.tags,
            value.notes,
            value.type,
            value.interests,
            json.dumps(value.customValues, ensure_ascii=False),
        )
        c.execute(
            "INSERT crm.Conversation(ConversationId,ContactId,State,Priority,ControlMode,Unread) "
            "VALUES(?,?,'open','normal','human',0)",
            identity(s, "conversation", pid),
            contact,
        )
        records.put(c, s, "ap", pid, {}, {"contact_id": contact})
    mark(c, s, contact, False, link["metadata"]["event_id"])
    p.update(
        contact_id=contact,
        existing_contact=bool(person),
        followup_requested=bool(person),
        person_ref=pid,
        source=source,
        program_id=program["program_id"] if program else 0,
        crm_program_name=program["name"] if program else "",
    )
    records.put(
        c,
        s,
        "al",
        ref,
        {
            **link["metadata"],
            "crm_state": "linked" if person else "created",
            "intake_state": "pending",
        },
        p,
        link,
    )
    db.audit(c, s, None, "siie.applicant_intake.crm_projected", ref)
    c.execute("UPDATE crm_workspace.State SET Revision=Revision+1 WHERE StateId=1")
    return contact


def existing_followup(c, s, contact):
    from app.institutional.workspace import members

    group = members(c, contact)
    if len(group) > 1000:
        raise HTTPException(409, "siie_applicant_identity_scope_review")
    active = db.one(
        c,
        "SELECT TOP(1) EnrollmentId,State FROM crm_campaign8.Enrollment WHERE InstitutionId=? "
        "AND (CanonicalContactId IN("
        + ",".join("?" for _ in group)
        + ") OR ContactId IN("
        + ",".join("?" for _ in group)
        + ")) AND State IN('waiting','queued','paused','uncertain') "
        "ORDER BY CreatedAt DESC,EnrollmentId",
        db.institution(s),
        *group,
        *group,
    )
    if active:
        return active
    return db.one(
        c,
        "SELECT TOP(1) r.CampaignId AS EnrollmentId,CASE WHEN b.State='paused' THEN 'paused' "
        "WHEN q.State='uncertain' THEN 'uncertain' ELSE 'queued' END AS State "
        "FROM crm_broadcast7.Recipient r JOIN crm_broadcast7.Campaign b ON b.InstitutionId=r.InstitutionId "
        "AND b.CampaignId=r.CampaignId JOIN crm_channels2.SendJob q ON q.InstitutionId=r.InstitutionId "
        "AND q.QueueId=r.CurrentQueueId WHERE r.InstitutionId=? AND r.ContactId IN("
        + ",".join("?" for _ in group)
        + ") AND q.State IN('queued','sending','uncertain') ORDER BY r.RecipientId",
        db.institution(s),
        *group,
    )


def reviewed_reply(c, s, ref, saved):
    link = records.get(c, s, "al", ref)
    c.execute("SAVE TRANSACTION siie_reply_review")
    try:
        prepare_reply(c, s, ref, link, saved)
    except HTTPException as error:
        c.execute("ROLLBACK TRANSACTION siie_reply_review")
        if error.status_code >= 500:
            raise
        records.put(
            c,
            s,
            "al",
            ref,
            {
                **link["metadata"],
                "intake_state": "review_required",
                "code": str(error.detail)[:100],
            },
            link["private"],
            link,
        )
    return records.get(c, s, "al", ref)["metadata"].get(
        "reply_state", "review_required"
    )


def prepare_reply(c, s, ref, link, saved):
    from app.institutional import campaigns
    from app.institutional.broadcast_prospects import link as route, prior_opt_out
    from app.institutional.broadcasts import consent
    from app.institutional.campaign_runtime import enroll
    from app.institutional.contact_preference import blocked
    from app.institutional.workspace import members, primary

    p = dict(link["private"])
    if p.get("reply_enrollment"):
        return
    contact = primary(c, p["contact_id"])
    native_phone = phone(p["data"].get("Celular") or "") or phone(
        p["data"].get("Telefono") or ""
    )
    current_phone = db.one(
        c, "SELECT Phone FROM crm.Contact WHERE ContactId=?", contact
    )
    if (
        not native_phone
        or not current_phone
        or phone(current_phone["Phone"]) != native_phone
    ):
        raise HTTPException(409, "siie_applicant_source_phone_changed")
    if blocked(c, s, contact):
        raise HTTPException(409, "contact_opted_out")
    if p.get("existing_contact") or link["metadata"].get("crm_state") == "linked":
        active = existing_followup(c, s, contact)
        if active:
            if active["State"] in {"paused", "uncertain"}:
                raise HTTPException(409, "siie_applicant_existing_campaign_review")
            p["existing_followup"] = str(active["EnrollmentId"])
            meta = {
                k: v
                for k, v in link["metadata"].items()
                if k not in {"code", "retry_at"}
            }
            records.put(
                c,
                s,
                "al",
                ref,
                {
                    **meta,
                    "intake_state": "completed",
                    "reply_state": "existing_campaign",
                },
                p,
                link,
            )
            return
    flows = saved["private"]["flows"]
    if p.get("followup_requested"):
        from app.institutional.commercial_followup import read

        progress, _ = read(c, s, contact)
        if progress.get("state") == "information_requested":
            flows = saved["private"].get("case_flows", {})
    fid = flows.get(str(p.get("program_id"))) or flows.get("0")
    if not fid:
        raise HTTPException(409, "siie_applicant_program_template_required")
    response_program = normalize(p.get("crm_program_name") or p["source"]["program"])
    program_hash = db.bound_hash(
        s, response_program, VERSION + ":initial-program"
    ).hex()
    group = members(c, contact)
    if len(group) > 1000:
        raise HTTPException(409, "siie_applicant_identity_scope_review")
    prior_receipt = db.one(
        c,
        "SELECT TOP(1) Section FROM crm_access.Setting WHERE InstitutionId=? AND Section LIKE 'al:%' "
        "AND JSON_VALUE(Document,'$.metadata.reply_program_hash')=? AND "
        "JSON_VALUE(Document,'$.metadata.reply_state')='enrolled' AND "
        "JSON_VALUE(Document,'$.metadata.reply_contact') IN("
        + ",".join("?" for _ in group)
        + ")",
        db.institution(s),
        program_hash,
        *group,
    )
    if prior_receipt:
        previous_link = records.get(c, s, "al", str(UUID(prior_receipt["Section"][3:])))
        p["reply_enrollment"] = previous_link["private"]["reply_enrollment"]
        records.put(
            c,
            s,
            "al",
            ref,
            {
                **link["metadata"],
                "intake_state": "completed",
                "reply_state": "enrolled",
                "reply_contact": contact,
                "reply_program_hash": program_hash,
            },
            p,
            link,
        )
        return
    flow = campaigns.get(c, s, fid)
    doc = json.loads(flow["Document"])
    iid = route(c, s, doc["integration_id"], contact, "all")
    previous = consent(c, s, iid)
    if previous and previous["State"] == "revoked" or prior_opt_out(c, s, iid):
        raise HTTPException(409, "prospect_revoked_consent_review_required")
    # One initial journey per canonical person/program, independent of event ID,
    # applicant ID, form or policy version. Never renew expired historic grants.
    key = identity(s, "initial", contact, response_program)
    existing = db.one(
        c,
        "SELECT EnrollmentId FROM crm_campaign8.Enrollment WHERE InstitutionId=? AND EntryKey=?",
        db.institution(s),
        key,
    )
    if existing:
        result = {
            "enrolled": True,
            "id": str(existing["EnrollmentId"]),
            "duplicate": True,
        }
    else:
        if previous and (not previous["ExpiresAt"] or previous["ExpiresAt"] <= now()):
            raise HTTPException(409, "siie_applicant_existing_consent_review")
        if not previous:
            operation = identity(s, "form-permission", key)
            c.execute(
                "INSERT crm_broadcast7.Consent(InstitutionId,ConsentId,IntegrationId,IdentityId,VersionNo,State,"
                "Evidence,Origin,ExpiresAt,ActorId,OperationId) VALUES(?,?,?,?,1,'granted',?,?,?,?,?)",
                db.institution(s),
                identity(s, "consent", key),
                doc["integration_id"],
                iid,
                saved["private"]["evidence"],
                "SIIE · Formulario · Declaración del titular",
                now() + timedelta(hours=48),
                saved["private"]["actor"]["ActorId"],
                operation,
            )
        result = enroll(c, s, flow, iid, key)
        if not result.get("enrolled"):
            raise HTTPException(
                409, result.get("reason", "siie_applicant_reply_review")
            )
    p["reply_enrollment"] = result["id"]
    records.put(
        c,
        s,
        "al",
        ref,
        {
            **link["metadata"],
            "intake_state": "completed",
            "reply_state": "enrolled",
            "reply_contact": contact,
            "reply_program_hash": program_hash,
        },
        p,
        link,
    )
    db.audit(
        c,
        s,
        saved["private"]["actor"]["ActorId"],
        "siie.applicant_intake.reply_prepared",
        ref,
    )


class Worker:
    def __init__(self, settings):
        self.settings = settings
        self.next_scan = 0

    def once(self):
        if time.monotonic() < self.next_scan:
            return False
        self.next_scan = time.monotonic() + 30
        s = self.settings
        try:
            with transaction(s, anonymous=True) as c:
                approved_policy(c, s)
                pending = db.rows(
                    c,
                    "SELECT TOP(5) Section FROM crm_access.Setting WHERE InstitutionId=? "
                    "AND Section LIKE 'al:%' AND JSON_VALUE(Document,'$.metadata.environment')='production' "
                    "AND COALESCE(JSON_VALUE(Document,'$.metadata.intake_state'),'pending') IN('pending','retry') "
                    "AND (JSON_VALUE(Document,'$.metadata.retry_at') IS NULL OR "
                    "JSON_VALUE(Document,'$.metadata.retry_at')<=?) ORDER BY UpdatedAt,Section",
                    db.institution(s),
                    db.utc(now()),
                )
        except HTTPException as error:
            if error.detail == "siie_applicant_intake_disabled":
                return False
            raise
        for row in pending:
            ref = str(UUID(row["Section"][3:]))
            try:
                with transaction(s, anonymous=True) as c:
                    approved_policy(c, s)
                    link = records.get(c, s, "al", ref)
                    data = link["private"]["data"]
                    source = link["private"].get("source")
                source = source or source_applicant(data)
                with transaction(s, True, anonymous=True) as c:
                    approved_policy(c, s)
                    link = records.get(c, s, "al", ref)
                    if link["metadata"].get("intake_state") in {
                        "completed",
                        "review_required",
                    }:
                        continue
                    project(c, s, ref, link, source)
                with transaction(s, True, anonymous=True) as c:
                    saved = approved_policy(c, s)
                    link = records.get(c, s, "al", ref)
                    if link["metadata"].get("intake_state") == "completed":
                        continue
                    prepare_reply(c, s, ref, link, saved)
            except HTTPException as error:
                if error.detail == "siie_applicant_intake_disabled":
                    return False
                transient = error.status_code >= 500 or error.detail in {
                    "broadcast_template_refresh_required",
                    "campaign_active_scope_limit",
                }
                with transaction(s, True, anonymous=True) as c:
                    link = records.get(c, s, "al", ref)
                    if link["metadata"].get("intake_state") == "completed":
                        continue
                    records.put(
                        c,
                        s,
                        "al",
                        ref,
                        {
                            **link["metadata"],
                            "intake_state": "retry" if transient else "review_required",
                            "code": str(error.detail)[:100],
                            "retry_at": db.utc(now() + timedelta(minutes=5))
                            if transient
                            else None,
                        },
                        link["private"],
                        link,
                    )
        return bool(pending)


def install(app, settings):
    @app.get(PATH)
    def get_policy():
        with transaction(settings, permission="campaigns.manage") as c:
            authorize(c, settings, request_authority.get(), "settings.webhooks.write")
            return metadata(c, settings)

    @app.post(PATH)
    def save_policy(body: Configuration):
        with transaction(settings, True, permission="settings.webhooks.write") as c:
            auth = request_authority.get()
            actor = authorize(c, settings, auth, "settings.webhooks.write", recent=True)
            for permission in ("crm.write", "inbox.write", "campaigns.manage"):
                authorize(c, settings, auth, permission)
            return configure(c, settings, body, actor)

    @app.post(
        "/api/institution/siie-registration/applicant-webhook/{applicant_id}/link"
    )
    def link_existing(applicant_id: int, body: LinkReview):
        from app.institutional.siie_applicant_webhook import (
            applicant_ref,
            active_environment,
        )

        if active_environment() != "production" or not 1 <= applicant_id <= 2147483647:
            raise HTTPException(404, "siie_applicant_webhook_record_not_found")
        ref = applicant_ref(settings, applicant_id, "production")
        with transaction(settings, permission="crm.write") as c:
            authorize(c, settings, request_authority.get(), "crm.write", recent=True)
            old = records.get(c, settings, "al", ref)
            if not old:
                raise HTTPException(404, "siie_applicant_webhook_record_not_found")
            data = old["private"]["data"]
        source = source_applicant(data)
        with transaction(settings, True, permission="crm.write") as c:
            actor = authorize(
                c, settings, request_authority.get(), "crm.write", recent=True
            )
            return link_review(c, settings, ref, body, actor, source)

    @app.post(
        "/api/institution/siie-registration/applicant-webhook/{applicant_id}/followup"
    )
    def followup_existing(applicant_id: int, body: FollowupReview):
        from app.institutional.siie_applicant_webhook import (
            applicant_ref,
            active_environment,
        )

        if active_environment() != "production" or not 1 <= applicant_id <= 2147483647:
            raise HTTPException(404, "siie_applicant_webhook_record_not_found")
        if not body.reviewed:
            raise HTTPException(422, "siie_applicant_identity_review_required")
        ref = applicant_ref(settings, applicant_id, "production")
        with transaction(settings, True, permission="crm.write") as c:
            actor = authorize(
                c, settings, request_authority.get(), "crm.write", recent=True
            )
            saved = approved_policy(c, settings)
            digest, replay = db.replay(
                c,
                settings,
                actor["UserId"],
                str(body.operation_id),
                "siie.applicant_intake.followup",
                ref,
                body.model_dump(mode="json"),
            )
            if replay:
                return replay
            old = records.get(c, settings, "al", ref)
            if not old or not old["private"].get("contact_id"):
                raise HTTPException(409, "siie_applicant_link_required")
            if old["revision"] != body.revision:
                raise HTTPException(409, "revision_conflict")
            if old["metadata"].get("intake_state") != "completed":
                records.put(
                    c,
                    settings,
                    "al",
                    ref,
                    old["metadata"],
                    {
                        **old["private"],
                        "existing_contact": True,
                        "followup_requested": True,
                    },
                    old,
                )
                state = reviewed_reply(c, settings, ref, saved)
            else:
                state = old["metadata"].get("reply_state", "enrolled")
            result = {"saved": True, "followup_state": state}
            db.record_operation(
                c,
                settings,
                actor["UserId"],
                str(body.operation_id),
                "siie.applicant_intake.followup",
                ref,
                digest,
                result,
            )
            db.audit(
                c,
                settings,
                actor["UserId"],
                "siie.applicant_intake.followup_reviewed",
                ref,
            )
            return result
