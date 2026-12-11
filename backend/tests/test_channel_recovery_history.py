import json
import sqlite3
from contextlib import nullcontext
from datetime import datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.institutional import channel_recovery
from app.institutional.postgres_dialect import postgres_sql


@pytest.mark.parametrize("can_read,module_enabled", [(True, True), (False, True), (True, False)])
def test_recovery_history_identifies_event_without_leaking_unreadable_body(
    monkeypatch, can_read, module_enabled,
):
    integration, event_id, app_id, user_id = [str(uuid4()) for _ in range(4)]
    actor = {"Actions": json.dumps(["inbox.read"] if can_read else []), "UserId": user_id}
    event = {
        "EventId": event_id, "Status": "quarantined", "LastErrorCode": None,
        "RowVersion": bytes.fromhex("0000000000000001"), "Kind": "comment",
        "CreatedAt": datetime(2026, 11, 17, 12, 0),
        "Payload": json.dumps({"text": "Texto privado de prueba", "provider": {"url": "secret-provider-url"}}),
    }
    monkeypatch.setattr(channel_recovery, "transaction", lambda *_a, **_k: nullcontext(object()))
    monkeypatch.setattr(channel_recovery, "authorize", lambda *_a, **_k: actor)
    monkeypatch.setattr(channel_recovery, "account", lambda *_: {
        "IntegrationId": integration, "ApplicationId": app_id,
        "Channel": "instagram", "ExternalAccountId": "fixture",
    })
    monkeypatch.setattr(channel_recovery, "institution", lambda _: "fixture")
    monkeypatch.setattr(channel_recovery, "rows", lambda _c, sql, *_: [event] if "e.EventId" in sql else [])
    monkeypatch.setattr(channel_recovery, "one", lambda *_: None)
    from app.institutional import settings
    monkeypatch.setattr(settings, "setting", lambda *_: {"document": {"enabled": {"inbox": module_enabled}}})

    result = channel_recovery.Recoveries(SimpleNamespace()).read(None, integration)
    visible = result["events"][0]
    assert visible["id"] == event_id and visible["kind"] == "comment"
    assert visible["created_at"] == "2026-11-17T12:00:00Z"
    assert visible["row_version"] == "0000000000000001"
    expected = "Texto privado de prueba" if can_read and module_enabled else None
    assert visible["body_preview"] == expected
    assert "secret-provider-url" not in json.dumps(result)
    if expected is None:
        assert "Texto privado de prueba" not in json.dumps(result)


def test_failed_chats_paginates_exact_account_and_only_open_attempted_failures(monkeypatch):
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.create_function("JSON_VALUE", 2, lambda value, path: json.loads(value).get(path[2:]))
    db.executescript("""
        ATTACH DATABASE ':memory:' AS crm;
        ATTACH DATABASE ':memory:' AS crm_channels2;
        CREATE TABLE crm.Message (MessageId TEXT, ConversationId TEXT, Direction TEXT);
        CREATE TABLE crm.Conversation (ConversationId TEXT, ContactId TEXT, State TEXT);
        CREATE TABLE crm.Contact (ContactId TEXT, Name TEXT, CustomValues TEXT);
        CREATE TABLE crm_channels2.ExternalIdentity (
            InstitutionId TEXT, IntegrationId TEXT, IdentityId TEXT, ConversationId TEXT,
            ContactId TEXT, LastIncomingAt TEXT
        );
        CREATE TABLE crm_channels2.SendJob (
            InstitutionId TEXT, IntegrationId TEXT, QueueId TEXT, IdentityId TEXT,
            MessageId TEXT, Kind TEXT, State TEXT, Attempts INT, LastErrorCode TEXT, CreatedAt TEXT
        );
    """)
    date = datetime(2026, 11, 17, 12)

    def insert(number, institution="cbn", account="4060", state="failed", attempts=1,
               conversation_state="open", custom="{}"):
        identity = str(UUID(int=number))
        db.execute("INSERT INTO crm.Message VALUES (?,?,'outgoing')", (identity, identity))
        db.execute("INSERT INTO crm.Conversation VALUES (?,?,?)", (identity, identity, conversation_state))
        db.execute("INSERT INTO crm.Contact VALUES (?, ?, ?)", (identity, str(number), custom))
        db.execute("INSERT INTO crm_channels2.ExternalIdentity VALUES (?,?,?,?,?,?)",
                   (institution, account, identity, identity, identity, date.isoformat()))
        db.execute("INSERT INTO crm_channels2.SendJob VALUES (?,?,?,?,?,'chat',?,?,'known_failure',?)",
                   (institution, account, identity, identity, identity, state, attempts, date.isoformat()))

    for number in range(1, 28):
        insert(number)
    insert(28, account="311")
    insert(29, institution="outside")
    insert(30, state="uncertain")
    insert(31, attempts=0)
    insert(32, conversation_state="closed")
    insert(33, custom='{"_rinovaDeleted":"true"}')
    # A subsequent job in the first conversation supersedes the earlier failure.
    db.execute("INSERT INTO crm_channels2.SendJob SELECT InstitutionId,IntegrationId,?,IdentityId,"
               "MessageId,Kind,State,Attempts,LastErrorCode,? FROM crm_channels2.SendJob WHERE QueueId=?",
               (str(UUID(int=34)), datetime(2026, 11, 18, 12).isoformat(), str(UUID(int=1))))

    def read(cursor, sql, *params):
        tables = ("crm.Message", "crm.Conversation", "crm.Contact",
                  "crm_channels2.SendJob", "crm_channels2.ExternalIdentity")
        translated = postgres_sql(sql, {table: table for table in tables})
        assert translated.endswith("ORDER BY page.CreatedAt,page.QueueId LIMIT 26")
        assert translated.count("%s") == len(params)
        sqlite_sql = sql.replace("SELECT TOP(26)", "SELECT", 1) + " LIMIT 26"
        return [{
            **dict(row), "CreatedAt": datetime.fromisoformat(row["CreatedAt"]),
            "LastIncomingAt": datetime.fromisoformat(row["LastIncomingAt"]),
        } for row in cursor.execute(sqlite_sql, params)]

    permissions = []
    monkeypatch.setattr(channel_recovery, "transaction", lambda *_a, **_k: nullcontext(db))
    monkeypatch.setattr(channel_recovery, "authorize", lambda _db, _settings, _actor, permission: permissions.append(permission))
    monkeypatch.setattr(channel_recovery, "account", lambda *_: {"IntegrationId": "4060", "Channel": "whatsapp"})
    monkeypatch.setattr(channel_recovery, "institution", lambda _: "cbn")
    monkeypatch.setattr(channel_recovery, "rows", read)
    from app.institutional import settings
    monkeypatch.setattr(settings, "setting", lambda *_: {"document": {"enabled": {"inbox": True}}})

    service = channel_recovery.Recoveries(SimpleNamespace())
    first = service.failed_chats(None, "4060")
    assert permissions == ["settings.channels.read", "inbox.read"]
    assert [entry["name"] for entry in first["items"]] == [str(n) for n in range(2, 27)]
    assert first["next_cursor"] == str(UUID(int=26))
    assert first["items"][0] == {
        "conversation_id": str(UUID(int=2)), "name": "2", "code": "known_failure",
        "created_at": "2026-11-17T12:00:00Z", "last_incoming_at": "2026-11-17T12:00:00Z",
    }
    second = service.failed_chats(None, "4060", first["next_cursor"])
    assert [entry["name"] for entry in second["items"]] == ["27", "1"]
    assert second["next_cursor"] is None
    assert service.failed_chats(None, "4060", str(UUID(int=28)))["items"] == []
    db.close()
