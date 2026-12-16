"""Lifecycle scenarios on an isolated store; no channel or SIIE requests."""
import json
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pglast import parse_sql
from pydantic import ValidationError

from app.institutional import contact_lifecycle as life, workspace, contact_preference
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


@pytest.fixture
def store(monkeypatch):
    stamp = datetime(2026, 12, 2, 19, tzinfo=timezone.utc)
    contact, conversation, identity, integration, actor_id, inst = [str(uuid4()) for _ in range(6)]
    s = SimpleNamespace(ticket={"context": [[1, inst]]}, connection={"database": "fixture"},
                        review={"session_token": "fixture-session-hmac"})
    actor = {"UserId": actor_id, "RoleKey": "admin", "RecentAt": stamp - timedelta(seconds=1)}
    data = SimpleNamespace(settings=s, actor=actor, contact=contact, conversation=conversation,
                           identity=identity, integration=integration, at=stamp, records={}, calls=[],
                           sending=False, occupied=False, opted_out=False, foreign=False, pending=False, messages=[])
    data.person = {"ContactId": contact, "Name": "PRUEBA NO MATRICULAR", "Phone": "573000001234", "CustomValues": "{}",
                   "UpdatedAt": "fixture-version-1"}
    data.identities = [{"IdentityId": identity, "IntegrationId": integration, "ExternalId": data.person["Phone"],
                        "ConversationId": conversation, "ContactId": contact}]
    data.threads = [{"ConversationId": conversation, "State": "open", "ControlMode": "ai", "Epoch": 9, "Sequence": 12}]
    data.aliases = [{"UserId": "scoped-fixture", "Phone": data.person["Phone"]}]
    data.flow = str(uuid4())
    data.records[("sf", data.flow)] = {"revision": 1, "metadata": {"automation_enabled": True},
        "private": {"agent_permission": {"enabled": True}, "order": {"id": "ORIGINAL-ORDER"},
                    "assignment": {"id": "ORIGINAL-ASSIGNMENT"}}}

    class Cursor:
        rowcount = 1
        value = None

        def execute(self, sql, *params):
            assert sql.count("?") == len(params), (sql, params)
            parse_sql(postgres_sql(sql, layout()["tables"]).replace("%s", "NULL"))
            data.calls.append((sql, params))
            self.value = None
            if sql == "SELECT SYSUTCDATETIME()":
                self.value = data.at.replace(tzinfo=None)
            elif sql.startswith("SELECT 1 FROM crm_workspace.Merge") or "FROM crm_channels.ExternalIdentity" in sql:
                pass
            elif "ContactId=? AND InstitutionId<>?" in sql:
                self.value = (1,) if data.foreign else None
            elif "AND State='sending'" in sql:
                self.value = (1,) if data.sending else None
            elif sql.startswith("SELECT 1 FROM crm.Contact WHERE ContactId<>") or "AND IdentityId<>?" in sql:
                self.value = (1,) if data.occupied else None
            elif sql.startswith("UPDATE crm_channels2.ExternalIdentity SET ExternalId="):
                row = next(v for v in data.identities if v["IdentityId"] == params[2])
                self.rowcount = int(row["ExternalId"] == params[3])
                if self.rowcount:
                    row["ExternalId"] = params[0]
            elif sql.startswith("UPDATE crm.Contact SET Phone="):
                data.person.update(Phone=params[0], CustomValues=params[1])
            elif sql.startswith("UPDATE crm.Conversation SET State='closed'"):
                data.threads[0].update(State="closed", ControlMode="human")
            elif sql.startswith("UPDATE crm_channels.ConversationControl"):
                data.threads[0]["Epoch"] += 1
            elif sql.startswith("INSERT crm_channels2.ExternalIdentity"):
                data.identities.append(dict(zip(("InstitutionId", "IdentityId", "IntegrationId", "ExternalId", "ContactId", "ConversationId"), params)))
            elif sql.startswith("SELECT 1,State,ControlMode FROM crm.Conversation WHERE ConversationId="):
                self.value = (1, "open", "ai") if any(v["ConversationId"] == params[0] and v["ContactId"] == params[1] for v in data.identities) else None
            elif sql.startswith("INSERT crm.Message("):
                data.messages.append({"id": params[0], "conversation": params[1], "body": params[2]})
            return self

        def fetchone(self):
            return self.value

        def fetchval(self):
            return self.value

    cursor = Cursor()
    def one(c, sql, *args):
        c.execute(sql, *args)
        if " FROM crm.Contact WITH" in sql:
            return deepcopy(data.person)
        if "FROM crm_channels2.ExternalIdentity WITH" in sql:
            return deepcopy(next((v for v in data.identities if v["IdentityId"] == args[-1]), None))
        raise AssertionError(sql)

    def rows(c, sql, *args):
        c.execute(sql, *args)
        if "FROM crm.Conversation v LEFT" in sql:
            return deepcopy(data.threads)
        if "FROM crm_channels2.ExternalIdentity WITH" in sql:
            return deepcopy(data.identities)
        if "DISTINCT JSON_VALUE" in sql:
            return deepcopy(data.aliases)
        if "FROM crm_campaign8.Enrollment" in sql:
            return []
        if "FROM crm_access.Setting" in sql:
            return [{"Section": "sf:" + data.flow.replace("-", "")}]
        raise AssertionError(sql)

    monkeypatch.setattr(workspace, "primary", lambda c, p: p)
    monkeypatch.setattr(contact_preference, "blocked", lambda *a: data.opted_out)
    monkeypatch.setattr(life.db, "one", one)
    monkeypatch.setattr(life.db, "rows", rows)
    monkeypatch.setattr(life.db, "replay", lambda *a: (b"fixture-digest", getattr(data, "replay", None)))
    monkeypatch.setattr(life.db, "record_operation", lambda *a: None)
    monkeypatch.setattr(life.db, "audit", lambda *a, **kw: None)
    monkeypatch.setattr(life.records, "get", lambda c, s, kind, key: deepcopy(data.records.get((kind, key))))
    def put(c, s, kind, key, metadata, private, previous=None):
        assert not previous or previous["revision"] == data.records[(kind, key)]["revision"]
        data.records[(kind, key)] = {"revision": (previous["revision"] if previous else 0) + 1,
                                    "metadata": deepcopy(metadata), "private": deepcopy(private)}
    monkeypatch.setattr(life.records, "put", put)
    data.cursor = cursor
    def reviewed():
        result = life.preview(cursor, s, contact, actor)
        actor["RecentAt"] = stamp + timedelta(microseconds=1)
        return life.DeleteContact(operationId=str(uuid4()), review=result["review"], confirmed=True)
    data.reviewed = reviewed
    return data


@pytest.mark.parametrize("value", [False, 1, "true"])
def test_explicit_confirmation_cannot_be_coerced(value):
    with pytest.raises(ValidationError):
        life.DeleteContact(operationId=str(uuid4()), review="x" * 40, confirmed=value)
    with pytest.raises(ValidationError):
        life.RestoreContact(operationId=str(uuid4()), revision=1, confirmed=value)


@pytest.mark.parametrize("role", ["agent", "supervisor", "viewer"])
def test_api_rejects_non_admin_even_with_crm_write(monkeypatch, store, role):
    store.actor["RoleKey"] = role
    monkeypatch.setattr(life, "authorize", lambda *a, **k: store.actor)
    with pytest.raises(HTTPException, match="contact_deletion_admin_required"):
        life.administrator(store.cursor, store.settings)


def test_preexisting_recent_login_does_not_replace_password_after_this_review(store):
    p = life.preview(store.cursor, store.settings, store.contact, store.actor)
    body = life.DeleteContact(operationId=str(uuid4()), review=p["review"], confirmed=True)
    with pytest.raises(HTTPException) as error:
        life.remove(store.cursor, store.settings, store.contact, body, store.actor)
    assert error.value.status_code == 428
    assert not [q for q, _ in store.calls if q.startswith("UPDATE")]


@pytest.mark.parametrize("change", ["signature", "actor", "contact", "expired", "message", "phone", "foreign"])
def test_stale_or_swapped_review_fails_before_mutation(store, change):
    body = store.reviewed()
    contact = store.contact
    if change == "signature":
        body = body.model_copy(update={"review": body.review[:-1] + ("0" if body.review[-1] != "0" else "1")})
    elif change == "actor":
        store.actor["UserId"] = str(uuid4())
    elif change == "contact":
        contact = str(uuid4())
    elif change == "expired":
        store.at += timedelta(minutes=6)
    elif change == "message":
        store.threads[0]["Sequence"] += 1
    elif change == "phone":
        store.person["Phone"] = "573000009876"
    else:
        store.foreign = True
    with pytest.raises(HTTPException):
        life.remove(store.cursor, store.settings, contact, body, store.actor)
    assert not [q for q, _ in store.calls if q.startswith("UPDATE")]


def test_removal_releases_route_and_phone_but_preserves_finance_and_receipts(store):
    result = life.remove(store.cursor, store.settings, store.contact, store.reviewed(), store.actor)
    assert result["deleted"] and result["recoverable"] and result["number_reusable"]
    assert store.person["Phone"] == ""
    assert json.loads(store.person["CustomValues"])[life.MARKER] is True
    assert store.identities[0]["ExternalId"].startswith("deleted:")
    assert store.threads[0]["State"] == "closed" and store.threads[0]["ControlMode"] == "human"
    flow = store.records[("sf", store.flow)]
    assert flow["private"]["order"] == {"id": "ORIGINAL-ORDER"}
    assert flow["private"]["assignment"] == {"id": "ORIGINAL-ASSIGNMENT"}
    assert flow["private"]["agent_permission"]["enabled"] is False
    assert len([k for k in store.records if k[0] == "cr"]) == 2  # number and authenticated alias
    writes = [q for q, _ in store.calls if q.startswith("UPDATE")]
    assert not any("DELETE " in q or "crm.Message SET" in q or "ExternalMessage SET" in q for q in writes)
    queue = next(q for q in writes if q.startswith("UPDATE crm_channels2.SendJob"))
    assert "State='queued'" in queue and "uncertain" not in queue


@pytest.mark.parametrize("kind", ["sending", "finance"])
def test_active_transport_or_unreconciled_finance_blocks_deletion(store, kind):
    body = store.reviewed()
    store.sending = kind == "sending"
    if kind == "finance":
        store.records[("sf", store.flow)]["private"]["pending"] = "original-operation"
    with pytest.raises(HTTPException):
        life.remove(store.cursor, store.settings, store.contact, body, store.actor)
    assert not [q for q, _ in store.calls if q.startswith("UPDATE")]


def test_no_contact_is_hidden_without_releasing_number_or_erasing_optout(store):
    store.opted_out = True
    original = store.identities[0]["ExternalId"]
    result = life.remove(store.cursor, store.settings, store.contact, store.reviewed(), store.actor)
    assert not result["number_reusable"]
    assert store.person["Phone"] == original and store.identities[0]["ExternalId"] == original
    assert store.opted_out
    assert not any("Consent" in q for q, _ in store.calls)


def test_same_command_does_not_delete_twice_even_after_old_review_expires(store):
    body = store.reviewed()
    result = life.remove(store.cursor, store.settings, store.contact, body, store.actor)
    store.replay = result
    store.at += timedelta(hours=1)
    calls = len(store.calls)
    assert life.remove(store.cursor, store.settings, store.contact, body, store.actor) == result
    assert len(store.calls) == calls


def test_restore_returns_original_identity_without_reactivating_ai_or_finance(store):
    life.remove(store.cursor, store.settings, store.contact, store.reviewed(), store.actor)
    body = life.RestoreContact(operationId=str(uuid4()), revision=1, confirmed=True)
    assert life.restore(store.cursor, store.settings, store.contact, body, store.actor)["restored"]
    assert store.person["Phone"] == "573000001234" and json.loads(store.person["CustomValues"]) == {}
    assert store.identities[0]["ExternalId"] == "573000001234"
    assert store.threads[0]["State"] == "closed" and store.threads[0]["ControlMode"] == "human"
    assert not store.records[("sf", store.flow)]["private"]["agent_permission"]["enabled"]


def test_restoration_never_merges_a_new_contact_using_same_number(store):
    life.remove(store.cursor, store.settings, store.contact, store.reviewed(), store.actor)
    store.occupied = True
    store.calls.clear()
    with pytest.raises(HTTPException, match="contact_restore_number_in_use"):
        life.restore(store.cursor, store.settings, store.contact,
                     life.RestoreContact(operationId=str(uuid4()), revision=1, confirmed=True), store.actor)
    assert not [q for q, _ in store.calls if q.startswith("UPDATE")]


def test_delayed_events_and_aliases_use_old_thread_while_fresh_input_can_create_new(store):
    life.remove(store.cursor, store.settings, store.contact, store.reviewed(), store.actor)
    for alias in ("573000001234", "scoped-fixture"):
        old = life.retired_identity(store.cursor, store.settings, store.integration, alias, store.at - timedelta(seconds=1))
        assert old["ConversationId"] == store.conversation
        assert life.retired_identity(store.cursor, store.settings, store.integration, alias, store.at + timedelta(seconds=1)) is None
        assert life.retired_identity(store.cursor, store.settings, str(uuid4()), alias, store.at) is None


def test_deployed_routes_are_registered_and_require_admin(monkeypatch, store):
    from contextlib import nullcontext
    app = FastAPI()
    life.install(app, store.settings)
    monkeypatch.setattr(life, "transaction", lambda *a, **k: nullcontext(store.cursor))
    monkeypatch.setattr(life, "authorize", lambda *a, **k: store.actor)
    store.actor["RoleKey"] = "agent"
    with TestClient(app) as client:
        for path in (f"/clients/{store.contact}/deletion-review", f"/clients/{store.contact}/delete"):
            body = {} if path.endswith("review") else {"operationId": str(uuid4()), "review": "x" * 40, "confirmed": True}
            reply = client.post("/api/institution/workspace" + path, json=body)
            assert reply.status_code == 403 and reply.json()["detail"] == "contact_deletion_admin_required"


@pytest.mark.parametrize("delayed", [False, True])
def test_real_ingress_after_deletion_separates_fresh_chat_from_delayed_input(monkeypatch, store, delayed):
    from app.institutional import channel_events, channel_media, automatic_optout, comment_private, whatsapp_gemini
    life.remove(store.cursor, store.settings, store.contact, store.reviewed(), store.actor)
    new_contact, new_conversation = str(uuid4()), str(uuid4())
    scheduled, created = [], []
    def create(c, s, item, name, **kw):
        created.append(kw)
        return new_contact, new_conversation
    def lookup(c, sql, *args):
        c.execute(sql, *args)
        assert "ExternalIdentity" in sql
        return next((v for v in store.identities if v["ExternalId"] == args[-1]), None)
    monkeypatch.setattr(channel_events, "one", lookup)
    monkeypatch.setattr(channel_events, "create_contact", create)
    monkeypatch.setattr(channel_events, "message_time", lambda *a: (store.at + timedelta(seconds=-1 if delayed else 1)).replace(tzinfo=None))
    monkeypatch.setattr(channel_media, "register_incoming", lambda *a: None)
    monkeypatch.setattr(comment_private, "incoming_source", lambda *a: None)
    monkeypatch.setattr(automatic_optout, "receive", lambda *a: False)
    monkeypatch.setattr(whatsapp_gemini, "schedule", lambda c, s, item, linked, msg, **kw: scheduled.append(linked.copy()))
    store.settings.ticket["version"] = "fixture"
    channel_events.incoming(store.cursor, store.settings, {"Channel": "whatsapp", "IntegrationId": store.integration},
        {"author": "573000001234", "external": "new-provider-message", "text": "Hola, quiero PRE-ICFES", "provider": {"type": "text"}})
    assert len(store.messages) == 1
    if delayed:
        assert not created and not scheduled
        assert store.messages[0]["conversation"] == store.conversation
    else:
        assert created == [{"phone": "573000001234", "control_mode": "ai"}]
        assert len(scheduled) == 1 and scheduled[0]["ContactId"] == new_contact
        assert store.messages[0]["conversation"] == new_conversation != store.conversation
    assert store.records[("sf", store.flow)]["private"]["order"] == {"id": "ORIGINAL-ORDER"}


def test_repeated_number_reuse_keeps_each_older_generation_in_its_original_thread(store):
    life.remove(store.cursor, store.settings, store.contact, store.reviewed(), store.actor)
    key = life.route_key(store.settings, store.integration, "573000001234")
    route = store.records[("cr", key)]
    second_id = str(uuid4())
    second_conversation = str(uuid4())
    store.identities.append({"IdentityId": second_id, "ConversationId": second_conversation})
    route["private"]["history"].append({"identity": second_id, "contact": str(uuid4()),
                                         "deleted_at": (store.at + timedelta(days=1)).isoformat()})
    first = life.retired_identity(store.cursor, store.settings, store.integration, "573000001234", store.at - timedelta(seconds=1))
    second = life.retired_identity(store.cursor, store.settings, store.integration, "573000001234", store.at + timedelta(hours=1))
    assert first["ConversationId"] == store.conversation
    assert second["ConversationId"] == second_conversation


@pytest.mark.parametrize("released", [True, False])
def test_authenticated_whatsapp_alias_sql_excludes_retired_routes_but_preserves_optout(released):
    import sqlite3
    from app.institutional.whatsapp_aliases import matches
    with sqlite3.connect(":memory:") as connection:
        for schema in ("crm", "crm_channels2", "crm_workspace"):
            connection.execute(f"ATTACH DATABASE ':memory:' AS {schema}")
        def json_value(raw, path):
            value = json.loads(raw).get(path[2:])
            return "true" if value is True else "false" if value is False else value
        connection.create_function("JSON_VALUE", 2, json_value)
        connection.executescript("""
            CREATE TABLE crm.Contact(ContactId TEXT, CustomValues TEXT);
            CREATE TABLE crm.Conversation(ConversationId TEXT, ContactId TEXT, State TEXT, ControlMode TEXT);
            CREATE TABLE crm_workspace.Merge(SourceContactId TEXT, TargetContactId TEXT, Active INT);
            CREATE TABLE crm_channels2.ExternalIdentity(InstitutionId TEXT, IntegrationId TEXT, IdentityId TEXT, ExternalId TEXT, ContactId TEXT, ConversationId TEXT);
            CREATE TABLE crm_channels2.MessageRoute(InstitutionId TEXT, IntegrationId TEXT, IdentityId TEXT, MessageId TEXT);
            CREATE TABLE crm_channels2.ExternalMessage(InstitutionId TEXT, IntegrationId TEXT, MessageId TEXT, Payload TEXT);
            INSERT INTO crm.Contact VALUES('old-contact','{"_rinovaDeleted":true}');
            INSERT INTO crm.Conversation VALUES('old-chat','old-contact','closed','human');
            INSERT INTO crm_channels2.MessageRoute VALUES('inst','account','old-identity','old-message');
            INSERT INTO crm_channels2.ExternalMessage VALUES('inst','account','old-message','{"whatsappUserId":"scoped-user","whatsappPhone":"573000001234"}');
        """)
        connection.execute("INSERT INTO crm_channels2.ExternalIdentity VALUES('inst','account','old-identity',?,'old-contact','old-chat')",
                           ("deleted:old-identity" if released else "573000001234",))
        class Cursor:
            def execute(self, sql, *params):
                self.result = connection.execute(sql.replace("SELECT TOP(101)", "SELECT"), params)
                self.description = self.result.description
                return self
            def fetchall(self):
                return self.result.fetchall()
        found = matches(Cursor(), "inst", "account", {"author": "scoped-user", "whatsapp_user_id": "scoped-user"})
        assert bool(found) is not released
        if found:
            assert found[0]["ContactId"] == "old-contact" and found[0]["ControlMode"] == "human"
