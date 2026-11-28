from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pglast import parse_sql

from app.institutional import whatsapp_aliases as aliases
from app.institutional import channel_recovery
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


def identity(**extra):
    return {"IdentityId": str(uuid4()), "ContactId": "person", "ConversationId": "thread",
            "ExternalId": "573009991234", **extra}


def test_same_thread_aliases_choose_exact_sender_without_merging_or_reassigning():
    phone = identity()
    scoped = identity(ExternalId="scoped-id")
    rows = [phone.copy(), scoped.copy()]
    assert aliases.select(rows, scoped, phone["ExternalId"]) == phone
    assert aliases.select(rows, phone, "scoped-id") == scoped
    assert rows == [phone, scoped]


@pytest.mark.parametrize("change", [{"ContactId": "other"}, {"ConversationId": "other"}])
def test_distinct_people_or_threads_remain_quarantined(change):
    with pytest.raises(HTTPException, match="provider_whatsapp_identity_conflict"):
        aliases.select([identity(), identity(**change)], None, "sender")


def test_hidden_third_context_and_unbounded_alias_set_never_silently_choose():
    with pytest.raises(HTTPException, match="provider_whatsapp_identity_conflict"):
        aliases.select([identity(), identity(), identity(ContactId="third")], None, "sender")
    with pytest.raises(HTTPException, match="provider_whatsapp_identity_conflict"):
        aliases.select([identity()] * 101, None, "sender")


def test_exact_link_cannot_be_overwritten_by_an_inconsistent_alias_result():
    with pytest.raises(HTTPException, match="provider_whatsapp_identity_conflict"):
        aliases.select([identity()], identity(ContactId="other"), "sender")
    linked = identity()
    assert aliases.select([], linked, "sender") is linked


def test_query_binds_account_and_institution_for_direct_and_historical_matches(monkeypatch):
    calls = []
    monkeypatch.setattr(aliases, "rows", lambda *args: calls.append(args) or [])
    effect = {"author": "573009991234", "whatsapp_user_id": "scoped-id"}
    assert aliases.matches(object(), "institution", "account", effect) == []
    _, sql, *params = calls[0]
    assert params == ["institution", "account", effect["author"], "scoped-id", "scoped-id", effect["author"]]
    assert sql.count("?") == len(params)
    assert "TOP(101)" in sql
    assert "r.InstitutionId=i.InstitutionId" in sql and "r.IntegrationId=i.IntegrationId" in sql
    parse_sql(postgres_sql(sql, layout()["tables"]).replace("%s", "NULL"))


def test_recovery_preview_requires_inbox_permission_and_never_changes_a_link(monkeypatch):
    monkeypatch.setattr(aliases, "matches", lambda *_: pytest.fail("Unauthorized identity lookup"))
    stored = {"LastErrorCode": "provider_whatsapp_identity_conflict", "Payload": '{}'}
    assert channel_recovery.identity_review(object(), object(), {}, stored, False) is None
    values = [identity(), identity(ExternalId="scoped-id")]
    monkeypatch.setattr(aliases, "matches", lambda *_: values)
    monkeypatch.setattr(channel_recovery, "one", lambda *_: {"Name": "Fixture person"})
    settings = SimpleNamespace(ticket={"context": [[1, str(uuid4())]]})
    result = channel_recovery.identity_review(object(), settings, {"IntegrationId": "account"}, stored, True)
    assert result == {"provider_name": "", "context_count": 1, "aliases_limit_exceeded": False,
                      "same_thread": True, "candidates": [{"name": "Fixture person", "conversation_id": "thread"}]}
