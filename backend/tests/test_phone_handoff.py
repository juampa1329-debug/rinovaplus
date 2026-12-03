from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pglast import parse_sql

from app.institutional import phone_handoff as handoff
from app.institutional import contact_preference, reply_recovery, whatsapp_gemini, workspace
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql
from app.modules.inbox.application import state


TIME = datetime(2026, 12, 3, 20, tzinfo=timezone.utc)


def setup(monkeypatch, mode="ai", epoch=2, previous=None, blocked=False, messages=None):
    conversation, contact = str(uuid4()), str(uuid4())
    queries, changes, writes, queues = [], [], [], []
    settings = SimpleNamespace(ticket={"context": [[1, str(uuid4())]]})
    current = {"ControlMode": mode, "State": "open", "ContactId": contact, "Epoch": epoch}
    class Cursor:
        def execute(self, sql, *args):
            queries.append((sql, args))
            assert sql.count("?") == len(args)
            parse_sql(postgres_sql(sql, layout()["tables"]).replace("%s", "NULL"))
            return self
    monkeypatch.setattr(handoff, "now", lambda: TIME)
    monkeypatch.setattr(handoff, "setting", lambda *_: {"document": {"phone_handoff_enabled": True, "phone_handoff_hours": 2}})
    monkeypatch.setattr(handoff, "pause_state", lambda *_: current)
    monkeypatch.setattr(handoff.db, "one", lambda *_: {"ConversationId": conversation, "Sequence": 5})
    monkeypatch.setattr(handoff.db, "rows", lambda *_: messages or [])
    monkeypatch.setattr(handoff.records, "get", lambda *_: previous)
    monkeypatch.setattr(handoff.records, "put", lambda *args: writes.append(args))
    monkeypatch.setattr(state, "change_control", lambda *args: changes.append(args[1:]))
    monkeypatch.setattr(contact_preference, "blocked", lambda *_: blocked)
    monkeypatch.setattr(workspace, "primary", lambda *_: contact)
    monkeypatch.setattr(reply_recovery, "missing", lambda *_: [])
    monkeypatch.setattr(whatsapp_gemini, "schedule", lambda *a, **k: queues.append(a))
    return Cursor(), settings, conversation, current, changes, writes, queues


def timer(epoch=3, elapsed=2):
    return {"metadata": {"active": True}, "revision": 1, "private": {"epoch": epoch,
        "last_sent_at": (TIME-timedelta(hours=elapsed)).isoformat(), "state": "pending", "sequence": 5}}


def test_fresh_phone_response_pauses_and_starts_two_hour_timer(monkeypatch):
    c, settings, conversation, _, changes, writes, queues = setup(monkeypatch)
    handoff.observe(c, settings, {"IntegrationId": str(uuid4())},
                    {"kind": "wa_app_echo", "external": "wamid.native"}, TIME.isoformat())
    assert changes == [(conversation, "ai", "human")]
    assert writes[0][4]["active"] and writes[0][5]["epoch"] == 3
    assert writes[0][5]["last_sent_at"] == TIME.isoformat() and not queues


@pytest.mark.parametrize("case", ["disabled", "history", "old", "manual", "out_of_order"])
def test_old_echoes_manual_pauses_and_disabled_policy_never_arm_timer(monkeypatch, case):
    previous = timer(elapsed=0) if case == "out_of_order" else None
    c, settings, _, _, changes, writes, _ = setup(monkeypatch, mode="human" if case in {"manual", "out_of_order"} else "ai", epoch=3, previous=previous)
    if case == "disabled":
        monkeypatch.setattr(handoff, "setting", lambda *_: {"document": {}})
    stamp = TIME-timedelta(hours=3) if case == "old" else TIME
    handoff.observe(c, settings, {"IntegrationId": str(uuid4())},
        {"kind": "wa_history_out" if case == "history" else "wa_app_echo", "external": "wamid.native"}, stamp.isoformat())
    assert not changes and not writes


@pytest.mark.parametrize("elapsed,expected", [(1.99, False), (2, True), (3, True)])
def test_expiry_uses_last_advisor_response_and_editable_hours(monkeypatch, elapsed, expected):
    value = timer(elapsed=elapsed)
    c, settings, conversation, _, changes, _, queues = setup(monkeypatch, mode="human", epoch=3)
    assert handoff.resume(c, settings, conversation, value, {"phone_handoff_hours": 2}) is expected
    assert bool(changes) is expected and not queues


@pytest.mark.parametrize("case", ["closed", "epoch", "ai", "no_contact", "human_requested"])
def test_expiry_never_overrides_later_control_close_suppression_or_human_request(monkeypatch, case):
    messages = [{"Body": "Quiero hablar con un asesor humano"}] if case == "human_requested" else []
    c, settings, conversation, current, changes, writes, queues = setup(monkeypatch, mode="human", epoch=3,
        blocked=case == "no_contact", messages=messages)
    if case == "closed":
        current["State"] = "closed"
    elif case == "epoch":
        current["Epoch"] = 4
    elif case == "ai":
        current["ControlMode"] = "ai"
    assert handoff.resume(c, settings, conversation, timer(), {"phone_handoff_hours": 2})
    assert not changes and not queues
    assert writes[0][5]["state"] == "cancelled"


def test_expiry_only_schedules_authentic_unanswered_input_through_existing_guards(monkeypatch):
    c, settings, conversation, _, changes, _, queues = setup(monkeypatch, mode="human", epoch=3)
    row = {"IdentityId": str(uuid4()), "MessageId": str(uuid4()), "IntegrationId": str(uuid4()), "Channel": "whatsapp"}
    monkeypatch.setattr(reply_recovery, "missing", lambda *_: [row])
    sources = []
    monkeypatch.setattr(whatsapp_gemini, "source", lambda *args: sources.append(args[-1]) or ({}, {}, {}))
    assert handoff.resume(c, settings, conversation, timer(), {"phone_handoff_hours": 2})
    assert changes and len(queues) == 1 and sources[0]["epoch"] == 4
    assert queues[0][-1] == row["MessageId"]


def test_manual_control_cancels_deadline_even_without_an_epoch_change(monkeypatch):
    c, settings, conversation, _, changes, writes, _ = setup(monkeypatch, previous=timer())
    handoff.cancel(c, settings, conversation)
    assert writes[0][4] == {"active": False} and not changes


def test_timer_configuration_defaults_to_two_hours_and_remains_opt_in():
    from app.institutional.models import AI
    from app.institutional.ui_contract import contract
    value = AI()
    assert value.phone_handoff_hours == 2 and value.phone_handoff_enabled is False
    fields = {v["path"]: v for v in contract()["fields"]["ai"]}
    assert fields["phone_handoff_hours"]["minimum"] == 1
    assert fields["phone_handoff_hours"]["maximum"] == 168
