"""Bounded recovery of explicitly rejected inference; never retry a channel send."""

import json
from time import monotonic
from uuid import UUID, uuid5

from fastapi import HTTPException

from app.institutional import db
from app.institutional.store import transaction

DELAYS = (60, 180)
REJECTIONS = {"provider_rate_limited", "provider_temporary_failure"}


def execution_field(data):
    return "transcription_execution" if data.get("interpreting_audio") else "language_execution"


def unavailable_fallback(attempt):
    return (
        isinstance(attempt, dict) and attempt.get("role") == "fallback"
        and attempt.get("state") == "failed" and attempt.get("upstream_status") is None
        and attempt.get("code") == "language_backup_model_unavailable"
    )


def eligible(data):
    attempts = data.get(execution_field(data), {}).get("attempts", [])
    if data.get("interpreting_audio"):
        # A fallback ruled out by its audio catalog never ran transcription.
        attempts = [attempt for attempt in attempts if not unavailable_fallback(attempt)]
    count = data.get("language_retry_count", 0)
    return (
        type(count) is int and 0 <= count < len(DELAYS)
        and data.get("channel", "whatsapp") in {"whatsapp", "messenger", "instagram"}
        and not any(data.get(k) for k in (
            "reply", "response_parts", "generated_text", "cancelled_generations",
            "interpreting_images", "siie_tool_action",
            "siie_document", "siie_needs_review", "siie_tool_error_code",
        ))
        and bool(attempts)
        and all(isinstance(a, dict) and a.get("state") == "failed"
                and a.get("code") in REJECTIONS and a.get("upstream_status") in {429, 503}
                and (a.get("retry_after_seconds") is None or type(a.get("retry_after_seconds")) is int and 0 <= a["retry_after_seconds"] <= 86400)
                for a in attempts)
    )


def defer(c, s, operation, integration, data, *, lease=None):
    if not eligible(data):
        return False
    from app.institutional import whatsapp_gemini as replies

    try:
        # Re-read newest authenticated input, AI epoch, optout, active account,
        # configuration and the 24h service window. No campaign quiet-hours gate.
        replies.source(c, s, integration, data)
    except HTTPException:
        return False
    if db.one(c, "SELECT TOP(1) QueueId FROM crm_channels2.SendJob "
              "WHERE InstitutionId=? AND IntegrationId=? AND "
              "(OperationId=? OR JSON_VALUE(Payload,'$.automationId')=?)",
              db.institution(s), integration, operation, db.uid(str(operation))):
        return False
    count = data.get("language_retry_count", 0)
    stage = execution_field(data)
    execution = data[stage]
    instructed = [a.get("retry_after_seconds") for a in execution["attempts"]]
    delay = max([DELAYS[count], *[v for v in instructed if type(v) is int and 0 < v <= 86400]])
    fresh = {**data, "language_retry_count": count + 1, "language_retry_wait_seconds": delay,
             "language_retry_history": [*data.get("language_retry_history", []), execution][-2:]}
    fresh.pop(stage, None)
    c.execute(
        "UPDATE crm_channels2.ProviderOperation SET Status='pending',ResultMetadata=?,"
        "ResultCode='language_retry_wait',LeaseId=NULL,CompletedAt=NULL,"
        "LeaseUntil=DATEADD(second,?,SYSUTCDATETIME()) "
        "WHERE InstitutionId=? AND IntegrationId=? AND OperationId=? AND Action=? AND ActorRef=? "
        + ("AND Status='running' AND LeaseId=? AND LeaseUntil>SYSUTCDATETIME()" if lease else
           "AND Status IN('failed','uncertain') AND COALESCE(TRY_CONVERT(int,JSON_VALUE(ResultMetadata,'$.language_retry_count')),0)=?"),
        json.dumps(fresh), delay, db.institution(s), integration, operation, replies.ACTION, replies.ACTOR,
        *((lease,) if lease else (count,)),
    )
    if c.rowcount != 1:
        return False
    c.execute("UPDATE crm_workspace.State SET Revision=Revision+1 WHERE StateId=1")
    return True


def attention(c, s, operation, data):
    """A persistently unavailable engine must leave actionable work, not silence."""
    if data.get("language_retry_count", 0) < len(DELAYS) and not (
        data.get("interpreting_audio") or data.get("interpreting_images")
    ):
        return
    task = str(uuid5(UUID(str(operation)), "language-unavailable-attention"))
    if not db.one(c, "SELECT TaskId FROM crm_workspace.Task WHERE InstitutionId=? AND TaskId=?",
                  db.institution(s), task):
        c.execute("INSERT crm_workspace.Task(TaskId,InstitutionId,ConversationId,UserId,Title,Status,Priority,DueAt) "
                  "VALUES(?,?,?,NULL,?,'pending','high',SYSUTCDATETIME())", task, db.institution(s),
                  data["conversation"], "Responder consulta pendiente: IA temporalmente no disponible")
    data["language_attention_task"] = task


class Worker:
    """Revisit only recent, explicitly rejected inference with no channel job."""

    def __init__(self, settings):
        self.settings, self.after = settings, 0

    def once(self):
        if monotonic() < self.after or not getattr(self.settings, "postgres_deployment", False):
            return False
        self.after = monotonic() + 30
        from app.institutional import whatsapp_gemini as replies
        from app.institutional.selection_reads import selection_reads

        with transaction(self.settings, True, anonymous=True) as c, selection_reads(c):
            candidates = db.rows(c,
                "SELECT TOP(24) OperationId,IntegrationId,ResultMetadata FROM crm_channels2.ProviderOperation "
                "WHERE InstitutionId=? AND Action=? AND ActorRef=? AND Status IN('failed','uncertain') "
                "AND ResultCode IN('provider_rate_limited','provider_temporary_failure') "
                "AND CreatedAt>=DATEADD(hour,-24,SYSUTCDATETIME()) "
                "AND COALESCE(TRY_CONVERT(int,JSON_VALUE(ResultMetadata,'$.language_retry_count')),0)<2 "
                "ORDER BY CreatedAt DESC,OperationId", db.institution(self.settings), replies.ACTION, replies.ACTOR)
            for row in candidates:
                data = json.loads(row["ResultMetadata"])
                if defer(c, self.settings, row["OperationId"], row["IntegrationId"], data):
                    return True
        return False
