"""Expiring native-advisor pauses. Manual control and financial grants are separate."""

import re
import time
from datetime import datetime, timedelta, timezone

from app.institutional import db, siie_records as records
from app.institutional.settings import setting
from app.institutional.store import transaction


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


def cancel(c, settings, conversation):
    value = records.get(c, settings, "hp", conversation)
    if value and value["metadata"].get("active"):
        records.put(c, settings, "hp", conversation, {"active": False}, {**value["private"], "state": "manual"}, value)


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
        return  # A manual or AI-requested human takeover never gets a deadline.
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


def resume(c, settings, conversation, value, options):
    private = value["private"]
    if now() < datetime.fromisoformat(private["last_sent_at"]) + timedelta(hours=options.get("phone_handoff_hours", 2)):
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
    if eligible:
        from app.modules.inbox.application.state import change_control
        change_control(c, conversation, "human", "ai")
        c.execute("UPDATE crm.Conversation SET ControlMode='ai',UpdatedAt=SYSUTCDATETIME() WHERE ConversationId=?", conversation)
        # Existing recovery handles only a new, authentic, latest unanswered
        # input with no operation. It never replays generations or old sends.
        from app.institutional.reply_recovery import missing
        from app.institutional.whatsapp_gemini import schedule, source
        for row in missing(c, settings, conversation):
            data = {"conversation": conversation, "identity": db.uid(str(row["IdentityId"])), "incoming": db.uid(str(row["MessageId"])),
                    "epoch": state["Epoch"] + 1, "channel": row["Channel"]}
            item, _, _ = source(c, settings, row["IntegrationId"], data)
            schedule(c, settings, item, row, data["incoming"])
        c.execute("UPDATE crm_workspace.State SET Revision=Revision+1 WHERE StateId=1")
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
            if not options.get("phone_handoff_enabled", False) or not options.get("enabled", False):
                return False
            candidates = db.rows(c, "SELECT TOP(20) Section FROM crm_access.Setting WHERE InstitutionId=? "
                "AND Section LIKE 'hp:%' AND JSON_VALUE(Document,'$.metadata.active')='true' ORDER BY UpdatedAt,Section",
                db.institution(self.settings))
            worked = False
            for row in candidates:
                conversation = db.uid(row["Section"][3:])
                value = records.get(c, self.settings, "hp", conversation)
                if value and value["metadata"].get("active"):
                    worked = resume(c, self.settings, conversation, value, options) or worked
            return worked
