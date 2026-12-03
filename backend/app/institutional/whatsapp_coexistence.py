"""WhatsApp Business app onboarding and passive, account-scoped synchronization."""

import hashlib
import re
from datetime import datetime, timezone

from fastapi import HTTPException

from app.institutional.crypto import canonical
from app.modules.channels import providers

FIELDS = "id,is_on_biz_app,platform_type"
SYNC_ACTIONS = {"history", "smb_app_state_sync"}


def inspect(adapter, item):
    value = providers.request(
        adapter, "GET", item["ExternalAccountId"], params={"fields": FIELDS}
    )
    if str(value.get("id")) != str(item["ExternalAccountId"]):
        raise providers.ProviderFailure("provider_asset_mismatch")
    on_app = value.get("is_on_biz_app")
    platform = value.get("platform_type")
    if type(on_app) is not bool or platform not in {
        "CLOUD_API",
        "ON_PREMISE",
        "NOT_APPLICABLE",
    }:
        raise providers.ProviderFailure("whatsapp_coexistence_status_unknown")
    return {
        "is_on_biz_app": on_app,
        "platform_type": platform,
        "active": on_app and platform == "CLOUD_API",
    }


def synchronize(adapter, item, status, kind):
    if kind not in SYNC_ACTIONS or not status["active"]:
        raise providers.ProviderFailure("whatsapp_coexistence_not_ready")
    value = providers.request(
        adapter,
        "POST",
        item["ExternalAccountId"] + "/smb_app_data",
        {"messaging_product": "whatsapp", "sync_type": kind},
    )
    identity = value.get("request_id")
    if not isinstance(identity, str) or not re.fullmatch(
        r"[A-Za-z0-9_.:-]{1,200}", identity
    ):
        raise providers.ProviderFailure(
            "whatsapp_coexistence_sync_unconfirmed", uncertain=True
        )
    return {"success": True, "request_id": identity}


def peer(phone, user=None):
    if isinstance(phone, str):
        number = phone.removeprefix("+")
        if re.fullmatch(r"[1-9][0-9]{5,19}", number):
            return number
    return user if providers.whatsapp_user_id(user) else ""


def normalize(field, value, waba):
    """Never interpret app echoes or historical messages as live inbound turns."""
    from app.institutional.channel_events import event, whatsapp_reply_text

    metadata = value.get("metadata") or {}
    phone = str(metadata.get("phone_number_id") or "")
    business = peer(metadata.get("display_phone_number"))
    result = []

    def append(kind, identity, author, text, provider):
        if len(result) >= 5000:
            # The encrypted receipt remains intact and is quarantined, not truncated.
            raise ValueError("coexistence_chunk_too_large")
        effect = event("whatsapp", phone, kind, identity, author, text, provider)
        effect["provider"].update(waba_id=str(waba), business_phone=business)
        result.append(effect)

    def message(raw, author, kind):
        if not isinstance(raw, dict):
            raise ValueError("coexistence_message_invalid")
        content = raw.get(raw.get("type"))
        text = (
            (raw.get("text") or {}).get("body")
            or whatsapp_reply_text(raw)
            or (content.get("caption") if isinstance(content, dict) else None)
            or "[" + str(raw.get("type", "multimedia")) + "]"
        )
        append(kind, raw.get("id", ""), author, text, raw)
        user = (
            raw.get("to_user_id") if kind == "wa_app_echo" else raw.get("from_user_id")
        )
        if providers.whatsapp_user_id(user):
            result[-1]["provider"]["peer_user_id"] = user

    if field == "smb_message_echoes":
        for raw in value.get("message_echoes", []):
            message(raw, peer(raw.get("to"), raw.get("to_user_id")), "wa_app_echo")
    elif field == "history":
        for chunk in value.get("history", []):
            # Progress is an observation, not consent or completion of local projection.
            progress = chunk.get("metadata") or {}
            errors = [
                v.get("code") for v in chunk.get("errors", []) if isinstance(v, dict)
            ]
            digest = hashlib.sha256(canonical(chunk)).hexdigest()
            append(
                "wa_sync_status",
                digest,
                "",
                "history",
                {
                    "status": "declined" if 2593109 in errors else "received",
                    "progress": progress.get("progress"),
                    "phase": progress.get("phase"),
                    "chunk_order": progress.get("chunk_order"),
                },
            )
            for thread in chunk.get("threads", []):
                context = thread.get("context") or {}
                author = peer(
                    thread.get("id") or context.get("wa_id"), context.get("user_id")
                )
                for raw in thread.get("messages", []):
                    outgoing = bool(business and peer(raw.get("from")) == business)
                    recipient = peer(raw.get("to"), raw.get("to_user_id"))
                    sender = peer(raw.get("from"), raw.get("from_user_id"))
                    if (
                        not author
                        or (outgoing and recipient != author)
                        or (not outgoing and sender != author)
                    ):
                        raise ValueError("coexistence_history_identity_invalid")
                    message(
                        raw, author, "wa_history_out" if outgoing else "wa_history_in"
                    )
        for raw in value.get("messages", []):
            append(
                "wa_history_media", raw.get("id", ""), "", "[adjunto histórico]", raw
            )
    elif field == "smb_app_state_sync":
        for raw in value.get("state_sync", []):
            if raw.get("type") != "contact":
                raise ValueError("coexistence_contact_type_unknown")
            person = raw.get("contact") or {}
            author = peer(person.get("phone_number"), person.get("user_id"))
            digest = hashlib.sha256(canonical(raw)).hexdigest()
            append(
                "wa_app_contact",
                digest,
                author,
                person.get("full_name") or person.get("first_name") or author,
                {
                    "action": raw.get("action"),
                    "timestamp": (raw.get("metadata") or {}).get("timestamp"),
                },
            )
    return result


def project(c, settings, item, effect):
    provider = effect["provider"]
    if (
        item["Channel"] != "whatsapp"
        or effect["route"] != item["ExternalAccountId"]
        or provider.get("waba_id") != item["ParentExternalId"]
    ):
        raise HTTPException(409, "whatsapp_coexistence_asset_mismatch")
    kind = effect["kind"]
    if kind == "wa_sync_status":
        # Durable WebhookEvent retains decline/progress. No CRM message or AI turn.
        return
    if kind == "wa_history_media":
        attach_media(c, settings, item, effect)
        return
    author = effect["author"]
    if not author or peer(author) != author and not providers.whatsapp_user_id(author):
        raise HTTPException(409, "whatsapp_coexistence_identity_invalid")
    if kind == "wa_app_contact":
        # Preserve address-book changes as received evidence for operator review.
        # Address-book removal never deletes CRM people, conversations or history.
        if provider.get("action") not in {"add", "remove"}:
            raise HTTPException(409, "whatsapp_coexistence_contact_action_invalid")
        raise HTTPException(409, "whatsapp_coexistence_contact_review_required")
    if kind == "wa_app_echo" and (
        not provider.get("business_phone")
        or peer(provider.get("from")) != provider["business_phone"]
        or peer(provider.get("to"), provider.get("peer_user_id")) != author
    ):
        raise HTTPException(409, "whatsapp_coexistence_identity_invalid")
    try:
        stamp = datetime.fromtimestamp(
            int(provider["timestamp"]), timezone.utc
        ).isoformat()
    except (KeyError, TypeError, ValueError, OverflowError, OSError):
        raise HTTPException(409, "whatsapp_coexistence_timestamp_invalid") from None
    from app.institutional.meta_history import project as passive_message

    projected = passive_message(
        c,
        settings,
        item,
        author,
        effect["external"],
        effect["text"],
        stamp,
        whatsapp_effect=effect,
        direction="incoming" if kind == "wa_history_in" else "outgoing",
    )
    attach_media(c, settings, item, effect)
    if projected and kind == "wa_app_echo":
        from app.institutional.phone_handoff import observe
        observe(c, settings, item, effect, stamp)


def attach_media(c, settings, item, effect):
    from app.institutional import db
    from app.institutional.channel_events import valid_external
    from app.institutional.channel_media import register_incoming

    provider = effect["provider"]
    kind = provider.get("type")
    reference = (
        provider.get(kind)
        if kind in {"image", "audio", "video", "document", "sticker"}
        else None
    )
    if not isinstance(reference, dict) or not valid_external(reference.get("id")):
        return
    linked = db.one(
        c,
        "SELECT x.MessageId,r.IdentityId,m.ConversationId FROM "
        "crm_channels2.ExternalMessage x "
        "JOIN crm_channels2.MessageRoute r ON r.InstitutionId=x.InstitutionId "
        "AND r.IntegrationId=x.IntegrationId AND r.MessageId=x.MessageId "
        "JOIN crm.Message m ON m.MessageId=x.MessageId "
        "JOIN crm.Conversation v ON v.ConversationId=m.ConversationId "
        "WHERE x.InstitutionId=? AND x.IntegrationId=? AND x.ExternalId=?",
        db.institution(settings),
        item["IntegrationId"],
        effect["external"],
    )
    if not linked:
        raise HTTPException(409, "whatsapp_history_media_waiting_for_message")
    if not c.execute(
        "SELECT 1 FROM crm_channels4.MediaAsset WHERE InstitutionId=? AND MessageId=?",
        db.institution(settings),
        linked["MessageId"],
    ).fetchone():
        register_incoming(c, settings, item, effect, linked, linked["MessageId"])


def recent_onboarding(c, settings, item):
    from app.institutional import db

    value = c.execute(
        "SELECT TOP(1) OAuthSessionId FROM crm_channels2.OAuthSession WHERE "
        "InstitutionId=? "
        "AND IntegrationId=? AND Status='completed' AND "
        "CompletedAt>DATEADD(hour,-24,SYSUTCDATETIME()) "
        "AND JSON_VALUE(RequestedScopes,'$.flow')='whatsapp_coexistence' "
        "AND JSON_VALUE(RequestedScopes,'$.phone_id')=? AND "
        "JSON_VALUE(RequestedScopes,'$.waba_id')=? ORDER BY CompletedAt DESC",
        db.institution(settings),
        item["IntegrationId"],
        item["ExternalAccountId"],
        item["ParentExternalId"],
    ).fetchone()
    return db.uid(str(value[0])) if value else None


def history_status(c, settings, item):
    from app.institutional import db

    integration, inst = item["IntegrationId"], db.institution(settings)
    eligible = bool(recent_onboarding(c, settings, item))
    request = db.one(
        c,
        "SELECT TOP(1) CreatedAt,Status FROM crm_channels2.ProviderOperation "
        "WHERE InstitutionId=? "
        "AND IntegrationId=? AND Action='coexistence_history' "
        "AND JSON_VALUE(ResultMetadata,'$.phone_id')=? ORDER BY CreatedAt DESC",
        inst,
        integration,
        item["ExternalAccountId"],
    )
    if not request:
        return {"requested": False, "eligible": eligible, "counts": []}
    counts = db.rows(
        c,
        "SELECT Kind,Status,COUNT(*) AS Total FROM crm_channels2.WebhookEvent "
        "WHERE InstitutionId=? "
        "AND IntegrationId=? AND RouteExternalId=? AND CreatedAt>=? "
        "AND Kind "
        "IN('wa_history_in','wa_history_out','wa_history_media','wa_sync_status')"
        " GROUP BY Kind,Status",
        inst,
        integration,
        item["ExternalAccountId"],
        request["CreatedAt"],
    )
    chunks = db.rows(
        c,
        "SELECT TOP(200) Payload FROM crm_channels2.WebhookEvent WHERE InstitutionId=? "
        "AND IntegrationId=? AND RouteExternalId=? AND CreatedAt>=? AND "
        "Kind='wa_sync_status' "
        "ORDER BY CreatedAt DESC",
        inst,
        integration,
        item["ExternalAccountId"],
        request["CreatedAt"],
    )
    import json

    values = [json.loads(v["Payload"]).get("provider", {}) for v in chunks]
    progress = [
        v["progress"]
        for v in values
        if type(v.get("progress")) is int and 0 <= v["progress"] <= 100
    ]
    return {
        "requested": True,
        "eligible": eligible,
        "request_status": request["Status"],
        "declined": any(v.get("status") == "declined" for v in values),
        "observed_progress": max(progress) if progress else None,
        "counts": [
            {"kind": v["Kind"], "status": v["Status"], "total": v["Total"]}
            for v in counts
        ],
    }


def install(app, settings):
    from fastapi import Request

    from app.institutional.auth import authorize
    from app.institutional.channel_operations import account
    from app.institutional.store import transaction

    @app.get("/api/institution/channels/{identity}/coexistence")
    def status(request: Request, identity: str):
        with transaction(settings, anonymous=True) as c:
            authorize(c, settings, request.state.authority, "settings.channels.read")
            item = account(c, settings, identity)
            if item["Channel"] != "whatsapp":
                raise HTTPException(422, "unsupported_channel_action")
            return history_status(c, settings, item)
