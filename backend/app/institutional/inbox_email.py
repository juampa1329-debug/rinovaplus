"""Branded email content for verified changes of conversation control."""

import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from app.institutional import db

HANDOFF = "inbox.ai_handoff"
RESUMED = "inbox.ai_resumed"
EVENTS = {HANDOFF, RESUMED}
LOGO_ID = "24a8c5c8-cfd7-40c0-be47-ba4f8075f736"
ASSETS = Path(__file__).with_name("email_assets")
MESSAGE_FIELDS = ("mensaje_uno", "mensaje_dos", "mensaje_tres")
VARIABLES = {"conversacion", "canal", "motivo", *MESSAGE_FIELDS}
REASONS = {
    "requested": "El contacto pidió hablar con un asesor.",
    "siie_review": "La consulta requiere verificar el trámite de SIIE antes de seguir.",
    "handoff": "La IA derivó el turno para que un asesor revise la consulta.",
    "ai_timer": "Terminó la pausa de atención humana y la IA retomó el chat.",
    "phone_timer": "Terminó la pausa iniciada por la respuesta del asesor desde el teléfono.",
    "manual": "Un usuario volvió a activar la IA desde el Inbox.",
}
CHANNELS = {
    "whatsapp": "WhatsApp",
    "instagram": "Instagram",
    "messenger": "Messenger",
    "facebook": "Facebook",
}
SENSITIVE = re.compile(
    r"\b(?:contrase[nñ]a|clave|token|bearer|otp|pin|cvv|c[oó]digo\s+de\s+"
    r"(?:seguridad|verificaci[oó]n|acceso)|n[uú]mero\s+de\s+cuenta)\b"
    r"|\b(?:pasaporte|documento|c[eé]dula|tarjeta de identidad)\s*[:#]\s*\w*[0-9]",
    re.I,
)
PRIVATE_VALUE = re.compile(
    r"https?://\S+|www\.\S+|[\w.+-]+@[\w.-]+\.\w+|(?<!\w)\+?\d(?:[ .()-]*\d){4,}(?!\w)",
    re.I,
)


def excerpt(value, limit):
    text = re.sub(r"\s+", " ", value or "").strip()
    if SENSITIVE.search(text):
        return "[Contenido sensible]"
    text = PRIVATE_VALUE.sub("[dato privado]", text)
    return text if len(text) <= limit else text[:limit].rstrip() + "…"


def local_time(value):
    return datetime.fromisoformat(db.utc(value)).astimezone(ZoneInfo("America/Bogota"))


def status_time(value):
    return local_time(value).strftime("%d/%m/%Y · %H:%M (Bogotá)")


def handoff_reason(body, siie_review):
    from app.institutional.phone_handoff import human_requested

    if human_requested(body) or re.search(
        r"\bhablar con alguien (?:de|del equipo de) admisi[oó]nes\b", body, re.I
    ):
        return "requested"
    return "siie_review" if siie_review else "handoff"


def message_values(messages):
    return {
        field: (
            (
                "Contacto"
                if item["Direction"] == "incoming"
                else "IA"
                if item["ActorKind"] == "bot"
                else "Asesor"
            )
            + " · "
            + local_time(item["CreatedAt"]).strftime("%H:%M")
            + " — "
            + (excerpt(item["Body"], 170) or "[Adjunto o contenido sin texto]")
        )
        for field, item in zip(MESSAGE_FIELDS, reversed(messages))
    }


def source(count):
    markup = (ASSETS / "inbox-control.html").read_text(encoding="utf-8")
    rows = "".join(
        f'<p style="margin:0 0 8px 0;font-size:15px;line-height:22px">{{{{{field}}}}}</p>'
        for field in MESSAGE_FIELDS[:count]
    )
    if not rows:
        rows = '<p style="margin:0;font-size:15px;line-height:22px">Abre el Inbox para consultar el hilo.</p>'
    return {
        "subject": "{{evento}} · RinovaPlus",
        "html": markup.replace("<!-- MESSAGE ROWS -->", rows),
        "signature": "",
    }


def context(c, settings, conversation, reason, integration=None):
    inst = db.institution(settings)
    contact = db.one(
        c,
        "SELECT p.Name FROM crm.Conversation v JOIN crm.Contact p ON p.ContactId=v.ContactId "
        "WHERE v.ConversationId=?",
        conversation,
    )
    if integration:
        account = db.one(
            c,
            "SELECT Channel,DisplayName FROM crm_channels2.Integration "
            "WHERE InstitutionId=? AND IntegrationId=?",
            inst,
            integration,
        )
    else:
        account = db.one(
            c,
            "SELECT TOP(1) a.Channel,a.DisplayName FROM crm.Message m "
            "JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId AND r.InstitutionId=? "
            "JOIN crm_channels2.Integration a ON a.InstitutionId=r.InstitutionId AND a.IntegrationId=r.IntegrationId "
            "WHERE m.ConversationId=? AND m.Direction='incoming' ORDER BY m.Sequence DESC",
            inst,
            conversation,
        )
    messages = db.rows(
        c,
        "SELECT TOP(3) m.Body,m.Direction,m.CreatedAt,r.ActorKind FROM crm.Message m "
        "JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId AND r.InstitutionId=? "
        "LEFT JOIN crm_channels2.SendJob j ON j.InstitutionId=r.InstitutionId AND j.QueueId=r.QueueId "
        "WHERE m.ConversationId=? AND (m.Direction='incoming' AND r.ActorKind='external' "
        "OR m.Direction='outgoing' AND (j.State IN('accepted','sent','delivered','read') "
        "OR r.QueueId IS NULL AND r.ActorKind='human')) ORDER BY m.Sequence DESC",
        inst,
        conversation,
    )
    name = excerpt(contact["Name"], 100) if contact else ""
    channel = CHANNELS.get(account["Channel"], "") if account else ""
    label = excerpt(account["DisplayName"], 80) if account else ""
    if label:
        channel = (
            f"{channel} · {label}"
            if channel and not label.casefold().startswith(channel.casefold())
            else label
        )
    return {
        "conversacion": name or "Conversación de Inbox",
        "canal": channel or "Canal sin identificar",
        "enlace": settings.public_origin + "/#/inbox/" + db.uid(conversation),
        "motivo": REASONS[reason],
        **message_values(messages),
    }, len(messages)
