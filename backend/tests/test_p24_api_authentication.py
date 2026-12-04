"""The new API counter never replaces live authority or business guards."""
from contextlib import nullcontext
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.institutional import auth, api_rate, postgres_rehearsal


@pytest.mark.parametrize("denied", [False, True])
def test_postgres_authenticates_before_atomic_counter_and_keeps_limit_reserve(monkeypatch, denied):
    events = []
    c = SimpleNamespace(execute=lambda *_: SimpleNamespace(fetchval=lambda: '{"requests_per_minute":120}'))
    settings = SimpleNamespace(postgres_profile=True)
    monkeypatch.setattr(postgres_rehearsal, "api_authentication_transaction", lambda s: nullcontext(c))
    monkeypatch.setattr(auth, "transaction", lambda *_a, **_k: pytest.fail("general writer must not be acquired for this counter"))
    monkeypatch.setattr(auth, "institution", lambda _: "institution")
    def authorize(cursor, s, authority, permission):
        assert cursor is c and permission == "inbox.read"
        events.append("authority")
        return {"UserId": "user"}
    def consume(cursor, s, reference, limit, window):
        assert events == ["authority"] and reference == "api:user" and limit == 96 and window == 60
        events.append("counter")
        return not denied
    monkeypatch.setattr(auth, "authorize", authorize)
    monkeypatch.setattr(api_rate, "consume", consume)
    monkeypatch.setattr(auth, "audit", lambda *_a, **_k: events.append("audit"))
    value = auth.Identity(settings)
    authority = dict(permission="inbox.read", method="GET", resource="/api/institution/workspace/inbox")
    if denied:
        with pytest.raises(HTTPException) as failure: value.authenticate(authority)
        assert failure.value.status_code == 429 and failure.value.headers == {"Retry-After": "60"}
        assert events == ["authority", "counter", "audit"]
    else:
        assert value.authenticate(authority) == {"UserId": "user"}
        assert events == ["authority", "counter"]


@pytest.mark.parametrize("code", [401, 403, 428])
def test_invalid_or_revoked_authority_never_consumes_counter(monkeypatch, code):
    monkeypatch.setattr(postgres_rehearsal, "api_authentication_transaction", lambda _: nullcontext(None))
    def reject(*_): raise HTTPException(code, "synthetic_authority_rejection")
    monkeypatch.setattr(auth, "authorize", reject)
    monkeypatch.setattr(api_rate, "consume", lambda *_: pytest.fail("authorization failed"))
    with pytest.raises(HTTPException) as failure:
        auth.Identity(SimpleNamespace(postgres_profile=True)).authenticate({})
    assert failure.value.status_code == code
