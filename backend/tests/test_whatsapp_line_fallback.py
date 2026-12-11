import json
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.institutional import channel_events, channel_outbox, reply_delivery
from app.institutional import whatsapp_line_fallback as fallback


def account(name, waba):
    return {"IntegrationId": str(uuid4()), "DisplayName": name, "ParentExternalId": waba,
            "Channel": "whatsapp", "Provider": "meta", "VerifiedStatus": "verified",
            "RequestedStatus": "connected", "ApplicationState": "active"}


@pytest.fixture
def policy(monkeypatch):
    cfg = {"sources": {"111110202": "Origen 0202", "111114060": "Origen 4060"},
           "target": {"waba": "111117294", "name": "Línea principal"}}
    monkeypatch.setenv("WHATSAPP_SERVICE_FALLBACK", json.dumps(cfg))
    return cfg


def test_config_scopes_typing_and_rejects_loop(monkeypatch, policy):
    assert fallback.suppress_typing({"channel": "whatsapp", "configuration": {"wabaId": "111110202"}})
    assert not fallback.suppress_typing({"channel": "whatsapp", "configuration": {"wabaId": "111117294"}})
    assert not fallback.suppress_typing({"channel": "instagram"})
    assert reply_delivery.typing({"channel": "whatsapp", "configuration": {"wabaId": "111114060"}},
                                 "573000000001", "wamid.synthetic", before=lambda: pytest.fail("read receipt")) == "disabled"
    policy["target"]["waba"] = "111110202"
    monkeypatch.setenv("WHATSAPP_SERVICE_FALLBACK", json.dumps(policy))
    assert fallback.policy() is None


def test_duplicate_failure_receipt_does_not_schedule_twice(monkeypatch):
    calls = []
    monkeypatch.setattr(channel_events, "institution", lambda _: "inst")
    monkeypatch.setattr(fallback, "on_status_failure", lambda *args: calls.append(args[-2:]))
    item = account("Origen 0202", "111110202")
    queue = {"QueueId": "q", "State": "accepted"}
    monkeypatch.setattr(channel_events, "rows", lambda *_: [dict(queue)])

    class Cursor:
        def execute(self, query, *values):
            assert "UPDATE crm_channels2.SendJob" in query
            queue["State"] = values[0]

    event = {"kind": "status", "external": "wamid.synthetic", "text": "failed", "failure": fallback.BILLING}
    channel_events.project(Cursor(), None, item, event)
    channel_events.project(Cursor(), None, item, event)
    assert calls == [("q", fallback.BILLING)]
    queue["State"] = "delivered"
    channel_events.project(Cursor(), None, item, event)
    assert len(calls) == 1


@pytest.mark.parametrize("billing", [False, True])
def test_failed_receipt_uses_raw_integration_and_preserves_status(monkeypatch, policy, billing):
    from app.institutional import channel_operations

    joined = account("Origen 4060", "111114060")
    raw = {key: value for key, value in joined.items() if key != "ApplicationState"}
    queue = {"QueueId": "q", "State": "accepted"}
    statements = []
    hydrated = []
    monkeypatch.setattr(channel_events, "institution", lambda _: "inst")
    monkeypatch.setattr(channel_events, "rows", lambda *_: [dict(queue)])

    def resolve(_cursor, _settings, identity):
        hydrated.append(identity)
        return joined

    def unavailable(_cursor, _settings, item, _queue, _code):
        assert fallback.available(item)
        raise RuntimeError("simulated unavailable backup")

    monkeypatch.setattr(channel_operations, "account", resolve)
    monkeypatch.setattr(fallback, "on_failure", unavailable)

    class Cursor:
        def execute(self, query, *values):
            statements.append(query)
            if query.startswith("UPDATE crm_channels2.SendJob"):
                queue["State"] = values[0]

    reason = fallback.BILLING if billing else "whatsapp_recipient_unreachable"
    event = {"kind": "status", "external": "wamid.synthetic", "text": "failed", "failure": reason}
    channel_events.project(Cursor(), None, raw, event)
    assert queue["State"] == "failed"
    assert hydrated == ([joined["IntegrationId"]] if billing else [])
    assert statements[1:] == (["SAVE TRANSACTION whatsapp_fallback_receipt",
                               "ROLLBACK TRANSACTION whatsapp_fallback_receipt"] if billing else [])


def test_prepare_uses_real_target_message_and_one_operation(monkeypatch, policy):
    source_account, target_account = account("Origen 0202", "111110202"), account("Línea principal", "111117294")
    source = {"ConversationId": str(uuid4()), "IdentityId": str(uuid4()), "IntegrationId": source_account["IntegrationId"],
              "ConversationState": "open", "ControlMode": "ai", "CanonicalContactId": str(uuid4())}
    target = {**source, "ConversationId": str(uuid4()), "IdentityId": str(uuid4()), "Epoch": 2,
              "IntegrationId": target_account["IntegrationId"]}
    job = {"QueueId": str(uuid4()), "OperationId": str(uuid4()), "IdentityId": source["IdentityId"],
           "IntegrationId": source_account["IntegrationId"], "Payload": json.dumps({"origin": "gemini_whatsapp", "replyPartIndex": 0})}
    saved, writes = {}, []
    fake = type("Cursor", (), {"execute": lambda self, query, *args: writes.append((query, args))})()
    monkeypatch.setattr(fallback, "institution", lambda _: "inst")
    monkeypatch.setattr(fallback, "original", lambda *args: job)
    monkeypatch.setattr(fallback, "route", lambda *args: source)
    monkeypatch.setattr(fallback, "target_account", lambda *args: target_account)
    monkeypatch.setattr(fallback, "target_route", lambda *args: target)
    monkeypatch.setattr(fallback, "target_boundary", lambda *args, **kwargs: 12)
    monkeypatch.setattr(fallback, "reply", lambda *args: ("Información del programa", {"incoming": "authentic-input"}))
    monkeypatch.setattr(fallback, "one", lambda _, sql, inst, identity: saved.get(identity))

    def enqueue(c, settings, item, actor, operation, payload, *, identity, message):
        assert item == target_account and message == operation
        assert identity == target["IdentityId"]
        assert payload["sourceQueue"] == job["QueueId"] and payload["sourceIncoming"] == "authentic-input"
        assert not {"replyToMessageId", "typingMessageId", "mediaId"} & payload.keys()
        saved[operation] = payload
        return "target-queue"

    monkeypatch.setattr(channel_outbox, "enqueue", enqueue)
    fallback.on_failure(fake, None, source_account, job["QueueId"], "provider_result_unknown")
    assert writes == []
    for _ in range(2):
        fallback.on_failure(fake, None, source_account, job["QueueId"], fallback.BILLING)
    assert len(saved) == 1
    messages = [v for sql, v in writes if sql.startswith("INSERT crm.Message(")]
    assert messages == [(next(iter(saved)), target["ConversationId"], "Información del programa")]
    assert any("Unread=1" in sql and v == (source["ConversationId"],) for sql, v in writes)


@pytest.mark.parametrize("prior_send", [True, False])
def test_full_reply_fences_partial_delivery(monkeypatch, prior_send):
    from app.institutional import whatsapp_gemini

    parts = [{"id": str(uuid4()), "kind": "text", "index": n, "text": text} for n, text in enumerate(("Precio", "Horario"))]
    monkeypatch.setattr(fallback, "institution", lambda _: "inst")
    monkeypatch.setattr(fallback, "one", lambda c, sql, *args:
                        {"ResultMetadata": json.dumps({"response_parts": parts})} if "ProviderOperation" in sql else prior_send)
    monkeypatch.setattr(whatsapp_gemini, "dispatch_authorized", lambda *_: None)
    if prior_send:
        with pytest.raises(HTTPException, match="fallback_original_reply_part_already_attempted"):
            fallback.reply(None, None, {"IntegrationId": "a", "IdentityId": "i"}, {"replyPartIndex": 0})
    else:
        body, _ = fallback.reply(None, None, {"IntegrationId": "a", "IdentityId": "i"}, {"replyPartIndex": 0})
        assert body.endswith("Precio\n\nHorario")


def test_window_and_two_distinct_exclusions_are_rechecked(monkeypatch):
    monkeypatch.setattr(fallback, "institution", lambda _: "inst")
    target = {"IdentityId": "target", "IntegrationId": "account", "ConversationId": "chat"}
    seen = []
    stamp = datetime(2026, 12, 11, 11, tzinfo=timezone.utc)

    def query(c, sql, *args):
        seen.append(args)
        if "ExternalMessage" in sql:
            assert "DATEADD(hour,-24" in sql and "wa_history_in" in sql
            return {"Body": "Hola", "CreatedAt": stamp}
        return None

    class Cursor:
        def execute(self, query, *args):
            seen.append(args)
            return self

        def fetchval(self):
            return 21

    monkeypatch.setattr(fallback, "one", query)
    assert fallback.target_boundary(Cursor(), None, target, queued={"QueueId": "job", "MessageId": "message"}) == 21
    assert seen == [("inst", "target", "account", "chat"), ("inst", "target", stamp, "job"), ("chat", "message")]
    monkeypatch.setattr(fallback, "one", lambda *_: None)
    with pytest.raises(HTTPException, match="fallback_target_window_closed"):
        fallback.target_boundary(Cursor(), None, target)


def test_new_savepoint_uses_postgres_syntax():
    from app.institutional.postgres_dialect import postgres_sql

    assert postgres_sql("SAVE TRANSACTION whatsapp_service_fallback", {}) == "SAVEPOINT whatsapp_service_fallback"
    assert postgres_sql("ROLLBACK TRANSACTION whatsapp_service_fallback", {}) == "ROLLBACK TO SAVEPOINT whatsapp_service_fallback"


def test_provider_dispatch_checks_frontier_before_sending_from_target(monkeypatch):
    from app.modules.channels import providers

    calls = []

    def request(adapter, method, path, body):
        calls.append((method, path, body["text"]["body"]))
        return {"messages": [{"id": "wamid.synthetic"}]}

    monkeypatch.setattr(providers, "request", request)
    adapter = {"channel": "whatsapp", "configuration": {"phoneNumberId": "311-synthetic"}}
    payload = {"origin": fallback.ORIGIN, "kind": "chat", "target": "573000000001", "body": "Información solicitada"}
    assert providers.send(adapter, payload, before_send=lambda: calls.append("frontier")) == "wamid.synthetic"
    assert calls == ["frontier", ("POST", "311-synthetic/messages", "Información solicitada")]


def test_missing_target_leaves_source_unread_and_assigns_review(monkeypatch, policy):
    source_account = account("Origen 4060", "111114060")
    source = {"ConversationId": str(uuid4()), "ConversationState": "open"}
    job = {"IdentityId": "source", "IntegrationId": source_account["IntegrationId"],
           "Payload": json.dumps({"origin": "gemini_whatsapp", "replyPartIndex": 0})}
    seen = []

    class Cursor:
        def execute(self, sql, *args):
            seen.append((sql, args))

    def no_route(*args):
        raise HTTPException(409, "fallback_target_window_closed")

    monkeypatch.setattr(fallback, "original", lambda *args: job)
    monkeypatch.setattr(fallback, "route", lambda *args: source)
    monkeypatch.setattr(fallback, "prepare", no_route)
    monkeypatch.setattr(fallback, "pending_review", lambda c, s, j, r: seen.append(("advisor_review", r)))
    fallback.on_failure(Cursor(), None, source_account, "job", fallback.BILLING)
    assert [v[0] for v in seen] == ["UPDATE crm.Conversation SET Unread=1 WHERE ConversationId=?",
                                    "SAVE TRANSACTION whatsapp_service_fallback",
                                    "ROLLBACK TRANSACTION whatsapp_service_fallback", "advisor_review"]
