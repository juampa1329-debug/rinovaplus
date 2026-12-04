"""Bounded, read-only review of recent price questions; never auto-send a quote."""

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, Request

from app.institutional import db
from app.institutional.auth import authorize
from app.institutional.store import transaction
from app.modules.agents.skill_policy import for_turn

PAGE = 25
HISTORY = 40


def window(since, until):
    if (since.tzinfo is None or until.tzinfo is None or not timedelta(0) < until-since <= timedelta(days=3)
            or until > datetime.now(timezone.utc)+timedelta(minutes=5)):
        raise HTTPException(422, "price_audit_invalid_window")
    return tuple(v.astimezone(timezone.utc).replace(tzinfo=None) for v in (since, until))


def summarize(row, history, since):
    history = sorted(history, key=lambda v: v["Sequence"])
    questions = []
    for index, message in enumerate(history):
        if message["Direction"] != "incoming" or message["CreatedAt"] < since:
            continue
        prior = [{"direction": v["Direction"], "text": v["Body"]} for v in history[max(0,index-12):index]]
        if for_turn(message["Body"], history=prior)["turn_plan"]["money_relevant"]:
            questions.append({"id": str(message["MessageId"]), "body": message["Body"][:2000],
                              "at": db.utc(message["CreatedAt"]), "sequence": message["Sequence"]})
    # A busy thread may have pushed a relevant question outside this bounded
    # slice. Surface it for manual history review instead of silently omitting it.
    if not questions and len(history) < HISTORY:
        return None
    earliest = questions[0]["sequence"] if questions else history[0]["Sequence"]-1
    answers = [{"body": v["Body"][:2400], "at": db.utc(v["CreatedAt"]),
                "state": v.get("SendState") or ("imported" if v.get("ActorKind") == "external" else "unconfirmed"),
                "actor": v.get("ActorKind") or "unknown"}
               for v in history if v["Direction"] == "outgoing" and v["Sequence"] > earliest]
    return {"conversation_id": str(row["ConversationId"]).lower(), "name": row["Name"],
            "channel": row["Channel"], "account": row["DisplayName"], "mode": row["ControlMode"], "state": row["State"],
            "questions": questions, "answers": answers, "history_truncated": len(history) >= HISTORY,
            "requires_review": True}


def read(c, settings, since, until, offset):
    since, until = window(since, until)
    if not 0 <= offset <= 10000:
        raise HTTPException(422, "price_audit_invalid_offset")
    threads = db.rows(c,
        "SELECT v.ConversationId,p.Name,v.ControlMode,v.State,a.Channel,a.DisplayName,MAX(m.CreatedAt) AS LastAt "
        "FROM crm.Message m JOIN crm.Conversation v ON v.ConversationId=m.ConversationId "
        "JOIN crm.Contact p ON p.ContactId=v.ContactId "
        "JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId AND r.InstitutionId=? AND r.ActorKind='external' "
        "JOIN crm_channels2.Integration a ON a.InstitutionId=r.InstitutionId AND a.IntegrationId=r.IntegrationId "
        "WHERE m.Direction='incoming' AND m.CreatedAt>=? AND m.CreatedAt<? "
        "GROUP BY v.ConversationId,p.Name,v.ControlMode,v.State,a.Channel,a.DisplayName "
        "ORDER BY MAX(m.CreatedAt) DESC,v.ConversationId OFFSET ? ROWS FETCH NEXT 26 ROWS ONLY",
        db.institution(settings), since, until, offset)
    page = threads[:PAGE]
    ids = list(dict.fromkeys(str(v["ConversationId"]) for v in page))
    history = db.rows(c,
        "SELECT * FROM(SELECT m.MessageId,m.ConversationId,m.Sequence,m.Direction,m.Body,m.CreatedAt,r.ActorKind,j.State AS SendState,"
        "ROW_NUMBER() OVER(PARTITION BY m.ConversationId ORDER BY m.Sequence DESC) AS HistoryRank "
        "FROM crm.Message m LEFT JOIN crm_channels2.MessageRoute r ON r.InstitutionId=? AND r.MessageId=m.MessageId "
        "LEFT JOIN crm_channels2.SendJob j ON j.InstitutionId=r.InstitutionId AND j.QueueId=r.QueueId "
        "WHERE m.ConversationId IN(" + ",".join("?" for _ in ids) + ") AND m.CreatedAt<?) scoped WHERE HistoryRank<=40",
        db.institution(settings), *ids, until) if ids else []
    items = [summarize(row, [v for v in history if str(v["ConversationId"]) == str(row["ConversationId"])], since) for row in page]
    return {"items": [v for v in items if v], "scanned": len(page), "offset": offset, "has_more": len(threads)>PAGE,
            "since": db.utc(since), "until": db.utc(until), "read_only": True, "history_limit": HISTORY,
            "note": "Review evidence, not an automatic verdict that a price was correct or delivered."}


def install(app, settings):
    @app.get("/api/institution/diagnostics/price-audit")
    def audit(request: Request, since: datetime, until: datetime, offset: int=0):
        with transaction(settings, anonymous=True) as c:
            authorize(c, settings, request.state.authority, "users.manage")
            authorize(c, settings, request.state.authority, "inbox.read")
            return read(c, settings, since, until, offset)
