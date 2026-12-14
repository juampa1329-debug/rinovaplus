"""Contact details from the WhatsApp form used on the admissions channel."""

import json
import re
import unicodedata

from app.institutional import db
from app.institutional.channel_ingress import body_owner, strict_json
from app.institutional.channel_text import sql_text
from app.institutional.crypto import unseal
from app.institutional.email_policy import EMAIL
from app.modules.crm_configuration.application.service import read_configuration

MESSAGE = "Compartí mi nombre y correo por WhatsApp."
EMAIL_FIELD = "correo_preinscripcion"
ADMISSIONS_FIELDS = (
    ("screen_0_Name_0", "screen_0_Email_1"),
    ("screen_0__0", "screen_0__1"),
)
SCHOOLS = (
    ("salud", "Salud"),
    ("tecnologia", "Tecnología"),
    ("logistica", "Logística"),
    ("gastronomia", "Gastronomía"),
    ("administracion", "Administración"),
    ("turismo", "Turismo"),
    ("idiomas", "Centro de Idiomas"),
    ("educacion", "Educación"),
)


def ad_schools(referral):
    if not referral or referral.get("authority") != "signed_ad_referral_not_program_facts" or referral.get("source_type") != "ad":
        return []
    copy = " ".join(str(referral.get(field) or "") for field in ("headline", "body")).casefold()
    copy = "".join(ch for ch in unicodedata.normalize("NFKD", copy) if not unicodedata.combining(ch))
    copy = re.sub(r"#\w+", "", copy)
    return [label for token, label in SCHOOLS if re.search(r"\b" + token + r"\b", copy)]


def school_overview(referral, has_program):
    """Give an overview only for an authenticated ad naming several areas."""
    if not referral or has_program or referral.get("program_id"):
        return None
    schools = ad_schools(referral)
    if len(schools) < 2:
        return None
    return (
        "¡Gracias por contactarnos! 😊 En CBN tenemos opciones de formación en estas escuelas.\n\n"
        + "\n".join("• " + school for school in schools)
        + "\n\n¿Cuál escuela o programa te interesa? Con gusto te compartimos los programas, jornadas y valores de esa opción."
    )


def contact_details(message):
    if message.get("type") != "interactive":
        return None
    interactive = message.get("interactive")
    if not isinstance(interactive, dict) or interactive.get("type") != "nfm_reply":
        return None
    reply = interactive.get("nfm_reply")
    raw = reply.get("response_json") if isinstance(reply, dict) else None
    if not isinstance(raw, str) or len(raw) > 8192:
        return None
    try:
        data = strict_json(raw)
    except (ValueError, RecursionError):
        return None
    if not isinstance(data, dict):
        return None
    matches = [(name, email) for name, email in ADMISSIONS_FIELDS if name in data and email in data]
    if len(matches) != 1:
        return None
    name_key, email_key = matches[0]
    name, email = data[name_key], data[email_key]
    if not isinstance(name, str) or not isinstance(email, str):
        return None
    name, email = " ".join(name.split()), email.strip()
    if (
        not 2 <= len(name) <= 180
        or not any(char.isalpha() for char in name)
        or not all(unicodedata.category(char)[0] in {"L", "M"} or char in " .-'’" for char in name)
        or len(email) > 254
        or not EMAIL.fullmatch(email)
    ):
        return None
    return {"name": sql_text(name, 180), "email": email}


def from_receipt(c, settings, event, effect):
    """Reopen only the verified envelope behind this exact account and message."""
    receipt = db.one(
        c,
        "SELECT ReceiptId,EndpointId,BodyNonce,BodyCiphertext FROM crm_channels2.WebhookReceipt "
        "WHERE InstitutionId=? AND ReceiptId=? AND EndpointId=? AND Authentication='verified' "
        "AND SignatureVerifiedAt IS NOT NULL AND BodyCiphertext IS NOT NULL",
        db.institution(settings), event["ReceiptId"], event["EndpointId"],
    )
    if not receipt:
        return None
    original = strict_json(unseal(
        db.key(settings), body_owner(settings, receipt["ReceiptId"], receipt["EndpointId"]),
        receipt["BodyNonce"], receipt["BodyCiphertext"],
    ))
    matches = [
        message for entry in original.get("entry", [])[:100]
        for change in entry.get("changes", [])[:100]
        if change.get("field") == "messages"
        and (value := change.get("value") or {}).get("messaging_product") == "whatsapp"
        and str((value.get("metadata") or {}).get("phone_number_id", "")) == effect["route"]
        for message in value.get("messages", [])[:100]
        if message.get("id") == effect["external"] and effect["author"] in (message.get("from"), message.get("from_user_id"))
    ]
    return contact_details(matches[0]) if len(matches) == 1 else None


def for_message(c, settings, message, integration):
    """Recover a legacy opaque message via its bound, already-processed receipt."""
    inst = db.institution(settings)
    external = db.one(c,
        "SELECT ExternalId FROM crm_channels2.ExternalMessage WHERE InstitutionId=? AND IntegrationId=? AND MessageId=?",
        inst, integration, message)
    if not external:
        return None
    found = db.rows(c,
        "SELECT TOP(2) Payload,ReceiptId,EndpointId FROM crm_channels2.WebhookEvent "
        "WHERE InstitutionId=? AND IntegrationId=? AND ProviderEventId=? AND Status='processed' "
        "AND Kind='message' AND JSON_VALUE(Payload,'$.provider.interactive.type')='nfm_reply'",
        inst, integration, external["ExternalId"])
    if len(found) != 1:
        return None
    event = found[0]
    return from_receipt(c, settings, event, json.loads(event["Payload"]))


def apply(c, link, details):
    from app.institutional.workspace import primary

    contact = primary(c, str(link["ContactId"]))
    current = db.one(c, "SELECT Name,Phone,CustomValues FROM crm.Contact WITH(UPDLOCK,HOLDLOCK) WHERE ContactId=?", contact)
    if not current:
        return
    fields = json.loads(current["CustomValues"] or "{}")
    if fields.get("_rinovaDeleted") is True:
        return
    name = current["Name"]
    if not name.strip() or name in {current["Phone"], link.get("ExternalId")}:
        name = details["name"]
    email_changed = False
    if not fields.get(EMAIL_FIELD):
        configuration, _ = read_configuration(c, foundation=True)
        if any(field.active and field.key == EMAIL_FIELD for field in configuration.fields):
            fields[EMAIL_FIELD] = details["email"]
            email_changed = True
    if name != current["Name"] or email_changed:
        c.execute("UPDATE crm.Contact SET Name=?,CustomValues=?,UpdatedAt=SYSUTCDATETIME() WHERE ContactId=?",
                  name, json.dumps(fields, ensure_ascii=False), contact)
