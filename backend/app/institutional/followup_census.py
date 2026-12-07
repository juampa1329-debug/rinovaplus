"""Read-only, keyset-paged WhatsApp follow-up coverage review."""

from datetime import datetime, timedelta, timezone
import json

from fastapi import HTTPException

from app.institutional import db
from app.institutional.agent_catalog import normalized
from app.institutional.auth import authorize
from app.institutional.policy import request_authority
from app.institutional.store import transaction

BATCH = 24
LABELS = {
    "excluded": "Excluido de seguimiento comercial",
    "human": "Atención humana pendiente",
    "student_service": "Trámite de estudiante",
    "reply_pending": "Nos corresponde responder",
    "delivery_review": "Revisar envío pendiente o incierto",
    "no_conversation": "Sin intercambio verificable",
    "awaiting_reply": "Esperando respuesta del contacto",
    "progress_followup": "Seguimiento del avance confirmado",
    "sequence_closed": "Secuencia terminada · no reiniciar",
    "followup_blocked": "Seguimiento detenido · requiere revisión",
}


def moment(value):
    if value is None:
        return None
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def classify(value, current):
    """Classify actual turns; a new incoming message always beats a reminder."""
    current = moment(current)
    incoming, outgoing = moment(value.get("incoming_at")), moment(value.get("outgoing_at"))
    stage = normalized(value.get("stage") or "")
    if value.get("no_contact") or stage in {"matriculado", "cerrado sin matricula"}:
        return "excluded", None
    kind = normalized(value.get("contact_type") or "")
    if any(term in kind for term in ("estudiante activo", "estudiante actual")):
        return "student_service", None
    if value.get("human"):
        return "human", None
    if value.get("pending_delivery"):
        return "delivery_review", None
    if incoming and (not outgoing or incoming > outgoing or (
        incoming == outgoing and value.get("incoming_sequence", 0) > value.get("outgoing_sequence", 0)
    )):
        return "reply_pending", None
    if not outgoing:
        return "no_conversation", None
    progress = value.get("progress") or {}
    if progress.get("state") in {
        "interest_confirmed", "form_sent", "form_reported_complete", "payment_requested", "payment_reported",
    } or stage in {"inscripcion", "propuesta y financiacion", "dudas y objeciones", "programa definido"}:
        return "progress_followup", None
    history = value.get("followup_history") or {}
    if history.get("state") == "completed":
        return "sequence_closed", None
    if history.get("state") in {"cancelled", "paused", "uncertain"}:
        return "followup_blocked", None
    # This is a timing proposal, never a delivery or enrollment assertion.
    elapsed = (current - outgoing).total_seconds() / 3600
    hours = 60 if elapsed >= 60 else 36 if elapsed >= 36 else 8
    return "awaiting_reply", {"hours": hours, "due_at": (outgoing + timedelta(hours=hours)).isoformat()}


def latest(c, s, identity, conversation):
    incoming = db.one(c,
        "SELECT TOP(1) m.MessageId,m.Body,m.CreatedAt,m.Sequence FROM crm.Message m "
        "JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
        "WHERE r.InstitutionId=? AND r.IdentityId=? AND m.ConversationId=? "
        "AND m.Direction='incoming' AND r.ActorKind='external' "
        "AND NOT EXISTS(SELECT 1 FROM crm_channels2.ExternalMessage x WHERE x.InstitutionId=r.InstitutionId "
        "AND x.IntegrationId=r.IntegrationId AND x.MessageId=m.MessageId "
        "AND JSON_VALUE(x.Payload,'$.source') IN('wa_history_import','wa_history_in','wa_history_out')) "
        "ORDER BY m.CreatedAt DESC,m.Sequence DESC", db.institution(s), identity, conversation)
    outgoing = db.one(c,
        "SELECT TOP(1) m.MessageId,m.Body,m.CreatedAt,m.Sequence,q.QueueId,"
        "CASE WHEN q.ExternalId IS NOT NULL THEN q.State ELSE 'accepted' END AS ReceiptState,"
        "JSON_VALUE(q.Payload,'$.origin') AS Origin "
        "FROM crm.Message m JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
        "LEFT JOIN crm_channels2.SendJob q ON q.InstitutionId=r.InstitutionId AND q.QueueId=r.QueueId "
        "LEFT JOIN crm_channels2.ExternalMessage x ON x.InstitutionId=r.InstitutionId "
        "AND x.IntegrationId=r.IntegrationId AND x.MessageId=m.MessageId "
        "WHERE r.InstitutionId=? AND r.IdentityId=? AND m.ConversationId=? AND m.Direction='outgoing' "
        "AND ((q.ExternalId IS NOT NULL AND q.State IN('accepted','sent','delivered','read')) "
        "OR (x.ExternalId IS NOT NULL AND JSON_VALUE(x.Payload,'$.meta_outgoing')='true' "
        "AND JSON_VALUE(x.Payload,'$.source') IN('meta_confirmed_outgoing','wa_app_echo','wa_history_out'))) "
        "ORDER BY m.CreatedAt DESC,m.Sequence DESC", db.institution(s), identity, conversation)
    pending = db.one(c,
        "SELECT TOP(1) q.State FROM crm_channels2.SendJob q JOIN crm.Message m ON m.MessageId=q.MessageId "
        "WHERE q.InstitutionId=? AND q.IdentityId=? AND q.State IN('queued','sending','uncertain') "
        + ("AND m.CreatedAt>=? " if outgoing else "") + "ORDER BY m.CreatedAt DESC,q.QueueId",
        db.institution(s), identity, *((outgoing["CreatedAt"],) if outgoing else ()))
    return incoming, outgoing, pending


def page(s, target, cursor=None):
    from app.institutional.broadcasts import consent
    from app.institutional.campaigns import person
    from app.institutional.channel_operations import account
    from app.institutional.contact_preference import blocked
    from app.institutional.commercial_followup import read
    from app.institutional.siie_classification import blocked as registered

    target = db.uid(target)
    if cursor:
        cursor = db.uid(cursor)
    with transaction(s, False, permission="crm.read") as c:
        authorize(c, s, request_authority.get(), "crm.read")
        authorize(c, s, request_authority.get(), "campaigns.manage")
        selected_account = account(c, s, target)
        if selected_account["Channel"] != "whatsapp":
            raise HTTPException(422, "followup_whatsapp_target_required")
        selected = db.rows(c,
            "SELECT TOP(24) i.IdentityId,a.DisplayName AS AccountName FROM crm_channels2.ExternalIdentity i "
            "JOIN crm_channels2.Integration a ON a.InstitutionId=i.InstitutionId AND a.IntegrationId=i.IntegrationId "
            "WHERE i.InstitutionId=? AND a.Channel='whatsapp' "
            "AND EXISTS(SELECT 1 FROM crm.Message history WHERE history.ConversationId=i.ConversationId) "
            + ("AND i.IdentityId>? " if cursor else "") + "ORDER BY i.IdentityId",
            db.institution(s), *((cursor,) if cursor else ()))
        output = []
        current = datetime.now(timezone.utc)
        for route in selected:
            identity = db.uid(str(route["IdentityId"]))
            p = person(c, s, identity)
            contact = db.uid(str(p["CanonicalContactId"]))
            incoming, outgoing, pending = latest(c, s, identity, p["ConversationId"])
            progress, _ = read(c, s, contact)
            profile = db.one(c, "SELECT Type FROM crm.Contact WHERE ContactId=?", contact)
            value = {
                "identity_id": identity, "contact_id": contact, "name": p["Name"],
                "account": route["AccountName"], "integration_id": db.uid(str(p["IntegrationId"])),
                "conversation_id": db.uid(str(p["ConversationId"])), "stage": p["Stage"],
                "contact_type": (profile or {}).get("Type"), "interests": p.get("Interests") or p.get("Program") or "",
                "human": p["ControlMode"] == "human", "no_contact": bool(blocked(c, s, contact)),
                "progress": {k: progress.get(k) for k in ("state", "label", "next_action")},
                "incoming_at": moment(incoming["CreatedAt"]).isoformat() if incoming else None,
                "incoming_sequence": incoming["Sequence"] if incoming else 0,
                "incoming_quote": (incoming["Body"] or "")[:400] if incoming else "",
                "outgoing_at": moment(outgoing["CreatedAt"]).isoformat() if outgoing else None,
                "outgoing_sequence": outgoing["Sequence"] if outgoing else 0,
                "outgoing_quote": (outgoing["Body"] or "")[:400] if outgoing else "",
                "receipt_state": outgoing["ReceiptState"] if outgoing else None,
                "outgoing_origin": outgoing.get("Origin") if outgoing else None,
                "pending_delivery": pending["State"] if pending else None,
            }
            history = db.one(c,
                "SELECT TOP(1) e.State,e.DueAt,e.LastReason,st.StepIndex FROM crm_campaign8.Enrollment e "
                "JOIN crm_campaign8.Step st ON st.InstitutionId=e.InstitutionId AND st.EnrollmentId=e.EnrollmentId "
                "WHERE e.InstitutionId=? AND (EXISTS(SELECT 1 FROM crm_broadcast7.Recipient r "
                "JOIN crm_broadcast7.Attempt a ON a.InstitutionId=r.InstitutionId AND a.RecipientId=r.RecipientId "
                "WHERE r.InstitutionId=st.InstitutionId AND r.CampaignId=st.NativeCampaignId AND a.QueueId=?) "
                "OR EXISTS(SELECT 1 FROM crm_campaign8.Event link WHERE link.InstitutionId=st.InstitutionId "
                "AND link.StepId=st.StepId AND link.Kind='native_chat' AND JSON_VALUE(link.Document,'$.queue_id')=?)) "
                "ORDER BY e.CreatedAt DESC,e.EnrollmentId", db.institution(s), outgoing["QueueId"],
                db.uid(str(outgoing["QueueId"]))) if outgoing and outgoing.get("QueueId") else None
            value["followup_history"] = ({"state": history["State"], "step": history["StepIndex"],
                "reason": history["LastReason"], "due_at": moment(history["DueAt"]).isoformat()} if history else None)
            group, milestone = classify(value, current)
            if p["ConversationState"] == "closed" or json.loads(p.get("CustomValues") or "{}").get("_rinovaDeleted") is True or (
                getattr(s, "postgres_deployment", False) and registered(c, s, contact, p.get("Phone", ""))
            ):
                group, milestone = "excluded", None
            value.update(group=group, label=LABELS[group], milestone=milestone)
            destination = p["ExternalId"]
            target_route = db.one(c,
                "SELECT i.IdentityId,COALESCE(g.TargetContactId,i.ContactId) AS CanonicalContactId "
                "FROM crm_channels2.ExternalIdentity i LEFT JOIN crm_workspace.Merge g "
                "ON g.SourceContactId=i.ContactId AND g.Active=1 "
                "WHERE i.InstitutionId=? AND i.IntegrationId=? AND i.ExternalId=?",
                db.institution(s), target, destination)
            reasons = []
            if selected_account["RequestedStatus"] != "connected" or selected_account["VerifiedStatus"] != "verified":
                reasons.append("target_account_not_ready")
            if not target_route:
                reasons.append("target_route_missing" if str(destination).isascii() and str(destination).isdigit()
                               else "verified_phone_required_for_cross_account")
            elif db.uid(str(target_route["CanonicalContactId"])) != contact:
                reasons.append("target_contact_review_required")
            grant = consent(c, s, str(target_route["IdentityId"])) if target_route else None
            if not grant or grant["State"] != "granted" or not grant["ExpiresAt"] or moment(grant["ExpiresAt"]) <= current:
                reasons.append("target_consent_required")
            runs = db.rows(c,
                "SELECT TOP(25) e.EnrollmentId,f.Name,e.State,e.DueAt,e.StepIndex FROM crm_campaign8.Enrollment e "
                "JOIN crm_campaign8.Record f ON f.InstitutionId=e.InstitutionId AND f.RecordId=e.FlowId "
                "WHERE e.InstitutionId=? AND e.CanonicalContactId=? "
                "AND e.State IN('waiting','queued','paused','uncertain') ORDER BY e.DueAt,e.EnrollmentId",
                db.institution(s), contact)
            value.update(target_reasons=reasons, target_ready=not reasons,
                         target_identity_id=db.uid(str(target_route["IdentityId"])) if target_route else None,
                         active_followups=[{"name": r["Name"], "state": r["State"], "step": r["StepIndex"],
                                            "due_at": moment(r["DueAt"]).isoformat()} for r in runs])
            if runs:
                value["milestone"] = None
            output.append(value)
        counts = {}
        for value in output:
            counts[value["group"]] = counts.get(value["group"], 0) + 1
        return {"items": output, "counts": counts, "scanned": len(selected),
                "next_cursor": db.uid(str(selected[-1]["IdentityId"])) if len(selected) == BATCH else None,
                "observed_at": current.isoformat(), "read_only": True, "scope": "page"}


def install(app, settings):
    @app.get("/api/institution/workspace/followup-census")
    def review(target: str, cursor: str | None = None):
        return page(settings, target, cursor)
