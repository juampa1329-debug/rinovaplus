"""Owner-reviewed assignment of unanswered turns to existing approved flows.

Discovery is read-only. Registration queues signed reviews; the normal worker
revalidates each person before granting the scoped route and enrolling it.
"""
import hmac
import json
from datetime import timedelta
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import Field, model_validator

from app.institutional import db
from app.institutional.auth import authorize
from app.institutional.campaigns import now, key
from app.institutional.followup_recovery import stamp
from app.institutional.models import Strict
from app.institutional.policy import request_authority
from app.institutional.store import transaction

PURPOSE = "crm.reviewed_followup_assignment"
PREFIX = "fa-"
BATCH = 12
CASES = {"interest_confirmed", "form_sent", "form_reported_complete"}


def expiry(value):
    result = stamp(value)
    if result <= now() or result > now() + timedelta(days=14):
        raise HTTPException(422, "followup_assignment_expiry_invalid")
    return result


def immutable(value):
    # Only the server advances the clock. Scope and all approved message
    # definitions remain inside the proof when a pending milestone advances.
    return {k: v for k, v in value.items() if k not in {"step", "due_at", "message"}}


def proof(s, value):
    return db.bound_hash(s, immutable(value), PURPOSE).hex()


def flows(c, s, target):
    from app.institutional.campaigns import authority
    values = db.rows(c, "SELECT TOP(101) * FROM crm_campaign8.Record WHERE InstitutionId=? "
                     "AND Kind='flow' AND State='active'", db.institution(s))
    if len(values) > 100:
        raise HTTPException(409, "followup_assignment_flow_scope_limit")
    result = []
    for row in values:
        doc = json.loads(row["Document"])
        if (doc.get("followup_only") and doc.get("channel") == "whatsapp"
                and doc.get("integration_id") == target and doc.get("exit_on_response")
                and not doc.get("ab_test", {}).get("enabled")
                and not doc.get("description", "").startswith("siie-applicant-intake-v1:")):
            try:
                authority(c, s, row)
            except HTTPException as exc:
                if exc.status_code >= 500:
                    raise
                continue
            result.append((row, doc))
    return result


def history(c, s, contact, queue, outgoing_at):
    # Any existing journey for this original output is protective, including
    # cancelled/finished work. Expired executions use the separate recovery UI.
    return db.one(c,
        "SELECT TOP(1) e.EnrollmentId,e.State FROM crm_campaign8.Enrollment e "
        "WHERE e.InstitutionId=? AND e.CanonicalContactId=? AND (e.State IN('waiting','queued','paused','uncertain') "
        "OR (e.CreatedAt>=? AND EXISTS(SELECT 1 FROM crm_campaign8.Record f WHERE f.InstitutionId=e.InstitutionId "
        "AND f.RecordId=e.FlowId AND JSON_VALUE(f.Document,'$.followup_only')='true')) "
        "OR JSON_VALUE(e.Context,'$.source_campaign_queue_id')=? "
        "OR JSON_VALUE(e.Context,'$.source_outgoing_queue_id')=? "
        "OR EXISTS(SELECT 1 FROM crm_campaign8.Step st WHERE st.InstitutionId=e.InstitutionId "
        "AND st.EnrollmentId=e.EnrollmentId AND (st.NativeCampaignId IN(SELECT r.CampaignId "
        "FROM crm_broadcast7.Recipient r JOIN crm_broadcast7.Attempt a ON a.InstitutionId=r.InstitutionId "
        "AND a.RecipientId=r.RecipientId WHERE a.InstitutionId=e.InstitutionId AND a.QueueId=?) "
        "OR st.StepId IN(SELECT x.StepId FROM crm_campaign8.Event x WHERE x.InstitutionId=e.InstitutionId "
        "AND x.Kind='native_chat' AND JSON_VALUE(x.Document,'$.queue_id')=?))))",
        db.institution(s), contact, outgoing_at, queue, queue, queue, queue)


def plan(c, s, target, expires, identity, available, *, diagnostics=None):
    from app.institutional import campaigns, broadcast_templates as meta
    from app.institutional.broadcasts import consent
    from app.institutional.broadcast_prospects import prior_opt_out
    from app.institutional.campaign_sources import resolve, observed, guard as source_guard
    from app.institutional.campaign_inactivity import campaign_origin, anchor, entry_phase, project_program
    from app.institutional.channel_operations import account
    from app.institutional.commercial_followup import read
    from app.institutional.contact_preference import blocked
    from app.institutional.followup_census import classify, latest

    def explain(record, reason, **extra):
        if diagnostics is not None:
            diagnostics.setdefault("flows", []).append(dict(name=record["Name"], reason=reason, **extra))

    source = campaigns.person(c, s, identity)
    if diagnostics is not None:
        diagnostics["source"] = dict(source)
    channel = account(c, s, target)
    if channel["Channel"] != "whatsapp" or channel["RequestedStatus"] != "connected" or channel["VerifiedStatus"] != "verified":
        raise HTTPException(409, "followup_assignment_sender_not_ready")
    contact = db.uid(str(source["CanonicalContactId"]))
    if db.one(c, "SELECT TOP(1) i.IdentityId FROM crm_channels2.ExternalIdentity i "
              "JOIN crm_channels2.Integration a ON a.InstitutionId=i.InstitutionId AND a.IntegrationId=i.IntegrationId "
              "LEFT JOIN crm_workspace.Merge g ON g.SourceContactId=i.ContactId AND g.Active=1 "
              "WHERE i.InstitutionId=? AND a.Channel='whatsapp' AND i.ExternalId=? "
              "AND COALESCE(g.TargetContactId,i.ContactId)<>?", db.institution(s), str(source["ExternalId"]), contact):
        raise HTTPException(409, "followup_assignment_identity_review")
    progress, _ = read(c, s, contact)
    profile = db.one(c, "SELECT Type FROM crm.Contact WHERE ContactId=?", contact) or {}
    incoming, outgoing, pending = latest(c, s, identity, source["ConversationId"])
    if diagnostics is not None:
        diagnostics.update(progress=progress, incoming=incoming, outgoing=outgoing)
    group, _ = classify(dict(stage=source["Stage"], human=source["ControlMode"] == "human",
                            no_contact=blocked(c, s, contact), contact_type=profile.get("Type"), progress=progress,
                            incoming_at=incoming["CreatedAt"] if incoming else None,
                            incoming_sequence=incoming["Sequence"] if incoming else 0,
                            outgoing_at=outgoing["CreatedAt"] if outgoing else None,
                            outgoing_sequence=outgoing["Sequence"] if outgoing else 0,
                            pending_delivery=bool(pending)), now())
    if group != "awaiting_reply" and not (group == "progress_followup" and progress.get("state") in CASES):
        raise HTTPException(409, "followup_assignment_" + group)
    if not outgoing or not outgoing.get("QueueId"):
        raise HTTPException(409, "followup_assignment_receipt_required")
    if outgoing["CreatedAt"] < now() - timedelta(days=90):
        raise HTTPException(409, "followup_assignment_history_too_old")
    queue = db.uid(str(outgoing["QueueId"]))
    previous = history(c, s, contact, queue, outgoing["CreatedAt"])
    if diagnostics is not None:
        diagnostics["previous"] = previous
    if previous:
        raise HTTPException(409, "followup_assignment_existing_journey")
    if db.one(c, "SELECT TOP(1) i.IdentityId FROM crm_channels2.ExternalIdentity i "
              "LEFT JOIN crm_workspace.Merge g ON g.SourceContactId=i.ContactId AND g.Active=1 "
              "JOIN crm.Conversation v ON v.ConversationId=i.ConversationId "
              "WHERE i.InstitutionId=? AND COALESCE(g.TargetContactId,i.ContactId)=? "
              "AND (v.ControlMode='human' OR v.State='closed')", db.institution(s), contact):
        raise HTTPException(409, "followup_assignment_sibling_control")
    if db.one(c, "SELECT TOP(1) recent.ConsentId FROM crm_channels2.ExternalIdentity i "
              "LEFT JOIN crm_workspace.Merge g ON g.SourceContactId=i.ContactId AND g.Active=1 "
              "CROSS APPLY(SELECT TOP(1) z.ConsentId,z.State,z.Origin FROM crm_broadcast7.Consent z "
              "WHERE z.InstitutionId=i.InstitutionId AND z.IdentityId=i.IdentityId ORDER BY z.VersionNo DESC) recent "
              "WHERE i.InstitutionId=? AND COALESCE(g.TargetContactId,i.ContactId)=? "
              "AND recent.State='revoked' AND recent.Origin='administrative_unregistered_correction_v1'",
              db.institution(s), contact):
        raise HTTPException(409, "followup_assignment_unregistered_correction")
    # Apply the existing canonical reply fence even when source and destination
    # use the same account; no sibling response can be treated as silence.
    source_guard(c, s, dict(source, SourceIdentityId=identity,
                           SourceIntegrationId=db.uid(str(source["IntegrationId"])),
                           SourceControlEpoch=source["ControlEpoch"], TargetIncomingCount=source["IncomingCount"]),
                 dict(source_identity_id=identity, source_integration_id=db.uid(str(source["IntegrationId"])),
                      source_control_epoch=source["ControlEpoch"], target_incoming_count=source["IncomingCount"],
                      source_outgoing_queue_id=queue))
    if prior_opt_out(c, s, identity):
        raise HTTPException(409, "no_contact")
    if json.loads(source.get("CustomValues") or "{}").get("_rinovaDeleted") is True:
        raise HTTPException(409, "followup_assignment_deleted_profile")
    interests = json.loads(source.get("CustomValues") or "{}").get("pre_programas", "") or source.get("Interests", "")
    if len({v.strip().casefold() for v in interests.split("|") if v.strip()}) > 1:
        raise HTTPException(409, "followup_assignment_multiple_interests")
    source_grant = consent(c, s, identity)
    if source_grant and source_grant["State"] != "granted":
        raise HTTPException(409, "followup_assignment_revoked")
    from_campaign = bool(db.one(c,
        "SELECT TOP(1) a.QueueId FROM crm_broadcast7.Attempt a WHERE a.InstitutionId=? AND a.QueueId=?",
        db.institution(s), queue))
    choices, resolved_routes, observed_routes = [], {}, {}
    for record, doc in available:
        states = doc.get("entry_conditions", {}).get("followup_states", [])
        if group == "progress_followup":
            if progress["state"] not in states:
                explain(record, "progress_state_not_matched")
                continue
        elif states or campaign_origin(doc) != from_campaign:
            explain(record, "source_origin_not_matched")
            continue
        try:
            if db.uid(str(source["IntegrationId"])) == target:
                p = dict(source)
            else:
                # Cache only this person's route within this plan invocation.
                # Different reviewed account scopes still require resolution.
                route_scope = (doc.get("integration_id"), tuple(sorted(doc.get("source_integration_ids", []))),
                               doc.get("followup_only"), doc.get("contact_basis"), doc.get("followup_origin", "conversation"))
                if route_scope not in resolved_routes:
                    resolved_routes[route_scope] = resolve(c, s, doc, identity)
                p = dict(resolved_routes[route_scope])
            p["CommercialProgress"] = progress
            project_program(c, s, doc, p)
            if not campaigns.matches(p, doc.get("entry_conditions", {})):
                explain(record, "program_or_segment_not_matched")
                continue
            target_identity = db.uid(str(p["IdentityId"]))
            grant = consent(c, s, target_identity)
            if prior_opt_out(c, s, target_identity) or (grant and grant["State"] != "granted"):
                explain(record, "target_optout_or_revoked")
                continue
            if campaign_origin(doc):
                origin = anchor(c, s, doc, p, queue)
            else:
                receipt_scope = (p.get("SourceIdentityId", p["IdentityId"]), p.get("SourceIntegrationId", p["IntegrationId"]))
                if receipt_scope not in observed_routes:
                    observed_routes[receipt_scope] = observed(c, s, p, queue)
                origin = observed_routes[receipt_scope]
            if not origin:
                explain(record, "original_receipt_not_matched")
                continue
            if campaign_origin(doc):
                p["SourceCampaignQueueId"] = queue
            denied = campaigns.reasons(c, s, doc, p)
            if set(denied) - {"marketing_consent_required"}:
                explain(record, "live_exclusions", exclusions=sorted(set(denied) - {"marketing_consent_required"}))
                continue
            steps = doc.get("steps", [])
            if len(steps) == 5 and doc.get("followup_clock") == "last_outgoing":
                index, _ = entry_phase(origin["ObservedAt"])
            elif len(steps) == 5 and campaign_origin(doc):
                index, _ = entry_phase(origin["ObservedAt"])
            else:
                # Advance reminders are activated after their original 8-hour
                # threshold, rather than delaying another eight hours now.
                if origin["ObservedAt"] + timedelta(hours=8) > now():
                    explain(record, "advance_threshold_not_due")
                    continue
                index = 0
            step = steps[index]
            selected = campaigns.send_document(doc, step, "A", person=p)
            if not step.get("meta_template_id") or step.get("crm_template_id"):
                explain(record, "current_step_is_not_meta", step=index)
                continue  # this reviewed route uses an approved Meta template
            template = meta.latest(c, s, selected["template_id"])
            if template["ProviderStatus"] != "APPROVED" or template["Paused"] or template["Origin"] != "provider":
                explain(record, "meta_template_not_ready", status=template["ProviderStatus"], paused=template["Paused"])
                continue
            _, message = meta.parameters(template, selected, p, record["Name"])
            choices.append((record, p, grant, index, origin["ObservedAt"], message,
                            bool(steps and steps[0].get("crm_template_id"))))
            explain(record, "eligible", step=index)
        except HTTPException as exc:
            if exc.status_code >= 500:
                raise
            explain(record, str(exc.detail))
    # Prefer the original hybrid journey when its due step is already Meta.
    # A manual all-Meta alternative only fills a step that cannot use CRM text.
    hybrid = [choice for choice in choices if choice[-1]]
    if hybrid:
        choices = hybrid
    if diagnostics is not None:
        diagnostics["eligible_flows"] = len(choices)
    if len(choices) != 1:
        raise HTTPException(409, "followup_assignment_unique_approved_flow_required")
    record, p, grant, index, observed_at, message, _ = choices[0]
    doc = json.loads(record["Document"])
    descriptors = {}
    for number, step in enumerate(doc["steps"]):
        if step.get("kind") != "send" or not step.get("meta_template_id") or step.get("crm_template_id"):
            continue
        selected = campaigns.send_document(doc, step, "A", person=p)
        template = meta.latest(c, s, selected["template_id"])
        if template["ProviderStatus"] != "APPROVED" or template["Paused"] or template["Origin"] != "provider":
            explain(record, "meta_sequence_step_not_ready", step=number, status=template["ProviderStatus"], paused=template["Paused"])
            raise HTTPException(409, "followup_assignment_approved_sequence_required")
        parameters, text = meta.parameters(template, selected, p, record["Name"])
        descriptors[str(number)] = dict(template_id=selected["template_id"], version=selected["template_version"],
                                        definition=meta.fingerprint(json.loads(template["Definition"])),
                                        parameters=parameters, message=text)
    frozen = dict(source_identity=identity, target=target, expires=db.utc(expires),
                  canonical_contact=contact, identity_id=db.uid(str(p["IdentityId"])),
                  source_queue=queue, outgoing_id=db.uid(str(outgoing["MessageId"])),
                  incoming_id=db.uid(str(incoming["MessageId"])) if incoming else None,
                  flow=db.uid(str(record["RecordId"])), version=record["CurrentVersion"],
                  revision=record["Revision"], epoch=record["Epoch"], context=campaigns.snapshot(p),
                  grant_id=db.uid(str(grant["ConsentId"])) if grant else None,
                  grant_version=grant["VersionNo"] if grant else 0, step=index,
                  observed_at=db.utc(observed_at), step_messages=descriptors,
                  due_at=observed_at.isoformat(), message=message)
    # Entry-phase due_at is "now" for an overdue step. Store the immutable
    # original threshold so signatures remain stable while the review runs.
    frozen["due_at"] = db.utc(observed_at + timedelta(hours=60 if index == 4 else 36 if index == 2 else 8))
    return frozen, source["Name"], record["Name"]


class Chosen(Strict):
    source_identity: str
    signature: str = Field(pattern=r"^[a-f0-9]{64}$")

    @model_validator(mode="after")
    def valid(self):
        self.source_identity = str(UUID(self.source_identity))
        return self


class Register(Strict):
    operation_id: str
    cohort: str
    target: str
    expires: str
    evidence: str = Field(min_length=10, max_length=1000)
    confirmed: bool
    items: list[Chosen] = Field(min_length=1, max_length=4)

    @model_validator(mode="after")
    def valid(self):
        for field in ("operation_id", "cohort", "target"):
            setattr(self, field, str(UUID(getattr(self, field))))
        if not self.confirmed or len({i.source_identity for i in self.items}) != len(self.items):
            raise ValueError("followup_assignment_confirmation_required")
        return self


def register(s, body):
    expires = expiry(body.expires)
    with transaction(s, True, permission="crm.write") as c:
        actor = authorize(c, s, request_authority.get(), "campaigns.manage", recent=True)
        for permission in ("crm.write", "inbox.write"):
            authorize(c, s, request_authority.get(), permission)
        digest, prior = db.replay(c, s, actor["UserId"], body.operation_id, PURPOSE, body.cohort, body.model_dump())
        if prior is not None:
            return prior
        values, held, duplicate = [], {}, 0
        available = flows(c, s, body.target)
        from app.institutional.campaigns import event
        for chosen in body.items:
            try:
                value, _, _ = plan(c, s, body.target, expires, chosen.source_identity, available)
                if not hmac.compare_digest(proof(s, value), chosen.signature):
                    raise HTTPException(409, "followup_assignment_preview_changed")
                fence = key(PURPOSE, value["canonical_contact"], value["source_queue"])
                if db.one(c, "SELECT EventId FROM crm_campaign8.Event WHERE InstitutionId=? AND SourceKey=?",
                          db.institution(s), fence):
                    duplicate += 1
                    continue
                event(c, s, "followup_assignment_scheduled", dict(cohort=body.cohort),
                      record=value["flow"], actor=actor["UserId"], source=fence)
                values.append(value)
            except HTTPException as exc:
                if exc.status_code >= 500:
                    raise
                held[str(exc.detail)] = held.get(str(exc.detail), 0) + 1
        document = dict(state="pending" if values else "complete", cohort=body.cohort, target=body.target,
                        items=values, index=0, outcomes=[], held=held, duplicates=duplicate, evidence=body.evidence,
                        approval=dict(ActorId=str(actor["UserId"]), ActorSessionId=str(actor["SessionId"]), ActorAuthVersion=actor["AuthVersion"]))
        section = PREFIX + UUID(body.operation_id).hex
        c.execute("INSERT crm_access.Setting(InstitutionId,Section,Document,Revision,UpdatedAt,UpdatedBy) "
                  "VALUES(?,?,?,1,SYSUTCDATETIME(),?)", db.institution(s), section, json.dumps(document), actor["UserId"])
        c.execute("INSERT crm_access.SettingHistory(InstitutionId,Section,Revision,Document,RecordedAt,ActorId) "
                  "VALUES(?,?,1,?,SYSUTCDATETIME(),?)", db.institution(s), section, json.dumps(document), actor["UserId"])
        result = dict(registered=len(values), held=held, duplicates=duplicate, consents_created=0, messages_created=0)
        db.record_operation(c, s, actor["UserId"], body.operation_id, PURPOSE, body.cohort, digest, result)
        db.audit(c, s, actor["UserId"], PURPOSE, body.cohort, count=len(values), reason="owner_reviewed_followup_assignment")
        return result


def process_one(s):
    from app.institutional import campaign_runtime as runtime
    from app.institutional.broadcasts import authority
    from app.institutional.campaigns import enabled, get
    with transaction(s, True, anonymous=True) as c:
        if not enabled(c, s):
            return False
        queued = db.one(c, "SELECT TOP(1) Section,Document,Revision FROM crm_access.Setting WHERE InstitutionId=? "
                        "AND Section LIKE 'fa-%' AND JSON_VALUE(Document,'$.state')='pending' ORDER BY UpdatedAt,Section", db.institution(s))
        if not queued:
            return False
        if c.execute("SELECT COUNT(*) FROM crm_campaign8.Enrollment WHERE InstitutionId=? "
                     "AND State IN('waiting','queued','paused','uncertain')", db.institution(s)).fetchval() >= 500:
            return False
        document = json.loads(queued["Document"])
        frozen = document["items"][document["index"]]
        outcome, reason, enrollment_id = "held", None, None
        c.execute("SAVE TRANSACTION followup_assignment_item")
        try:
            actor = authority(c, s, document["approval"])
            if not {"crm.write", "inbox.write", "campaigns.manage"}.issubset(json.loads(actor["Actions"])):
                raise HTTPException(403, "followup_assignment_authority_revoked")
            available = [(r, d) for r, d in flows(c, s, frozen["target"]) if db.uid(str(r["RecordId"])) == frozen["flow"]]
            current, _, _ = plan(c, s, frozen["target"], expiry(frozen["expires"]), frozen["source_identity"], available)
            if immutable(current) != immutable(frozen) or current["step"] < frozen["step"]:
                raise HTTPException(409, "followup_assignment_preview_changed")
            consent_id = str(uuid4())
            c.execute("INSERT crm_broadcast7.Consent(InstitutionId,ConsentId,IntegrationId,IdentityId,VersionNo,State,"
                      "Evidence,Origin,ExpiresAt,ActorId,OperationId) VALUES(?,?,?,?,?,'granted',?,'owner_reviewed_followup_assignment',?,?,?)",
                      db.institution(s), consent_id, frozen["target"], frozen["identity_id"], frozen["grant_version"]+1,
                      document["evidence"], stamp(frozen["expires"]), actor["UserId"], consent_id)
            result = runtime.enroll(c, s, get(c, s, frozen["flow"]), frozen["identity_id"],
                                    key(PURPOSE, frozen["canonical_contact"], frozen["source_queue"]),
                                    source_queue_id=frozen["source_queue"], source_identity_id=frozen["source_identity"])
            if not result.get("enrolled") or result.get("duplicate"):
                raise HTTPException(409, result.get("reason", "followup_assignment_existing_journey"))
            outcome = "enrolled"
            enrollment_id = result["id"]
        except HTTPException as exc:
            c.execute("ROLLBACK TRANSACTION followup_assignment_item")
            if exc.status_code >= 500:
                raise
            reason = str(exc.detail)
        document["outcomes"].append(dict(outcome=outcome, reason=reason, enrollment_id=enrollment_id))
        document["index"] += 1
        if document["index"] == len(document["items"]):
            document["state"] = "complete"
        c.execute("UPDATE crm_access.Setting SET Document=?,Revision=Revision+1,UpdatedAt=SYSUTCDATETIME() "
                  "WHERE InstitutionId=? AND Section=? AND Revision=?", json.dumps(document), db.institution(s), queued["Section"], queued["Revision"])
        if c.rowcount != 1:
            raise HTTPException(409, "followup_assignment_queue_changed")
        return True


def candidates(c, s, cursor):
    return db.rows(c, "SELECT TOP(12) i.IdentityId,COALESCE(g.TargetContactId,i.ContactId) AS CanonicalContactId FROM crm_channels2.ExternalIdentity i "
                   "LEFT JOIN crm_workspace.Merge g ON g.SourceContactId=i.ContactId AND g.Active=1 "
                   "JOIN crm_channels2.Integration a ON a.InstitutionId=i.InstitutionId AND a.IntegrationId=i.IntegrationId "
                   "JOIN crm.Conversation v ON v.ConversationId=i.ConversationId AND v.ControlMode<>'human' AND v.State<>'closed' "
                   "WHERE i.InstitutionId=? AND a.Channel='whatsapp' "
                   "AND EXISTS(SELECT 1 FROM crm_channels2.SendJob q WHERE q.InstitutionId=i.InstitutionId "
                   "AND q.IdentityId=i.IdentityId AND q.ExternalId IS NOT NULL AND q.State IN('sent','delivered','read')) "
                   + ("AND i.IdentityId>? " if cursor else "") + "ORDER BY i.IdentityId",
                   db.institution(s), *((db.uid(cursor),) if cursor else ()))


class SelectedReview(Strict):
    target: str
    expires: str
    cohort: str | None = None
    identities: list[str] = Field(min_length=1, max_length=BATCH)

    @model_validator(mode="after")
    def valid(self):
        self.target = str(UUID(self.target))
        self.cohort = str(UUID(self.cohort)) if self.cohort else None
        self.identities = [str(UUID(v)) for v in self.identities]
        if len(set(self.identities)) != len(self.identities):
            raise ValueError("distinct_reviewed_identities_required")
        return self


def selected_preview(s, body):
    from app.institutional.followup_assignment_audit import registered_sources

    until = expiry(body.expires)
    with transaction(s, False, permission="crm.read") as c:
        for action in ("crm.read", "inbox.read", "campaigns.manage"):
            authorize(c, s, request_authority.get(), action)
        excluded, contacts = registered_sources(c, s, body.target, body.cohort)
        available, items, held = flows(c, s, body.target), [], {}
        from app.institutional.campaigns import person
        for identity in body.identities:
            try:
                if identity in excluded or db.uid(str(person(c, s, identity)["CanonicalContactId"])) in contacts:
                    raise HTTPException(409, "followup_assignment_already_registered")
                value, name, flow = plan(c, s, body.target, until, identity, available)
                items.append(dict(source_identity=identity, contact_id=value["canonical_contact"], name=name, flow=flow,
                                  step=value["step"], due_at=value["due_at"], message=value["message"], signature=proof(s, value)))
            except HTTPException as exc:
                if exc.status_code >= 500:
                    raise
                held[str(exc.detail)] = held.get(str(exc.detail), 0) + 1
        return dict(items=items, held=held, scanned=len(body.identities), next_cursor=None, read_only=True)


def install(app, s):
    @app.post("/api/institution/workspace/followup-assignments/preview-selected")
    def selected(body: SelectedReview):
        return selected_preview(s, body)

    @app.get("/api/institution/workspace/followup-assignments/preview")
    def preview(target: str, expires: str, cursor: str | None = None):
        target, until = db.uid(target), expiry(expires)
        with transaction(s, False, permission="crm.read") as c:
            authorize(c, s, request_authority.get(), "crm.read")
            authorize(c, s, request_authority.get(), "campaigns.manage")
            batch = candidates(c, s, cursor)
            available, items, held = flows(c, s, target), [], {}
            for candidate in batch:
                identity = db.uid(str(candidate["IdentityId"]))
                try:
                    value, name, flow = plan(c, s, target, until, identity, available)
                    items.append(dict(source_identity=identity, contact_id=value["canonical_contact"], name=name, flow=flow,
                                      step=value["step"], due_at=value["due_at"], message=value["message"], signature=proof(s, value)))
                except HTTPException as exc:
                    if exc.status_code >= 500:
                        raise
                    held[str(exc.detail)] = held.get(str(exc.detail), 0) + 1
            return dict(items=items, held=held, scanned=len(batch), read_only=True,
                        next_cursor=db.uid(str(batch[-1]["IdentityId"])) if len(batch) == BATCH else None)

    @app.post("/api/institution/workspace/followup-assignments/register")
    def create(body: Register):
        return register(s, body)

    @app.get("/api/institution/workspace/followup-assignments/status")
    def status(target: str, cohort: str):
        with transaction(s, False, permission="crm.read") as c:
            authorize(c, s, request_authority.get(), "crm.read")
            authorize(c, s, request_authority.get(), "campaigns.manage")
            documents = db.rows(c, "SELECT Document FROM crm_access.Setting WHERE InstitutionId=? "
                               "AND Section LIKE 'fa-%' AND JSON_VALUE(Document,'$.target')=? "
                               "AND JSON_VALUE(Document,'$.cohort')=?", db.institution(s), db.uid(target), db.uid(cohort))
            registered = pending = enrolled = duplicates = 0
            enrollment_ids = []
            held = {}
            for row in documents:
                d = json.loads(row["Document"])
                registered += len(d["items"])
                pending += len(d["items"]) - d["index"]
                duplicates += d.get("duplicates", 0)
                for reason, count in d["held"].items():
                    held[reason] = held.get(reason, 0) + count
                for item in d["outcomes"]:
                    enrolled += item["outcome"] == "enrolled"
                    if item.get("enrollment_id"):
                        enrollment_ids.append(db.uid(item["enrollment_id"]))
                    if item["reason"]:
                        held[item["reason"]] = held.get(item["reason"], 0) + 1
            if len(enrollment_ids) > 5000:
                raise HTTPException(413, "followup_assignment_report_scope_limit")
            phases, states, dates = {}, {}, {}
            runs = db.rows(c, "SELECT EnrollmentId,State,StepIndex,DueAt FROM crm_campaign8.Enrollment WHERE InstitutionId=? "
                           "AND EnrollmentId IN(SELECT CONVERT(uniqueidentifier,value) FROM OPENJSON(?))",
                           db.institution(s), json.dumps(enrollment_ids)) if enrollment_ids else []
            for run in runs:
                state = run["State"]
                states[state] = states.get(state, 0) + 1
                if state not in {"waiting", "queued", "paused", "uncertain"}:
                    continue
                phase = "8h" if run["StepIndex"] == 0 else "36h" if run["StepIndex"] <= 2 else "60h"
                phases[phase] = phases.get(phase, 0) + 1
                if state in {"waiting", "queued"}:
                    due = db.utc(run["DueAt"])
                    dates[phase] = min(dates.get(phase, due), due)
            active = c.execute("SELECT COUNT(*) FROM crm_campaign8.Enrollment WHERE InstitutionId=? "
                               "AND State IN('waiting','queued','paused','uncertain')", db.institution(s)).fetchval()
            return dict(registered=registered, pending=pending, enrolled=enrolled, duplicates=duplicates,
                        capacity=dict(active=active, maximum=500),
                        held=held, phases=phases, next_due_at=dates, execution_states=states, read_only=True)
