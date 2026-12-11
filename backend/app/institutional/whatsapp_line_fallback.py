"""Continue a confirmed, unsent WhatsApp reply on a reviewed service line."""

import json
import logging
import os
import re
from contextlib import contextmanager
from uuid import UUID, uuid5

from fastapi import HTTPException

from app.institutional.db import institution, one, rows, uid

ORIGIN = "whatsapp_line_fallback"
BILLING = "whatsapp_billing_issue"
PREFIX = "Hola 👋 Te escribe Admisiones de CBN desde nuestra línea principal. Retomamos tu consulta por aquí."
logger = logging.getLogger(__name__)


def policy():
    """Account name and WABA must both match. Empty config disables the route."""
    try:
        value = json.loads(os.getenv("WHATSAPP_SERVICE_FALLBACK", "null"))
        origin, target = value["sources"], value["target"]
        if not isinstance(origin, dict) or not 1 <= len(origin) <= 5:
            return None
        accounts = [*origin.items(), (target["waba"], target["name"])]
        if len({waba for waba, _ in accounts}) != len(accounts):
            return None
        if all(re.fullmatch(r"[0-9]{5,25}", waba) and 1 <= len(name.strip()) <= 100 for waba, name in accounts):
            return value
    except (ValueError, KeyError, TypeError, AttributeError):
        pass
    return None


def suppress_typing(adapter):
    if adapter["channel"] != "whatsapp":
        return False
    value = policy()
    return bool(value and adapter["configuration"].get("wabaId") in value["sources"])


def route(c, settings, identity, integration):
    return one(c, "SELECT i.*,v.State AS ConversationState,v.ControlMode,"
               "COALESCE(ctrl.Epoch,0) AS Epoch,p.ContactId AS CanonicalContactId "
               "FROM crm_channels2.ExternalIdentity i JOIN crm.Conversation v "
               "ON v.ConversationId=i.ConversationId AND v.ContactId=i.ContactId "
               "LEFT JOIN crm_channels.ConversationControl ctrl ON ctrl.ConversationId=v.ConversationId "
               "LEFT JOIN crm_workspace.Merge g ON g.SourceContactId=i.ContactId AND g.Active=1 "
               "JOIN crm.Contact p ON p.ContactId=COALESCE(g.TargetContactId,i.ContactId) "
               "WHERE i.InstitutionId=? AND i.IdentityId=? AND i.IntegrationId=? "
               "AND ISNULL(JSON_VALUE(p.CustomValues,'$._rinovaDeleted'),'false')<>'true'",
               institution(settings), identity, integration)


def available(item):
    return (item and item["Channel"] == "whatsapp" and item["Provider"] == "meta"
            and item["VerifiedStatus"] == "verified" and item["RequestedStatus"] == "connected"
            and item["ApplicationState"] != "retired")


def source_enabled(item, options):
    return (available(item) and options["sources"].get(item["ParentExternalId"])
            == item["DisplayName"])


def target_account(c, settings, options):
    from app.institutional.channel_operations import account

    target = options["target"]
    matches = rows(c, "SELECT TOP(2) IntegrationId FROM crm_channels2.Integration "
                   "WHERE InstitutionId=? AND Channel='whatsapp' AND Provider='meta' "
                   "AND ParentExternalId=? AND DisplayName=? AND RequestedStatus='connected' "
                   "AND VerifiedStatus='verified'", institution(settings), target["waba"], target["name"])
    if len(matches) != 1:
        raise HTTPException(409, "fallback_account_not_available")
    item = account(c, settings, uid(str(matches[0]["IntegrationId"])))
    if not available(item) or item["DisplayName"] != target["name"] or item["ParentExternalId"] != target["waba"]:
        raise HTTPException(409, "fallback_account_not_available")
    return item


def target_route(c, settings, source, destination):
    import app.institutional.broadcasts as broadcasts
    from app.institutional.contact_preference import blocked

    external = str(source["ExternalId"])
    if not re.fullmatch(r"[1-9][0-9]{7,14}", external):
        raise HTTPException(409, "fallback_verified_phone_required")
    found = one(c, "SELECT IdentityId FROM crm_channels2.ExternalIdentity "
                "WHERE InstitutionId=? AND IntegrationId=? AND ExternalId=?",
                institution(settings), destination["IntegrationId"], external)
    target = route(c, settings, found["IdentityId"], destination["IntegrationId"]) if found else None
    if (not target or str(target["ExternalId"]) != external
            or target["CanonicalContactId"] != source["CanonicalContactId"]
            or target["ConversationId"] == source["ConversationId"]):
        raise HTTPException(409, "fallback_target_identity_required")
    if any(r["ControlMode"] != "ai" or r["ConversationState"] == "closed" for r in (source, target)):
        raise HTTPException(409, "fallback_conversation_unavailable")
    if blocked(c, settings, source["CanonicalContactId"]):
        raise HTTPException(409, "fallback_contact_opted_out")
    for r in (source, target):
        consent = broadcasts.consent(c, settings, str(r["IdentityId"]))
        if consent and consent["State"] == "revoked":
            raise HTTPException(409, "fallback_contact_opted_out")
    return target


def target_boundary(c, settings, target, *, queued=None):
    from app.institutional.contact_intent import opted_out

    inst = institution(settings)
    recent = one(c, "SELECT TOP(1) m.Body,m.CreatedAt FROM crm.Message m "
                 "JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
                 "JOIN crm_channels2.ExternalMessage x ON x.InstitutionId=r.InstitutionId "
                 "AND x.IntegrationId=r.IntegrationId AND x.MessageId=m.MessageId "
                 "WHERE r.InstitutionId=? AND r.IdentityId=? AND r.IntegrationId=? "
                 "AND m.ConversationId=? AND m.Direction='incoming' AND r.ActorKind='external' "
                 "AND m.CreatedAt>DATEADD(hour,-24,SYSUTCDATETIME()) AND m.CreatedAt<=SYSUTCDATETIME() "
                 "AND COALESCE(JSON_VALUE(x.Payload,'$.source'),'') NOT IN('wa_history_in','wa_history_out','wa_history_import') "
                 "ORDER BY m.Sequence DESC", inst, target["IdentityId"], target["IntegrationId"], target["ConversationId"])
    if not recent:
        raise HTTPException(409, "fallback_target_window_closed")
    if opted_out(recent["Body"]):
        raise HTTPException(409, "fallback_contact_opted_out")
    if one(c, "SELECT TOP(1) QueueId FROM crm_channels2.SendJob WHERE InstitutionId=? AND IdentityId=? "
           "AND (State IN('queued','sending') OR (State IN('accepted','uncertain') AND CreatedAt>=?)) "
           + ("AND QueueId<>?" if queued else ""), inst, target["IdentityId"], recent["CreatedAt"],
           *((queued["QueueId"],) if queued else ())):
        raise HTTPException(409, "fallback_target_pending_send")
    return c.execute("SELECT COALESCE(MAX(Sequence),0) FROM crm.Message WHERE ConversationId=? "
                     + ("AND MessageId<>?" if queued else ""), target["ConversationId"],
                     *((queued["MessageId"],) if queued else ())).fetchval()


def original(c, settings, queue):
    return one(c, "SELECT q.* FROM crm_channels2.SendJob q WHERE q.InstitutionId=? "
               "AND q.QueueId=? AND q.State='failed' AND q.LastErrorCode=? AND q.Kind='chat' "
               "AND q.MessageId IS NOT NULL AND q.IdentityId IS NOT NULL "
               "AND q.CreatedAt>DATEADD(hour,-24,SYSUTCDATETIME())",
               institution(settings), queue, BILLING)


def reply(c, settings, job, payload):
    from app.institutional.whatsapp_gemini import ACTION, ACTOR, dispatch_authorized

    if payload.get("replyPartIndex") != 0 or payload.get("handoffNotice") or payload.get("mediaId"):
        raise HTTPException(409, "fallback_full_text_reply_required")
    saved = one(c, "SELECT ResultMetadata FROM crm_channels2.ProviderOperation WHERE "
                "InstitutionId=? AND IntegrationId=? AND OperationId=? AND Action=? AND ActorRef=? "
                "AND Status='confirmed'", institution(settings), job["IntegrationId"], payload.get("automationId"), ACTION, ACTOR)
    data = json.loads(saved["ResultMetadata"]) if saved else {}
    parts = data.get("response_parts", [])
    if (not 1 <= len(parts) <= 10 or data.get("siie_document") or data.get("voiceMedia")
            or any(p.get("kind") != "text" or not p.get("text") for p in parts)):
        raise HTTPException(409, "fallback_full_text_reply_required")
    other_parts = [p["id"] for p in parts if p["index"] != 0]
    if other_parts and one(c, "SELECT TOP(1) QueueId FROM crm_channels2.SendJob WHERE InstitutionId=? "
                           "AND IntegrationId=? AND IdentityId=? AND MessageId IN("
                           + ",".join("?" for _ in other_parts) + ") "
                           "AND (Attempts>0 OR ExternalId IS NOT NULL OR State IN('sending','uncertain','accepted','sent','delivered','read'))",
                           institution(settings), job["IntegrationId"], job["IdentityId"], *other_parts):
        raise HTTPException(409, "fallback_original_reply_part_already_attempted")
    # The source guard rechecks the actual inbound, pre-write context, mode and
    # source account. The normal queue fences every later part after part zero fails.
    dispatch_authorized(c, settings, job, payload)
    body = PREFIX + "\n\n" + "\n\n".join(p["text"] for p in parts)
    if len(body) > 4096:
        raise HTTPException(409, "fallback_text_limit")
    return body, data


def prepare(c, settings, source_job, source, payload, options):
    from app.institutional.channel_outbox import enqueue

    inst = institution(settings)
    message = str(uuid5(UUID(str(source_job["OperationId"])), ORIGIN))
    if one(c, "SELECT OperationId FROM crm_channels2.ProviderOperation WHERE InstitutionId=? AND OperationId=?",
           inst, message):
        return
    item = target_account(c, settings, options)
    target = target_route(c, settings, source, item)
    boundary = target_boundary(c, settings, target)
    body, data = reply(c, settings, source_job, payload)
    c.execute("INSERT crm.Message(MessageId,ConversationId,Body,Direction) VALUES(?,?,?,'outgoing')",
              message, target["ConversationId"], body)
    queue = enqueue(c, settings, item, None, message, {
        "origin": ORIGIN, "body": body, "sourceQueue": uid(str(source_job["QueueId"])),
        "sourceIncoming": data["incoming"], "targetBoundary": boundary, "targetEpoch": target["Epoch"],
    }, identity=uid(str(target["IdentityId"])), message=message)
    c.execute("INSERT crm_channels2.MessageRoute(InstitutionId,MessageId,IntegrationId,IdentityId,QueueId,ActorKind,ControlEpoch) "
              "VALUES(?,?,?,?,?,'bot',?)", inst, message, item["IntegrationId"], target["IdentityId"], queue, target["Epoch"])
    c.execute("UPDATE crm.Conversation SET UpdatedAt=SYSUTCDATETIME() WHERE ConversationId=?", target["ConversationId"])


def pending_review(c, settings, source_job, source):
    from app.institutional.contact_preference import blocked
    from app.institutional.email_notifications import queue_handoff_alert

    if source["ConversationState"] == "closed" or blocked(c, settings, source["CanonicalContactId"]):
        return
    inst = institution(settings)
    task = str(uuid5(UUID(str(source_job["OperationId"])), ORIGIN + "-review"))
    conversation = source["ConversationId"]
    assigned = one(c, "SELECT UserId FROM crm_workspace.Assignment WHERE InstitutionId=? AND ConversationId=?", inst, conversation)
    user = assigned["UserId"] if assigned else None
    inserted = c.execute("INSERT crm_workspace.Task(TaskId,InstitutionId,ConversationId,UserId,Title,Status,Priority,DueAt) "
                         "SELECT ?,?,?,?,?,'pending','high',SYSUTCDATETIME() WHERE NOT EXISTS("
                         "SELECT 1 FROM crm_workspace.Task WHERE InstitutionId=? AND TaskId=?)", task, inst,
                         conversation, user, "Continuar por la línea de respaldo · revisar mensaje de WhatsApp", inst, task)
    if inserted.rowcount:
        queue_handoff_alert(c, settings, task, user)


def on_failure(c, settings, item, queue, code):
    options = policy()
    if code != BILLING or not options or not source_enabled(item, options):
        return
    source_job = original(c, settings, queue)
    if not source_job:
        return
    payload = json.loads(source_job["Payload"])
    if payload.get("origin") != "gemini_whatsapp" or payload.get("replyPartIndex", 0) != 0:
        return
    source = route(c, settings, source_job["IdentityId"], source_job["IntegrationId"])
    if not source or source["ConversationState"] == "closed":
        return
    c.execute("UPDATE crm.Conversation SET Unread=1 WHERE ConversationId=?", source["ConversationId"])
    c.execute("SAVE TRANSACTION whatsapp_service_fallback")
    try:
        prepare(c, settings, source_job, source, payload, options)
        return
    except HTTPException as error:
        logger.info("whatsapp_service_fallback_review reason=%s", error.detail)
    except Exception:
        logger.warning("whatsapp_service_fallback_preparation_failed")
    c.execute("ROLLBACK TRANSACTION whatsapp_service_fallback")
    pending_review(c, settings, source_job, source)


def authorize(c, settings, item, job, payload):
    from app.institutional.channel_operations import account

    options = policy()
    source_job = original(c, settings, payload.get("sourceQueue")) if options else None
    if not source_job or item["IntegrationId"] != target_account(c, settings, options)["IntegrationId"]:
        raise HTTPException(409, "fallback_original_reconciled")
    source_item = account(c, settings, uid(str(source_job["IntegrationId"])))
    if not source_enabled(source_item, options):
        raise HTTPException(409, "fallback_source_account_changed")
    source = route(c, settings, source_job["IdentityId"], source_job["IntegrationId"])
    if not source:
        raise HTTPException(409, "fallback_source_identity_changed")
    target = target_route(c, settings, source, item)
    if (target["IdentityId"] != job["IdentityId"] or target["Epoch"] != payload.get("targetEpoch")
            or target_boundary(c, settings, target, queued=job) != payload.get("targetBoundary")):
        raise HTTPException(409, "fallback_target_history_changed")
    body, data = reply(c, settings, source_job, json.loads(source_job["Payload"]))
    if body != payload.get("body") or data["incoming"] != payload.get("sourceIncoming"):
        raise HTTPException(409, "fallback_reply_changed")


def failed_destination(c, settings, payload):
    source_job = original(c, settings, payload.get("sourceQueue"))
    if source_job:
        source = route(c, settings, source_job["IdentityId"], source_job["IntegrationId"])
        if source:
            pending_review(c, settings, source_job, source)


@contextmanager
def preserve_receipt(c):
    """A fallback failure cannot undo the authoritative provider outcome."""
    c.execute("SAVE TRANSACTION whatsapp_fallback_receipt")
    try:
        yield
    except Exception:
        c.execute("ROLLBACK TRANSACTION whatsapp_fallback_receipt")
        logger.warning("whatsapp_service_fallback_receipt_preserved")


def on_status_failure(c, settings, item, queue, code):
    options = policy()
    if not options:
        return
    waba = item["ParentExternalId"]
    if code == BILLING and options["sources"].get(waba) == item["DisplayName"]:
        from app.institutional.channel_operations import account

        with preserve_receipt(c):
            # The projector supplies an Integration row. ApplicationState is
            # available only on the joined account used by the send worker.
            sender = account(c, settings, uid(str(item["IntegrationId"])))
            on_failure(c, settings, sender, queue, code)
    elif waba == options["target"]["waba"]:
        with preserve_receipt(c):
            result = one(c, "SELECT Payload FROM crm_channels2.SendJob WHERE InstitutionId=? AND QueueId=?",
                         institution(settings), queue)
            if result:
                payload = json.loads(result["Payload"])
                if payload.get("origin") == ORIGIN:
                    failed_destination(c, settings, payload)


def prior_question(c, settings, data):
    """Read one redacted question from a delivered, still-linked handover."""
    options = policy()
    if not options or data.get("channel", "whatsapp") != "whatsapp":
        return ""
    target = options["target"]
    prior = one(c, "SELECT TOP(1) JSON_VALUE(q.Payload,'$.sourceQueue') AS SourceQueue,"
                "JSON_VALUE(q.Payload,'$.sourceIncoming') AS SourceIncoming "
                "FROM crm_channels2.SendJob q JOIN crm_channels2.Integration i "
                "ON i.InstitutionId=q.InstitutionId AND i.IntegrationId=q.IntegrationId "
                "JOIN crm.Message m ON m.MessageId=q.MessageId AND m.ConversationId=? "
                "WHERE q.InstitutionId=? AND q.IntegrationId=? AND q.IdentityId=? "
                "AND i.DisplayName=? AND i.ParentExternalId=? AND i.Channel='whatsapp' "
                "AND q.ExternalId IS NOT NULL AND q.State IN('accepted','sent','delivered','read') "
                "AND q.CreatedAt>DATEADD(hour,-24,SYSUTCDATETIME()) AND JSON_VALUE(q.Payload,'$.origin')=? "
                "ORDER BY q.CreatedAt DESC,q.QueueId", data["conversation"], institution(settings),
                data["integration"], data["identity"], target["name"], target["waba"], ORIGIN)
    if not prior:
        return ""
    # The original trusted input stays in its own thread. Read it by the exact
    # source route and source message, never by searching the phone or name.
    job = original(c, settings, prior["SourceQueue"])
    if not job:
        return ""
    source, destination = (route(c, settings, *identity) for identity in (
        (job["IdentityId"], job["IntegrationId"]), (data["identity"], data["integration"])))
    if (not source or not destination or source["CanonicalContactId"] != destination["CanonicalContactId"]
            or source["ExternalId"] != destination["ExternalId"]):
        return ""
    result = one(c, "SELECT m.Body FROM crm.Message m JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
                 "WHERE m.MessageId=? AND m.ConversationId=? AND m.Direction='incoming' AND r.ActorKind='external' "
                 "AND r.InstitutionId=? AND r.IntegrationId=? AND r.IdentityId=?",
                 prior["SourceIncoming"], source["ConversationId"], institution(settings),
                 source["IntegrationId"], source["IdentityId"])
    return (result["Body"] or "")[:1000] if result else ""
