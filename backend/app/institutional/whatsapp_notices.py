"""Readable transport notices; missing provider content is never reconstructed."""

import json

DELETED = "Mensaje eliminado por el contacto"
UNAVAILABLE = "Contenido no disponible en la API de WhatsApp"
SYSTEM = "Aviso de WhatsApp · sin mensaje del contacto"


def display(body, direction="incoming"):
    deleted = DELETED if direction == "incoming" else "Mensaje eliminado"
    return {"[revoke]": deleted, "[unsupported]": UNAVAILABLE, "[system]": SYSTEM}.get(body, body)


def guidance(body, origin=None):
    origin = origin or {}
    readable = bool(body and body not in {"[unsupported]", UNAVAILABLE})
    ad = origin.get("authority") == "signed_ad_referral_not_program_facts"
    if readable or ad:
        guidance = (
            "El canal marcó una parte como no compatible, pero conserva texto legible o una "
            "referencia autenticada del anuncio. Atiende ese contenido y el programa identificado "
            "con su ficha revisada. No pidas reenviar toda la consulta ni afirmes que no pudiste "
            "leerla. No inventes el contenido del adjunto ausente ni uses precios del anuncio."
        )
    else:
        guidance = (
            "WhatsApp no entregó el contenido de este evento. Puede ser una vista previa, un "
            "evento del canal o un formato no disponible; no presupongas que el cliente envió "
            "un archivo defectuoso. Atiende las dudas legibles pendientes y el programa ya "
            "identificado. Sólo si no hay contexto, pregunta brevemente qué programa le interesa. "
            "No inventes un anuncio ni pidas reenviar imágenes o audios que no sabes si existieron."
        )
    return guidance


def enrich(context, body):
    query = json.loads(context["query"])
    from app.modules.agents.domain import digest

    context["system"] += "\n" + guidance(body, query.get("anuncio_de_origen"))
    context["components"]["system"] = digest(context["system"])
    context["fingerprint"] = digest([context["fingerprint"], context["system"], "transport-notice-v1"])
    return context


def diagnostic_code(provider):
    """Only a closed set of structural facts, never message/referral/error text."""
    kind = provider.get("type")
    if kind == "system":
        return "whatsapp_system_notice"
    if kind not in {"unsupported", "revoke"}:
        return None
    subtype = (provider.get("unsupported") or {}).get("type") if isinstance(provider.get("unsupported"), dict) else None
    subtype = subtype if isinstance(subtype, str) and subtype in {"link_preview", "edit", "image", "video", "gif", "revoke"} else "unknown"
    text = provider.get("text")
    readable = isinstance(text, dict) and isinstance(text.get("body"), str) and bool(text["body"].strip())
    from app.institutional.sales_referrals import sanitize
    referral = bool(sanitize(provider.get("referral")))
    errors = provider.get("errors")
    codes = {e.get("code") for e in errors if isinstance(e, dict) and type(e.get("code")) is int} if isinstance(errors, list) else set()
    error = "131051" if 131051 in codes else "131060" if 131060 in codes else "other"
    return f"whatsapp_{kind}_{subtype}_text{int(readable)}_referral{int(referral)}_error{error}"


def diagnostics(c, settings, conversation):
    from cryptography.exceptions import InvalidTag
    from app.institutional import db
    from app.institutional.channel_ingress import body_owner, strict_json
    from app.institutional.channel_events import normalize
    from app.institutional.crypto import unseal
    sources = db.rows(c,
        "SELECT TOP(10) m.MessageId,m.CreatedAt,e.Payload,i.DisplayName,w.ReceiptId,w.EndpointId,w.BodyNonce,w.BodyCiphertext "
        "FROM crm.Message m JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId AND r.InstitutionId=? AND r.ActorKind='external' "
        "JOIN crm_channels2.ExternalMessage x ON x.InstitutionId=r.InstitutionId AND x.IntegrationId=r.IntegrationId AND x.MessageId=m.MessageId "
        "JOIN crm_channels2.WebhookEvent e ON e.InstitutionId=x.InstitutionId AND e.IntegrationId=x.IntegrationId "
        "AND e.ProviderEventId COLLATE Latin1_General_100_BIN2=x.ExternalId AND e.Kind='message' "
        "JOIN crm_channels2.Integration i ON i.InstitutionId=r.InstitutionId AND i.IntegrationId=r.IntegrationId AND i.Channel='whatsapp' "
        "JOIN crm_channels2.WebhookReceipt w ON w.InstitutionId=e.InstitutionId AND w.ReceiptId=e.ReceiptId AND w.Authentication='verified' "
        "WHERE m.ConversationId=? AND m.Direction='incoming' AND JSON_VALUE(e.Payload,'$.provider.type') IN('unsupported','revoke','system') "
        "ORDER BY m.Sequence DESC", db.institution(settings), db.uid(conversation))
    result = []
    for row in sources:
        saved = json.loads(row["Payload"])
        provider = saved.get("provider", {})
        if row.get("BodyCiphertext"):
            try:
                raw = unseal(db.key(settings), body_owner(settings, row["ReceiptId"], row["EndpointId"]), row["BodyNonce"], row["BodyCiphertext"])
                matches = [e["provider"] for e in normalize("meta", strict_json(raw))
                    if all(e.get(k) == saved.get(k) for k in ("channel", "route", "kind", "external", "author"))]
                if len(matches) == 1:
                    provider = matches[0]
            except (InvalidTag, ValueError, TypeError, KeyError, RecursionError):
                pass
        code = diagnostic_code(provider)
        if code:
            result.append({"id": db.uid(str(row["MessageId"])), "section": "webhook", "action": "whatsapp_incoming_notice",
                "state": "confirmed", "code": code, "at": db.utc(row["CreatedAt"]), "channel": "whatsapp", "account": row["DisplayName"]})
    return result
