"""Only bounded schema paths/codes may leave signed webhook validation."""

import hmac
import json
import logging
import time
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.institutional import siie_webhook as hook


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("SIIE_WEBHOOK_SECRET", "synthetic-secret-not-to-be-logged-1234567890")
    monkeypatch.setattr(hook, "transaction", lambda *_a, **_k: pytest.fail("No storage for invalid payload"))
    app = FastAPI()
    hook.install(app, SimpleNamespace())
    return TestClient(app)


def payload():
    return {"schema_version": "siie-crm-event-v1", "event_id": str(uuid4()),
            "event_type": "registration.created", "occurred_at": datetime.now(timezone.utc).isoformat(),
            "sequence": 2, "documento": "PRIVATE123", "idEstudiante": 11, "idInscripcion": 12,
            "idOferta": 13, "idPeriodo": 14,
            "persona": {"nombres": "PRIVATE PERSON", "primerApellido": "PRIVATE SURNAME",
                        "celular": "3000000000", "correo": "private@example.invalid"}}


def signed(raw):
    timestamp = str(int(time.time()))
    return {"content-type": "application/json", "x-siie-timestamp": timestamp,
            "x-siie-signature": "sha256=" + hmac.digest(hook.secret().encode(),
                b"rinovaplus-siie-v1." + timestamp.encode() + b"." + raw, "sha256").hex()}


@pytest.mark.parametrize("change,field,code", [
    ({"occurred_at": "2026-11-28"}, "occurred_at", "value_error"),
    ({"sequence": True}, "sequence", "int_type"),
    ({"idOferta": "PRIVATE VALUE"}, "idOferta", "int_type"),
    ({"documentos": [1, "PRIVATE VALUE"]}, "documentos[1]", "int_type"),
    ({"idInscripcion": None}, "idInscripcion", "missing_reference"),
    ({"event_id": "PRIVATE VALUE"}, "event_id", "value_error"),
    ({"PRIVATE_UNKNOWN_KEY": "PRIVATE VALUE"}, "$", "extra_forbidden"),
])
def test_signed_failure_logs_exact_path_code_without_any_received_values(client, caplog, change, field, code):
    value = {**payload(), **change}
    raw = json.dumps(value).encode()
    headers = signed(raw)
    with caplog.at_level(logging.WARNING):
        response = client.post(hook.HOOK_PATH, content=raw, headers=headers)
    assert response.status_code == 422
    assert response.json() == {"detail": "siie_webhook_invalid_event"}
    records = [r.getMessage() for r in caplog.records if r.name == hook.__name__]
    assert records == [f"siie_webhook_invalid_field field={field} code={code}"]
    for private in [value["event_id"], value["documento"], hook.secret(), headers["x-siie-signature"],
                    "PRIVATE VALUE", "PRIVATE_UNKNOWN_KEY", "PRIVATE PERSON", "private@example.invalid"]:
        assert private not in "\n".join(records)


@pytest.mark.parametrize("personal,field,code", [
    ({"celular": "PRIVATE VALUE"}, "persona.celular", "string_pattern_mismatch"),
    ({"correo": "PRIVATE VALUE"}, "persona.correo", "value_error"),
    ({"PRIVATE_UNKNOWN_KEY": "PRIVATE VALUE"}, "persona.$", "extra_forbidden"),
])
def test_personal_paths_are_allowlisted_and_unknown_names_never_leak(client, caplog, personal, field, code):
    value = payload()
    value["persona"].update(personal)
    raw = json.dumps(value).encode()
    with caplog.at_level(logging.WARNING):
        response = client.post(hook.HOOK_PATH, content=raw, headers=signed(raw))
    assert response.status_code == 422
    assert f"field={field} code={code}" in caplog.text
    assert "PRIVATE" not in caplog.text and "private@example.invalid" not in caplog.text


def test_future_time_is_value_error_without_logging_the_time(client, caplog):
    value = payload()
    value["occurred_at"] = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
    raw = json.dumps(value).encode()
    with caplog.at_level(logging.WARNING):
        assert client.post(hook.HOOK_PATH, content=raw, headers=signed(raw)).status_code == 422
    assert "field=occurred_at code=value_error" in caplog.text
    assert value["occurred_at"] not in caplog.text


def test_duplicate_json_keys_are_not_projected_or_logged(client, caplog):
    raw = b'{"PRIVATE":"VALUE","PRIVATE":"VALUE"}'
    with caplog.at_level(logging.WARNING):
        assert client.post(hook.HOOK_PATH, content=raw, headers=signed(raw)).status_code == 422
    assert "field=$ code=invalid_json" in caplog.text
    assert "PRIVATE" not in caplog.text and "VALUE" not in caplog.text


def test_unverified_requests_cannot_probe_field_diagnostics(client, caplog):
    raw = b'{"PRIVATE":"VALUE"}'
    with caplog.at_level(logging.WARNING):
        assert client.post(hook.HOOK_PATH, content=raw, headers={**signed(raw), "x-siie-signature": "sha256=" + "0"*64}).status_code == 403
    assert "siie_webhook_invalid_field" not in caplog.text


def test_error_volume_is_bounded_without_logging_unknown_property_names(client, caplog):
    value = {**payload(), **{f"PRIVATE_{i}": "VALUE" for i in range(100)}}
    raw = json.dumps(value).encode()
    with caplog.at_level(logging.WARNING):
        assert client.post(hook.HOOK_PATH, content=raw, headers=signed(raw)).status_code == 422
    assert sum(r.name == hook.__name__ for r in caplog.records) == 16
    assert "PRIVATE_" not in caplog.text and "VALUE" not in caplog.text
