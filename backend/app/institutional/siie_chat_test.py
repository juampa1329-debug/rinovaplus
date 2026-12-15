"""Opt-in routing for the commercial voucher pilot in a live WhatsApp inbox."""

import hashlib
import hmac
import json
import os
import re
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException

from app.institutional import siie_environment


def document_hash(declaration):
    text = declaration["type"] + ":" + declaration["number"].upper()
    return hashlib.sha256(text.encode()).hexdigest()


def allows_document(pilot, declaration):
    return hmac.compare_digest(pilot["document_sha256"], document_hash(declaration))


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


def selected(data):
    pilot = configured_entry(data)
    if not isinstance(pilot, dict):
        return None
    try:
        if (str(UUID(pilot["integration"])) != data["integration"]
                or str(UUID(pilot["identity"])) != data["identity"]
                or not siie_environment.primary().base_url.casefold().endswith("/siiewebplus/")):
            return None
        expiry = datetime.fromisoformat(pilot["expires_at"].replace("Z", "+00:00"))
        now = datetime.now(timezone.utc)
        ids = pilot["registration_ids"]
        if (expiry.tzinfo is None or not now < expiry <= now + timedelta(hours=24)
                or not isinstance(ids, list) or not 1 <= len(ids) <= 8
                or any(type(value) is not int or not 1 <= value <= 2147483647 for value in ids)
                or type(pilot.get("allow_test_document", False)) is not bool
                or not re.fullmatch(r"[0-9a-f]{64}", pilot["document_sha256"])):
            return None
        tag = hashlib.sha256(json.dumps([data["conversation"], pilot], sort_keys=True).encode()).hexdigest()
        return {**pilot, "tag": tag}
    except (HTTPException, KeyError, TypeError, ValueError, AttributeError, OverflowError, RecursionError):
        return None


def require(data):
    pilot = selected(data)
    if (data.get("siie_chat_test") != (pilot["tag"] if pilot else None)
            or not pilot and configured_entry(data) is not None):
        raise HTTPException(409, "siie_commercial_test_route_changed")
    return pilot


def notice(text, pilot):
    return "🧪 SIIE Test. No realices pagos.\n\n" + text if pilot else text
