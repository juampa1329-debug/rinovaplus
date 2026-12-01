"""Operational diagnostics for synthetic PRE-ICFES traffic."""

import json
import logging
from uuid import uuid4

import httpx2 as httpx
import pytest
from fastapi import HTTPException

from app.institutional import siie_environment as environments
from app.institutional import siie_preicfes as journey
from app.institutional import siie_preicfes_client as client
from app.institutional import siie_preicfes_log as telemetry


@pytest.mark.parametrize(("status", "code", "state", "version"), [
    (500, "internal_error", "uncertain", "20261127-catalogo-dinamico-v2"),
    (422, "amount_schema_limit", "rejected", "private-source-version"),
    (422, "private-source-code", "rejected", "private-source-version"),
])
def test_log_correlates_sanitized_upstream_error_and_writes_file(monkeypatch, tmp_path, status, code, state, version):
    api_key = "synthetic-credential-not-for-logs-123456"
    monkeypatch.setenv("SIIE_BASE_URL", "https://siie.example.test/SIIEWebPlustest/")
    monkeypatch.setenv("SIIE_API_HOSTS", "siie.example.test")
    monkeypatch.setattr(client.siie_api, "credential", lambda: (api_key, "fixture"))
    environment = environments.current().document()
    request_id, binding_id = str(uuid4()), str(uuid4())
    payload = dict(zip(client.IDS, (11, 12, 13, 14)))
    payload.update(requestId=request_id, bindingId=binding_id, conversationId="private-chat",
                   channelAccountId="private-channel", assignmentId=41, installmentId=42)
    source_trace = []

    def upstream(request):
        assert request.headers["X-API-Key"] == api_key
        assert json.loads(request.content)["requestId"] == request_id
        source_trace.append(request.headers["X-SIIE-Trace-Id"])
        return httpx.Response(status, headers={"X-Private-Header": "private-header-value",
                                              "X-SIIE-PreIcfes-Version": version},
                              json={"status": "error", "schemaVersion": 1, "code": code,
                                    "message": "private-source-message"})

    log_file = tmp_path / "siie-preicfes.log"
    sink = telemetry.configured_file_handler(str(log_file))
    assert sink is not None
    assert sink.maxBytes == 1024 * 1024 and sink.backupCount == 3
    monkeypatch.setattr(telemetry.logger, "level", logging.INFO)
    telemetry.logger.addHandler(sink)
    try:
        with telemetry.finance_scope("order", request_id=request_id):
            result = client.request("order", payload, environment, transport=httpx.MockTransport(upstream))
    finally:
        telemetry.logger.removeHandler(sink)
        sink.close()

    assert result["state"] == state
    log_text = log_file.read_text(encoding="utf-8")
    records = [json.loads(line) for line in log_text.splitlines()]
    assert len(source_trace) == 1
    assert {event["trace_id"] for event in records} == set(source_trace)
    assert all(event["request_id"] == request_id for event in records)
    failures = [record for record in records if record["stage"] == "response_rejected"]
    assert failures and failures[0]["http_status"] == status
    assert failures[0].get("provider_code") == telemetry.provider_error_code(code)
    assert failures[0].get("source_version") == (version if status == 500 else None)
    assert not any(value in log_text for value in (
        api_key, binding_id, "siie.example.test", "private-chat", "private-channel",
        "private-source-message", "private-header-value", "private-source-code", "private-source-version",
    ))


def test_file_open_failure_does_not_interrupt_finance(tmp_path):
    path = tmp_path / "private-existing-directory.log"
    path.mkdir()
    sink = telemetry.configured_file_handler(str(path))
    assert sink is not None
    telemetry.logger.addHandler(sink)
    try:
        telemetry.finance_event("order", "response_rejected", http_status=422)
    finally:
        telemetry.logger.removeHandler(sink)
        sink.close()


def test_recovery_rejects_amount_other_than_original_assigned_installment(monkeypatch):
    request = {"requestId": str(uuid4()), "assignmentId": 41, "installmentId": 42}
    assignment = {"assignmentId": 41, "plan": {"installments": [
        {"installmentId": 42, "amountCop": 220000},
        {"installmentId": 43, "amountCop": 230000},
    ]}}
    monkeypatch.setattr(journey.source, "validate", lambda *args: None)
    with pytest.raises(HTTPException) as error:
        journey.validate_recovery("order", {"data": {"amountCop": 230000}}, request, assignment)
    assert error.value.status_code == 502
    assert error.value.detail == "siie_finance_invalid_response"
    journey.validate_recovery("order", {"data": {"amountCop": 220000}}, request, assignment)


def test_recovery_converts_invalid_source_shape_to_bounded_http_error(monkeypatch):
    def malformed(*args):
        raise KeyError("private-source-data")

    request = {"requestId": str(uuid4())}
    monkeypatch.setattr(journey.source, "validate", malformed)
    with pytest.raises(HTTPException) as error:
        journey.validate_recovery("order", {"data": {}}, request, {})
    assert error.value.status_code == 502
    assert error.value.detail == "siie_finance_invalid_response"
