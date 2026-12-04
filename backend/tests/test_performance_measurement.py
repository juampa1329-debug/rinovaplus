import re
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI, Response
from fastapi.testclient import TestClient
from starlette.concurrency import run_in_threadpool

from app.institutional import performance, postgres_rehearsal as postgres
from app.institutional.postgres_dialect import Cursor


def test_request_local_trace_crosses_threadpool_but_not_next_request():
    app = FastAPI()
    performance.install(app)
    @app.get("/api/institution/workspace/inbox")
    async def read():
        await run_in_threadpool(performance.record, dict(sql=12, queries=3, private="DO NOT COLLECT"))
        return {"items": []}
    @app.get("/api/institution/workspace/denied")
    def denied():
        return Response(status_code=403)
    @app.post("/api/institution/workspace/write")
    def write():
        return {}
    with TestClient(app) as client:
        assert "server-timing" not in client.get("/api/institution/workspace/inbox").headers
        result = client.get("/api/institution/workspace/inbox?q=PRIVATE", headers={"X-CRM-Performance": "1"})
        header = result.headers["Server-Timing"]
        assert "db_sql;dur=12.0" in header and 'db_queries;desc="3"' in header
        assert "PRIVATE" not in header and "DO NOT COLLECT" not in header
        assert "server-timing" not in client.get("/api/institution/workspace/denied", headers={"X-CRM-Performance":"1"}).headers
        assert "server-timing" not in client.post("/api/institution/workspace/write", headers={"X-CRM-Performance":"1"}).headers
        assert "server-timing" not in client.get("/api/institution/workspace/inbox").headers


def test_trace_is_bounded_nested_and_contains_only_numeric_allowlist():
    performance.record(dict(sql=99))
    with performance.capture() as outer:
        performance.record(dict(sql=1, queries=2, private="secret"))
        with performance.capture() as inner:
            performance.record(dict(sql=9))
        for _ in range(20): performance.record(dict(sql=-10, queries=1))
    assert len(outer) == 8 and inner[0]["sql"] == 9
    assert sum(v["sql"] for v in outer) == 1
    assert all(set(v) <= set(performance.FIELDS) for v in outer)
    assert all(v >= 0 for item in outer for v in item.values())


def test_cursor_totals_and_write_serial_preserve_results_and_failures():
    raw = MagicMock()
    cursor = Cursor(raw, {}, {})
    for sql in ("SELECT 'UPDATE private'", "WITH base AS (SELECT 1) SELECT * FROM base", "SHOW search_path"):
        assert cursor.native(sql) is cursor
    assert cursor.write_serial == 0 and cursor.query_count == 3
    cursor.native("UPDATE synthetic SET value=1")
    cursor.native("SAVEPOINT synthetic")
    raw.execute.side_effect = ValueError("private SQL must not be in timing")
    with pytest.raises(ValueError): cursor.native("DELETE FROM synthetic")
    assert cursor.write_serial == 3 and cursor.query_count == 6 and cursor.sql_ms >= 0
    assert re.fullmatch(r"[a-f0-9]{12}", cursor.failed_statement[0])


def test_transaction_parts_are_numeric_and_do_not_relax_authority_or_writer(monkeypatch, caplog):
    raw, conn = MagicMock(), MagicMock()
    conn.cursor.return_value.__enter__.return_value = raw
    raw.fetchone.return_value = ("db", "app", "inst")
    cursor = SimpleNamespace(sql_ms=500.0, compile_ms=20.0, query_count=60, slowest=(100,"safe_digest","source:1"))
    monkeypatch.setattr(postgres, "Cursor", lambda *_: cursor)
    clock = [10.0]
    monkeypatch.setattr(postgres, "monotonic", lambda: clock[0])
    settings = SimpleNamespace(postgres_connect=lambda:conn, connection={"database":"db"}, postgres_user="app",
        ticket={"context":[[1,"inst"]],"table_map":{}}, postgres_columns={})
    with performance.capture() as timings:
        with postgres.transaction(settings, True, anonymous=True) as value:
            assert value is cursor
            clock[0] += 1.6
    assert timings[0]["body"] == pytest.approx(1600)
    assert timings[0]["sql"] == 500 and timings[0]["queries"] == 60
    assert any("pg_advisory_xact_lock" in call.args[0] for call in raw.execute.call_args_list)
    assert "postgres_transaction_parts" in caplog.text
    assert "sql_ms=500.0" in caplog.text and "queries=60" in caplog.text
