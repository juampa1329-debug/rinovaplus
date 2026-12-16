"""Opt-in routing for the commercial voucher pilot in a live WhatsApp inbox."""

import hashlib
import hmac
import json
import os
import re
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException

from app.institutional import siie_environment, siie_records


COMMANDS = {"activar modo test": True, "salir de modo test": False, "test finalizado": False}
NOTICES = {
    "test": "🧪 Modo Test activo durante 2 horas. Envíame el tipo y número de documento de SIIE Test. Para salir, escribe *Salir de modo Test*. No realices pagos con los volantes de prueba.",
    "production": "✅ Saliste del modo Test. Este chat volvió a SIIE Producción.",
    "unavailable": "El modo Test aún no está disponible en este chat. Revisa la configuración con un administrador.",
}


def document_hash(declaration):
    text = declaration["type"] + ":" + declaration["number"].upper()
    return hashlib.sha256(text.encode()).hexdigest()


def allows_document(pilot, declaration):
    return (
        pilot.get("search_test_catalog") is True
        or hmac.compare_digest(document_hash(declaration), pilot["document_sha256"])
    )


def allows_registration(pilot, registration):
    return (
        pilot.get("search_test_catalog") is True
        or registration["idInscripcion"] in pilot["registration_ids"]
    )


def configured_entry(data):
    raw = os.getenv("SIIE_COMMERCIAL_TEST_CHATS", "")
    if not raw or data.get("channel", "whatsapp") != "whatsapp":
        return None
    try:
        scopes = json.loads(raw)
        conversation = data.get("conversation")
        return (scopes[conversation] or {}) if isinstance(scopes, dict) and conversation in scopes else None
    except (TypeError, ValueError, RecursionError):
        return None


def route(data, c=None, settings=None):
    """Return the test scope, its chat-command generation and the routing fence."""
    pilot = configured_entry(data)
    if pilot is None:
        return None, None, False
    try:
        if (str(UUID(pilot["integration"])) != data["integration"]
                or str(UUID(pilot["identity"])) != data["identity"]
                or not siie_environment.primary().base_url.casefold().endswith("/siiewebplus/")):
            return None, None, True
        now = datetime.now(timezone.utc)
        catalog = pilot.get("search_test_catalog", False)
        document_authorized = pilot.get("allow_test_document", False)
        commands = pilot.get("chat_commands", False)
        if (type(document_authorized) is not bool or type(catalog) is not bool or type(commands) is not bool
                or (catalog and not document_authorized) or (commands and not catalog)):
            return None, None, True
        tag = hashlib.sha256(json.dumps([data["conversation"], pilot], sort_keys=True).encode()).hexdigest()
        if commands:
            if c is None:
                return None, None, True
            record = siie_records.get(c, settings, "tc", data["conversation"])
            if not record or record["private"]["scope"] != tag:
                return None, None, False
            private = record["private"]
            expiry = datetime.fromisoformat(private["expires_at"])
            generation = private["message"]
            active = private["active"] and now < expiry
            return ({**pilot, "tag": generation} if active else None), generation, False
        expiry = datetime.fromisoformat(pilot["expires_at"].replace("Z", "+00:00"))
        if expiry.tzinfo is None or not now < expiry <= now + timedelta(hours=24):
            return None, None, True
        if not catalog and (
            not isinstance(ids := pilot["registration_ids"], list) or not 1 <= len(ids) <= 8
            or not all(type(identity) is int and 1 <= identity <= 2147483647 for identity in ids)
            or not re.fullmatch(r"[0-9a-f]{64}", pilot["document_sha256"])
        ):
            return None, None, True
        return {**pilot, "tag": tag}, None, False
    except (HTTPException, KeyError, TypeError, ValueError, AttributeError, OverflowError, RecursionError):
        return None, None, True


def selected(data):
    return route(data)[0]


def requested_command(body):
    return " ".join(body.casefold().split()) in COMMANDS


def receive_command(c, settings, data, body, observed, message):
    command = COMMANDS.get(" ".join(body.casefold().split()))
    config = configured_entry(data)
    if command is None or not isinstance(config, dict) or config.get("chat_commands") is not True:
        return None
    _, _, blocked = route(data, c, settings)
    if blocked:
        return None
    now = datetime.now(timezone.utc)
    observed = observed.replace(tzinfo=timezone.utc)
    if not now - timedelta(minutes=5) <= observed <= now + timedelta(minutes=1):
        return None
    scope = hashlib.sha256(json.dumps([data["conversation"], config], sort_keys=True).encode()).hexdigest()
    record = siie_records.get(c, settings, "tc", data["conversation"])
    if record and observed < datetime.fromisoformat(record["private"]["observed"]):
        return None
    if command:
        from app.institutional import siie_api
        from app.institutional.siie_commercial_agent import enabled

        with siie_environment.chat_test(True):
            if not enabled(data) or not siie_api.configured("admissions"):
                return "unavailable"
    siie_records.put(c, settings, "tc", data["conversation"], {}, {
        "scope": scope, "active": command, "message": message, "observed": observed.isoformat(),
        "expires_at": (now + timedelta(hours=2) if command else now).isoformat(),
    }, record)
    return "test" if command else "production"


def require(data, c=None, settings=None):
    pilot, generation, blocked = route(data, c, settings)
    if (blocked or data.get("siie_chat_test") != (pilot["tag"] if pilot else None)
            or data.get("siie_chat_test_generation") != generation):
        raise HTTPException(409, "siie_commercial_test_route_changed")
    return pilot


def notice(text, pilot):
    return "🧪 SIIE Test. No realices pagos.\n\n" + text if pilot else text
