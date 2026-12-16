"""One runtime SIIE origin; durable work never migrates to another environment."""

import hashlib
import os
import re
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

from fastapi import HTTPException
from app.institutional.program_commercial import approved_url


TEST_ORIGIN = "https://siieplus.online/SIIEWebPlusTest/"
_chat_test = ContextVar("siie_preicfes_chat_test", default=False)


@contextmanager
def chat_test(enabled):
    token = _chat_test.set(bool(enabled))
    try:
        yield
    finally:
        _chat_test.reset(token)


def chat_test_active():
    return _chat_test.get()


@dataclass(frozen=True)
class Environment:
    base_url: str

    @property
    def fingerprint(self):
        return hashlib.sha256(self.base_url.encode()).hexdigest()

    def document(self):
        return {"base_url": self.base_url, "fingerprint": self.fingerprint}

    def endpoint(self, path):
        if not re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_.-]+)*", path) or any(
            part in {".", ".."} for part in path.split("/")):
            raise ValueError("invalid_siie_relative_route")
        return urljoin(self.base_url, path)


def current():
    if chat_test_active():
        return Environment(TEST_ORIGIN)
    return primary()


def primary():
    value = os.getenv("SIIE_BASE_URL", "").strip()
    hosts = {v.strip().lower() for v in os.getenv("SIIE_API_HOSTS", "siieplus.online").split(",") if v.strip()}
    try:
        parsed = urlsplit(value)
        local_http = (
            os.getenv("SIIE_ALLOW_LOOPBACK_HTTP") == "true"
            and os.getenv("CRM_PUBLIC_BASE_URL") == "https://localhost"
            and parsed.scheme == "http"
            and re.fullmatch(r"127\.0\.0\.1(?::[0-9]{1,5})?", parsed.netloc)
            and parsed.port != 0
            and not re.search(r"[\s\x00-\x1f\x7f\\]", value)
            and re.fullmatch(r"/(?:[A-Za-z0-9_.-]+/)*", parsed.path)
        )
        checked = value if local_http else approved_url(value, hosts)
    except (HTTPException, ValueError):
        raise HTTPException(409, "siie_base_url_invalid") from None
    if (not checked.endswith("/") or parsed.query or parsed.fragment or
            not parsed.path or any(p in {".", ".."} for p in parsed.path.split("/")) or
            "%" in parsed.path or "\\" in parsed.path):
        raise HTTPException(409, "siie_base_url_invalid")
    return Environment(checked)


def configured():
    return bool(os.getenv("SIIE_BASE_URL", "").strip())


def require(expected):
    environment = current()
    if expected != environment.document():
        raise HTTPException(409, "siie_environment_changed")
    return environment


def request_context(request):
    environment = current()
    if request.headers.get("X-SIIE-Environment") != environment.fingerprint:
        raise HTTPException(409, "siie_environment_refresh_required")
    return environment
