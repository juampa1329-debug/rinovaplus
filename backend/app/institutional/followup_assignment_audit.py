"""Read-only explanations of retained follow-ups; never grants or sends."""
import json
import re

from fastapi import HTTPException

from app.institutional import db, followup_assignment as assignment
from app.institutional.auth import authorize
from app.institutional.policy import request_authority
from app.institutional.store import transaction


def registered_sources(c, s, target, cohort):
    if not cohort:
        return set(), set()
    documents = db.rows(c, "SELECT TOP(1001) Document FROM crm_access.Setting WHERE InstitutionId=? "
                          "AND Section LIKE 'fa-%' AND JSON_VALUE(Document,'$.target')=? "
                          "AND JSON_VALUE(Document,'$.cohort')=?", db.institution(s), target, db.uid(cohort))
    if len(documents) > 1000:
        raise HTTPException(413, "followup_assignment_audit_scope_limit")
    values = [v for row in documents for v in json.loads(row["Document"])["items"]]
    return ({db.uid(v["source_identity"]) for v in values},
            {db.uid(v["canonical_contact"]) for v in values if v.get("canonical_contact")})


def journeys(c, s, contact):
    rows = db.rows(c, "SELECT TOP(26) e.EnrollmentId,e.State,e.StepIndex,e.DueAt,e.LastReason,e.VersionNo,"
                     "f.Name,v.Document FROM crm_campaign8.Enrollment e "
                     "JOIN crm_campaign8.Record f ON f.InstitutionId=e.InstitutionId AND f.RecordId=e.FlowId "
                     "JOIN crm_campaign8.Version v ON v.InstitutionId=e.InstitutionId AND v.RecordId=e.FlowId "
                     "AND v.VersionNo=e.VersionNo AND v.Kind IN('flow','campaign') "
                     "WHERE e.InstitutionId=? AND e.CanonicalContactId=? "
                     "ORDER BY e.CreatedAt DESC,e.EnrollmentId", db.institution(s), contact)
    result = []
    for r in rows[:25]:
        doc = json.loads(r["Document"])
        steps = doc.get("steps", [])
        active = r["State"] in {"waiting", "queued", "paused", "uncertain"}
        next_send = next((n for n in range(r["StepIndex"], len(steps)) if steps[n].get("kind") == "send"), None)
        phase = ("8h" if next_send == 0 else "36h" if next_send == 2 else "60h") if doc.get("followup_only") and len(steps) == 5 and next_send in {0, 2, 4} else "specific"
        result.append(dict(id=db.uid(str(r["EnrollmentId"])), name=r["Name"], state=r["State"],
                           phase=phase if active else None, step=r["StepIndex"], version=r["VersionNo"],
                           next_due_at=db.utc(r["DueAt"]) if active else None, reason=r["LastReason"]))
    return result, len(rows) > 25


def message_type(text):
    from app.institutional.agent_catalog import normalized
    value = normalized(text or "").strip()
    if not value:
        return "sin_texto"
    if re.search(r"\b(pago|pagar|volante|cuenta|consign|transfer|abono|cuota|precio|valor|cuanto)\w*", value):
        return "costos_pago"
    if re.search(r"\b(formulario|inscripcion|inscrib|documentos|diligenci)\w*", value):
        return "formulario_inscripcion"
    if re.search(r"\b(horario|jornada|cuando|semestre|clases|programa|carrera|informacion|beca)\w*", value):
        return "programa_horarios"
    if re.fullmatch(r"(?:muchas )?gracias[.! ]*|(?:ok|listo|vale|perfecto)[.! ]*", value):
        return "agradecimiento_confirmacion"
    if re.fullmatch(r"(?:hola|buenos dias|buenas tardes|buenas noches|buenas)[.! ]*", value):
        return "saludo"
    return "otro"


def inspect(c, s, target, until, identity, available):
    from app.institutional import campaigns, commercial_followup, followup_census
    from app.institutional.contact_preference import blocked
    trace = {}
    try:
        value, _, _ = assignment.plan(c, s, target, until, identity, available, diagnostics=trace)
        reason, proposed = "eligible", dict(flow=value["flow"], step=value["step"], due_at=value["due_at"])
    except HTTPException as exc:
        if exc.status_code >= 500:
            raise
        reason, proposed = str(exc.detail), None
    source = trace.get("source") or campaigns.person(c, s, identity)
    contact = db.uid(str(source["CanonicalContactId"]))
    if "incoming" not in trace:
        incoming, outgoing, _ = followup_census.latest(c, s, identity, source["ConversationId"])
    else:
        incoming, outgoing = trace["incoming"], trace["outgoing"]
    progress = trace.get("progress")
    if progress is None:
        progress, _ = commercial_followup.read(c, s, contact)
    old, truncated = journeys(c, s, contact)
    custom = json.loads(source.get("CustomValues") or "{}")
    interests = custom.get("pre_programas") or source.get("Interests") or source.get("Program") or ""
    account = db.one(c, "SELECT DisplayName FROM crm_channels2.Integration WHERE InstitutionId=? AND IntegrationId=?",
                     db.institution(s), source["IntegrationId"]) or {}
    def quote(message):
        return dict(text=(message.get("Body") or "")[:500], at=db.utc(message["CreatedAt"])) if message else None
    return dict(identity_id=identity, contact_id=contact, name=source["Name"],
                phone=str(source["ExternalId"]), account=account.get("DisplayName", ""),
                stage=source["Stage"], interests=interests, reason=reason, proposed=proposed,
                control_mode=source["ControlMode"], conversation_state=source["ConversationState"],
                no_contact=bool(blocked(c, s, contact)),
                progress={k: progress.get(k) for k in ("state", "label", "next_action")},
                incoming=quote(incoming), outgoing=quote(outgoing),
                message_type=message_type(incoming.get("Body") if incoming else ""),
                journeys=old, journeys_truncated=truncated, flows=trace.get("flows", []),
                eligible_flows=trace.get("eligible_flows"))


def install(app, s):
    @app.get("/api/institution/workspace/followup-assignments/audit")
    def audit(target: str, expires: str, cohort: str | None = None, cursor: str | None = None):
        target, until = db.uid(target), assignment.expiry(expires)
        with transaction(s, False, permission="crm.read") as c:
            for action in ("crm.read", "inbox.read", "campaigns.manage"):
                authorize(c, s, request_authority.get(), action)
            excluded, excluded_contacts = registered_sources(c, s, target, cohort)
            batch = assignment.candidates(c, s, cursor)
            available = assignment.flows(c, s, target)
            output, skipped = [], 0
            for row in batch:
                identity = db.uid(str(row["IdentityId"]))
                if identity in excluded or db.uid(str(row["CanonicalContactId"])) in excluded_contacts:
                    skipped += 1
                    continue
                output.append(inspect(c, s, target, until, identity, available))
            return dict(items=output, scanned=len(batch), skipped_registered=skipped, read_only=True,
                        next_cursor=db.uid(str(batch[-1]["IdentityId"])) if len(batch) == assignment.BATCH else None,
                        observed_at=db.utc(assignment.now()))
