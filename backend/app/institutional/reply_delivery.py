"""Complete, ordered reply groups over the existing outbox, with no startup DDL."""

import re
import logging
from uuid import uuid4

from fastapi import HTTPException

from app.institutional.db import institution, one, rows
from app.modules.channels import providers

WAITING = "reply_group_waiting_previous"
ACCEPTED = {"accepted", "sent", "delivered", "read"}
logger = logging.getLogger(__name__)


def chunks(text, target=350, *, enabled=True, channel="whatsapp"):
    """Prefer paragraphs/sentences. Never drop a tail or cut a word, URL or emoji."""
    if not text.strip():
        return []
    hard_limit = (
        1000 if channel == "instagram" else 2000 if channel == "messenger" else 4096
    )
    if not enabled or target <= 0:
        if len(text.strip()) > hard_limit:
            raise HTTPException(409, "gemini_whatsapp_segment_too_long")
        return [text.strip()]
    target = max(80, min(2000, target), (len(text) + 5) // 6)
    units, start = [], 0
    abbreviation = re.compile(
        r"\b(?:sr|sra|dr|dra|av|no|art|pág|etc|[ap]|[ap]\.\s*m)\.$", re.I
    )
    for boundary in re.finditer(r"\n\s*\n|(?<=[.!?])\s+", text):
        if "\n" not in boundary.group() and abbreviation.search(
            text[: boundary.start()]
        ):
            continue
        units.append((text[start : boundary.start()], "\n" in boundary.group()))
        start = boundary.end()
    units.append((text[start:], False))
    result, current = [], ""
    for unit, paragraph_end in units:
        unit = unit.strip()
        if not unit:
            continue
        if current and len(current) + len(unit) + 2 > target:
            result.append(current)
            current = ""
        current = current + " " + unit if current else unit
        if paragraph_end and current:
            result.append(current)
            current = ""
    if current:
        result.append(current)
    # A long complete sentence stays intact. Bound fragment count by merging,
    # rather than slicing [:N], which silently loses the end of the response.
    while len(result) > 6:
        index = min(
            range(len(result) - 1), key=lambda i: len(result[i]) + len(result[i + 1])
        )
        result[index : index + 2] = [result[index] + " " + result[index + 1]]
    if any(len(part) > hard_limit for part in result):
        raise HTTPException(409, "gemini_whatsapp_segment_too_long")
    if "".join(text.split()) != "".join("".join(result).split()):
        raise HTTPException(409, "gemini_whatsapp_segment_incomplete")
    return result


def plan(text, document, channel, *, audio=False):
    parts = chunks(
        text,
        document.get("chars_per_message", 350),
        enabled=not audio
        and document.get("split_responses", True)
        and document.get("human_reply_style_enabled", True),
        channel=channel,
    )
    gap = max(
        document.get("fragment_delay_ms", 3000),
        document.get("reply_min_chunk_delay_ms", 3000),
    )
    initial = document.get("typing_ms", 1500)
    return [
        {
            "id": str(uuid4()),
            "text": part,
            "index": index,
            "total": len(parts),
            "delay_ms": initial + index * gap,
            "gap_ms": gap,
            "typing": document.get("show_typing", True),
        }
        for index, part in enumerate(parts)
    ]


def part_for(data, message):
    return next(
        (v for v in data.get("response_parts", []) if v["id"] == str(message).lower()),
        None,
    )


def plan_voice(spoken, links, document, channel):
    """One note followed by clickable text, sharing the existing ordered outbox."""
    parts = [{**v, "kind": "audio"} for v in plan(spoken, document, channel, audio=True)]
    parts.extend({**v, "kind": "text"} for v in plan(links, document, channel))
    for index, part in enumerate(parts):
        part.update(index=index, total=len(parts),
                    delay_ms=document.get("typing_ms", 1500) + index * part["gap_ms"])
    return parts


def plan_document(caption, followups, document, channel, *, preface=""):
    """Queue the optional opening text, PDF and closing text in one order."""
    parts = [{**v, "kind": "text"} for v in plan(preface, document, channel, audio=True)]
    parts.extend({**v, "kind": "document"} for v in plan(caption, document, channel, audio=True))
    for body in followups:
        parts.extend({**v, "kind": "text"} for v in plan(body, document, channel, audio=True))
    for index, part in enumerate(parts):
        part.update(index=index, total=len(parts),
                    delay_ms=document.get("typing_ms", 1500) + index * part["gap_ms"])
    return parts


def quote_reference(data, part):
    """Quote the oldest pending input once; the newest input still fences dispatch."""
    channel = data.get("channel", "whatsapp")
    reference = data.get("quote_external", data.get("external_incoming"))
    if (
        data.get("quote_first_reply")
        and data.get("supports_quoted_reply", True)
        # Keep the pending-input batch and latest-input fence even when a
        # channel cannot reliably send the optional visual quote. Instagram's
        # live quoted sends are rejected while plain sends are accepted; do
        # not let that decoration block a fresh automatic reply, nor retry an
        # already rejected/uncertain POST without its reference.
        and channel in {"whatsapp", "messenger"}
        and part["index"] == 0
        and isinstance(reference, str)
        and reference
        and len(reference) <= 2000
        and (channel != "whatsapp" or reference.startswith("wamid."))
    ):
        return {
            "replyToMessageId": reference,
            "replyToInternalId": data.get("quote_incoming", data["incoming"]),
        }
    return {}


def require_previous(c, settings, integration, data, part):
    if part["index"] == 0:
        return
    previous = data["response_parts"][part["index"] - 1]
    job = one(
        c,
        "SELECT State,CASE WHEN CompletedAt<=DATEADD(millisecond,?,SYSUTCDATETIME()) THEN 1 ELSE 0 END AS Spaced FROM crm_channels2.SendJob WHERE InstitutionId=? AND IntegrationId=? AND MessageId=?",
        -part["gap_ms"],
        institution(settings),
        integration,
        previous["id"],
    )
    if not job or job["State"] in {"failed", "uncertain", "cancelled"}:
        raise HTTPException(409, "gemini_whatsapp_previous_part_not_sent")
    if job["State"] not in ACCEPTED or not job["Spaced"]:
        raise HTTPException(409, WAITING)


def typing(adapter, target, incoming, *, before=None, enabled=True):
    """Best effort provider action, never a message receipt fabricated by the CRM."""
    from app.institutional.whatsapp_line_fallback import suppress_typing

    if not enabled or suppress_typing(adapter):
        return "disabled"
    if before:
        before()
    config, channel = adapter["configuration"], adapter["channel"]
    if channel == "whatsapp":
        if not incoming or not incoming.startswith("wamid."):
            return "provider_message_id_missing"
        path = config["phoneNumberId"] + "/messages"
        body = {
            "messaging_product": "whatsapp",
            "status": "read",
            "message_id": incoming,
            "typing_indicator": {"type": "text"},
        }
    elif channel in {"messenger", "instagram"}:
        asset = config.get("accountId") if channel == "instagram" else config["pageId"]
        path = asset + "/messages"
        body = {"recipient": {"id": target}, "sender_action": "typing_on"}
    else:
        return "unsupported"
    try:
        providers.request(adapter, "POST", path, body)
        return "requested"
    except providers.ProviderFailure as error:
        return error.code  # Optional indicator cannot turn a good reply into failure.


def confirmed_meta_echo(alias="m"):
    """Recognize a redundant projection only by the provider's accepted ID.

    An echo can beat our acceptance transaction. Keep its stored history but,
    once the original SendJob is confirmed, do not treat it as another speaker
    or a new conversation turn. Never infer a duplicate from matching text.
    """
    if alias not in {"m", "other"}:
        raise ValueError("unsupported_message_alias")
    return (
        f"({alias}.Direction='outgoing' AND EXISTS(SELECT 1 "
        "FROM crm_channels2.ExternalMessage echo "
        "JOIN crm_channels2.MessageRoute echoRoute ON echoRoute.InstitutionId=echo.InstitutionId "
        "AND echoRoute.IntegrationId=echo.IntegrationId AND echoRoute.MessageId=echo.MessageId "
        "AND echoRoute.ActorKind='external' "
        "JOIN crm_channels2.Integration echoAccount ON echoAccount.InstitutionId=echo.InstitutionId "
        "AND echoAccount.IntegrationId=echo.IntegrationId AND echoAccount.Channel IN('instagram','messenger') "
        "JOIN crm_channels2.SendJob ownSend ON ownSend.InstitutionId=echo.InstitutionId "
        "AND ownSend.IntegrationId=echo.IntegrationId AND ownSend.IdentityId=echoRoute.IdentityId "
        "AND ownSend.ExternalId COLLATE Latin1_General_100_BIN2=echo.ExternalId COLLATE Latin1_General_100_BIN2 "
        "AND ownSend.State IN('accepted','sent','delivered','read') "
        "JOIN crm_channels2.MessageRoute ownRoute ON ownRoute.InstitutionId=ownSend.InstitutionId "
        "AND ownRoute.IntegrationId=ownSend.IntegrationId AND ownRoute.IdentityId=ownSend.IdentityId "
        "AND ownRoute.QueueId=ownSend.QueueId AND ownRoute.MessageId=ownSend.MessageId "
        "AND ownRoute.ActorKind IN('bot','human') "
        "JOIN crm.Message original ON original.MessageId=ownSend.MessageId "
        f"AND original.ConversationId={alias}.ConversationId AND original.Direction='outgoing' "
        f"AND original.Body COLLATE Latin1_General_100_BIN2={alias}.Body COLLATE Latin1_General_100_BIN2 "
        f"WHERE echo.MessageId={alias}.MessageId AND original.MessageId<>{alias}.MessageId "
        "AND JSON_VALUE(echo.Payload,'$.meta_outgoing')='true'))"
    )


def pending_bot_history(alias="m"):
    return (
        "NOT EXISTS(SELECT 1 FROM crm_channels2.MessageRoute br JOIN crm_channels2.SendJob bj "
        "ON bj.InstitutionId=br.InstitutionId AND bj.QueueId=br.QueueId "
        f"WHERE br.MessageId={alias}.MessageId AND br.ActorKind='bot' "
        "AND bj.State NOT IN('accepted','sent','delivered','read')) "
        "AND NOT " + confirmed_meta_echo(alias)
    )


def diagnose_meta_echoes(c, settings, conversation, *, read_rows=None):
    """Bounded flags for a scoped admin read, never source text or identifiers.

    This observation does not relax the dispatch fence or rewrite projections.
    A native Meta send without our accepted provider ID must remain distinct.
    """
    flags = (read_rows or rows)(c,
        "SELECT TOP(12) CASE WHEN q.QueueId IS NOT NULL THEN 1 ELSE 0 END AS ProviderId,"
        "CASE WHEN q.State IN('accepted','sent','delivered','read') THEN 1 ELSE 0 END AS Accepted,"
        "CASE WHEN q.IdentityId=r.IdentityId THEN 1 ELSE 0 END AS SameIdentity,"
        "CASE WHEN ownRoute.MessageId IS NOT NULL THEN 1 ELSE 0 END AS SameRoute,"
        "CASE WHEN original.ConversationId=m.ConversationId THEN 1 ELSE 0 END AS SameConversation,"
        "CASE WHEN original.Body COLLATE Latin1_General_100_BIN2=m.Body COLLATE Latin1_General_100_BIN2 THEN 1 ELSE 0 END AS SameBody,"
        "CASE WHEN " + confirmed_meta_echo() + " THEN 1 ELSE 0 END AS ExactEcho "
        "FROM crm.Message m JOIN crm_channels2.ExternalMessage x ON x.MessageId=m.MessageId "
        "JOIN crm_channels2.Integration a ON a.InstitutionId=x.InstitutionId AND a.IntegrationId=x.IntegrationId "
        "AND a.Channel IN('instagram','messenger') "
        "JOIN crm_channels2.MessageRoute r ON r.InstitutionId=x.InstitutionId AND r.IntegrationId=x.IntegrationId "
        "AND r.MessageId=m.MessageId AND r.ActorKind='external' "
        "LEFT JOIN crm_channels2.SendJob q ON q.InstitutionId=x.InstitutionId AND q.IntegrationId=x.IntegrationId "
        "AND q.ExternalId COLLATE Latin1_General_100_BIN2=x.ExternalId COLLATE Latin1_General_100_BIN2 "
        "LEFT JOIN crm.Message original ON original.MessageId=q.MessageId AND original.Direction='outgoing' "
        "LEFT JOIN crm_channels2.MessageRoute ownRoute ON ownRoute.InstitutionId=q.InstitutionId "
        "AND ownRoute.IntegrationId=q.IntegrationId AND ownRoute.IdentityId=q.IdentityId "
        "AND ownRoute.MessageId=q.MessageId AND ownRoute.QueueId=q.QueueId AND ownRoute.ActorKind IN('bot','human') "
        "WHERE x.InstitutionId=? AND m.ConversationId=? AND m.Direction='outgoing' "
        "AND JSON_VALUE(x.Payload,'$.meta_outgoing')='true' ORDER BY m.Sequence DESC,m.MessageId",
        institution(settings), conversation)
    if flags:
        # Column names and all numbers are locally bounded; no DB value is logged.
        totals = [sum(v[name] == 1 for v in flags) for name in
                  ("ProviderId", "Accepted", "SameIdentity", "SameRoute", "SameConversation", "SameBody", "ExactEcho")]
        logger.warning("meta_echo_diagnostic sampled=%d provider_id=%d accepted=%d identity=%d route=%d conversation=%d body=%d exact=%d",
                       len(flags), *totals)


def next_typing(settings, job, payload):
    """Show processing during the actual persisted gap, after prior acceptance."""
    if payload.get("origin") != "gemini_whatsapp" or not payload.get("showTyping"):
        return
    from app.institutional.store import transaction
    from app.institutional.whatsapp_gemini import ACTION, source
    from app.institutional.channel_provider import provider_account

    try:
        with transaction(settings, anonymous=True) as c:
            operation = one(
                c,
                "SELECT ResultMetadata FROM crm_channels2.ProviderOperation WHERE InstitutionId=? AND IntegrationId=? AND OperationId=? AND Action=? AND Status='confirmed'",
                institution(settings),
                job["IntegrationId"],
                payload["automationId"],
                ACTION,
            )
            if not operation:
                return
            import json

            data = json.loads(operation["ResultMetadata"])
            part = part_for(data, job["MessageId"])
            if not part or part["index"] + 1 >= part["total"]:
                return
            item, _, _ = source(c, settings, job["IntegrationId"], data)
            adapter, _ = provider_account(c, settings, item)
        typing(adapter, payload["target"], data.get("external_incoming"))
    except Exception:
        # The accepted message cannot become uncertain because an optional
        # presentation action failed. Never retry a message from this path.
        return
