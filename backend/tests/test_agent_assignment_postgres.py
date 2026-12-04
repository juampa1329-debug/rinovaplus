"""Run the real assignment write through the deployed SQL translator."""
from contextlib import nullcontext
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pglast import parse_sql

from app.modules.agents import service
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


@pytest.mark.parametrize("bound", [False, True])
def test_assignment_write_is_portable_and_keeps_existing_human_owner(monkeypatch, bound):
    conversation, agent = str(uuid4()), str(uuid4())
    statements = []
    class Cursor:
        def execute(self, sql, *args):
            assert len(args) == sql.count("?")
            parse_sql(postgres_sql(sql, layout()["tables"]).replace("%s", "NULL"))
            statements.append(sql)
            self.sql = sql
            return self
        def fetchone(self):
            if "SELECT ControlMode,State" in self.sql: return ("human", "open")
            if "SELECT Revision" in self.sql: return None
            if "SELECT 1 FROM crm_inbox.Assignment" in self.sql: return (1,) if bound else None
            raise AssertionError(self.sql)
        def fetchval(self): return 12
    monkeypatch.setattr(service, "load", lambda *_: ({}, {}))
    monkeypatch.setattr(service, "replay", lambda *_: (False, {}))
    monkeypatch.setattr(service, "context_row", lambda *_: None)
    monkeypatch.setattr(service, "resolve", lambda *_: {"agent_id": agent, "reason": "manual"})
    monkeypatch.setattr(service, "history", lambda *_: None)
    monkeypatch.setattr(service, "invalidate", lambda *_: None)
    controls = []
    monkeypatch.setattr(service, "change_control", lambda *_: controls.append(True))
    value = service.AgentsService.__new__(service.AgentsService)
    value.transaction = lambda *_: nullcontext(Cursor())
    request = SimpleNamespace(confirmed=True, note="Reviewed test", mode="manual", agent_id=agent, context_id=None, revision=0)
    assert value.assign(conversation, request) == {"confirmed": True}
    binding = [sql for sql in statements if sql.startswith(("UPDATE crm_inbox.Assignment", "INSERT crm_inbox.Assignment"))]
    assert len(binding) == 1 and binding[0].startswith("UPDATE" if bound else "INSERT")
    assert not any("HumanEmployeeId=" in sql or "UserId=" in sql for sql in statements)
    assert len(controls) == 1
