import json
from types import SimpleNamespace
from uuid import uuid4

import httpx2 as httpx
import pytest
from fastapi import HTTPException
from pglast import parse_sql

from app.institutional import diagnostics
from app.institutional import channel_events
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql
from app.modules.channels import providers


@pytest.mark.parametrize('channel,object_kind', [('instagram', 'instagram'), ('messenger', 'page')])
@pytest.mark.parametrize('folder', ['requests', 'inbox', 'pending'])
def test_authentic_request_text_is_replyable_on_both_meta_channels_without_folder_grants(channel, object_kind, folder):
    payload = {'object': object_kind, 'entry': [{'id': 'owned', 'messaging': [{
        'sender': {'id': 'person'}, 'recipient': {'id': 'owned'}, 'timestamp': 1796077373000,
        'folder': folder, 'is_unapproved': True,
        'message': {'mid': 'm.authentic', 'text': 'Quiero los requisitos de Salud Oral'}}]}]}
    effects = channel_events.normalize('meta', payload)
    assert len(effects) == 1
    incoming = effects[0]
    assert incoming['channel'] == channel and incoming['kind'] == 'message'
    assert incoming['valid_source_ids'] and channel_events.replyable_message(channel, incoming['provider'])
    # Folder hints neither impersonate CRM authority nor enable bypassing the
    # normal account/identity/control/opt-out checks in the transactional path.
    assert 'folder' not in incoming['provider'] and 'is_unapproved' not in incoming['provider']
    incoming['provider']['message']['text'] = 'No quiero recibir más mensajes'
    assert not channel_events.replyable_message(channel, incoming['provider'])


@pytest.mark.parametrize('status,subcode,expected,uncertain', [
    (400, 2534037, 'instagram_business_agent_owns_thread', False),
    (403, 99, 'provider_permission_or_request_rejected', False),
    (500, 99, 'provider_unavailable', True),
    (200, 99, 'provider_permission_or_request_rejected', False),
])
def test_real_adapter_keeps_only_numeric_meta_rejection_details(monkeypatch, status, subcode, expected, uncertain):
    original = httpx.Client
    requests = []
    def reject(request):
        requests.append(request)
        return httpx.Response(status, json={'error': {'code': 100, 'error_subcode': subcode,
            'message': 'private body and token', 'error_data': {'token': 'never store'}}})
    monkeypatch.setattr(providers.httpx, 'Client', lambda **kw: original(transport=httpx.MockTransport(reject), **kw))
    account = {'channel': 'instagram', 'configuration': {'apiVersion': 'v23.0'}, 'secrets': {'accessToken': 'fixture'}}
    with pytest.raises(providers.ProviderFailure) as caught:
        providers.request(account, 'POST', 'owned/messages', {'message': {'text': 'test'}})
    assert caught.value.code == expected and caught.value.uncertain is uncertain
    assert caught.value.safe_details == {'http_status': status, 'provider_code': 100, 'provider_subcode': subcode}
    assert len(requests) == 1 and 'private' not in json.dumps(caught.value.safe_details)


def test_diagnostic_projection_drops_untrusted_error_values_and_free_text():
    projected = diagnostics.projection(json.dumps({'provider_error': {'http_status': 400, 'provider_code': True,
        'provider_subcode': '2534037', 'message': 'secret'}, 'social_decision': {'intent': 'information',
        'delivery': 'private', 'program_id': 'private-id'}, 'generated_text': 'private body'}))
    assert projected['provider_error'] == {'http_status': 400}
    assert projected['social_intent'] == 'information' and projected['social_delivery'] == 'private'
    assert not any(s in json.dumps(projected) for s in ['secret', 'private body', 'private-id'])
    assert providers.safe_error_details({'provider_code': -1, 'provider_subcode': 2**50}) == {}


def test_comment_timeline_is_scoped_before_limit_and_never_reads_global_events(monkeypatch):
    inst, comment = str(uuid4()), str(uuid4())
    settings = SimpleNamespace(ticket={'context': [[1, inst]]})
    queries = []
    def capture(_c, query, *args):
        assert query.count('?') == len(args)
        parse_sql(postgres_sql(query, layout()['tables']).replace('%s', 'NULL'))
        assert args[0] == inst and all(v == comment for v in args[1:])
        assert 'SELECT *' not in query and 'WebhookEvent' not in query
        queries.append(query)
        return []
    monkeypatch.setattr(diagnostics, 'rows', capture)
    assert diagnostics.read(None, settings, comment=comment)['read_only']
    assert len(queries) == 2 and 'AND q.CommentId=?' in queries[0]
    assert 'j.InstitutionId=p.InstitutionId' in queries[1] and 'j.IntegrationId=p.IntegrationId' in queries[1]
    assert 'p.OperationId=?' in queries[1] and "'$.comment'" in queries[1]
    with pytest.raises(HTTPException):
        diagnostics.read(None, settings, comment="' OR 1=1")
    with pytest.raises(HTTPException, match='diagnostics_single_scope_required'):
        diagnostics.read(None, settings, str(uuid4()), comment)


def test_conversation_timeline_includes_send_operations_without_conversation_metadata(monkeypatch):
    inst, conversation = str(uuid4()), str(uuid4())
    settings = SimpleNamespace(ticket={'context': [[1, inst]]})
    queries = []
    def capture(_c, query, *args):
        assert query.count('?') == len(args)
        parse_sql(postgres_sql(query, layout()['tables']).replace('%s', 'NULL'))
        queries.append(query)
        assert args[0] == inst and all(v == conversation for v in args[1:])
        return []
    monkeypatch.setattr(diagnostics, 'rows', capture)
    diagnostics.read(None, settings, conversation)
    operations = queries[1]
    assert 'j.OperationId=p.OperationId' in operations
    assert 'j.InstitutionId=p.InstitutionId' in operations
    assert 'j.IntegrationId=p.IntegrationId' in operations
    assert 'm.ConversationId=?' in operations
    assert 'WebhookEvent' not in '\n'.join(queries)


@pytest.mark.parametrize('quoted', [False, True])
def test_instagram_facebook_text_uses_linked_page_and_keeps_quote_without_post_retry(monkeypatch, quoted):
    original, requests = httpx.Client, []
    def respond(request):
        requests.append(request)
        return httpx.Response(400, json={'error': {'code': 100, 'error_subcode': 2534002}})
    monkeypatch.setattr(providers.httpx, 'Client', lambda **kw: original(transport=httpx.MockTransport(respond), **kw))
    account = {'channel': 'instagram', 'configuration': {'apiVersion': 'v23.0',
        'instagramLogin': 'facebook', 'accountId': 'ig-account', 'pageId': 'linked-page'},
        'secrets': {'accessToken': 'fixture'}}
    payload = {'kind': 'chat', 'target': 'ig-person', 'body': 'Respuesta'}
    if quoted:
        payload['replyToMessageId'] = 'm.original'
    with pytest.raises(providers.ProviderFailure) as caught:
        providers.send(account, payload)
    assert len(requests) == 1
    assert requests[0].url.path == '/v23.0/linked-page/messages'
    body = json.loads(requests[0].content)
    assert body['recipient'] == {'id': 'ig-person'} and body['message'] == {'text': 'Respuesta'}
    assert body.get('reply_to') == ({'mid': 'm.original'} if quoted else None)
    assert caught.value.safe_details['provider_subcode'] == 2534002


def test_instagram_text_requires_linked_page_only_for_facebook_chat(monkeypatch):
    calls = []
    monkeypatch.setattr(providers, 'request', lambda _a, _m, path, body: calls.append(path) or {'message_id': 'accepted'})
    account = {'channel': 'instagram', 'configuration': {'instagramLogin': 'facebook', 'accountId': 'ig'}}
    payload = {'kind': 'chat', 'target': 'person', 'body': 'Respuesta'}
    with pytest.raises(providers.ProviderFailure, match='instagram_page_messages_required'):
        providers.send(account, payload)
    assert not calls
    account['configuration']['instagramLogin'] = 'instagram'
    assert providers.send(account, payload) == 'accepted'
    assert calls == ['ig/messages']
