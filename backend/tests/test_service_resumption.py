from types import SimpleNamespace
from uuid import uuid4

import pytest
from pglast import parse_sql

from app.institutional import service_resumption as target, contact_preference, campaigns, workspace
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


def fixture(monkeypatch, *, state="closed", body="Buenas", suppressed=True, attributable=True):
    institution, identity, message, conversation, contact = [str(uuid4()) for _ in range(5)]
    settings = SimpleNamespace(ticket={"version": "cbn-institutional-operations-p11-v1", "context": [[1, institution]]})
    source = {"Body": body, "State": state, "ConversationId": conversation, "ContactId": contact}
    statements, events = [], []

    class Cursor:
        rowcount = 1

        def execute(self, sql, *args):
            assert sql.count("?") == len(args)
            parse_sql(postgres_sql(sql, layout()["tables"]).replace("%s", "NULL"))
            statements.append((sql, args))
            if sql.startswith("UPDATE crm.Conversation SET State='open'"):
                source["State"] = "open"
            return self

    cursor = Cursor()

    def one(c, sql, *args):
        c.execute(sql, *args)
        if sql.startswith("SELECT 1 AS Allowed"):
            return {"Allowed": 1} if events else None
        return source if attributable else None

    monkeypatch.setattr(target.db, "one", one)
    monkeypatch.setattr(contact_preference, "blocked", lambda *_: suppressed)
    monkeypatch.setattr(workspace, "primary", lambda *_: contact)
    monkeypatch.setattr(campaigns, "event", lambda *a, **kw: events.append((a, kw)))
    return cursor, settings, identity, message, conversation, source, statements, events


def test_new_customer_message_reopens_once_preserving_consent_and_control(monkeypatch):
    c, settings, identity, message, conversation, source, statements, events = fixture(monkeypatch)
    assert target.receive(c, settings, identity, message)
    assert source["State"] == "open"
    assert not target.receive(c, settings, identity, message)
    assert len(events) == 1 and events[0][0][2] == "service_resumed"
    proof = events[0][0][3]
    assert proof["identity_id"] == identity and proof["message_id"] == message
    assert proof["conversation_id"] == conversation and proof["marketing_consent_unchanged"] is True
    writes = [sql for sql, _ in statements if sql.startswith("UPDATE")]
    assert len(writes) == 3
    assert all("Consent" not in sql and "Enrollment" not in sql and "ControlMode" not in sql for sql in writes)
    assert any("Epoch=Epoch+1" in sql for sql in writes)


@pytest.mark.parametrize("change", [dict(body="No recibir mensajes"), dict(state="archived"),
                                      dict(suppressed=False), dict(attributable=False)])
def test_stop_open_ordinary_closure_and_unattributed_input_do_not_reopen(monkeypatch, change):
    c, settings, identity, message, _, _, statements, events = fixture(monkeypatch, **change)
    assert not target.receive(c, settings, identity, message)
    assert not events and not any(sql.startswith("UPDATE") for sql, _ in statements)


def test_reopening_requires_live_routed_source_after_latest_canonical_stop(monkeypatch):
    c, settings, identity, message, _, _, statements, _ = fixture(monkeypatch)
    target.receive(c, settings, identity, message)
    sql = statements[0][0]
    assert "r.ActorKind='external'" in sql and "m.Direction='incoming'" in sql
    assert "i.IntegrationId=r.IntegrationId" in sql and "i.ContactId=v.ContactId" in sql
    assert "DATEADD(hour,-24" in sql and "'wa_history_in','wa_history_out'" in sql
    assert "laterStop.CreatedAt>=m.CreatedAt" in sql and "stopPlan.CreatedAt>=m.CreatedAt" in sql
    assert "crm_workspace.Merge" in sql
    assert "'recorded_no_contact_recovery'" in sql and "'existing_persisted_no_contact'" in sql


def test_operator_opening_does_not_restore_marketing_and_can_bind_new_customer_request(monkeypatch):
    c, settings, identity, message, _, _, _, events = fixture(monkeypatch, state="open")
    assert target.receive(c, settings, identity, message)
    assert len(events) == 1 and events[0][0][3]["marketing_consent_unchanged"]
    assert not target.receive(c, settings, identity, message)


def test_service_dispatch_requires_same_identity_and_invalidates_on_new_stop(monkeypatch):
    c, settings, identity, _, conversation, _, statements, _ = fixture(monkeypatch)
    target.allowed(c, settings, conversation, identity)
    sql, args = statements[0]
    assert args == (conversation, settings.ticket["context"][0][1], identity)
    assert "serviceIdentity.IdentityId=?" in sql and "v.State<>'closed'" in sql
    assert "laterStop.CreatedAt>=serviceMessage.CreatedAt" in sql
    assert "stopPlan.CreatedAt>=serviceMessage.CreatedAt" in sql
    assert "serviceRoute.ActorKind='external'" in sql


def test_historical_closure_preserves_resumed_sibling_and_uncertain_jobs(monkeypatch):
    c, settings, _, _, _, source, statements, events = fixture(monkeypatch)
    assert target.close_unrequested(c, settings, source["ContactId"])
    assert "AND NOT EXISTS" in statements[0][0] and "resumed.Kind='service_resumed'" in statements[0][0]
    assert all("State='queued'" in sql for sql, _ in statements if "SendJob SET" in sql)
    assert all("v.State='closed'" in sql for sql, _ in statements if "SendJob SET" in sql)
    assert not events and not any(sql.startswith("INSERT") for sql, _ in statements)


@pytest.mark.parametrize("channel,kind,expected", [
    ("whatsapp", "text", True), ("whatsapp", "button", True),
    ("whatsapp", "audio", True), ("whatsapp", "image", True),
    ("whatsapp", "unsupported", False), ("whatsapp", "reaction", False),
    ("instagram", "text", True), ("messenger", "text", True),
])
def test_ingress_reopens_before_schedule_only_for_new_request(monkeypatch, channel, kind, expected):
    from datetime import datetime, timezone
    from app.institutional import channel_events, channel_media, contact_lifecycle, comment_private, automatic_optout, whatsapp_gemini, campaign_runtime
    c, settings, identity, _, conversation, source, _, _ = fixture(monkeypatch)
    linked = {"IdentityId": identity, "ContactId": source["ContactId"], "ConversationId": conversation}
    monkeypatch.setattr(contact_lifecycle, "retired_identity", lambda *_: None)
    monkeypatch.setattr(channel_events, "one", lambda *_: linked)
    monkeypatch.setattr(channel_media, "register_incoming", lambda *_: None)
    monkeypatch.setattr(comment_private, "incoming_source", lambda *_: None)
    monkeypatch.setattr(automatic_optout, "receive", lambda *_: False)
    monkeypatch.setattr(campaign_runtime, "observe_identity", lambda *a, **kw: None)
    order = []
    monkeypatch.setattr(target, "receive", lambda *_: order.append("resume"))
    monkeypatch.setattr(whatsapp_gemini, "schedule", lambda *a, **kw: order.append("schedule"))

    class IngressCursor:
        def execute(self, sql, *args):
            self.sql = sql
            return self

        def fetchone(self):
            return None if "SELECT 1 FROM crm_channels2.ExternalMessage" in self.sql else (1, "closed")

    now = datetime.now(timezone.utc).timestamp()
    provider = ({"type": kind, "text": {"body": "Buenas"}, "button": {"text": "Hablar con Juan Pablo"},
                 kind: {"id": "native-asset"} if kind in {"image", "audio"} else {}, "timestamp": str(int(now))}
                if channel == "whatsapp" else {"message": {"text": "Buenas"}, "timestamp": int(now * 1000)})
    if kind == "text" and channel == "whatsapp":
        provider["text"] = {"body": "Buenas"}
    if kind == "button":
        provider["button"] = {"text": "Hablar con Juan Pablo"}
    channel_events.incoming(IngressCursor(), settings, {"Channel": channel, "IntegrationId": str(uuid4())},
                            {"author": "573000000000", "external": "native-message", "text": "Buenas", "provider": provider})
    assert ("resume" in order) is expected
    if expected:
        assert order == ["resume", "schedule"]


def test_followup_stays_held_even_when_service_is_allowed(monkeypatch):
    from app.institutional import commercial_followup, siie_classification
    monkeypatch.setattr(target, "allowed", lambda *_: True)
    monkeypatch.setattr(contact_preference, "blocked", lambda *_: True)
    monkeypatch.setattr(siie_classification, "blocked", lambda *_: False)
    monkeypatch.setattr(commercial_followup, "person", lambda *_: {"Name": "Persona", "Stage": "Seguimiento"})
    monkeypatch.setattr(commercial_followup, "read", lambda *_: ({}, 0))
    found = {"state": "form_requested", "message_id": str(uuid4())}
    # Pick a supported state, preserving the actual planning implementation.
    found["state"] = next(iter(commercial_followup.CASES))
    result = commercial_followup.plan(None, SimpleNamespace(), str(uuid4()), found)
    assert result["no_contact"] and result["suppressed"] and result["held"]


@pytest.mark.parametrize("found", [False, True])
def test_pending_recovery_uses_only_fresh_unworked_native_request(monkeypatch, found):
    from contextlib import nullcontext
    from unittest.mock import Mock
    from app.institutional import store, channel_operations, whatsapp_gemini
    c, settings, identity, message, conversation, source, statements, _ = fixture(monkeypatch)
    candidate = {"IdentityId": identity, "MessageId": message, "ConversationId": conversation,
                 "ContactId": source["ContactId"], "IntegrationId": str(uuid4()), "Body": "Buenas", "ExternalId": "native-message"}
    def one(c, sql, *args):
        c.execute(sql, *args)
        return {"Payload": '{"provider":{"type":"text","text":{"body":"Buenas"}}}'}
    def rows(c, sql, *args):
        c.execute(sql, *args)
        return [candidate] if found else []
    monkeypatch.setattr(target.db, "one", one)
    monkeypatch.setattr(target.db, "rows", rows)
    monkeypatch.setattr(store, "transaction", lambda *a, **kw: nullcontext(c))
    resumed = Mock(return_value=True)
    scheduled = Mock()
    monkeypatch.setattr(target, "receive", resumed)
    monkeypatch.setattr(whatsapp_gemini, "schedule", scheduled)
    monkeypatch.setattr(channel_operations, "account", lambda *_: {"Channel": "whatsapp", "IntegrationId": candidate["IntegrationId"]})
    assert target.resume_pending(settings) is found
    assert resumed.called is found and scheduled.called is found
    sql = statements[0][0]
    assert "TOP(8)" in sql and "v.ControlMode='ai'" in sql
    assert "worked.OperationId=m.MessageId" in sql and "AND NOT EXISTS" in sql
    assert "newer.Sequence>m.Sequence" in sql and "DATEADD(hour,-24" in sql
    assert "crm_campaign8.Event" not in sql and "crm_workspace.Merge" not in sql and "WebhookEvent" not in sql
    if found:
        assert "Status='processed'" in statements[1][0]
        assert scheduled.call_args.args[-1] == message
