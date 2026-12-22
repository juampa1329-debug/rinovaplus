"""Expiring advisor handoffs. Manual control and financial grants are separate."""

import json
import re
import time
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from app.institutional import db, siie_records as records
from app.institutional.settings import setting
from app.institutional.store import transaction

AI_HANDOFF_HOURS = 4


def now():
    return datetime.now(timezone.utc)


def human_requested(text):
    return bool(re.search(r"(?:hablar|comunicar|contactar|atienda|quiero|necesito).{0,55}"
        r"(?:asesor|humano|persona|tesorer[ií]a|contabilidad)|\bll[aá]mame\b", str(text), re.I))


def pause_state(c, conversation):
    return db.one(c,
        "SELECT v.ControlMode,v.State,v.ContactId,ctrl.Epoch FROM crm.Conversation v WITH(UPDLOCK,HOLDLOCK) "
        "JOIN crm_channels.ConversationControl ctrl ON ctrl.ConversationId=v.ConversationId WHERE v.ConversationId=?",
        db.uid(conversation))


def cancel(c, settings, conversation, *, phone_only=False):
    value = records.get(c, settings, "hp", conversation)
    if value and value["metadata"].get("active") and not (phone_only and value["private"].get("origin") == "ai"):
        records.put(c, settings, "hp", conversation, {"active": False}, {**value["private"], "state": "manual"}, value)


def start_ai_handoff(c, settings, conversation, epoch, body, *, started_at=None):
    if human_requested(body):
        return None
    previous = records.get(c, settings, "hp", conversation)
    metadata = {"active": True, "origin": "ai"}
    private = {"epoch": epoch, "last_sent_at": started_at or now().isoformat(), "origin": "ai", "state": "pending"}
    revision = records.put(c, settings, "hp", conversation, metadata, private, previous)
    return {"metadata": metadata, "private": private, "revision": revision}


def restore_legacy(c, settings, conversation, options, *, recover_pending=True):
    """Adopt an older automatic handoff only if its control epoch is still current."""
    state = pause_state(c, conversation)
    if not state or state["ControlMode"] != "human" or state["State"] == "closed":
        return
    previous = records.get(c, settings, "hp", conversation)
    if previous and previous["private"].get("epoch") == state["Epoch"]:
        return
    handoff = db.one(c,
        "SELECT TOP(1) p.CompletedAt,p.ResultMetadata,m.Body FROM crm_channels2.ProviderOperation p "
        "JOIN crm.Message m ON m.ConversationId=? AND m.Direction='incoming' "
        "AND LOWER(CONVERT(varchar(36),m.MessageId))=JSON_VALUE(p.ResultMetadata,'$.incoming') "
        "WHERE p.InstitutionId=? AND p.Action='whatsapp_gemini_intro' "
        "AND p.ActorRef='system:gemini-whatsapp' AND p.Status='confirmed' AND p.ResultCode='gemini_handoff' "
        "AND JSON_VALUE(p.ResultMetadata,'$.conversation')=? AND p.CompletedAt IS NOT NULL "
        "AND NOT EXISTS(SELECT 1 FROM crm_access.Audit a WHERE a.InstitutionId=p.InstitutionId "
        "AND a.ResourceRef=? AND a.Action IN('workspace.control','workspace.conversation') "
        "AND a.OccurredAt>=p.CompletedAt) ORDER BY p.CompletedAt DESC,p.OperationId",
        conversation, db.institution(settings), conversation, conversation,
    )
    if not handoff or json.loads(handoff["ResultMetadata"]).get("epoch") != state["Epoch"] - 1:
        return
    epoch = state["Epoch"]
    value = start_ai_handoff(c, settings, conversation, epoch, handoff["Body"], started_at=db.utc(handoff["CompletedAt"]))
    if value:
        resume(c, settings, conversation, value, options, recover_pending=recover_pending)


def last_advisor_response(c, settings, conversation, after):
    row = db.one(c,
        "SELECT TOP(1) m.CreatedAt FROM crm.Message m JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
        "LEFT JOIN crm_channels2.SendJob j ON j.InstitutionId=r.InstitutionId AND j.QueueId=r.QueueId "
        "LEFT JOIN crm_channels2.ExternalMessage x ON x.InstitutionId=r.InstitutionId "
        "AND x.IntegrationId=r.IntegrationId AND x.MessageId=m.MessageId "
        "WHERE r.InstitutionId=? AND m.ConversationId=? AND m.Direction='outgoing' AND m.CreatedAt>? "
        "AND ((r.ActorKind='human' AND j.State IN('sending','uncertain','accepted','sent','delivered','read')) "
        "OR (r.ActorKind='external' AND JSON_VALUE(x.Payload,'$.source') IN('wa_app_echo','meta_confirmed_outgoing') "
        "AND JSON_VALUE(x.Payload,'$.private_queue_id') IS NULL)) ORDER BY m.CreatedAt DESC,m.Sequence DESC",
        db.institution(settings), conversation, after.replace(tzinfo=None),
    )
    return db.utc(row["CreatedAt"]) if row else None


def observe(c, settings, item, effect, stamp):
    """Called only after a fresh native app echo was projected, never our own send."""
    options = setting(c, settings, "ai")["document"]
    if not options.get("phone_handoff_enabled", False) or effect["kind"] != "wa_app_echo":
        return
    instant = datetime.fromisoformat(stamp)
    hours = options.get("phone_handoff_hours", 2)
    if not now() - timedelta(hours=hours) < instant <= now() + timedelta(minutes=5):
        return
    target = db.one(c,
        "SELECT m.ConversationId,m.Sequence FROM crm_channels2.ExternalMessage x "
        "JOIN crm.Message m ON m.MessageId=x.MessageId WHERE x.InstitutionId=? AND x.IntegrationId=? AND x.ExternalId=?",
        db.institution(settings), item["IntegrationId"], effect["external"])
    if not target:
        return
    conversation = db.uid(str(target["ConversationId"]))
    state = pause_state(c, conversation)
    previous = records.get(c, settings, "hp", conversation)
    if not state or state["State"] == "closed":
        return
    active = bool(previous and previous["metadata"].get("active") and previous["private"].get("epoch") == state["Epoch"])
    if state["ControlMode"] == "human" and not active:
        return  # Manual control has no timer.
    if active and previous["private"].get("origin") == "ai":
        return  # The four-hour timer reads verified advisor responses at expiry.
    if active and instant <= datetime.fromisoformat(previous["private"]["last_sent_at"]):
        return
    epoch = state["Epoch"]
    if state["ControlMode"] == "ai":
        from app.modules.inbox.application.state import change_control
        change_control(c, conversation, "ai", "human")
        c.execute("UPDATE crm.Conversation SET ControlMode='human',UpdatedAt=SYSUTCDATETIME() WHERE ConversationId=?", conversation)
        epoch += 1
    private = {"epoch": epoch, "last_sent_at": instant.isoformat(), "sequence": target["Sequence"],
               "integration": db.uid(str(item["IntegrationId"])), "state": "pending"}
    records.put(c, settings, "hp", conversation, {"active": True}, private, previous)
    c.execute("UPDATE crm_workspace.State SET Revision=Revision+1 WHERE StateId=1")


def resume(c, settings, conversation, value, options, *, recover_pending=True):
    private = value["private"]
    automatic = private.get("origin") == "ai"
    hours = AI_HANDOFF_HOURS if automatic else options.get("phone_handoff_hours", 2)
    since = datetime.fromisoformat(private["last_sent_at"])
    if now() < since + timedelta(hours=hours):
        return False
    state = pause_state(c, conversation)
    from app.institutional.contact_preference import blocked
    from app.institutional.workspace import primary
    eligible = bool(state and state["State"] != "closed" and state["ControlMode"] == "human"
        and state["Epoch"] == private["epoch"] and not blocked(c, settings, primary(c, str(state["ContactId"]))))
    messages = db.rows(c,
        "SELECT TOP(12) m.MessageId,m.Body,m.Sequence,m.Direction,m.CreatedAt FROM crm.Message m "
        "WHERE m.ConversationId=? AND m.Direction='incoming' AND m.CreatedAt>=DATEADD(hour,-24,SYSUTCDATETIME()) "
        "ORDER BY m.Sequence DESC", conversation) if eligible else []
    eligible = eligible and not any(human_requested(v["Body"]) for v in messages)
    if eligible and automatic:
        advisor_response = last_advisor_response(c, settings, conversation, since)
        if advisor_response and now() < datetime.fromisoformat(advisor_response) + timedelta(hours=hours):
            records.put(c, settings, "hp", conversation, value["metadata"], {**private, "last_sent_at": advisor_response}, value)
            return True
    if eligible:
        from app.modules.inbox.application.state import change_control
        change_control(c, conversation, "human", "ai")
        c.execute("UPDATE crm.Conversation SET ControlMode='ai',UpdatedAt=SYSUTCDATETIME() WHERE ConversationId=?", conversation)
        # Existing recovery handles only a new, authentic, latest unanswered
        # input with no operation. It never replays generations or old sends.
        from app.institutional.reply_recovery import missing
        from app.institutional.whatsapp_gemini import schedule, source
        for row in missing(c, settings, conversation) if recover_pending else ():
            data = {"conversation": conversation, "identity": db.uid(str(row["IdentityId"])), "incoming": db.uid(str(row["MessageId"])),
                    "epoch": state["Epoch"] + 1, "channel": row["Channel"]}
            try:
                item, _, _ = source(c, settings, row["IntegrationId"], data)
            except HTTPException as error:
                if error.status_code != 409:
                    raise
                continue
            schedule(c, settings, item, row, data["incoming"])
        c.execute("UPDATE crm_workspace.State SET Revision=Revision+1 WHERE StateId=1")
        from app.institutional.email_notifications import queue_resume_alert

        queue_resume_alert(
            c, settings, conversation, f"inbox:resumed:{conversation}:{state['Epoch'] + 1}",
            "ai_timer" if automatic else "phone_timer", integration=private.get("integration"),
        )
    records.put(c, settings, "hp", conversation, {"active": False}, {**private, "state": "resumed" if eligible else "cancelled"}, value)
    return True


class Worker:
    def __init__(self, settings):
        self.settings, self.next_check = settings, 0

    def once(self):
        if time.monotonic() < self.next_check:
            return False
        self.next_check = time.monotonic() + 60
        with transaction(self.settings, True, anonymous=True) as c:
            options = setting(c, self.settings, "ai")["document"]
            if not options.get("enabled", False):
                return False
            candidates = db.rows(c, "SELECT TOP(20) Section FROM crm_access.Setting WHERE InstitutionId=? "
                "AND Section LIKE 'hp:%' AND JSON_VALUE(Document,'$.metadata.active')='true' "
                "AND (?=1 OR JSON_VALUE(Document,'$.metadata.origin')='ai') ORDER BY UpdatedAt,Section",
                db.institution(self.settings), int(options.get("phone_handoff_enabled", False)))
            worked = False
            for row in candidates:
                conversation = db.uid(row["Section"][3:])
                value = records.get(c, self.settings, "hp", conversation)
                if value and value["metadata"].get("active"):
                    worked = resume(c, self.settings, conversation, value, options) or worked
            return worked
