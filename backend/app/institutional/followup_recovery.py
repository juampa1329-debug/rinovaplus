"""Explicit, scoped renewal and closure recovery; never restarts past messages."""

import hmac
import json
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import Field, model_validator

from app.institutional import db
from app.institutional.auth import authorize
from app.institutional.campaign_models import next_allowed, now
from app.institutional.policy import request_authority
from app.institutional.models import Strict
from app.institutional.store import transaction

PURPOSE = "crm.expired_followup_recovery"
PREFIX = "fr-"


def stamp(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return value.replace(tzinfo=None) if value.tzinfo is None else value.astimezone(timezone.utc).replace(tzinfo=None)


def closure_due(run, steps):
    """Use original receipt anchor or a persisted wait; never date an invented chat."""
    context = json.loads(run["Context"])
    anchor = context.get("source_delivered_at") or context.get("source_outgoing_at")
    if anchor:
        return stamp(anchor) + timedelta(hours=60)
    index = run["StepIndex"]
    step = next((v for v in steps if v["StepIndex"] == index), None)
    if index in (3, 4) and step:
        return stamp(step["DueAt"])
    if index in (1, 2) and step:
        return stamp(step["DueAt"]) + timedelta(hours=24)
    raise HTTPException(409, "recovery_original_schedule_required")


def signature(s, value):
    return db.bound_hash(s, value, PURPOSE).hex()


class Scope:
    def __init__(self, target, cutoff, expires, cohort):
        self.target, self.cohort = db.uid(target), db.uid(cohort)
        self.cutoff, self.expires = stamp(cutoff), stamp(expires)
        if self.cutoff > now() or self.cutoff < now() - timedelta(days=14):
            raise HTTPException(422, "recovery_cutoff_invalid")
        if self.expires <= now() or self.expires > now() + timedelta(days=14):
            raise HTTPException(422, "recovery_expiry_invalid")


def targets(c, s, target):
    from app.institutional.campaign_replacement import shape
    return [r for r in db.rows(c, "SELECT TOP(101) * FROM crm_campaign8.Record WHERE InstitutionId=? "
                              "AND Kind='flow' AND State='active'", db.institution(s))
            if (d := json.loads(r["Document"])).get("integration_id") == target and shape(d)
            and d.get("channel") == "whatsapp" and d.get("contact_basis") == "marketing"
            and d["steps"][4].get("meta_template_id") and not d["steps"][4].get("crm_template_id")]


def plan(c, s, scope, identity, flows):
    from app.institutional import campaign_runtime as runtime, broadcast_templates as meta
    from app.institutional.broadcasts import consent
    from app.institutional.broadcast_prospects import prior_opt_out
    from app.institutional.campaigns import get, person, reasons, snapshot, send_document
    from app.institutional.campaign_inactivity import project_program
    from app.institutional.channel_operations import account
    from app.institutional.commercial_followup import read, BASELINE
    from app.institutional.followup_census import latest

    p = person(c, s, identity)
    if json.loads(p.get("CustomValues") or "{}").get("_rinovaDeleted") is True:
        raise HTTPException(409,"recovery_deleted_profile_excluded")
    if db.uid(str(p["IntegrationId"])) != scope.target:
        raise HTTPException(409, "recovery_original_sender_required")
    channel = account(c, s, scope.target)
    if channel["Channel"] != "whatsapp" or channel["RequestedStatus"] != "connected" or channel["VerifiedStatus"] != "verified":
        raise HTTPException(409, "recovery_verified_sender_required")
    profile = db.one(c, "SELECT Type FROM crm.Contact WHERE ContactId=?", p["CanonicalContactId"])
    if any(v in str((profile or {}).get("Type") or "").casefold() for v in ("estudiante", "matriculad")):
        raise HTTPException(409, "recovery_student_excluded")
    progress, _ = read(c, s, p["CanonicalContactId"])
    if progress.get("state") and progress["state"] not in BASELINE:
        raise HTTPException(409, "recovery_progress_excluded")
    incoming, outgoing, pending = latest(c, s, identity, p["ConversationId"])
    if pending or not outgoing or not outgoing.get("QueueId"):
        raise HTTPException(409, "recovery_delivery_review_required")
    if incoming and (incoming["CreatedAt"], incoming["Sequence"]) > (outgoing["CreatedAt"], outgoing["Sequence"]):
        raise HTTPException(409, "campaign_response_received")
    linked = db.rows(c, "SELECT TOP(2) e.* FROM crm_campaign8.Enrollment e JOIN crm_campaign8.Step st "
                     "ON st.InstitutionId=e.InstitutionId AND st.EnrollmentId=e.EnrollmentId "
                     "WHERE e.InstitutionId=? AND e.IdentityId=? AND (st.NativeCampaignId IN("
                     "SELECT r.CampaignId FROM crm_broadcast7.Recipient r JOIN crm_broadcast7.Attempt a "
                     "ON a.InstitutionId=r.InstitutionId AND a.RecipientId=r.RecipientId WHERE r.InstitutionId=? AND a.QueueId=?) "
                     "OR st.StepId IN(SELECT x.StepId FROM crm_campaign8.Event x WHERE x.InstitutionId=? "
                     "AND x.Kind='native_chat' AND JSON_VALUE(x.Document,'$.queue_id')=?)) "
                     "ORDER BY e.CreatedAt DESC,e.EnrollmentId", db.institution(s), identity, db.institution(s),
                     outgoing["QueueId"], db.institution(s), db.uid(str(outgoing["QueueId"])))
    if len(linked) != 1:
        raise HTTPException(409, "recovery_unique_execution_required")
    run = linked[0]
    if db.one(c,"SELECT TOP(1) EventId FROM crm_campaign8.Event WHERE InstitutionId=? AND EnrollmentId=? "
              "AND Kind='recovery_scheduled' AND JSON_VALUE(Document,'$.cohort')<>?",
              db.institution(s),run["EnrollmentId"],scope.cohort):
        raise HTTPException(409,"recovery_already_scheduled")
    if run["State"] != "cancelled" or run["LastReason"] != "marketing_consent_required" or stamp(run["UpdatedAt"]) > scope.cutoff:
        raise HTTPException(409, "recovery_scope_changed")
    if run["StepIndex"] not in range(5):
        raise HTTPException(409, "recovery_sequence_already_finished")
    old = get(c, s, str(run["FlowId"]))
    old_doc = json.loads(old["Document"])
    if old["CurrentVersion"] != run["VersionNo"]:
        # A corrected deadline creates a new version on the same flow. Review
        # the immutable version actually used by this cancelled enrollment;
        # the destination below must still pass all current dispatch guards.
        source = db.one(c, "SELECT Document FROM crm_campaign8.Version WHERE InstitutionId=? "
                        "AND RecordId=? AND VersionNo=? AND Kind='flow'",
                        db.institution(s), run["FlowId"], run["VersionNo"])
        if not source:
            raise HTTPException(409, "recovery_original_version_changed")
        old_doc = json.loads(source["Document"])
    from app.institutional.campaign_replacement import shape
    if not shape(old_doc):
        raise HTTPException(409, "recovery_original_version_changed")
    steps = db.rows(c, "SELECT * FROM crm_campaign8.Step WHERE InstitutionId=? AND EnrollmentId=? ORDER BY StepIndex",
                    db.institution(s), run["EnrollmentId"])
    closing = next((v for v in steps if v["StepIndex"] == 4), None)
    if closing and (closing.get("NativeCampaignId") or runtime_links(c, s, closing)):
        raise HTTPException(409, "recovery_closure_already_prepared")
    due = closure_due(run, steps)
    next_index = 4 if due <= now() or run["StepIndex"] >= 3 else 2
    pending_due = due if next_index == 4 else due - timedelta(hours=24)
    pending_step = next((v for v in steps if v["StepIndex"] == next_index), None)
    if pending_step and (pending_step.get("NativeCampaignId") or runtime_links(c,s,pending_step)):
        raise HTTPException(409,"recovery_pending_step_already_prepared")
    previous = consent(c, s, identity)
    if (not previous or previous["State"] != "granted" or not previous["ExpiresAt"]
            or stamp(previous["ExpiresAt"]) > now() or prior_opt_out(c, s, identity)):
        raise HTTPException(409, "recovery_expired_grant_required")
    # Any sibling's response, manual control, closure, or newer output is protective.
    siblings = db.rows(c, "SELECT TOP(9) i.IdentityId,i.ConversationId,v.ControlMode,v.State FROM crm_channels2.ExternalIdentity i "
                     "LEFT JOIN crm_workspace.Merge g ON g.SourceContactId=i.ContactId AND g.Active=1 "
                     "JOIN crm.Conversation v ON v.ConversationId=i.ConversationId AND v.ContactId=i.ContactId "
                     "WHERE i.InstitutionId=? AND COALESCE(g.TargetContactId,i.ContactId)=? ORDER BY i.IdentityId",
                     db.institution(s), p["CanonicalContactId"])
    if len(siblings)>8:
        raise HTTPException(409,"recovery_identity_group_review_required")
    if incoming and incoming["CreatedAt"]>run["CreatedAt"]:
        raise HTTPException(409, "recovery_sibling_activity_review_required")
    for sibling in siblings:
        if sibling["ControlMode"]=="human" or sibling["State"]=="closed":
            raise HTTPException(409,"recovery_sibling_activity_review_required")
        if db.uid(str(sibling["IdentityId"]))==identity:
            continue
        other_in,other_out,other_pending=latest(c,s,str(sibling["IdentityId"]),sibling["ConversationId"])
        if (other_pending or (other_in and other_in["CreatedAt"]>run["CreatedAt"])
                or (other_out and other_out["CreatedAt"]>outgoing["CreatedAt"])):
            raise HTTPException(409,"recovery_sibling_activity_review_required")
    if db.one(c, "SELECT TOP(1) EnrollmentId FROM crm_campaign8.Enrollment WHERE InstitutionId=? "
              "AND CanonicalContactId=? AND State IN('waiting','queued','paused','uncertain')",
              db.institution(s), p["CanonicalContactId"]):
        raise HTTPException(409, "recovery_existing_execution")
    project_program(c, s, old_doc, p)
    frozen = json.loads(run["Context"])
    if any(frozen.get(k) != value for k, value in snapshot(p).items()):
        raise HTTPException(409, "recovery_original_context_changed")
    choices = []
    for target in flows:
        d = json.loads(target["Document"])
        if d.get("followup_origin", "conversation") != old_doc.get("followup_origin", "conversation"):
            continue
        probe = dict(p)
        if frozen.get("source_campaign_queue_id"):
            probe["SourceCampaignQueueId"] = frozen["source_campaign_queue_id"]
        denied = reasons(c, s, d, probe)
        if set(denied) <= {"marketing_consent_required"}:
            choices.append((target, d, probe))
    if len(choices) != 1:
        raise HTTPException(409, "recovery_unique_approved_flow_required")
    target, doc, p = choices[0]
    candidate = dict(run, FlowId=target["RecordId"], VersionNo=target["CurrentVersion"], FlowEpoch=target["Epoch"],
                     TriggerId=None, TriggerVersion=None, State="waiting", StepIndex=next_index)
    try:
        runtime.guard(c, s, candidate)
    except HTTPException as exc:
        if exc.detail != "marketing_consent_required":
            raise
    selected = send_document(doc, doc["steps"][next_index], run["Variant"], person=p)
    template = meta.latest(c, s, selected["template_id"])
    if template["ProviderStatus"] != "APPROVED" or template["Paused"] or template["Origin"] != "provider":
        raise HTTPException(409, "recovery_approved_template_required")
    _, preview = meta.parameters(template, selected, p, target["Name"])
    value = dict(identity_id=identity, enrollment_id=db.uid(str(run["EnrollmentId"])),
                 canonical_contact=db.uid(str(p["CanonicalContactId"])), target=scope.target,
                 cutoff=scope.cutoff.isoformat(), expires=scope.expires.isoformat(), cohort=scope.cohort,
                 source_flow=db.uid(str(run["FlowId"])), source_version=run["VersionNo"], source_epoch=run["FlowEpoch"],
                 source_step=run["StepIndex"], source_updated=stamp(run["UpdatedAt"]).isoformat(),
                 context=frozen, progress=progress, outgoing_id=db.uid(str(outgoing["MessageId"])),
                 grant_id=db.uid(str(previous["ConsentId"])), grant_version=previous["VersionNo"],
                 target_flow=db.uid(str(target["RecordId"])), target_version=target["CurrentVersion"], target_epoch=target["Epoch"],
                 target_revision=target["Revision"], original_closure_due=due.isoformat(), message=preview)
    if next_index!=4:
        value.update(recovery_step=next_index,recovery_due=pending_due.isoformat())
    return value, p["Name"], target["Name"]


def runtime_links(c, s, step):
    from app.institutional.campaign_chat import links
    return links(c, s, step)


class Review(Strict):
    target: str
    cohort: str
    cutoff: str
    expires: str
    identities: list[str] = Field(min_length=1, max_length=4)

    @model_validator(mode="after")
    def valid(self):
        self.target, self.cohort = str(UUID(self.target)), str(UUID(self.cohort))
        self.identities = [str(UUID(v)) for v in self.identities]
        if len(set(self.identities)) != len(self.identities):
            raise ValueError("distinct_recoveries_required")
        return self


class Register(Strict):
    operation_id: str
    target: str
    cohort: str
    cutoff: str
    expires: str
    evidence: str = Field(min_length=10, max_length=1000)
    items: list[dict[str, str]] = Field(min_length=1, max_length=4)
    confirmed: bool

    @model_validator(mode="after")
    def valid(self):
        self.operation_id, self.target, self.cohort = [str(UUID(v)) for v in (self.operation_id,self.target,self.cohort)]
        if not self.confirmed or len({v.get("identity_id") for v in self.items}) != len(self.items):
            raise ValueError("reviewed_distinct_recoveries_required")
        for item in self.items:
            item["identity_id"] = str(UUID(item["identity_id"]))
            if set(item) != {"identity_id","signature"} or len(item["signature"]) != 64:
                raise ValueError("recovery_signature_required")
        return self


def register(s, body):
    scope = Scope(body.target, body.cutoff, body.expires, body.cohort)
    with transaction(s, True, permission="crm.write") as c:
        actor = authorize(c, s, request_authority.get(), "campaigns.manage", recent=True)
        for permission in ("crm.write", "inbox.write"):
            authorize(c, s, request_authority.get(), permission)
        digest, prior = db.replay(c, s, actor["UserId"], body.operation_id, PURPOSE, scope.cohort, body.model_dump())
        if prior is not None:
            return prior
        available = targets(c, s, scope.target)
        values, duplicates, held = [], 0, []
        from app.institutional.campaigns import event, key
        existing = db.rows(c, "SELECT Document FROM crm_access.Setting WHERE InstitutionId=? AND Section LIKE 'fr-%' "
                           "AND JSON_VALUE(Document,'$.cohort')=?", db.institution(s),scope.cohort)
        if sum(len(json.loads(v["Document"])["items"]) for v in existing) + len(body.items) > 672:
            raise HTTPException(409,"recovery_cohort_limit")
        for chosen in body.items:
            try:
                value, _, _ = plan(c, s, scope, chosen["identity_id"], available)
                if not hmac.compare_digest(signature(s, value), chosen["signature"]):
                    raise HTTPException(409, "recovery_preview_changed")
            except HTTPException as exc:
                if exc.status_code>=500:
                    raise
                held.append(dict(identity_id=chosen["identity_id"],reason=str(exc.detail)))
                continue
            dedupe = key(PURPOSE, scope.cohort, scope.target, value["canonical_contact"])
            if db.one(c, "SELECT EventId FROM crm_campaign8.Event WHERE InstitutionId=? AND SourceKey=?", db.institution(s), dedupe):
                duplicates += 1
                continue
            event(c, s, "recovery_scheduled", dict(cohort=scope.cohort, canonical_contact=value["canonical_contact"], target=scope.target),
                  enrollment=value["enrollment_id"], actor=actor["UserId"], source=dedupe)
            values.append(value)
        section = PREFIX + UUID(body.operation_id).hex
        document = dict(state="pending" if values else "complete", cohort=scope.cohort, target=scope.target,
                        expires=scope.expires.isoformat(), evidence=body.evidence, items=values, index=0, outcomes=[],
                        registration_held=held,
                        approval=dict(ActorId=str(actor["UserId"]),ActorSessionId=str(actor["SessionId"]),ActorAuthVersion=actor["AuthVersion"]))
        c.execute("INSERT crm_access.Setting(InstitutionId,Section,Document,Revision,UpdatedAt,UpdatedBy) "
                  "VALUES(?,?,?,1,SYSUTCDATETIME(),?)", db.institution(s),section,json.dumps(document),actor["UserId"])
        c.execute("INSERT crm_access.SettingHistory(InstitutionId,Section,Revision,Document,RecordedAt,ActorId) "
                  "VALUES(?,?,1,?,SYSUTCDATETIME(),?)",db.institution(s),section,json.dumps(document),actor["UserId"])
        result = dict(section=section, scheduled=len(values), duplicates=duplicates, held=len(held), consents_created=0, messages_created=0)
        db.record_operation(c, s, actor["UserId"], body.operation_id, PURPOSE, scope.cohort, digest, result)
        db.audit(c, s, actor["UserId"], PURPOSE, scope.cohort, count=len(values), reason="owner_reviewed_expired_followup_recovery")
        return result


def process_one(s):
    """Capacity remains 500. Queued reviews persist while the normal sender drains."""
    from app.institutional import campaign_runtime as runtime
    from app.institutional.broadcasts import authority
    from app.institutional.campaigns import enabled, event, key
    with transaction(s, True, anonymous=True) as c:
        if not enabled(c, s):
            return False
        queued = db.one(c, "SELECT TOP(1) Section,Document,Revision FROM crm_access.Setting WHERE InstitutionId=? "
                        "AND Section LIKE 'fr-%' AND JSON_VALUE(Document,'$.state')='pending' ORDER BY UpdatedAt,Section", db.institution(s))
        if not queued:
            return False
        if c.execute("SELECT COUNT(*) FROM crm_campaign8.Enrollment WHERE InstitutionId=? "
                     "AND State IN('waiting','queued','paused','uncertain')",db.institution(s)).fetchval() >= 500:
            return False
        document = json.loads(queued["Document"])
        frozen = document["items"][document["index"]]
        outcome = "held"
        reason = None
        c.execute("SAVE TRANSACTION recovery_item")
        try:
            actor = authority(c, s, document["approval"])
            if "crm.write" not in json.loads(actor["Actions"]):
                raise HTTPException(403,"recovery_authority_revoked")
            scope = Scope(frozen["target"],frozen["cutoff"],frozen["expires"],frozen["cohort"])
            current, _, _ = plan(c,s,scope,frozen["identity_id"],targets(c,s,scope.target))
            if current != frozen:
                raise HTTPException(409,"recovery_preview_changed")
            consent_id = str(uuid4())
            c.execute("INSERT crm_broadcast7.Consent(InstitutionId,ConsentId,IntegrationId,IdentityId,VersionNo,State,"
                      "Evidence,Origin,ExpiresAt,ActorId,OperationId) VALUES(?,?,?,?,?,'granted',?,'owner_reviewed_followup_recovery',?,?,?)",
                      db.institution(s),consent_id,scope.target,frozen["identity_id"],frozen["grant_version"]+1,
                      document["evidence"],scope.expires,actor["UserId"],consent_id)
            doc = json.loads(db.one(c,"SELECT Document FROM crm_campaign8.Record WHERE InstitutionId=? AND RecordId=?",
                                   db.institution(s),frozen["target_flow"])["Document"])
            next_index=frozen.get("recovery_step",4)
            due = next_allowed(max(now(),stamp(frozen.get("recovery_due",frozen["original_closure_due"]))),doc["quiet_hours"])
            context = dict(frozen["context"],recovery_original_closure_at=frozen["original_closure_due"],
                           recovery_source_flow=frozen["source_flow"],recovery_cohort=scope.cohort)
            c.execute("UPDATE crm_campaign8.Enrollment SET FlowId=?,VersionNo=?,FlowEpoch=?,TriggerId=NULL,TriggerVersion=NULL,"
                      "State='waiting',StepIndex=?,DueAt=?,Context=?,LastReason=NULL,UpdatedAt=SYSUTCDATETIME() "
                      "WHERE InstitutionId=? AND EnrollmentId=? AND State='cancelled' AND LastReason='marketing_consent_required' "
                      "AND FlowId=? AND VersionNo=? AND FlowEpoch=? AND StepIndex=?",
                      frozen["target_flow"],frozen["target_version"],frozen["target_epoch"],next_index,due,json.dumps(context),db.institution(s),
                      frozen["enrollment_id"],frozen["source_flow"],frozen["source_version"],frozen["source_epoch"],frozen["source_step"])
            if c.rowcount != 1:
                raise HTTPException(409,"recovery_execution_changed")
            c.execute("UPDATE crm_campaign8.Step SET State='waiting',DueAt=?,LastReason=NULL WHERE InstitutionId=? "
                      "AND EnrollmentId=? AND StepIndex=? AND NativeCampaignId IS NULL",due,db.institution(s),frozen["enrollment_id"],next_index)
            live = db.one(c,"SELECT * FROM crm_campaign8.Enrollment WHERE InstitutionId=? AND EnrollmentId=?",db.institution(s),frozen["enrollment_id"])
            runtime.guard(c,s,live)
            outcome = "resumed_closure" if next_index==4 else "resumed_36h"
            event(c,s,"expired_followup_recovered",dict(cohort=scope.cohort,previous_step=frozen["source_step"],next_step=next_index,
                  original_closure_due=frozen["original_closure_due"],due=due.isoformat(),consent_version=frozen["grant_version"]+1),
                  record=frozen["target_flow"],enrollment=frozen["enrollment_id"],actor=actor["UserId"],
                  source=key(PURPOSE,"resumed",frozen["enrollment_id"],scope.cohort))
        except HTTPException as exc:
            c.execute("ROLLBACK TRANSACTION recovery_item")
            if exc.status_code >= 500:
                raise
            reason = str(exc.detail)
        document["outcomes"].append(dict(enrollment_id=frozen["enrollment_id"],outcome=outcome,reason=reason))
        document["index"] += 1
        if document["index"] == len(document["items"]):
            document["state"] = "complete"
        c.execute("UPDATE crm_access.Setting SET Document=?,Revision=Revision+1,UpdatedAt=SYSUTCDATETIME() "
                  "WHERE InstitutionId=? AND Section=? AND Revision=?",json.dumps(document),db.institution(s),queued["Section"],queued["Revision"])
        if c.rowcount != 1:
            raise HTTPException(409,"recovery_queue_changed")
        c.execute("INSERT crm_access.SettingHistory(InstitutionId,Section,Revision,Document,RecordedAt,ActorId) "
                  "VALUES(?,?,?,?,SYSUTCDATETIME(),NULL)",db.institution(s),queued["Section"],queued["Revision"]+1,json.dumps(document))
        return True


def totals(documents):
    result=dict(scheduled=0,pending=0,resumed_closure=0,resumed_36h=0,held=0,reasons={})
    for doc in documents:
        result["scheduled"]+=len(doc["items"])
        result["pending"]+=len(doc["items"])-doc["index"]
        for item in doc.get("registration_held",[]):
            result["held"]+=1
            result["reasons"][item["reason"]]=result["reasons"].get(item["reason"],0)+1
        for item in doc["outcomes"]:
            result[item["outcome"]]+=1
            if item["reason"]:result["reasons"][item["reason"]]=result["reasons"].get(item["reason"],0)+1
    return result


def install(app, s):
    @app.get("/api/institution/workspace/followup-recovery/delivery")
    def delivery(target:str,cohorts:str):
        from app.institutional.followup_recovery_report import report
        target=db.uid(target)
        selected=list(dict.fromkeys(db.uid(value) for value in cohorts.split(",")))
        if not 1<=len(selected)<=20:raise HTTPException(422,"recovery_report_cohort_limit")
        with transaction(s,False,permission="crm.read") as c:
            authorize(c,s,request_authority.get(),"crm.read")
            authorize(c,s,request_authority.get(),"campaigns.manage")
            return report(c,s,target,selected)

    @app.get("/api/institution/workspace/followup-recovery/history")
    def history(target:str):
        target=db.uid(target)
        with transaction(s,False,permission="crm.read") as c:
            authorize(c,s,request_authority.get(),"crm.read")
            authorize(c,s,request_authority.get(),"campaigns.manage")
            values=db.rows(c,"SELECT TOP(1001) v.Document,v.UpdatedAt,h.RecordedAt AS CreatedAt FROM crm_access.Setting v "
                           "JOIN crm_access.SettingHistory h ON h.InstitutionId=v.InstitutionId AND h.Section=v.Section AND h.Revision=1 "
                           "WHERE v.InstitutionId=? AND v.Section LIKE 'fr-%' AND JSON_VALUE(v.Document,'$.target')=? "
                           "ORDER BY v.UpdatedAt DESC,v.Section",db.institution(s),target)
            if len(values)>1000:raise HTTPException(413,"recovery_history_scope_limit")
            groups={}
            for row in values:
                doc=json.loads(row["Document"])
                group=groups.setdefault(doc["cohort"],dict(documents=[],created=row["CreatedAt"],updated=row["UpdatedAt"]))
                group["documents"].append(doc)
                group["created"]=min(group["created"],row["CreatedAt"])
                group["updated"]=max(group["updated"],row["UpdatedAt"])
            return dict(read_only=True,items=[dict(cohort=cohort,created_at=db.utc(g["created"]),updated_at=db.utc(g["updated"]),
                           expires_at=db.utc(stamp(g["documents"][0]["expires"])),**totals(g["documents"]))
                           for cohort,g in sorted(groups.items(),key=lambda item:item[1]["created"],reverse=True)])
    @app.get("/api/institution/workspace/followup-recovery/candidates")
    def candidates(target:str,cutoff:str):
        target,cutoff=db.uid(target),stamp(cutoff)
        if cutoff>now() or cutoff<now()-timedelta(days=14):
            raise HTTPException(422,"recovery_cutoff_invalid")
        with transaction(s,False,permission="crm.read") as c:
            authorize(c,s,request_authority.get(),"crm.read")
            authorize(c,s,request_authority.get(),"campaigns.manage")
            selected=db.rows(c,"SELECT TOP(1001) i.IdentityId FROM crm_channels2.ExternalIdentity i "
                            "WHERE i.InstitutionId=? AND i.IntegrationId=? AND EXISTS(SELECT 1 FROM crm_campaign8.Enrollment e "
                            "WHERE e.InstitutionId=i.InstitutionId AND e.IdentityId=i.IdentityId AND e.State='cancelled' "
                            "AND e.LastReason='marketing_consent_required' AND e.UpdatedAt<=?) ORDER BY i.IdentityId",
                            db.institution(s),target,cutoff)
            if len(selected)>1000:raise HTTPException(413,"recovery_candidate_scope_limit")
            return dict(identities=[db.uid(str(v["IdentityId"])) for v in selected],read_only=True)

    @app.post("/api/institution/workspace/followup-recovery/preview")
    def preview(body:Review):
        scope = Scope(body.target,body.cutoff,body.expires,body.cohort)
        with transaction(s,False,permission="crm.read") as c:
            authorize(c,s,request_authority.get(),"crm.read")
            authorize(c,s,request_authority.get(),"campaigns.manage")
            flows=targets(c,s,scope.target)
            ready,held=[],{}
            for identity in body.identities:
                try:
                    value,name,flow=plan(c,s,scope,identity,flows)
                    ready.append(dict(identity_id=identity,signature=signature(s,value),name=name,flow=flow,message=value["message"],
                                      step=value.get("recovery_step",4),due_at=value.get("recovery_due",value["original_closure_due"])+"Z"))
                except HTTPException as exc:
                    if exc.status_code>=500:raise
                    held[str(exc.detail)]=held.get(str(exc.detail),0)+1
            return dict(items=ready,held=held,scanned=len(body.identities),read_only=True)

    @app.post("/api/institution/workspace/followup-recovery/register")
    def create(body:Register):
        return register(s,body)

    @app.get("/api/institution/workspace/followup-recovery/status")
    def status(cohort:str):
        cohort=db.uid(cohort)
        with transaction(s,False,permission="crm.read") as c:
            authorize(c,s,request_authority.get(),"crm.read")
            authorize(c,s,request_authority.get(),"campaigns.manage")
            values=db.rows(c,"SELECT Document FROM crm_access.Setting WHERE InstitutionId=? AND Section LIKE 'fr-%' "
                           "AND JSON_VALUE(Document,'$.cohort')=?",db.institution(s),cohort)
            return totals(json.loads(row["Document"]) for row in values)
