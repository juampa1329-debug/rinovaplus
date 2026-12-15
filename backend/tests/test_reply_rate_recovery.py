import copy
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.institutional import reply_rate_recovery as r
from app.institutional import whatsapp_gemini as replies


def data():
    return {"conversation": str(uuid4()), "identity": str(uuid4()), "incoming": str(uuid4()), "epoch": 3,
            "language_execution": {"attempts": [
                {"state": "failed", "code": "provider_temporary_failure", "upstream_status": 503},
                {"state": "failed", "code": "provider_rate_limited", "upstream_status": 429}]}}


@pytest.mark.parametrize("field,value", [
    ("reply", "message"), ("response_parts", [{"id": "message"}]),
    ("generated_text", "complete"), ("interpreting_audio", True), ("interpreting_images", True),
    ("siie_tool_action", "emitir"), ("siie_needs_review", True), ("language_retry_count", 2),
])
def test_recovery_never_replays_outputs_tools_media_or_exhausted_work(field, value):
    record = data()
    record[field] = value
    assert not r.eligible(record)


@pytest.mark.parametrize("attempt", [
    {"state": "uncertain", "code": "provider_response_timeout", "upstream_status": None},
    {"state": "completed"}, {"state": "failed", "code": "provider_rate_limited"},
    {"state": "failed", "code": "openrouter_payment_required", "upstream_status": 402},
])
def test_only_explicitly_rejected_requests_are_retryable(attempt):
    record = data()
    record["language_execution"]["attempts"].append(attempt)
    assert not r.eligible(record)


def setup(monkeypatch, *, source_error=None, job=None):
    class Cursor:
        rowcount = 1
        statements = []

        def execute(self, sql, *args):
            from pglast import parse_sql
            from app.institutional.operations_policy import layout
            from app.institutional.postgres_dialect import postgres_sql
            assert sql.count("?") == len(args)
            parse_sql(postgres_sql(sql, layout()["tables"]).replace("%s", "NULL"))
            self.statements.append((sql, args))
            return self

    c = Cursor()
    c.statements = []
    monkeypatch.setattr(r.db, "institution", lambda s: "institution")
    monkeypatch.setattr(r.db, "one", lambda *a: job)

    def source(*args):
        if source_error:
            raise HTTPException(409, source_error)

    monkeypatch.setattr(replies, "source", source)
    return c


def test_delayed_retry_retains_history_and_same_operation_without_channel_io(monkeypatch):
    import json
    c = setup(monkeypatch)
    record = data()
    original = copy.deepcopy(record)
    op = str(uuid4())
    assert r.defer(c, SimpleNamespace(), op, "integration", record, lease="lease")
    sql, args = c.statements[0]
    fresh = json.loads(args[0])
    assert args[1] == 60 and op in args
    assert "LeaseId=?" in sql and "Status='running'" in sql
    assert fresh["language_retry_count"] == 1
    assert fresh["language_retry_history"] == [original["language_execution"]]
    assert "language_execution" not in fresh
    assert record == original
    assert all("INSERT" not in sql and "UPDATE crm_channels2.SendJob" not in sql for sql, _ in c.statements)
    fresh["language_execution"] = original["language_execution"]
    assert r.defer(c, SimpleNamespace(), op, "integration", fresh, lease="lease")
    assert c.statements[-2][1][1] == 180


@pytest.mark.parametrize("reason", ["contact_opted_out", "gemini_whatsapp_control_or_history_changed", "account_paused_or_unverified"])
def test_new_input_human_takeover_or_suppression_prevents_recovery(monkeypatch, reason):
    c = setup(monkeypatch, source_error=reason)
    assert not r.defer(c, None, str(uuid4()), "integration", data())
    assert not c.statements


def test_existing_channel_job_even_unattempted_is_never_recovered_here(monkeypatch):
    c = setup(monkeypatch, job={"QueueId": str(uuid4())})
    assert not r.defer(c, None, str(uuid4()), "integration", data())
    assert not c.statements


def test_provider_retry_after_is_respected_instead_of_polling_too_early(monkeypatch):
    c = setup(monkeypatch)
    record = data()
    record["language_execution"]["attempts"][-1]["retry_after_seconds"] = 3600
    assert r.defer(c, None, str(uuid4()), "integration", record, lease="lease")
    assert c.statements[0][1][1] == 3600


def test_rejected_transcription_retries_only_before_any_reply_or_financial_effect(monkeypatch):
    import json

    c = setup(monkeypatch)
    record = data()
    record["interpreting_audio"] = True
    record["transcription_execution"] = record.pop("language_execution")
    incompatible = {"state": "failed", "role": "fallback", "code": "language_backup_model_unavailable"}
    record["transcription_execution"]["attempts"].append(incompatible)
    assert r.defer(c, None, str(uuid4()), "integration", record, lease="lease")
    scheduled = json.loads(c.statements[0][1][0])
    assert scheduled["language_retry_history"] == [record["transcription_execution"]]
    assert "transcription_execution" not in scheduled
    assert not r.eligible({**record, "response_parts": [{"id": "existing"}]})
    assert not r.eligible({**record, "transcription_execution": {"attempts": [incompatible]}})
    record["transcription_execution"]["attempts"].append({"state": "uncertain"})
    assert not r.eligible(record)
