import json
from contextlib import nullcontext
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pglast import parse_sql

from app.institutional import continuity_pilot as pilot
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


@pytest.fixture
def state(monkeypatch):
    inst, conversation, integration, identity, contact = [str(uuid4()) for _ in range(5)]
    row = dict(IdentityId=identity, IntegrationId=integration, ContactId=contact,
               ExternalId='573000000044', Phone='+573000000044', Name='Prueba', ControlMode='human', Epoch=4)
    queries = []
    class Cursor:
        rowcount = 1
        def execute(self, sql, *args):
            assert sql.count('?') == len(args)
            parse_sql(postgres_sql(sql, layout()['tables']).replace('%s', 'NULL'))
            queries.append((sql, args))
            return self
    from app.institutional import channel_operations, channel_outbox, contact_preference, workspace
    monkeypatch.setattr(contact_preference, 'blocked', lambda *_: False)
    monkeypatch.setattr(workspace, 'primary', lambda _c, contact: contact)
    monkeypatch.setattr(pilot.db, 'one', lambda *_: None)
    monkeypatch.setattr(channel_operations, 'account', lambda *_: {'IntegrationId': integration})
    enqueued = []
    queue = str(uuid4())
    def enqueue(*args, **kwargs):
        enqueued.append((args, kwargs))
        return queue
    monkeypatch.setattr(channel_outbox, 'enqueue', enqueue)
    from app.modules.channels import providers
    monkeypatch.setattr(providers, 'request', lambda *_a, **_k: pytest.fail('No provider call in simulated fixture'))
    return SimpleNamespace(settings=SimpleNamespace(ticket={'context': [[1, inst]]}), inst=inst,
                           conversation=conversation, row=row, cursor=Cursor(), queries=queries,
                           queue=queue, enqueued=enqueued)


def test_create_commits_only_a_new_terminal_labelled_fixture_without_touching_old_messages(state, monkeypatch):
    monkeypatch.setattr(pilot, 'fixture', lambda *_: None)
    op = str(uuid4())
    actor = {'UserId': str(uuid4()), 'SessionId': str(uuid4())}
    value = pilot.create(state.cursor, state.settings, state.conversation, state.row, actor, op)
    assert value == {'saved': True, 'fixture_id': state.queue, 'simulated': True, 'provider_calls': 0}
    args, kwargs = state.enqueued[0]
    assert args[3:5] == (actor, op) and args[5]['origin'] == pilot.ORIGIN
    assert kwargs['identity'] == state.row['IdentityId'] and kwargs['message'] == state.queries[0][1][0]
    assert pilot.TEXT in state.queries[0][1] and 'no se envió a WhatsApp' in pilot.TEXT
    assert not any('UPDATE crm.Message' in sql or 'DELETE' in sql for sql, _ in state.queries)
    updates = [(sql, args) for sql, args in state.queries if 'UPDATE crm_channels2.SendJob' in sql]
    assert len(updates) == 1 and updates[0][1] == (pilot.CODE, state.inst, state.queue)
    assert "State='queued' AND Attempts=0 AND ExternalId IS NULL AND ReservationId IS NULL" in updates[0][0]
    metadata = json.loads(next(args[1] for sql, args in state.queries if 'ResultMetadata=?' in sql))
    assert metadata['provider_calls'] == 0 and metadata['synthetic_attempts'] == 1


@pytest.mark.parametrize('change,code', [
    ('phone', 'continuity_pilot_phone_mismatch'), ('external', 'continuity_pilot_phone_mismatch'),
    ('ai', 'continuity_pilot_human_required'), ('optout', 'contact_opted_out'),
    ('active', 'continuity_pilot_active_send'),
])
def test_review_rejects_wrong_contact_control_optout_and_active_work(state, monkeypatch, change, code):
    from app.institutional import contact_preference
    if change == 'phone': state.row['Phone'] = '+573111111144'
    if change == 'external': state.row['ExternalId'] = '573111111144'
    if change == 'ai': state.row['ControlMode'] = 'ai'
    if change == 'optout': monkeypatch.setattr(contact_preference, 'blocked', lambda *_: True)
    if change == 'active': monkeypatch.setattr(pilot.db, 'one', lambda *_: {'QueueId': str(uuid4())})
    with pytest.raises(HTTPException, match=code):
        pilot.review(state.cursor, state.settings, state.conversation, state.row, '3000000044')
    assert not state.queries and not state.enqueued


def test_target_scope_is_one_verified_open_whatsapp_thread(state, monkeypatch):
    def rows(c, sql, *args):
        state.cursor.execute(sql, *args)
        assert args == (state.inst, state.conversation)
        assert "a.Channel='whatsapp'" in sql and "v.State<>'closed'" in sql
        assert "a.RequestedStatus='connected' AND a.VerifiedStatus='verified'" in sql
        return [state.row]
    monkeypatch.setattr(pilot.db, 'rows', rows)
    assert pilot.target(state.cursor, state.settings, state.conversation) == state.row
    for values in [[], [state.row, state.row]]:
        monkeypatch.setattr(pilot.db, 'rows', lambda *_: values)
        with pytest.raises(HTTPException, match='continuity_pilot_single_whatsapp_required'):
            pilot.target(state.cursor, state.settings, state.conversation)


def fixture_row(state):
    return dict(QueueId=state.queue, State='uncertain', Attempts=1, ExternalId=None, ReservationId=None,
                LeaseId=None, LeaseUntil=None, LastErrorCode=pilot.CODE, OperationId=str(uuid4()),
                Payload=json.dumps({'origin': pilot.ORIGIN, 'body': pilot.TEXT, 'continuityPilotSimulation': True}))


@pytest.mark.parametrize('field,value', [
    ('State', 'accepted'), ('LastErrorCode', 'provider_unavailable'), ('Attempts', 2),
    ('ExternalId', 'wamid.real'), ('ReservationId', 'real-quota'), ('LeaseId', 'active'),
    ('LeaseUntil', 'active'), ('Payload', '{}'),
])
def test_finish_cannot_change_real_sends_or_an_unrelated_fixture(state, monkeypatch, field, value):
    row = fixture_row(state)
    row[field] = value
    monkeypatch.setattr(pilot, 'fixture', lambda *_: row)
    with pytest.raises(HTTPException, match='continuity_pilot_real_send_protected'):
        pilot.finish(state.cursor, state.settings, state.conversation, state.queue)
    with pytest.raises(HTTPException, match='continuity_pilot_changed'):
        pilot.finish(state.cursor, state.settings, state.conversation, str(uuid4()))
    assert not state.queries


def test_finish_preserves_the_simulation_record_and_only_updates_its_exact_keys(state, monkeypatch):
    row = fixture_row(state)
    monkeypatch.setattr(pilot, 'fixture', lambda *_: row)
    value = pilot.finish(state.cursor, state.settings, state.conversation, state.queue)
    assert value['finished'] and value['provider_calls'] == 0
    assert len(state.queries) == 2
    assert state.queries[0][1] == (pilot.COMPLETE, state.inst, state.queue, pilot.CODE)
    assert state.queries[1][1] == (pilot.COMPLETE, state.inst, row['OperationId'], pilot.CODE)
    assert all('DELETE' not in sql and 'crm.Message' not in sql for sql, _ in state.queries)


def test_api_requires_recent_channel_authority_and_is_idempotent(state, monkeypatch):
    from app.institutional.api import core_permission
    assert core_permission('/api/institution/continuity-pilot/' + state.conversation, 'GET') == ('users.manage', 'inbox')
    assert core_permission('/api/institution/continuity-pilot/' + state.conversation, 'POST') == ('users.manage', 'inbox')
    monkeypatch.setattr(pilot, 'transaction', lambda *_a, **_k: nullcontext(state.cursor))
    permissions = []
    monkeypatch.setattr(pilot, 'authorize', lambda _c, _s, _a, p, **kw: permissions.append((p, kw)) or {'UserId': 'actor'})
    monkeypatch.setattr(pilot, 'target', lambda *_: state.row)
    monkeypatch.setattr(pilot, 'review', lambda *_: None)
    monkeypatch.setattr(pilot.db, 'bound_hash', lambda *_: b'bound')
    saved = []
    monkeypatch.setattr(pilot.db, 'replay', lambda *_: (b'digest', saved[0] if saved else None))
    monkeypatch.setattr(pilot.db, 'record_operation', lambda *args: saved.append(args[-1]))
    monkeypatch.setattr(pilot.db, 'audit', lambda *_a, **_k: None)
    created = []
    monkeypatch.setattr(pilot, 'create', lambda *_: created.append(True) or {'saved': True, 'provider_calls': 0})
    app = FastAPI()
    @app.middleware('http')
    async def authority(request, call_next):
        request.state.authority = {}
        return await call_next(request)
    pilot.install(app, state.settings)
    client = TestClient(app)
    body = dict(operation_id=str(uuid4()), confirmed=True, action='create', phone='3000000044')
    for _ in range(2):
        assert client.post('/api/institution/continuity-pilot/' + state.conversation, json=body).json()['provider_calls'] == 0
    assert len(created) == 1
    assert ('settings.channels.write', {'recent': True}) in permissions
    assert ('users.manage', {}) in permissions and ('inbox.write', {}) in permissions
    body['confirmed'] = False
    assert client.post('/api/institution/continuity-pilot/' + state.conversation, json=body).status_code == 422
