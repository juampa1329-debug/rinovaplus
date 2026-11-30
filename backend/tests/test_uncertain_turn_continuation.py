"""Execute continuation guards against real scoped histories, without channel IO."""
import sqlite3
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from pglast import parse_sql

from app.institutional import reply_turns
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


@pytest.fixture
def history(monkeypatch):
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    con.executescript("""
        ATTACH ':memory:' AS crm; ATTACH ':memory:' AS crm_channels2;
        CREATE TABLE crm.Message(MessageId TEXT,ConversationId TEXT,Sequence INT,Direction TEXT,Body TEXT);
        CREATE TABLE crm_channels2.MessageRoute(MessageId TEXT,InstitutionId TEXT,IntegrationId TEXT,IdentityId TEXT,ActorKind TEXT,QueueId TEXT);
        CREATE TABLE crm_channels2.SendJob(InstitutionId TEXT,IntegrationId TEXT,QueueId TEXT,State TEXT,IdentityId TEXT,Attempts INT,LeaseId TEXT,LeaseUntil TEXT,CompletedAt TEXT,CreatedAt TEXT);
        CREATE TABLE crm_channels2.ExternalMessage(InstitutionId TEXT,IntegrationId TEXT,MessageId TEXT);
        INSERT INTO crm.Message VALUES('old','thread',4,'outgoing','Con gusto te cuento sobre PRE-ICFES.'),('new','thread',10,'incoming','Estoy atento a la información');
        INSERT INTO crm_channels2.MessageRoute VALUES('old','inst','account','identity','bot','q1'),('new','inst','account','identity','external',NULL);
        INSERT INTO crm_channels2.SendJob VALUES('inst','account','q1','uncertain','identity',1,NULL,NULL,'2026-11-28T10:30:19Z','2026-11-28T10:30:00Z');
        INSERT INTO crm_channels2.ExternalMessage VALUES('inst','account','new');
    """)
    statements = []

    def rows(_c, sql, *args):
        assert sql.count('?') == len(args)
        parse_sql(postgres_sql(sql, layout()["tables"]).replace('%s', 'NULL'))
        statements.append(sql)
        sql = sql.replace('DATEADD(second,-60,SYSUTCDATETIME())', "'2026-11-30T10:09:00Z'").replace('SYSUTCDATETIME()', "'2026-11-30T10:10:00Z'")
        sql = sql.replace('TOP(25) ', '') + (' LIMIT 25' if 'TOP(25)' in sql else '')
        return [dict(v) for v in con.execute(sql, args).fetchall()]

    monkeypatch.setattr(reply_turns.db, 'rows', rows)
    monkeypatch.setattr(reply_turns.db, 'one', lambda *_: None)
    monkeypatch.setattr(reply_turns.db, 'institution', lambda _: 'inst')
    state = SimpleNamespace(con=con, data=dict(integration='account', identity='identity', conversation='thread', incoming='new'), source={'Sequence': 10}, statements=statements)
    yield state
    con.close()


def test_new_authenticated_input_continues_without_settling_or_replaying_unknown_send(history):
    assert reply_turns.require_settled(None, None, history.data, history.source) == ['old']
    assert history.con.execute("SELECT State,Attempts FROM crm_channels2.SendJob WHERE QueueId='q1'").fetchone()[:] == ('uncertain', 1)
    assert all(v.startswith('SELECT') for v in history.statements)


@pytest.mark.parametrize('change', [
    "DELETE FROM crm_channels2.ExternalMessage",
    "UPDATE crm_channels2.ExternalMessage SET IntegrationId='foreign'",
    "UPDATE crm_channels2.ExternalMessage SET InstitutionId='foreign'",
    "UPDATE crm_channels2.MessageRoute SET InstitutionId='foreign' WHERE MessageId='new'",
    "UPDATE crm_channels2.MessageRoute SET IntegrationId='foreign' WHERE MessageId='new'",
    "UPDATE crm_channels2.MessageRoute SET IdentityId='foreign' WHERE MessageId='new'",
    "UPDATE crm_channels2.MessageRoute SET ActorKind='human' WHERE MessageId='new'",
    "UPDATE crm.Message SET ConversationId='foreign' WHERE MessageId='new'",
    "UPDATE crm.Message SET Direction='outgoing' WHERE MessageId='new'",
    "UPDATE crm.Message SET Sequence=3 WHERE MessageId='new'",
    "UPDATE crm_channels2.SendJob SET State='queued'",
    "UPDATE crm_channels2.SendJob SET State='sending'",
    "UPDATE crm_channels2.SendJob SET Attempts=0",
    "UPDATE crm_channels2.SendJob SET LeaseId='active'",
    "UPDATE crm_channels2.SendJob SET LeaseUntil='2026-11-30T10:11:00Z'",
    "UPDATE crm_channels2.SendJob SET CompletedAt='2026-11-30T10:09:50Z'",
])
def test_active_recent_or_unattributable_turn_defers_without_permanently_failing_input(history, change):
    history.con.execute(change)
    with pytest.raises(HTTPException, match='reply_turn_waiting_previous'):
        reply_turns.require_settled(None, None, history.data, history.source)


def test_another_active_job_after_the_unknown_one_still_blocks(history):
    history.con.executescript("""
        INSERT INTO crm.Message VALUES('active','thread',6,'outgoing','Other part');
        INSERT INTO crm_channels2.MessageRoute VALUES('active','inst','account','identity','bot','q2');
        INSERT INTO crm_channels2.SendJob VALUES('inst','account','q2','sending','identity',1,'lease','2026-11-30T10:11:00Z',NULL,'2026-11-30T10:09:00Z');
    """)
    with pytest.raises(HTTPException, match='reply_turn_waiting_previous'):
        reply_turns.require_settled(None, None, history.data, history.source)


def test_expired_crash_keeps_unknown_state_but_allows_later_input(history):
    history.con.execute("UPDATE crm_channels2.SendJob SET CompletedAt=NULL")
    assert reply_turns.require_settled(None, None, history.data, history.source) == ['old']


def test_possible_content_is_scoped_and_late_receipt_changes_context(history):
    history.data['uncertain_continuation_ids'] = reply_turns.require_settled(None, None, history.data, history.source)
    first = reply_turns.uncertain_context(None, None, history.data, history.source)
    assert first == [{'id': 'old', 'text': 'Con gusto te cuento sobre PRE-ICFES.', 'state': 'uncertain'}]
    history.con.execute("UPDATE crm_channels2.SendJob SET State='delivered'")
    second = reply_turns.uncertain_context(None, None, history.data, history.source)
    assert second != first and second[0]['state'] == 'delivered'
    history.con.execute("UPDATE crm_channels2.MessageRoute SET IdentityId='foreign' WHERE MessageId='old'")
    with pytest.raises(HTTPException, match='gemini_reply_context_changed'):
        reply_turns.uncertain_context(None, None, history.data, history.source)


@pytest.mark.parametrize('channel', ['whatsapp', 'messenger', 'instagram'])
def test_exact_unknown_part_is_removed_before_text_or_voice_but_pending_information_is_kept(channel):
    turn = {'uncertain_prior': [{'text': 'Con gusto te cuento sobre PRE-ICFES.', 'state': 'uncertain'}]}
    text = 'Con gusto te cuento sobre PRE-ICFES.\n\nSon 120 horas presenciales y hay tres grupos.'
    assert reply_turns.continuation_text(text, turn, {}, channel) == ('Son 120 horas presenciales y hay tres grupos.', 1)
    assert reply_turns.continuation_text(turn['uncertain_prior'][0]['text'], turn, {}, channel) == (None, 1)
    assert reply_turns.continuation_text(text, {}, {}, channel) == (text, 0)


def test_unknown_context_is_not_silently_truncated(history):
    history.data['uncertain_continuation_ids'] = ['old']
    history.con.execute("UPDATE crm.Message SET Body=? WHERE MessageId='old'", ('x' * 12001,))
    with pytest.raises(HTTPException, match='reply_turn_batch_review_required'):
        reply_turns.uncertain_context(None, None, history.data, history.source)


def test_diagnostics_only_expose_bounded_counts_not_unknown_content_or_identifiers():
    import json
    from app.institutional.diagnostics import projection
    value = projection(json.dumps({'uncertain_continuation_ids': ['private-id'] * 30,
                                   'uncertain_echo_parts_skipped': 12,
                                   'reply_turn': {'uncertain_prior': [{'text': 'private-content'}]}}))
    assert value['uncertain_continuation_count'] == 24 and value['uncertain_echo_parts_skipped'] == 6
    assert 'private-' not in json.dumps(value)
