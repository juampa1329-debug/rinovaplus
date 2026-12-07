from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from contextlib import nullcontext
from uuid import uuid4

import pytest

from app.institutional import followup_census as census

NOW = datetime(2026, 12, 7, 18, tzinfo=timezone.utc)


def conversation(**changes):
    return dict(stage="Seguimiento", human=False, no_contact=False, contact_type="Preinscrito",
                incoming_at=NOW - timedelta(days=2), outgoing_at=NOW - timedelta(hours=10),
                progress={}, **changes)


@pytest.mark.parametrize("hours,expected", [(1, 8), (8, 8), (35, 8), (36, 36), (59, 36), (60, 60), (120, 60)])
def test_thresholds_are_absolute_from_last_confirmed_output(hours, expected):
    value = conversation()
    value["outgoing_at"] = NOW - timedelta(hours=hours)
    value["incoming_at"] = NOW - timedelta(days=10)
    group, milestone = census.classify(value, NOW)
    assert group == "awaiting_reply"
    assert milestone["hours"] == expected
    assert census.moment(milestone["due_at"]) == value["outgoing_at"] + timedelta(hours=expected)


def test_customer_answer_needs_service_instead_of_a_silence_reminder():
    value = conversation()
    value.update(incoming_at=NOW - timedelta(minutes=1), progress={"state": "interest_confirmed"})
    assert census.classify(value, NOW) == ("reply_pending", None)


def test_message_sequence_breaks_equal_timestamp_ties():
    value = conversation()
    value.update(incoming_at=NOW, outgoing_at=NOW, incoming_sequence=20, outgoing_sequence=19)
    assert census.classify(value, NOW) == ("reply_pending", None)


@pytest.mark.parametrize("changes,group", [
    ({"no_contact": True}, "excluded"),
    ({"stage": "Matriculado"}, "excluded"),
    ({"stage": "Cerrado sin matrícula"}, "excluded"),
    ({"human": True}, "human"),
    ({"contact_type": "Estudiante actual (declarado) · trámite administrativo"}, "student_service"),
    ({"pending_delivery": "uncertain"}, "delivery_review"),
    ({"progress": {"state": "payment_reported"}}, "progress_followup"),
    ({"progress": {"state": "form_sent"}}, "progress_followup"),
    ({"incoming_at": None, "outgoing_at": None}, "no_conversation"),
    ({"followup_history": {"state": "completed"}}, "sequence_closed"),
    ({"followup_history": {"state": "cancelled"}}, "followup_blocked"),
])
def test_protected_and_advanced_cases_never_get_a_generic_reminder(changes, group):
    value = conversation()
    value.update(changes)
    assert census.classify(value, NOW) == (group, None)


def test_naive_database_utc_does_not_use_the_host_timezone():
    assert census.moment(datetime(2026, 12, 7, 18)) == NOW


def test_a_new_reply_after_a_closed_journey_still_needs_an_answer():
    value = conversation()
    value.update(followup_history={"state": "completed"}, incoming_at=NOW)
    assert census.classify(value, NOW) == ("reply_pending", None)


def test_last_turn_queries_are_authenticated_read_only_and_identity_bounded(monkeypatch):
    statements = []
    settings = SimpleNamespace(ticket={"context": [[1, str(uuid4())]]})
    identity, conversation_id = str(uuid4()), str(uuid4())

    def one(c, query, *args):
        statements.append(query)
        assert query.startswith("SELECT")
        assert query.count("?") == len(args)
        assert identity in args
        from app.institutional.postgres_dialect import postgres_sql
        from app.institutional.operations_policy import layout
        from pglast import parse_sql
        parse_sql(postgres_sql(query, layout()["tables"]).replace("%s", "NULL"))
        return None

    monkeypatch.setattr(census.db, "one", one)
    assert census.latest(None, settings, identity, conversation_id) == (None, None, None)
    assert len(statements) == 3
    assert "wa_history_in" in statements[0]
    assert "q.ExternalId IS NOT NULL" in statements[1]
    assert "wa_app_echo" in statements[1]
    assert "ORDER BY m.CreatedAt DESC,m.Sequence DESC" in statements[1]
    assert "uncertain" in statements[2]


def test_page_never_creates_routes_or_grants_for_a_missing_target(monkeypatch):
    from app.institutional import broadcasts, campaigns, channel_operations, contact_preference, commercial_followup

    inst, identity, source, target, contact, conversation_id = [str(uuid4()) for _ in range(6)]
    settings = SimpleNamespace(ticket={"context": [[1, inst]]})
    statements = []

    def rows(c, query, *args):
        statements.append(query)
        assert query.startswith("SELECT") and query.count("?") == len(args)
        from app.institutional.postgres_dialect import postgres_sql
        from app.institutional.operations_policy import layout
        from pglast import parse_sql
        parse_sql(postgres_sql(query, layout()["tables"]).replace("%s", "NULL"))
        if "AccountName" in query:
            assert "i.IdentityId>?" in query
            return [{"IdentityId": identity, "AccountName": "Cuenta de origen"}]
        return []

    def one(c, query, *args):
        statements.append(query)
        assert query.startswith("SELECT") and query.count("?") == len(args)
        from app.institutional.postgres_dialect import postgres_sql
        from app.institutional.operations_policy import layout
        from pglast import parse_sql
        parse_sql(postgres_sql(query, layout()["tables"]).replace("%s", "NULL"))
        return {"Type": "Preinscrito"} if "SELECT Type" in query else None

    monkeypatch.setattr(census, "transaction", lambda *a, **k: nullcontext(None))
    monkeypatch.setattr(census, "authorize", lambda *a, **k: {})
    monkeypatch.setattr(census.db, "rows", rows)
    monkeypatch.setattr(census.db, "one", one)
    monkeypatch.setattr(channel_operations, "account", lambda *a: {"Channel": "whatsapp", "RequestedStatus": "connected", "VerifiedStatus": "verified"})
    monkeypatch.setattr(campaigns, "person", lambda *a: {"CanonicalContactId": contact, "ConversationId": conversation_id,
        "Name": "Caso de prueba", "Stage": "Seguimiento", "IntegrationId": source, "ControlMode": "ai",
        "ConversationState": "open", "ExternalId": "573100000001"})
    monkeypatch.setattr(contact_preference, "blocked", lambda *a: False)
    monkeypatch.setattr(commercial_followup, "read", lambda *a: ({}, 0))
    monkeypatch.setattr(broadcasts, "consent", lambda *a: pytest.fail("Missing route must not query or grant a synthetic identity"))
    monkeypatch.setattr(census, "latest", lambda *a: (None, None, None))
    result = census.page(settings, target, str(uuid4()))
    assert result["read_only"] and result["scope"] == "page"
    assert result["next_cursor"] is None
    assert result["items"][0]["target_reasons"] == ["target_route_missing", "target_consent_required"]
    assert not result["items"][0]["target_ready"]
    assert all(sql.startswith("SELECT") for sql in statements)
