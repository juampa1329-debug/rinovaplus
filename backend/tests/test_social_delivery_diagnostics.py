import json
from types import SimpleNamespace
from uuid import uuid4

import httpx2 as httpx
import pytest
from fastapi import HTTPException
from pglast import parse_sql

from app.institutional import diagnostics
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql
from app.modules.channels import providers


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
