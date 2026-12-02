import json
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.institutional import (
    channel_events,
    channel_oauth,
    channel_provider,
    meta_history,
)
from app.institutional import whatsapp_coexistence as coex
from app.modules.channels import providers


def item():
    return {
        "Channel": "whatsapp",
        "Provider": "meta",
        "IssuerProfile": "meta_whatsapp",
        "ApiVersion": "v27.0",
        "ClientId": "999",
        "ExternalAccountId": "123",
        "ParentExternalId": "890",
        "IntegrationId": str(uuid4()),
    }


def payload(field, content):
    return {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "id": "890",
                "changes": [
                    {
                        "field": field,
                        "value": {
                            "messaging_product": "whatsapp",
                            "metadata": {
                                "phone_number_id": "123",
                                "display_phone_number": "15555550100",
                            },
                            **content,
                        },
                    }
                ],
            }
        ],
    }


def raw_message(**changes):
    return {
        "id": "wamid.synthetic",
        "from": "15555550100",
        "to": "15555550101",
        "timestamp": "1795000000",
        "type": "text",
        "text": {"body": "Consulta sintética"},
        **changes,
    }


@pytest.mark.parametrize(
    "on_app,platform,active",
    [
        (True, "CLOUD_API", True),
        (True, "NOT_APPLICABLE", False),
        (False, "CLOUD_API", False),
    ],
)
def test_diagnostic_distinguishes_registration_from_token_validity(
    monkeypatch, on_app, platform, active
):
    calls = []

    def request(adapter, method, path, **kwargs):
        calls.append((method, path, kwargs))
        return {"id": "123", "is_on_biz_app": on_app, "platform_type": platform}

    monkeypatch.setattr(providers, "request", request)
    result = channel_provider.call_provider({}, "coexistence", item())
    assert result["coexistence"]["active"] is active
    assert calls == [("GET", "123", {"params": {"fields": coex.FIELDS}})]


@pytest.mark.parametrize(
    "response",
    [
        {"id": "other", "is_on_biz_app": False, "platform_type": "CLOUD_API"},
        {"id": "123", "platform_type": "CLOUD_API"},
        {"id": "123", "is_on_biz_app": "false", "platform_type": "CLOUD_API"},
        {"id": "123", "is_on_biz_app": True, "platform_type": "UNKNOWN"},
        {"id": "123", "is_on_biz_app": True, "platform_type": "CLOUD_API"},
        {"id": "123", "is_on_biz_app": True, "platform_type": "NOT_APPLICABLE"},
    ],
)
def test_conventional_registration_never_posts_for_app_numbers_or_unknown_status(
    monkeypatch, response
):
    calls = []

    def request(_adapter, method, path, **_kwargs):
        calls.append((method, path))
        assert method == "GET"
        return response

    monkeypatch.setattr(providers, "request", request)
    with pytest.raises(providers.ProviderFailure):
        channel_provider.call_provider({}, "register", item(), "123456")
    assert calls == [("GET", "123")]


def test_conventional_registration_remains_available_off_business_app(monkeypatch):
    calls = []

    def request(_adapter, method, path, data=None, **_kwargs):
        calls.append((method, path))
        if method == "GET":
            return {"id": "123", "is_on_biz_app": False, "platform_type": "CLOUD_API"}
        assert data == {"messaging_product": "whatsapp", "pin": "123456"}
        return {"success": True}

    monkeypatch.setattr(providers, "request", request)
    assert channel_provider.call_provider({}, "register", item(), "123456")["success"]
    assert calls == [("GET", "123"), ("POST", "123/register")]


@pytest.mark.parametrize(
    "on_app,platform",
    [(True, "CLOUD_API"), (True, "NOT_APPLICABLE"), (False, "CLOUD_API")],
)
def test_embedded_exchange_checks_actual_saved_phone_and_app_binding(
    monkeypatch, on_app, platform
):
    calls = []

    def request(method, url, *, params=None, headers=None):
        calls.append(url)
        if url.endswith("/oauth/access_token"):
            assert "redirect_uri" not in params
            return {"access_token": "synthetic-access"}
        if url.endswith("/890/phone_numbers"):
            return {"data": [{"id": "123", "display_phone_number": "+15555550100"}]}
        if url.endswith("/123"):
            return {"id": "123", "is_on_biz_app": on_app, "platform_type": platform}
        assert url.endswith("/debug_token")
        return {"data": {"is_valid": True, "app_id": "999"}}

    monkeypatch.setattr(channel_oauth, "http_json", request)
    if on_app and platform == "CLOUD_API":
        result = channel_oauth.exchange(
            {**item(), "Coexistence": True},
            "synthetic-secret",
            "code",
            "https://crm.example/hooks/oauth/test",
            None,
        )
        assert len(result["assets"]) == 1 and result["assets"][0]["id"] == "123"
    else:
        with pytest.raises(
            providers.ProviderFailure, match="whatsapp_coexistence_not_ready"
        ):
            channel_oauth.exchange(
                {**item(), "Coexistence": True},
                "synthetic-secret",
                "code",
                "https://crm.example/hooks/oauth/test",
                None,
            )
    assert not any("/register" in v for v in calls)


def test_app_echo_is_outgoing_and_isolated_by_phone_and_waba(monkeypatch):
    effect = channel_events.normalize(
        "meta", payload("smb_message_echoes", {"message_echoes": [raw_message()]})
    )[0]
    assert effect["kind"] == "wa_app_echo" and effect["author"] == "15555550101"
    assert effect["normalizer_version"] == 4
    seen = []
    monkeypatch.setattr(
        meta_history, "project", lambda *args, **kwargs: seen.append((args, kwargs))
    )
    coex.project(None, None, item(), effect)
    assert seen[0][1]["direction"] == "outgoing"
    assert seen[0][1]["whatsapp_effect"] == effect
    for wrong in ({"ExternalAccountId": "456"}, {"ParentExternalId": "891"}):
        with pytest.raises(HTTPException, match="whatsapp_coexistence_asset_mismatch"):
            coex.project(None, None, {**item(), **wrong}, effect)
    assert len(seen) == 1


def test_history_preserves_both_directions_and_explicit_decline(monkeypatch):
    incoming = raw_message(id="wamid.in", **{"from": "15555550101"})
    incoming.pop("to")
    document = payload(
        "history",
        {
            "history": [
                {
                    "metadata": {"phase": 0, "chunk_order": 1, "progress": 100},
                    "threads": [
                        {"id": "15555550101", "messages": [raw_message(), incoming]}
                    ],
                }
            ]
        },
    )
    effects = channel_events.normalize("meta", document)
    assert [e["kind"] for e in effects] == [
        "wa_sync_status",
        "wa_history_out",
        "wa_history_in",
    ]
    assert effects[0]["provider"]["progress"] == 100
    calls = []
    monkeypatch.setattr(
        meta_history, "project", lambda *args, **kw: calls.append((args, kw))
    )
    for effect in effects:
        coex.project(None, None, item(), effect)
    assert [v[1]["direction"] for v in calls] == ["outgoing", "incoming"]
    declined = channel_events.normalize(
        "meta", payload("history", {"history": [{"errors": [{"code": 2593109}]}]})
    )
    assert declined[0]["provider"]["status"] == "declined"
    coex.project(None, None, item(), declined[0])
    assert len(calls) == 2


def test_legacy_replay_keeps_original_subevent_index_when_coexistence_is_present():
    document = payload("smb_message_echoes", {"message_echoes": [raw_message()]})
    document["entry"][0]["changes"].extend(
        payload("messages", {"messages": [raw_message(**{"from": "15555550101"})]})[
            "entry"
        ][0]["changes"]
    )
    modern = channel_events.normalize("meta", document)
    legacy = channel_events.normalize("meta", document, whatsapp_coexistence=False)
    assert [e["kind"] for e in modern] == ["wa_app_echo", "message"]
    assert all(e["normalizer_version"] == 4 for e in modern)
    assert len(legacy) == 1 and legacy[0]["kind"] == "message"
    assert legacy[0]["normalizer_version"] == 1


@pytest.mark.parametrize("direction", ["incoming", "outgoing"])
def test_passive_history_is_idempotent_and_cannot_schedule_ai_or_open_reply_window(
    monkeypatch, direction
):
    from app.institutional import contact_lifecycle
    monkeypatch.setattr(contact_lifecycle, "retired_identity", lambda *a: None)
    settings = SimpleNamespace(ticket={"context": [[1, str(uuid4())]]})
    account = item()
    statements = []
    stored = []
    linked = {
        "IdentityId": str(uuid4()),
        "ConversationId": str(uuid4()),
        "ContactId": str(uuid4()),
    }

    class Cursor:
        def execute(self, sql, *params):
            assert sql.count("?") == len(params)
            statements.append((sql, params))
            if sql.startswith("INSERT crm_channels2.ExternalMessage"):
                stored.append(True)
            return self

        def fetchone(self):
            return None

    def one(_c, sql, *_):
        if "ExternalMessage" in sql:
            return {"MessageId": "old"} if stored else None
        return linked

    monkeypatch.setattr(meta_history.db, "one", one)
    effect = {
        "kind": "wa_history_in" if direction == "incoming" else "wa_history_out",
        "provider": {},
    }
    for expected in (True, False):
        assert (
            meta_history.project(
                Cursor(),
                settings,
                account,
                "15555550101",
                "wamid.synthetic",
                "Historial sintético",
                datetime.now(timezone.utc).isoformat(),
                whatsapp_effect=effect,
                direction=direction,
            )
            is expected
        )
    assert (
        len([sql for sql, _ in statements if sql.startswith("INSERT crm.Message")]) == 1
    )
    assert not any(
        "LastIncomingAt" in sql
        or "Unread=" in sql
        or "SendJob" in sql
        and sql.startswith("INSERT")
        for sql, _ in statements
    )
    metadata = json.loads(
        next(
            params[-1]
            for sql, params in statements
            if sql.startswith("INSERT crm_channels2.ExternalMessage")
        )
    )
    assert metadata["coexistence"] is True and metadata["source"] == effect["kind"]


@pytest.mark.parametrize("sync_type", ["history", "smb_app_state_sync"])
def test_sync_acceptance_keeps_request_id_and_never_implies_history_consent(
    monkeypatch, sync_type
):
    seen = []

    def request(_adapter, method, path, data):
        seen.append((method, path, data))
        return {"request_id": "synthetic-request"}

    monkeypatch.setattr(providers, "request", request)
    result = coex.synchronize({}, item(), {"active": True}, sync_type)
    assert result == {"success": True, "request_id": "synthetic-request"}
    assert seen == [
        (
            "POST",
            "123/smb_app_data",
            {"messaging_product": "whatsapp", "sync_type": sync_type},
        )
    ]
    with pytest.raises(providers.ProviderFailure):
        coex.synchronize({}, item(), {"active": False}, sync_type)
    assert len(seen) == 1


def test_unconfirmed_history_request_is_uncertain_not_retryable_success(monkeypatch):
    monkeypatch.setattr(providers, "request", lambda *_args, **_kw: {"success": True})
    with pytest.raises(providers.ProviderFailure) as caught:
        coex.synchronize({}, item(), {"active": True}, "history")
    assert caught.value.uncertain


def test_imported_timeline_pagination_orders_by_date_including_late_old_messages():
    import sqlite3

    from app.institutional.postgres_dialect import postgres_sql
    from app.institutional.workspace import MESSAGE_TIMELINE_SQL

    c = sqlite3.connect(":memory:")
    c.execute("ATTACH DATABASE ':memory:' AS rinovaplus_crm")
    c.execute(
        "CREATE TABLE rinovaplus_crm.messages(messageid TEXT, body TEXT, "
        "direction TEXT, createdat TEXT, sequence INTEGER, conversationid TEXT)"
    )
    c.executemany(
        "INSERT INTO rinovaplus_crm.messages VALUES(?,?,'incoming',?,?,'conversation')",
        [
            ("old", "old", "2026-01-01", 1),
            ("live", "live", "2026-12-01", 2),
            ("import", "import", "2026-06-01", 3),
            ("tie", "tie", "2026-12-01", 4),
        ],
    )
    sql = (
        postgres_sql(MESSAGE_TIMELINE_SQL, {"crm.Message": "history_test.messages"})
        .replace("%s", "?")
        .replace("(m.Sequence)::text", "CAST(m.Sequence AS TEXT)")
    )
    assert [v[0] for v in c.execute(sql, (None, "conversation", None))] == [
        "tie",
        "live",
        "import",
        "old",
    ]
    assert [v[0] for v in c.execute(sql, (2, "conversation", 2))] == ["import", "old"]
    assert [v[0] for v in c.execute(sql, (4, "conversation", 4))] == [
        "live",
        "import",
        "old",
    ]
    assert list(c.execute(sql, (4, "other-conversation", 4))) == []


def test_history_authorization_is_bound_to_original_number_and_waba():
    settings = SimpleNamespace(ticket={"context": [[1, str(uuid4())]]})
    account = item()
    seen = []

    class Cursor:
        def execute(self, sql, *params):
            assert sql.count("?") == len(params)
            assert (
                "$.phone_id" in sql and "$.waba_id" in sql and "DATEADD(hour,-24" in sql
            )
            seen.append(params)
            return self

        def fetchone(self):
            return (str(uuid4()),)

    assert coex.recent_onboarding(Cursor(), settings, account)
    assert seen[0][-3:] == (account["IntegrationId"], "123", "890")


def test_history_media_callback_uses_existing_owned_message_route(monkeypatch):
    from app.institutional import channel_media, db

    effect = channel_events.normalize(
        "meta",
        payload(
            "history",
            {"messages": [raw_message(type="image", image={"id": "synthetic-media"})]},
        ),
    )[0]
    assert effect["kind"] == "wa_history_media"
    linked = {
        "MessageId": str(uuid4()),
        "IdentityId": str(uuid4()),
        "ConversationId": str(uuid4()),
    }
    monkeypatch.setattr(db, "one", lambda *_: linked)
    stored = []
    monkeypatch.setattr(
        channel_media, "register_incoming", lambda *args: stored.append(args)
    )

    class Cursor:
        def execute(self, *_):
            return self

        def fetchone(self):
            return None

    settings = SimpleNamespace(ticket={"context": [[1, str(uuid4())]]})
    coex.project(Cursor(), settings, item(), effect)
    assert len(stored) == 1 and stored[0][-1] == linked["MessageId"]
    monkeypatch.setattr(db, "one", lambda *_: None)
    with pytest.raises(
        HTTPException, match="whatsapp_history_media_waiting_for_message"
    ):
        coex.project(Cursor(), settings, item(), effect)
    assert len(stored) == 1


@pytest.mark.parametrize("scope", ["owned", "other_account", "other_institution"])
def test_history_media_lookup_executes_against_actual_route_columns(monkeypatch, scope):
    import sqlite3
    from app.institutional import channel_media

    account = item()
    institution, message, identity, conversation = [str(uuid4()) for _ in range(4)]
    settings = SimpleNamespace(ticket={"context": [[1, institution]]})
    database = sqlite3.connect(":memory:")
    for schema in ("crm", "crm_channels2", "crm_channels4"):
        database.execute(f"ATTACH DATABASE ':memory:' AS {schema}")
    database.execute("CREATE TABLE crm.Message(MessageId TEXT,ConversationId TEXT)")
    database.execute("CREATE TABLE crm.Conversation(ConversationId TEXT)")
    database.execute("CREATE TABLE crm_channels2.MessageRoute(InstitutionId TEXT,IntegrationId TEXT,MessageId TEXT,IdentityId TEXT)")
    database.execute("CREATE TABLE crm_channels2.ExternalMessage(InstitutionId TEXT,IntegrationId TEXT,MessageId TEXT,ExternalId TEXT)")
    database.execute("CREATE TABLE crm_channels4.MediaAsset(InstitutionId TEXT,MessageId TEXT)")
    database.execute("INSERT INTO crm.Message VALUES(?,?)", (message, conversation))
    database.execute("INSERT INTO crm.Conversation VALUES(?)", (conversation,))
    inst = str(uuid4()) if scope == "other_institution" else institution
    integration = str(uuid4()) if scope == "other_account" else account["IntegrationId"]
    database.execute("INSERT INTO crm_channels2.MessageRoute VALUES(?,?,?,?)", (inst, integration, message, identity))
    effect = channel_events.normalize("meta", payload("history", {
        "messages": [raw_message(type="image", image={"id": "synthetic-media"})],
    }))[0]
    database.execute("INSERT INTO crm_channels2.ExternalMessage VALUES(?,?,?,?)", (inst, integration, message, effect["external"]))

    class Cursor:
        def execute(self, sql, *params):
            self.cursor = database.execute(sql, params)
            self.description = self.cursor.description
            return self

        def fetchone(self):
            return self.cursor.fetchone()

    stored = []
    monkeypatch.setattr(channel_media, "register_incoming", lambda *a: stored.append(a))
    if scope == "owned":
        coex.project(Cursor(), settings, account, effect)
        assert len(stored) == 1
        assert stored[0][-2] == {"MessageId": message, "IdentityId": identity, "ConversationId": conversation}
    else:
        with pytest.raises(HTTPException, match="whatsapp_history_media_waiting_for_message"):
            coex.project(Cursor(), settings, account, effect)
        assert stored == []
    database.close()


@pytest.mark.parametrize("outcome", ["confirmed", "uncertain", "failed"])
def test_sync_fence_survives_unknown_effects_and_allows_only_definite_rejection_retry(
    monkeypatch, outcome
):
    from contextlib import nullcontext

    from app.institutional.channel_provider import ProviderAction, ProviderOperations

    inst, actor, application, onboarding, secret = [str(uuid4()) for _ in range(5)]
    settings = SimpleNamespace(
        ticket={"context": [[1, inst]], "identity": {"database": "synthetic"}},
        deployment_transport=True,
        review={"session_token": "synthetic-session"},
    )
    account = {
        **item(),
        "ApplicationId": application,
        "ApplicationVersion": bytes(8),
        "RowVersion": bytes(8),
        "ApplicationState": "active",
        "RequestedStatus": "connected",
        "VerifiedStatus": "verified",
    }
    operations = {}
    calls = []

    class Cursor:
        result = None

        def execute(self, sql, *params):
            assert sql.count("?") == len(params)
            self.result = None
            if sql.startswith("INSERT crm_channels2.ProviderOperation"):
                _, op, app, integration, user, action, digest, *_ = params
                operations[op] = {
                    "IntegrationId": integration,
                    "Action": action,
                    "ActorRef": user,
                    "RequestDigest": digest,
                    "ApplicationId": app,
                    "Status": "running",
                    "ResultCode": None,
                    "ResultMetadata": "{}",
                }
            elif "SET ResultMetadata=?" in sql:
                operations[params[-1]]["ResultMetadata"] = params[0]
            elif "SET Status=?,ResultCo" in sql:
                row = operations[params[-1]]
                row.update(
                    Status=params[0], ResultCode=params[1], ResultMetadata=params[2]
                )
            elif "Status<>'failed'" in sql:
                self.result = next(
                    (
                        (1,)
                        for row in operations.values()
                        if row["Status"] != "failed"
                        and json.loads(row["ResultMetadata"]).get("onboarding_id")
                        == params[-1]
                    ),
                    None,
                )
            return self

        def fetchone(self):
            return self.result

    c = Cursor()
    monkeypatch.setattr(
        channel_provider, "transaction", lambda *_args, **_kw: nullcontext(c)
    )
    monkeypatch.setattr(
        channel_provider, "authorize", lambda *_args, **_kw: {"UserId": actor}
    )
    monkeypatch.setattr(
        channel_provider,
        "configuration",
        lambda *_: {"ModuleEnabled": True, "IngressEnabled": True},
    )
    monkeypatch.setattr(channel_provider, "account", lambda *_: account)
    monkeypatch.setattr(
        channel_provider, "one", lambda _c, _sql, *params: operations.get(params[-1])
    )
    monkeypatch.setattr(
        channel_provider,
        "provider_account",
        lambda *_args, **_kw: ({}, {"SecretId": secret}),
    )
    monkeypatch.setattr(
        channel_provider, "get", lambda *_: ("synthetic-token", {"SecretId": secret})
    )
    monkeypatch.setattr(
        channel_provider,
        "endpoint",
        lambda *_: ({"active": True, "challenge_verified_at": "2026-12-01"}, {}),
    )
    monkeypatch.setattr(coex, "recent_onboarding", lambda *_: onboarding)

    def transport(*_):
        calls.append(True)
        if outcome != "confirmed":
            raise providers.ProviderFailure(
                "synthetic-rejection", uncertain=outcome == "uncertain"
            )
        return {"success": True, "request_id": "synthetic-request"}

    service = ProviderOperations(settings, transport)
    first = ProviderAction(operation_id=str(uuid4()), row_version=bytes(8).hex())
    assert (
        service.perform(
            {"token": "synthetic"},
            account["IntegrationId"],
            "coexistence_history",
            first,
        )["status"]
        == outcome
    )
    # Replaying the same intent never performs IO again, including definite failures.
    service.perform(
        {"token": "synthetic"}, account["IntegrationId"], "coexistence_history", first
    )
    assert len(calls) == 1
    other = ProviderAction(operation_id=str(uuid4()), row_version=bytes(8).hex())
    if outcome == "failed":
        service.perform(
            {"token": "synthetic"},
            account["IntegrationId"],
            "coexistence_history",
            other,
        )
        assert len(calls) == 2
    else:
        with pytest.raises(
            HTTPException, match="whatsapp_coexistence_sync_already_requested"
        ):
            service.perform(
                {"token": "synthetic"},
                account["IntegrationId"],
                "coexistence_history",
                other,
            )
        assert len(calls) == 1
    assert all(
        json.loads(row["ResultMetadata"])["phone_id"] == "123"
        for row in operations.values()
    )


@pytest.mark.parametrize("days", [0, 60, -1])
def test_embedded_token_expiry_uses_meta_observation_including_no_scheduled_expiry(
    monkeypatch, days
):
    epoch = int(datetime.now(timezone.utc).timestamp())
    expiry = 0 if days == 0 else epoch + days * 86400

    def request(_method, url, **_kwargs):
        if url.endswith("/oauth/access_token"):
            return {"access_token": "synthetic-access"}
        if url.endswith("/890/phone_numbers"):
            return {"data": [{"id": "123", "display_phone_number": "+15555550100"}]}
        if url.endswith("/123"):
            return {"id": "123", "is_on_biz_app": True, "platform_type": "CLOUD_API"}
        assert url.endswith("/debug_token")
        return {"data": {"is_valid": True, "app_id": "999", "expires_at": expiry}}

    monkeypatch.setattr(channel_oauth, "http_json", request)
    if days < 0:
        with pytest.raises(
            providers.ProviderFailure, match="token_application_mismatch_or_invalid"
        ):
            channel_oauth.exchange(
                {**item(), "Coexistence": True},
                "synthetic-secret",
                "code",
                "https://crm.example",
                None,
            )
    else:
        result = channel_oauth.exchange(
            {**item(), "Coexistence": True},
            "synthetic-secret",
            "code",
            "https://crm.example",
            None,
        )
        if days == 0:
            assert result["expires_in"] is None
        else:
            assert 60 * 86400 - 5 <= result["expires_in"] <= 60 * 86400
