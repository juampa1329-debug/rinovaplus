"""Read-only receipts for recovered steps, excluding migrated historical sends."""

import json
from collections import Counter, defaultdict

from fastapi import HTTPException

from app.institutional import db
from app.institutional.campaign_metrics import attempts_query
from app.institutional.campaign_models import now


def report(c, s, target, cohorts):
    documents = db.rows(c, "SELECT TOP(1001) Document FROM crm_access.Setting WHERE InstitutionId=? "
                        "AND Section LIKE 'fr-%' AND JSON_VALUE(Document,'$.target')=? "
                        "AND JSON_VALUE(Document,'$.cohort') IN(SELECT value FROM OPENJSON(?))",
                        db.institution(s), target, json.dumps(cohorts))
    if len(documents) > 1000:
        raise HTTPException(413, "recovery_report_scope_limit")
    docs = [json.loads(row["Document"]) for row in documents]
    if set(cohorts) != {doc["cohort"] for doc in docs}:
        raise HTTPException(404, "recovery_report_cohort_not_found")
    frozen, outcomes = {}, {}
    pending = held = 0
    reasons = Counter()
    for doc in docs:
        pending += len(doc["items"]) - doc["index"]
        for item in doc.get("registration_held", []):
            held += 1
            reasons[item["reason"]] += 1
        for item in doc["outcomes"]:
            outcomes[str(item["enrollment_id"]).lower()] = item["outcome"]
            if item["outcome"] == "held":
                held += 1
                reasons[item["reason"]] += 1
        for item in doc["items"]:
            key = str(item["enrollment_id"]).lower()
            if key in frozen:
                raise HTTPException(409, "recovery_report_duplicate_execution")
            frozen[key] = item
    if len(frozen) > 1000:
        raise HTTPException(413, "recovery_report_scope_limit")
    selected = {key: item for key, item in frozen.items() if outcomes.get(key, "").startswith("resumed_")}
    ids = json.dumps(list(selected))
    steps = db.rows(c, "SELECT e.EnrollmentId,e.State AS EnrollmentState,e.StepIndex AS CurrentStep,"
                    "e.DueAt AS EnrollmentDueAt,e.LastReason AS EnrollmentReason,e.Context,"
                    "step.StepId,step.StepIndex,step.State AS StepState,step.LastReason AS StepReason,"
                    "step.NativeCampaignId,r.State AS RecipientState,r.LastError AS RecipientError "
                    "FROM crm_campaign8.Enrollment e LEFT JOIN crm_campaign8.Step step "
                    "ON step.InstitutionId=e.InstitutionId AND step.EnrollmentId=e.EnrollmentId AND step.StepIndex IN(2,4) "
                    "LEFT JOIN crm_broadcast7.Recipient r ON r.InstitutionId=step.InstitutionId AND r.CampaignId=step.NativeCampaignId "
                    "WHERE e.InstitutionId=? AND e.EnrollmentId IN(SELECT CONVERT(uniqueidentifier,value) FROM OPENJSON(?))",
                    db.institution(s), ids) if selected else []
    runs, allowed = {}, {}
    step_errors = defaultdict(set)
    for step in steps:
        key = str(step["EnrollmentId"]).lower()
        runs[key] = step
        if step["StepId"] and step["StepIndex"] >= selected[key].get("recovery_step", 4):
            allowed[str(step["StepId"]).lower()] = key
            if step.get("RecipientError") and step.get("RecipientState") not in {"sent", "delivered", "read"}:
                step_errors[key].add(step["RecipientError"])
    jobs = db.rows(c, attempts_query(materialized=getattr(s, "postgres_deployment", False), recovery_scope=True),
                   db.institution(s), ids) if selected else []
    # A migrated execution retains old step 0/2 receipts. Only the immutable
    # reviewed pending step (and its later closure) belongs to this recovery.
    jobs = {str(job["QueueId"]): job for job in jobs if str(job["StepId"]).lower() in allowed}
    by_run = defaultdict(list)
    for job in jobs.values():
        by_run[str(job["EnrollmentId"]).lower()].append(job)
    moment = now()
    states, waiting = Counter(), Counter()
    error_people = defaultdict(set)
    due_dates = []
    for key in selected:
        run = runs.get(key)
        if not run:
            waiting["missing_execution"] += 1
            continue
        states[run["EnrollmentState"]] += 1
        related = by_run[key]
        errors = {job["LastErrorCode"] for job in related if job["LastErrorCode"] and job["State"] in {"failed", "uncertain", "queued", "sending"}}
        errors.update(step_errors[key])
        if run["EnrollmentReason"] and run["EnrollmentState"] != "completed":
            errors.add(run["EnrollmentReason"])
        for error in errors:
            error_people[error].add(key)
        if run["EnrollmentState"] in {"waiting", "queued"}:
            due_dates.append(run["EnrollmentDueAt"])
        if any(job["ExternalId"] for job in related):
            continue
        if run["EnrollmentState"] == "cancelled":
            waiting["excluded_after_recovery"] += 1
        elif any(job["State"] == "uncertain" for job in related) or run["EnrollmentState"] == "uncertain":
            waiting["uncertain"] += 1
        elif run["EnrollmentState"] == "failed" or any(job["State"] == "failed" for job in related):
            waiting["failed"] += 1
        elif run["EnrollmentState"] == "waiting" and run["EnrollmentDueAt"] > moment:
            waiting["scheduled_future"] += 1
        else:
            waiting["dispatch_queue"] += 1
    accepted = [job for job in jobs.values() if job["ExternalId"]]
    return dict(read_only=True, observed_at=db.utc(moment), cohorts=cohorts,
                registered=len(frozen), revalidation_pending=pending, held=held,
                resumed=len(selected), expected_message_steps=sum(2 if item.get("recovery_step") == 2 else 1 for item in selected.values()),
                queued_jobs=sum(job["State"] in {"queued", "sending"} and not job["ExternalId"] for job in jobs.values()),
                attempted_jobs=sum(bool(job["DispatchAttempts"] or job["ExternalId"]) for job in jobs.values()),
                accepted=len(accepted), delivered=sum(job["State"] in {"delivered", "read"} for job in accepted),
                read=sum(job["State"] == "read" for job in accepted),
                replied=len({str(job["EnrollmentId"]).lower() for job in accepted if job["Replied"]}),
                accepted_contacts=len({str(job["EnrollmentId"]).lower() for job in accepted}),
                failed=sum(job["State"] == "failed" for job in jobs.values()),
                uncertain=sum(job["State"] == "uncertain" for job in jobs.values()),
                without_acceptance=dict(waiting), execution_states=dict(states),
                errors={code: len(people) for code, people in error_people.items()}, held_reasons=dict(reasons),
                next_due_at=db.utc(min(due_dates)) if due_dates else None,
                attribution="authenticated_explicit_reply_context_same_account_and_identity")
