"""Read-only operational timeline. No prompt, credentials, payload or customer body."""

import json
from fastapi import HTTPException, Request

from app.institutional.auth import authorize
from app.institutional.db import institution, rows, uid, utc
from app.institutional.store import transaction


def projection(value):
    """Only explicitly selected telemetry crosses the administrative boundary."""
    data = json.loads(value or "{}")
    trace = data.get("language_execution") or (data.get("language_retry_history") or [{}])[-1]
    from app.modules.channels.providers import safe_error_details
    from app.institutional.siie_preicfes_log import CODES
    social = data.get("social_decision") or {}
    return {"provider": str(trace.get("provider") or "")[:40], "model": str(trace.get("model") or "")[:180],
            "siie_tool_error_code": data.get("siie_tool_error_code") if isinstance(data.get("siie_tool_error_code"), str) and data["siie_tool_error_code"] in CODES else None,
            "provider_error": safe_error_details(data.get("provider_error")),
            "social_intent": social.get("intent") if social.get("intent") in {"information", "support", "question", "complaint", "other"} else "",
            "social_delivery": social.get("delivery") if social.get("delivery") in {"private", "public", "review"} else "",
            "fallback_used": trace.get("fallback_used") is True,
            "language_retry_count": min(2, max(0, data.get("language_retry_count", 0))) if type(data.get("language_retry_count", 0)) is int else 0,
            "language_retry_wait_seconds": data.get("language_retry_wait_seconds") if type(data.get("language_retry_wait_seconds")) is int and 60 <= data["language_retry_wait_seconds"] <= 86400 else None,
            "language_attention_task_created": isinstance(data.get("language_attention_task"), str) and len(data["language_attention_task"]) == 36,
            "context_changes": data.get("dispatch_context_changes", [])[:30],
            "context_replans": min(3, max(0, data.get("context_replans", 0))) if type(data.get("context_replans", 0)) is int else 0,
            "context_recovery_scheduled": isinstance(data.get("recovery_operation"), str) and len(data["recovery_operation"]) == 36,
            "uncertain_continuation_count": min(24, len(data["uncertain_continuation_ids"])) if isinstance(data.get("uncertain_continuation_ids"), list) else 0,
            "uncertain_echo_parts_skipped": min(6, max(0, data["uncertain_echo_parts_skipped"])) if type(data.get("uncertain_echo_parts_skipped")) is int else 0,
            "own_projection_context_refreshed": data.get("own_projection_context_refreshed") is True,
            "own_projection_binding_refreshed": data.get("own_projection_binding_refreshed") is True,
            "handoff_task_created": isinstance(data.get("handoff_task"), str) and len(data["handoff_task"]) == 36,
            "handoff_notice_queued": isinstance(data.get("handoff_notice"), str) and len(data["handoff_notice"]) == 36,
            "campaign_entry_context": "inicio_comercial_campana" in data.get("contextComponents", {}),
            "masterclass_context": "opciones_relacionadas_masterclass" in data.get("contextComponents", {}),
            "attempts": [{k: a.get(k) for k in ("provider", "model", "role", "state", "code")}
                         for a in trace.get("attempts", [])[:4] if isinstance(a, dict)],
            "completion_recoveries": [{k: a.get(k) for k in ("provider", "model", "reason", "state", "code")}
                                      for a in trace.get("completion_recoveries", [])[:1] if isinstance(a, dict)],
            "conversation_id": str(data.get("conversation") or "")[:36]}


def read(c, settings, conversation=None, comment=None):
    inst = institution(settings)
    bind = uid(conversation) if conversation else None
    comment_bind = uid(comment) if comment else None
    if bind and comment_bind:
        raise HTTPException(422, "diagnostics_single_scope_required")
    sends = rows(c, "SELECT TOP(50) q.QueueId,q.State,q.LastErrorCode,q.Attempts,q.CreatedAt,"
        "m.ConversationId,i.Channel,i.DisplayName FROM crm_channels2.SendJob q "
        "JOIN crm_channels2.Integration i ON i.InstitutionId=q.InstitutionId AND i.IntegrationId=q.IntegrationId "
        "LEFT JOIN crm.Message m ON m.MessageId=q.MessageId WHERE q.InstitutionId=? "
        + ("AND m.ConversationId=? " if bind else "AND q.CommentId=? " if comment_bind else "")
        + "ORDER BY q.CreatedAt DESC,q.QueueId", inst, *((bind or comment_bind,) if bind or comment_bind else ()))
    operations = rows(c, "SELECT TOP(50) p.OperationId,p.Action,p.Status,p.ResultCode,p.CreatedAt,p.ResultMetadata,"
        "i.Channel,i.DisplayName FROM crm_channels2.ProviderOperation p "
        "JOIN crm_channels2.Integration i ON i.InstitutionId=p.InstitutionId AND i.IntegrationId=p.IntegrationId "
        "WHERE p.InstitutionId=? " + ("AND (JSON_VALUE(p.ResultMetadata,'$.conversation')=? OR EXISTS(SELECT 1 FROM crm_channels2.SendJob j "
        "JOIN crm.Message m ON m.MessageId=j.MessageId WHERE j.InstitutionId=p.InstitutionId "
        "AND j.IntegrationId=p.IntegrationId AND j.OperationId=p.OperationId AND m.ConversationId=?)) " if bind else
        "AND (p.OperationId=? OR JSON_VALUE(p.ResultMetadata,'$.comment')=? OR EXISTS(SELECT 1 FROM crm_channels2.SendJob j "
        "WHERE j.InstitutionId=p.InstitutionId AND j.IntegrationId=p.IntegrationId AND j.OperationId=p.OperationId AND j.CommentId=?)) " if comment_bind else "")
        + "ORDER BY p.CreatedAt DESC,p.OperationId", inst, *((bind,) * 2 if bind else (comment_bind,) * 3 if comment_bind else ()))
    events = [] if bind or comment_bind else rows(c, "SELECT TOP(50) e.EventId,e.Kind,e.Status,e.LastErrorCode,e.CreatedAt,"
        "i.Channel,i.DisplayName FROM crm_channels2.WebhookEvent e LEFT JOIN crm_channels2.Integration i "
        "ON i.InstitutionId=e.InstitutionId AND i.IntegrationId=e.IntegrationId WHERE e.InstitutionId=? "
        "ORDER BY e.CreatedAt DESC,e.EventId", inst)
    result = []
    for v in sends:
        result.append({"id": uid(str(v["QueueId"])), "section": "outbound", "action": "send", "state": v["State"],
            "code": v["LastErrorCode"], "attempt_count": v["Attempts"], "at": utc(v["CreatedAt"]),
            "channel": v["Channel"], "account": v["DisplayName"], "conversation_id": uid(str(v["ConversationId"])) if v["ConversationId"] else ""})
    for v in operations:
        result.append({"id": uid(str(v["OperationId"])), "section": "ai" if v["Action"] in {"gemini_whatsapp_reply", "gemini_comment_reply"} or "gemini" in v["Action"] else "channel",
            "action": v["Action"], "state": v["Status"], "code": v["ResultCode"], "at": utc(v["CreatedAt"]),
            "channel": v["Channel"], "account": v["DisplayName"], **projection(v["ResultMetadata"])})
    for v in events:
        result.append({"id": uid(str(v["EventId"])), "section": "webhook", "action": v["Kind"], "state": v["Status"],
            "code": v["LastErrorCode"], "at": utc(v["CreatedAt"]), "channel": v["Channel"] or "", "account": v["DisplayName"] or "Sin cuenta vinculada"})
    if bind:
        from app.institutional.reply_delivery import diagnose_meta_echoes
        diagnose_meta_echoes(c, settings, bind, read_rows=rows)
    return {"items": sorted(result, key=lambda v: (v["at"], v["id"]), reverse=True), "limit_per_section": 50,
            "read_only": True, "contains_prompts_or_credentials": False}


def install(app, settings):
    from app.institutional.price_audit import install as install_price_audit
    install_price_audit(app, settings)
    @app.get("/api/institution/diagnostics/whatsapp-notices")
    def transport_notices(request: Request, conversation_id: str):
        from app.institutional.whatsapp_notices import diagnostics as transport_diagnostics
        with transaction(settings, anonymous=True) as c:
            authorize(c, settings, request.state.authority, "users.manage")
            return {"items": transport_diagnostics(c, settings, uid(conversation_id)), "read_only": True}
    from app.institutional.continuity_pilot import install as install_pilot
    install_pilot(app, settings)
    from app.institutional.reply_recovery import install as install_recovery
    install_recovery(app, settings)
    from app.institutional.advisor_recovery import install as install_advisor_recovery
    install_advisor_recovery(app, settings)
    @app.get("/api/institution/diagnostics")
    def overview(request: Request, conversation_id: str | None = None, comment_id: str | None = None):
        with transaction(settings, anonymous=True) as c:
            authorize(c, settings, request.state.authority, "users.manage")
            return read(c, settings, conversation_id, comment_id)
