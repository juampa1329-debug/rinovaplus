"""Explicit route/consent onboarding for a saved, scoped registration notice."""

import json
from datetime import datetime, timezone
from uuid import UUID, uuid4, uuid5

from fastapi import HTTPException

from app.institutional import broadcast_registered_notice as notice, db
from app.institutional.auth import authorize
from app.institutional.broadcast_models import ConsentWrite
from app.institutional.prospect_import import phone

SOURCE_SHA = "1d1f73a14864ee2dcc09a7a533092c96cddd73c87414e3515a112965bad6ab3e"
PURPOSE = "broadcast.registered_setup"


def history(service, auth, campaign_id):
    """Read the durable onboarding outcome; never repeat route or consent writes."""
    from app.institutional.broadcasts import current

    with service.tx(auth) as (c, _actor):
        campaign = current(c, service.settings, campaign_id)
        doc = json.loads(campaign["Document"])
        if not notice.scoped(doc):
            raise HTTPException(409, "registered_notice_scope_required")
        allowed = set(doc["filters"]["contact_ids"])
        operations = db.rows(c, "SELECT TOP(100) Result FROM crm_access.Operation WHERE InstitutionId=? AND Action=? AND ResourceRef=? ORDER BY CreatedAt DESC,OperationId DESC", db.institution(service.settings), PURPOSE, campaign_id)
        seen, result = set(), []
        for operation in operations:
            outcome = json.loads(operation["Result"])
            for item in [*outcome.get("items", []), *outcome.get("held", [])]:
                contact = item["contact_id"]
                if contact not in allowed or contact in seen:
                    continue
                seen.add(contact)
                person = db.one(c, "SELECT Name FROM crm.Contact WHERE ContactId=?", contact)
                result.append({"contact_id": contact, "name": person["Name"] if person else "Ficha no disponible", "reason": item.get("reason", "route_registered")})
        return {"items": result, "messages_sent": 0}


def source_phone(notes):
    numbers = set()
    for row in notes:
        try:
            value = json.loads(row["Body"])
        except (ValueError, TypeError):
            continue
        if not isinstance(value, dict) or value.get("sha256") != SOURCE_SHA or value.get("archivo") != "Inscritos Pre icfes.xlsx":
            continue
        mapped = value.get("campos_mapeados", {})
        if isinstance(mapped, dict) and mapped.get("estado_literal") == "Inscrito":
            number = phone(str(mapped.get("telefono", "")))
            if number:
                numbers.add(number.removeprefix("+"))
    if len(numbers) != 1:
        raise HTTPException(409, "registered_notice_phone_source_review")
    return numbers.pop()


def plan(c, s, document, template, contact, progress, blocked, effects):
    from app.institutional.broadcast_prospects import prior_opt_out
    from app.institutional.broadcasts import consent
    from app.institutional.workspace import primary

    person = db.one(c, "SELECT ContactId,Name,Phone,Stage,CustomValues FROM crm.Contact WHERE ContactId=?", contact)
    if not person or primary(c, contact) != contact:
        raise HTTPException(409, "registered_notice_canonical_review")
    if json.loads(person.get("CustomValues") or "{}").get("_rinovaDeleted") is True:
        raise HTTPException(409, "registered_notice_canonical_review")
    reason = notice.exclusion(document, template, person, progress.get(contact, {}))
    if reason or contact in blocked or contact in effects:
        raise HTTPException(409, reason or ("no_contact" if contact in blocked else "registered_notice_prior_effect"))
    notes = db.rows(c, "SELECT TOP(40) Body FROM crm_workspace.Note WHERE ContactId=? AND Body LIKE ? ORDER BY CreatedAt DESC", contact, "%" + SOURCE_SHA + "%")
    destination = source_phone(notes)
    related = db.rows(c,
        "SELECT i.* FROM crm_channels2.ExternalIdentity i LEFT JOIN crm_workspace.Merge g "
        "ON g.SourceContactId=i.ContactId AND g.Active=1 "
        "WHERE i.InstitutionId=? AND COALESCE(g.TargetContactId,i.ContactId)=?",
        db.institution(s), contact)
    if phone(person.get("Phone", "")).removeprefix("+") != destination and not any(phone("+" + str(v["ExternalId"])).removeprefix("+") == destination for v in related):
        raise HTTPException(409, "registered_notice_phone_source_review")
    for identity in related:
        grant = consent(c, s, str(identity["IdentityId"]))
        if grant and grant["State"] == "revoked" or prior_opt_out(c, s, str(identity["IdentityId"])):
            raise HTTPException(409, "prospect_revoked_consent_review_required")
    existing = db.one(c, "SELECT * FROM crm_channels2.ExternalIdentity WHERE InstitutionId=? AND IntegrationId=? AND ExternalId=?", db.institution(s), document["integration_id"], destination)
    if existing and primary(c, str(existing["ContactId"]).lower()) != contact:
        raise HTTPException(409, "prospect_phone_identity_conflict")
    conversations = db.rows(c,
        "SELECT v.ConversationId,v.ContactId,v.State,v.ControlMode,COALESCE(ctrl.Epoch,0) AS ControlEpoch,"
        "CASE WHEN EXISTS(SELECT 1 FROM crm.Message m WHERE m.ConversationId=v.ConversationId) THEN 1 ELSE 0 END AS HasHistory "
        "FROM crm.Conversation v LEFT JOIN crm_workspace.Merge g ON g.SourceContactId=v.ContactId AND g.Active=1 "
        "LEFT JOIN crm_channels.ConversationControl ctrl ON ctrl.ConversationId=v.ConversationId "
        "WHERE COALESCE(g.TargetContactId,v.ContactId)=? ORDER BY v.ConversationId", contact)
    if any(v["ControlMode"] == "human" and (v["HasHistory"] or v["ControlEpoch"]) for v in conversations):
        raise HTTPException(409, "human_control")
    selected = next((v for v in conversations if existing and str(v["ConversationId"]) == str(existing["ConversationId"])), None)
    selected = selected or next((v for v in conversations if v["State"] == "open" and v["ControlMode"] == "ai"), None)
    selected = selected or next((v for v in conversations if v["State"] == "open" and not v["HasHistory"] and not v["ControlEpoch"]), None)
    if conversations and not selected or selected and selected["State"] != "open":
        raise HTTPException(409, "conversation_closed")
    old = consent(c, s, str(existing["IdentityId"])) if existing else None
    return dict(contact=contact, destination=destination, existing=existing, conversation=selected, old_consent=old)


def link(c, s, integration, item):
    from app.modules.inbox.application.state import change_control, control

    if item["existing"]:
        return str(item["existing"]["IdentityId"])
    conversation = item["conversation"]
    if conversation:
        conversation_id, original = str(conversation["ConversationId"]), str(conversation["ContactId"])
        if conversation["ControlMode"] != "ai":
            c.execute("UPDATE crm.Conversation SET ControlMode='ai' WHERE ConversationId=? AND ControlMode='human' AND NOT EXISTS(SELECT 1 FROM crm.Message m WHERE m.ConversationId=?) AND NOT EXISTS(SELECT 1 FROM crm_channels.ConversationControl ctrl WHERE ctrl.ConversationId=? AND ctrl.Epoch<>0)", conversation_id, conversation_id, conversation_id)
            if c.rowcount != 1:
                raise HTTPException(409, "conversation_control_changed")
            change_control(c, conversation_id, "human", "ai")
    else:
        conversation_id, original = str(uuid4()), item["contact"]
        c.execute("INSERT crm.Conversation(ConversationId,ContactId,State,Priority,ControlMode,Unread) VALUES(?,?,'open','normal','ai',0)", conversation_id, original)
        control(c, conversation_id)
    identity = str(uuid4())
    c.execute("INSERT crm_channels2.ExternalIdentity(InstitutionId,IdentityId,IntegrationId,ExternalId,ContactId,ConversationId,CreatedAt) VALUES(?,?,?,?,?,?,SYSUTCDATETIME())", db.institution(s), identity, integration, item["destination"], original, conversation_id)
    return identity


def setup(service, auth, integration, body):
    from app.institutional import broadcast_templates as templates
    from app.institutional.broadcasts import current
    from app.institutional.channel_operations import account
    from app.institutional.commercial_followup import progress_map
    from app.institutional.contact_preference import blocked_contacts

    with service.tx(auth, True, recent=True) as (c, actor):
        authorize(c, service.settings, auth, "crm.write")
        authorize(c, service.settings, auth, "inbox.write")
        digest, prior = db.replay(c, service.settings, actor["UserId"], str(body.operation_id), PURPOSE, str(body.campaign_id), body.model_dump(mode="json"))
        if prior is not None:
            result = prior
        else:
            campaign = current(c, service.settings, str(body.campaign_id))
            doc = json.loads(campaign["Document"])
            if campaign["State"] not in {"draft", "paused", "prepared"} or str(campaign["IntegrationId"]).lower() != integration or not notice.scoped(doc) or set(body.contact_ids) - set(doc["filters"]["contact_ids"]):
                raise HTTPException(409, "registered_notice_scope_required")
            if datetime.fromisoformat(body.expires_at.replace("Z", "+00:00")) > notice.EXPIRES:
                raise HTTPException(422, "registered_notice_expiry_outside_offer")
            item = account(c, service.settings, integration)
            if item["Channel"] != "whatsapp" or item["VerifiedStatus"] != "verified" or item["RequestedStatus"] != "connected":
                raise HTTPException(409, "broadcast_verified_whatsapp_account_required")
            template = templates.approved(c, service.settings, campaign, item, controlled=service.controlled)
            progress, blocked = progress_map(c, service.settings), blocked_contacts(c, service.settings)
            effects = notice.prior_effects(c, service.settings, campaign["TemplateId"], body.contact_ids)
            planned, held = [], []
            for contact in body.contact_ids:
                try:
                    planned.append(plan(c, service.settings, doc, template, contact, progress, blocked, effects))
                except HTTPException as error:
                    if error.status_code != 409:
                        raise
                    held.append({"contact_id": contact, "reason": error.detail})
            items = []
            for planned_item in planned:
                identity = link(c, service.settings, integration, planned_item)
                old = planned_item["old_consent"]
                items.append({"contact_id": planned_item["contact"], "identity_id": identity, "consent_revision": old["VersionNo"] if old else 0, "preserve_consent": bool(old and old["State"] == "granted" and old["ExpiresAt"] and old["ExpiresAt"] > datetime.now(timezone.utc).replace(tzinfo=None))})
            result = {"items": items, "held": held, "program": notice.PURPOSE}
            db.record_operation(c, service.settings, actor["UserId"], str(body.operation_id), PURPOSE, str(body.campaign_id), digest, result)
            db.audit(c, service.settings, actor["UserId"], PURPOSE, str(body.campaign_id), count=len(items), fields=["registered_notice_route", "untouched_import_control"])
    for item in result["items"]:
        if not item["preserve_consent"]:
            command = ConsentWrite(operation_id=uuid5(UUID(str(body.operation_id)), item["identity_id"]), revision=item["consent_revision"], reason=body.reason, confirmed=True, state="granted", evidence=body.evidence, origin=body.origin, expires_at=body.expires_at)
            service.save_consent(auth, integration, item["identity_id"], command)
    return {**result, "consent_saved": True, "messages_sent": 0}
