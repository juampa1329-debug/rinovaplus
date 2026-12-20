"""Synthetic HTTP and durable-intent tests; no real people, keys or SIIE writes."""

from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import json
import logging
from types import SimpleNamespace
from uuid import uuid4

import httpx2 as httpx
import pytest
from fastapi import HTTPException
from pglast import parse_sql

from app.institutional import siie_environment as environments, siie_preicfes as journey
from app.institutional import siie_preicfes_client as client, siie_records, workspace
from app.institutional.crypto import canonical
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setenv("SIIE_BASE_URL","https://siie.example.test/SIIEWebPlustest/")
    monkeypatch.setenv("SIIE_API_HOSTS","siie.example.test")
    monkeypatch.setenv("SIIE_API_TOKEN","fixture-only-single-api-key-1234567890")
    return environments.current().document()


@pytest.mark.parametrize("url",["https://siie.example.test/SIIEWebPlustest", "http://siie.example.test/test/",
    "https://foreign.invalid/test/", "https://siie.example.test/test/?x=1/", "https://siie.example.test/a/../test/",
    "https://siie.example.test/a/%2e%2e/test/"])
def test_invalid_base_rejected_before_transport(env,monkeypatch,url):
    monkeypatch.setenv("SIIE_BASE_URL",url)
    with pytest.raises(HTTPException):environments.current()


@pytest.mark.parametrize("base", [
    "http://127.0.0.1/SIIEWEBPLUS/",
    "http://127.0.0.1:8082/SIIEWEBPLUS/",
])
def test_loopback_http_requires_explicit_local_rinova_origin(env, monkeypatch, base):
    monkeypatch.setenv("SIIE_BASE_URL", base)
    monkeypatch.setenv("CRM_PUBLIC_BASE_URL", "https://localhost")
    monkeypatch.setenv("SIIE_ALLOW_LOOPBACK_HTTP", "false")
    with pytest.raises(HTTPException, match="siie_base_url_invalid"):
        environments.current()
    monkeypatch.setenv("SIIE_ALLOW_LOOPBACK_HTTP", "true")
    assert environments.current().endpoint("Api/CRM/v1/Periodos.aspx") == base + "Api/CRM/v1/Periodos.aspx"
    with pytest.raises(HTTPException, match="siie_environment_changed"):
        environments.require(env)
    monkeypatch.setenv("CRM_PUBLIC_BASE_URL", "https://app.example.test")
    with pytest.raises(HTTPException, match="siie_base_url_invalid"):
        environments.current()


@pytest.mark.parametrize("base", [
    "http://localhost/SIIEWEBPLUS/",
    "http://127.0.0.1.example.test/SIIEWEBPLUS/",
    "http://127.0.0.1@foreign.invalid/SIIEWEBPLUS/",
    "http://127.0.0.1:0/SIIEWEBPLUS/",
    "http://127.0.0.1:65536/SIIEWEBPLUS/",
    "http://127.0.0.1/a/../SIIEWEBPLUS/",
    "http://127.0.0.1/a%2f/SIIEWEBPLUS/",
    "http://127.0.0.1/a/?id=/",
])
def test_local_opt_in_never_allows_other_http_origins_or_paths(env, monkeypatch, base):
    monkeypatch.setenv("CRM_PUBLIC_BASE_URL", "https://localhost")
    monkeypatch.setenv("SIIE_ALLOW_LOOPBACK_HTTP", "true")
    monkeypatch.setenv("SIIE_BASE_URL", base)
    with pytest.raises(HTTPException, match="siie_base_url_invalid"):
        environments.current()


def test_only_central_base_selects_the_entire_client(env,monkeypatch):
    monkeypatch.setenv("SIIE_API_BASE_URL","https://foreign.invalid/ignored/")
    assert environments.current().endpoint("Api/CRM/v1/Periodos.aspx")==env["base_url"]+"Api/CRM/v1/Periodos.aspx"
    for path in ["/Api/CRM", "../Api/CRM", "https://foreign.invalid/", "Api/%2fprivate", "Api/CRM?token=x"]:
        with pytest.raises(ValueError):environments.current().endpoint(path)
    monkeypatch.setenv("SIIE_BASE_URL","https://siie.example.test/SIIEWEBPLUS/")
    with pytest.raises(HTTPException,match="siie_environment_changed"):environments.require(env)


@pytest.fixture
def pilot(monkeypatch,env):
    ids=dict(zip(client.IDS,[101,102,103,104])); contact,conv,event,choice=[str(uuid4()) for _ in range(4)]
    proof={"identity_id":str(uuid4()),"contact_id":contact,"waId":"573000000000",
           "channelAccountId":str(uuid4()),"conversationId":conv}
    store={("se",event):{"revision":1,"metadata":{},"private":{"contact_id":contact,"event":{
        **ids,"event_type":"registration.created","documento":"FIXTURE123"}}}}
    active={"write":False}; calls=[]; fail={"assign":False,"pdf":False,"configuration":False,"writes":True}
    expires=(datetime.now(timezone.utc)+timedelta(hours=2)).isoformat()
    pdf=b"%PDF-1.7\nsynthetic integration test\n%%EOF";sha=hashlib.sha256(pdf).hexdigest()
    quote={**ids,"planId":201,"mode":"CONTADO","level":1,"currency":"COP","amountCop":800000,
        "quoteRevisionId":"a"*64,"expiresAtUtc":expires,"installments":[{"concept":"CONTADO","amountCop":800000,"dueDate":"2027-02-10"}]}
    assignment={"idInscripcion":101,"assignmentId":301,"state":"plan_assigned","academicEnrollmentApplied":False,
        "paymentConfirmed":False,"conversationId":conv,"channelAccountId":proof["channelAccountId"],
        "plan":{"planId":201,"mode":"CONTADO","quoteRevisionId":"a"*64,
        "installments":[{"installmentId":401,"concept":"CONTADO","amountCop":800000,"dueDate":"2027-02-10"}]}}
    order={"idInscripcion":101,"orderId":str(uuid4()),"idVolante":501,"assignmentId":301,"installmentId":401,
        "state":"issued","amountCop":800000,"currency":"COP","expiresAtUtc":expires,"paymentConfirmed":None,
        "pdf":{"mime":"application/pdf","sizeBytes":len(pdf),"sha256":sha,"version":sha,
               "maximumBytes":client.MAX_PDF,"endpoint":client.PDF_PATH,"requiresBinding":True}}
    def remote(request):
        assert not active["write"],"Network IO inside writer transaction"
        assert request.url.path.startswith('/SIIEWebPlustest/Api/CRM/v1/')
        assert request.headers['X-API-Key']=='fixture-only-single-api-key-1234567890'
        name=request.url.path.rsplit('/',1)[-1];calls.append((request.method,name))
        body=json.loads(request.content) if request.method=='POST' else dict(request.url.params)
        if name=='Inscripcion.aspx':data={**ids,"documento":"FIXTURE123","celular":"3000000000","studentName":"Synthetic Person","status":"registration_confirmed"}
        elif name=='ConsultaInscripcion.aspx':
            assert request.method == 'POST' and not request.url.query
            assert body == {'documento': '000aB0123', 'tipoId': 81, 'idOferta': 103, 'idPeriodo': 104}
            return httpx.Response(200,json={'status':'ok','data':{**ids,'programa':'PRE ICFES'}})
        elif name=='Conversacion.aspx':
            document = fail.get('document_mode')
            if document:
                assert body['tipoId'] == 81 and body['documento'] == '000aB0123'
                assert body['waId'] == proof['waId']
            data={"idInscripcion":101,"bindingId":str(uuid4()),"expiresAtUtc":expires,"conversationId":conv,
                  "channelAccountId":proof["channelAccountId"],
                  "verificationBasis":client.DOCUMENT_BASIS if document else client.PHONE_BASIS}
        elif name=='Plan.aspx' and request.method=='GET':
            data={"idInscripcion":101,"options":[quote],"requiresConfiguration":fail["configuration"],"canAssign":not fail["configuration"]}
            if fail.get('document_mode'):
                data['assignments'] = fail.get('assignments', [{"assignmentId": 301}])
        elif name=='Plan.aspx':
            assert not set(body)&{'level','amountCop','installments','dueDate'}
            assert any(k=='sx' and v['metadata']['state']=='pending_review' for (k,_),v in store.items())
            if fail['assign']:fail['assign']=False;raise httpx.ReadTimeout('uncertain fixture',request=request)
            data=assignment
        elif name=='ConsultaOperacion.aspx':
            if 'assignmentId' in body:
                assert 'installmentId' not in body and 'operation' not in body and 'requestId' not in body
                state = fail['selection']
                if state == 'plan_settled':
                    return httpx.Response(409,json={'status':'error','schemaVersion':1,'code':'plan_settled'})
                data = {**order, 'state': state, 'paymentConfirmed': False}
                if state in {'native_voucher_pending_adoption', 'not_issued'}:
                    data = {k:data[k] for k in ('idInscripcion','assignmentId','installmentId','state')}
                    data.update(orderId=None, idVolante=501 if state == 'native_voucher_pending_adoption' else None)
                return httpx.Response(200,json={'status':'ok','schemaVersion':1,'data':data})
            if 'orderId' in body:
                data=dict(order)
                if not fail.get('existing_omit_context'):
                    data.update(conversationId=conv,channelAccountId=proof['channelAccountId'])
                if fail.get('existing_mismatch'):data[fail['existing_mismatch']]=999
                return httpx.Response(200,json={'status':'ok','schemaVersion':1,'data':data})
            if fail.get('operation_missing'):
                return httpx.Response(404,json={'status':'error','schemaVersion':1,'code':'operation_not_found'})
            data={"requestId":body['requestId'],"operation":body['operation'],"state":"confirmed",
                  "result":{**order,'conversationId':conv,'channelAccountId':proof['channelAccountId']}
                  if body['operation']=='Volante' else assignment}
        elif name=='Volante.aspx':
            assert body['assignmentId']==301 and body['installmentId']==401
            if fail.get('new_order_uncertain'):
                raise httpx.ReadTimeout('uncertain fixture',request=request)
            if fail.get('order_rejected'):
                return httpx.Response(409,json={'detail':'private@example.invalid'})
            data={**order,'conversationId':conv,'channelAccountId':proof['channelAccountId']}
        elif name=='VolantePdf.aspx':
            if fail.get('pdf_unavailable'):
                return httpx.Response(503, json={'status': 'error', 'code': 'service_unavailable'})
            content=pdf+b'bad' if fail['pdf'] else pdf
            return httpx.Response(200,content=content,headers={'Content-Type':'application/pdf','Content-Length':str(len(content)),
                 'X-Content-SHA256':sha,'X-PDF-Version':sha,'Content-Disposition':'attachment; filename="test.pdf"'})
        elif name=='PagoEstado.aspx':data={"orderId":order['orderId'],"state":"pending","currency":"COP","paymentConfirmed":False,
              'verificationBasis':'verified_non_void_receipts_with_exact_voucher_and_deposit_reference'}
        else:pytest.fail(name)
        return httpx.Response(200,json={'status':'ok','schemaVersion':1,'data':data})
    real_request=client.request
    monkeypatch.setattr(client,'request',lambda kind,values,environment,**kw:real_request(kind,values,environment,transport=httpx.MockTransport(remote),**kw))
    @contextmanager
    def tx(self,write=False,**kw):
        active['write']=write
        try:yield None
        finally:active['write']=False
    monkeypatch.setattr(journey.Finance,'tx',tx)
    monkeypatch.setattr(journey,'actor',lambda *a:{'UserId':str(uuid4())})
    monkeypatch.setattr(journey,'sender',lambda *a:deepcopy(proof))
    monkeypatch.setattr(journey,'config',lambda *a:{'writes_enabled':fail['writes']})
    monkeypatch.setattr(journey,'rate',lambda *a:True)
    monkeypatch.setattr(workspace,'primary',lambda c,id:id)
    monkeypatch.setattr(journey.db,'audit',lambda *a,**k:None)
    monkeypatch.setattr(journey.db,'bound_hash',lambda s,v,*a:hashlib.sha256(canonical(v)).digest())
    monkeypatch.setattr(journey.db,'one',lambda *a:{'Body':'Elijo contado'})
    monkeypatch.setattr(siie_records,'get',lambda c,s,k,id:deepcopy(store.get((k,id))))
    monkeypatch.setattr(siie_records,'recent',lambda c,s,kind,offset=0:{
        'items':[{'id':id,**value['metadata']} for (k,id),value in reversed(list(store.items())) if k==kind][offset:offset+25],
        'has_more':False})
    def put(c,s,k,id,metadata,private,previous=None):
        assert active['write'];revision=(previous or {}).get('revision',0)+1
        assert (k,id) not in store or store[(k,id)]['revision']==previous['revision']
        store[(k,id)]={'revision':revision,'metadata':deepcopy(metadata),'private':deepcopy(private)}
        return revision
    monkeypatch.setattr(siie_records,'put',put)
    service=journey.Finance(SimpleNamespace(ticket={'context':[[1,str(uuid4())]]}))
    work=service.prepare(journey.Prepare(event_id=event,conversation_id=conv,environment=env,reviewed=True))
    def command(kind,**kw):
        work=service.read(work_id)
        body=journey.Command(operation_id=str(uuid4()),revision=work['revision'],reviewed=True,**kw)
        return body,service.command(work_id,kind,body)
    work_id=work['id']
    return SimpleNamespace(service=service,id=work_id,command=command,store=store,calls=calls,fail=fail,env=env,choice=choice,pdf=pdf,proof=proof,
                           quote=quote,assignment=assignment,order=order,real_request=real_request)


def assigned(p):
    p.command('binding');p.service.query(p.id,'plans')
    return p.command('assign',plan_id=201,mode='CONTADO',quote_revision_id='a'*64,choice_message_id=p.choice)


def document_binding(p, monkeypatch):
    monkeypatch.setenv("SIIE_PREICFES_DOCUMENT_IDENTITY_URLS", p.env["base_url"])
    p.fail['document_mode'] = True
    p.store[('sf', p.id)]['private']['document_identity'] = {'tipoId': 81, 'documento': '000aB0123'}
    assert p.command('binding')[1]["data"]["verificationBasis"] == client.DOCUMENT_BASIS


@pytest.mark.parametrize("state,order_posts", [
    ("issued", 0), ("expired", 0), ("not_issued", 1), ("native_voucher_pending_adoption", 1),
])
def test_document_voucher_uses_the_same_order_and_never_reassigns(pilot, monkeypatch, state, order_posts):
    p = pilot
    document_binding(p, monkeypatch)
    p.fail['selection'] = state
    work = p.service.resolve_pending_voucher(p.id, p.choice)
    assert work["order"]["orderId"] == p.order["orderId"]
    assert p.service.pdf(p.id).body == p.pdf
    before = p.calls[:]
    assert p.service.resolve_pending_voucher(p.id, p.choice)["order"] == work["order"]
    assert p.calls == before
    assert p.calls.count(("POST","Volante.aspx")) == order_posts
    assert ("POST","Plan.aspx") not in p.calls
    assert ("POST","Inscripcion.aspx") not in p.calls


def test_uncertain_document_voucher_reconciles_original_order_without_reposting(pilot, monkeypatch):
    p = pilot
    document_binding(p, monkeypatch)
    p.fail.update(selection="not_issued", new_order_uncertain=True)
    with pytest.raises(HTTPException, match="pending_reconciliation"):
        p.service.resolve_pending_voucher(p.id, p.choice)
    with pytest.raises(HTTPException, match="reconciliation_required"):
        p.service.resolve_pending_voucher(p.id, p.choice)
    assert p.service.reconcile(p.id)["order"]["orderId"] == p.order["orderId"]
    assert p.calls.count(("POST","Volante.aspx")) == 1


def test_document_lookup_preserves_case_and_uses_the_catalog_type(pilot, monkeypatch):
    from app.institutional import siie_catalogs
    p = pilot
    monkeypatch.setattr(siie_catalogs, 'read', lambda: {"items":{"tipoId":[
        {"value": 81, "label": "Tarjeta de identidad"}, {"value": 17, "label": "Cédula de ciudadanía"}]}})
    assert p.service.corroborate_document(p.env, {
        **p.store[('sf', p.id)]["private"]["ids"], "documento": "000aB0123",
    }, "TI") == {"documento": "000aB0123", "tipoId": 81}
    assert p.calls[-1] == ('POST', 'ConsultaInscripcion.aspx')


@pytest.mark.parametrize('reconcile',[False,True])
def test_existing_assignment_reports_payment_not_evaluated(pilot,reconcile):
    p=pilot;p.assignment['paymentConfirmed']=None;p.fail['assign']=reconcile
    command,result=assigned(p)
    if reconcile:
        assert result['state']=='uncertain'
        assert p.service.read(p.id)['pending']==command.operation_id
        p.service.reconcile(p.id)
    else:
        assert result['state']=='confirmed'
    assert p.service.read(p.id)['assignment']['paymentConfirmed'] is None
    assert p.calls.count(('POST','Plan.aspx'))==1


@pytest.mark.parametrize('value',[True,0,'false','missing'])
def test_assignment_rejects_invalid_or_missing_payment_confirmation(pilot,value):
    p=pilot
    if value=='missing':
        del p.assignment['paymentConfirmed']
    else:
        p.assignment['paymentConfirmed']=value
    command,result=assigned(p)
    assert result['state']=='uncertain'
    assert p.service.read(p.id)['pending']==command.operation_id


def test_existing_order_lookup_and_pdf_use_only_get_and_preserve_uncertain_post(pilot):
    p=pilot; assigned(p)
    p.fail['writes']=False
    p.fail['existing_omit_context']=True
    p.store['sf',p.id]['private']['pending']=str(uuid4())
    before=deepcopy(p.store);count=len(p.calls);revision=p.service.read(p.id)['revision']
    result=p.service.existing_order(p.id,p.order['orderId'],revision,401,501)
    assert result['pending_unchanged'] and result['order']['idVolante']==501
    pdf=p.service.existing_order(p.id,p.order['orderId'],revision,401,501,pdf_version=p.order['pdf']['version'])
    assert pdf.body==p.pdf and p.store==before
    assert p.calls[count:]==[('GET','ConsultaOperacion.aspx'),('GET','ConsultaOperacion.aspx'),('GET','VolantePdf.aspx')]


@pytest.mark.parametrize('omitted',['conversationId','channelAccountId'])
def test_existing_order_rejects_partial_context_echo(pilot,omitted):
    p=pilot;assigned(p)
    data={**p.order,'conversationId':p.proof['conversationId'],'channelAccountId':p.proof['channelAccountId']}
    del data[omitted]
    request={**journey.payload(p.store['sf',p.id]['private']),'orderId':p.order['orderId']}
    transport=httpx.MockTransport(lambda _:httpx.Response(200,json={'status':'ok','schemaVersion':1,'data':data}))
    with pytest.raises(HTTPException,match='siie_finance_invalid_response'):
        p.real_request('existing_order',request,p.env,transport=transport)


@pytest.mark.parametrize('path,code', [
    ('idInscripcion','positive_integer_required'), ('idVolante','positive_integer_required'),
    ('assignmentId','positive_integer_required'), ('installmentId','positive_integer_required'),
    ('amountCop','positive_integer_required'), ('orderId','context_mismatch'),
    ('conversationId','context_mismatch'), ('channelAccountId','context_mismatch'),
    ('state','literal_mismatch'), ('currency','literal_mismatch'), ('pdf','object_required'),
    ('pdf.mime','literal_mismatch'), ('pdf.endpoint','literal_mismatch'),
    ('pdf.maximumBytes','literal_mismatch'), ('pdf.requiresBinding','true_required'),
    ('pdf.sizeBytes','size_out_of_range'), ('pdf.sha256','hex64_required'), ('pdf.version','hash_mismatch'),
])
def test_existing_order_diagnostic_never_logs_source_values(pilot,caplog,path,code):
    p=pilot;assigned(p);before=deepcopy(p.store)
    data={**deepcopy(p.order),'conversationId':p.proof['conversationId'],'channelAccountId':p.proof['channelAccountId']}
    target=data
    keys=path.split('.')
    for key in keys[:-1]:target=target[key]
    target[keys[-1]]='PRIVATE SOURCE VALUE private@example.invalid'
    def response(request):
        assert request.method=='GET'
        return httpx.Response(200,json={'status':'ok','schemaVersion':1,'data':data})
    request={**journey.payload(p.store['sf',p.id]['private']),'orderId':p.order['orderId']}
    with caplog.at_level(logging.WARNING),pytest.raises(HTTPException,match='siie_finance_invalid_response'):
        p.real_request('existing_order',request,p.env,transport=httpx.MockTransport(response))
    records=[r.getMessage() for r in caplog.records if r.name==client.__name__]
    assert records==[f'siie_existing_order_invalid_field field=data.{path} code={code}']
    assert 'PRIVATE' not in caplog.text and 'private@example.invalid' not in caplog.text
    assert p.order['orderId'] not in caplog.text and p.store==before


@pytest.mark.parametrize('body,stage',[(b'not json','envelope'),(b'{"status":"ok","schemaVersion":1,"data":[]}','envelope')])
def test_existing_order_malformed_envelope_logs_only_fixed_stage(pilot,caplog,body,stage):
    p=pilot;assigned(p)
    request={**journey.payload(p.store['sf',p.id]['private']),'orderId':p.order['orderId']}
    with caplog.at_level(logging.WARNING),pytest.raises(HTTPException,match='siie_finance_invalid_response'):
        p.real_request('existing_order',request,p.env,transport=httpx.MockTransport(lambda req:httpx.Response(200,content=body)))
    assert [r.getMessage() for r in caplog.records if r.name==client.__name__]==[f'siie_existing_order_invalid_response stage={stage}']


@pytest.mark.parametrize('wire,accepted', [
    ('800000.00',True),('8e5',True),('800000',True),
    ('800000.000000000000000000000001',False),('"800000.00"',False),
    ('true',False),('0.0',False),('-1.0',False),('2147483648.0',False),
    ('NaN',False),('Infinity',False),('1e9999',False),
])
def test_existing_order_amount_accepts_exact_whole_json_numbers_without_rounding(pilot,wire,accepted):
    p=pilot;assigned(p)
    data={**deepcopy(p.order),'conversationId':p.proof['conversationId'],'channelAccountId':p.proof['channelAccountId']}
    raw=json.dumps({'status':'ok','schemaVersion':1,'data':data}).replace('"amountCop": 800000','"amountCop": '+wire).encode()
    request={**journey.payload(p.store['sf',p.id]['private']),'orderId':p.order['orderId']}
    def call():return p.real_request('existing_order',request,p.env,transport=httpx.MockTransport(lambda req:httpx.Response(200,content=raw)))
    if accepted:
        result=call()
        assert result['data']['amountCop']==800000 and type(result['data']['amountCop']) is int
    else:
        with pytest.raises(HTTPException,match='siie_finance_invalid_response'):call()


@pytest.mark.parametrize('kind',['order','operation'])
@pytest.mark.parametrize('wire,accepted',[('800000.00',True),('800000.0000000000001',False),('"800000.00"',False)])
def test_order_and_reconciliation_preserve_only_exact_whole_amount(pilot,kind,wire,accepted):
    p=pilot;assigned(p)
    context=journey.payload(p.store['sf',p.id]['private'])
    request_id=str(uuid4())
    order={**p.order,'conversationId':context['conversationId'],'channelAccountId':context['channelAccountId'],
           'paymentOptions':[{'surchargeCop':12.5}]}
    request={**context,'requestId':request_id}
    if kind=='operation':
        request['operation']='Volante'
        data={'requestId':request_id,'operation':'Volante','state':'confirmed','result':order}
    else:
        request.update(assignmentId=301,installmentId=401)
        data=order
    raw=json.dumps({'status':'ok','schemaVersion':1,'data':data}).replace('"amountCop": 800000','"amountCop": '+wire)
    transport=httpx.MockTransport(lambda _:httpx.Response(200,content=raw.encode()))
    if not accepted and kind=='operation':
        with pytest.raises(HTTPException,match='siie_finance_invalid_response'):
            p.real_request(kind,request,p.env,transport=transport)
        return
    result=p.real_request(kind,request,p.env,transport=transport)
    if accepted:
        assert result['state']=='confirmed'
        assert type(result['data']['amountCop']) is int and result['data']['amountCop']==800000
        assert type(result['data']['paymentOptions'][0]['surchargeCop']) is float
    else:
        assert result['state']=='uncertain'


@pytest.mark.parametrize('invalid',['conversationId','channelAccountId','idVolante'])
def test_direct_order_and_recovery_validator_reject_invalid_scope_or_voucher_id(pilot,invalid):
    p=pilot;assigned(p)
    request={**journey.payload(p.store['sf',p.id]['private']),'requestId':str(uuid4()),'assignmentId':301,'installmentId':401}
    response={**p.order,'conversationId':request['conversationId'],'channelAccountId':request['channelAccountId']}
    response[invalid]=None
    transport=httpx.MockTransport(lambda _:httpx.Response(200,json={'status':'ok','schemaVersion':1,'data':response}))
    assert p.real_request('order',request,p.env,transport=transport)['state']=='uncertain'
    with pytest.raises((ValueError,TypeError)):
        client.validate('order',response,request)


@pytest.mark.parametrize('field',['orderId','conversationId','channelAccountId','idInscripcion',
                                 'idVolante','assignmentId','installmentId','amountCop'])
def test_existing_order_must_match_verified_flow_and_exact_reviewed_installment(pilot,field):
    p=pilot;assigned(p);p.fail['existing_mismatch']=field
    before=deepcopy(p.store);count=len(p.calls)
    with pytest.raises(HTTPException):
        p.service.existing_order(p.id,p.order['orderId'],p.service.read(p.id)['revision'],401,501)
    assert p.store==before and p.calls[count:]==[('GET','ConsultaOperacion.aspx')]


def test_existing_order_download_rejects_stale_revision_pdf_and_sender_before_returning_data(pilot,monkeypatch):
    p=pilot;assigned(p);revision=p.service.read(p.id)['revision'];before=len(p.calls)
    with pytest.raises(HTTPException,match='revision_conflict'):
        p.service.existing_order(p.id,p.order['orderId'],revision-1,401,501)
    assert len(p.calls)==before
    with pytest.raises(HTTPException,match='existing_order_changed'):
        p.service.existing_order(p.id,p.order['orderId'],revision,401,501,pdf_version='b'*64)
    p.fail['pdf']=True
    with pytest.raises(HTTPException,match='invalid_response'):
        p.service.existing_order(p.id,p.order['orderId'],revision,401,501,pdf_version=p.order['pdf']['version'])
    monkeypatch.setattr(journey,'sender',lambda *a:{**p.proof,'waId':'573000000001'})
    before=len(p.calls)
    with pytest.raises(HTTPException,match='sender_changed'):
        p.service.existing_order(p.id,p.order['orderId'],revision,401,501)
    assert len(p.calls)==before


def test_existing_pdf_never_reaches_browser_if_sender_changes_during_source_download(pilot,monkeypatch):
    p=pilot;assigned(p);before=deepcopy(p.store);request=client.request
    def changed(kind,*args,**kwargs):
        result=request(kind,*args,**kwargs)
        if kind=='pdf':p.proof['waId']='573000000001'
        return result
    monkeypatch.setattr(client,'request',changed)
    with pytest.raises(HTTPException,match='sender_changed'):
        p.service.existing_order(p.id,p.order['orderId'],p.service.read(p.id)['revision'],401,501,pdf_version=p.order['pdf']['version'])
    assert p.store==before


def test_application_registration_uses_only_the_native_registration_id(monkeypatch, env):
    key = "siie_app_" + "a" * 32
    monkeypatch.setenv("SIIE_PREICFES_APPLICATION_TOKEN", key)
    registration = dict(zip(client.IDS, (111, 222, 333, 444), strict=True))
    registration.update(status="registration_confirmed", documento="SYNTHETIC42",
                        celular="0000000000", studentName="SYNTHETIC")

    def remote(request):
        assert request.method == "GET" and request.url.path.endswith("/PreIcfes/Inscripcion.aspx")
        assert dict(request.url.params) == {"idInscripcion": "111"}
        assert request.headers["X-API-Key"] == key
        return httpx.Response(200, json={"status": "ok", "schemaVersion": 1, "data": registration})

    assert client.request("registration", {"idInscripcion": 111}, env,
                          transport=httpx.MockTransport(remote))["data"] == registration


def test_application_pending_order_omits_installment_and_checks_provider_selection():
    ids = dict(zip(client.IDS, (111, 222, 333, 444), strict=True))
    request = {**ids, "assignmentId": 12, "requestId": str(uuid4())}
    assert client.parameters("order", request) == request
    selection = {"assignmentId": 12, "installmentId": 14}
    assignment = {"assignmentId": 12, "plan": {"installments": [{"installmentId": 14, "amountCop": 220000}]}}
    assert journey.order_matches_selection(assignment, request, {**selection, "amountCop": 220000}, selection)
    assert not journey.order_matches_selection(
        assignment, request, {**selection, "installmentId": 15, "amountCop": 220000}, selection
    )


def test_application_key_fetches_existing_pdf_using_only_registration_and_order(monkeypatch, env):
    import hashlib

    key = "siie_app_" + "a" * 32
    monkeypatch.setenv("SIIE_PREICFES_APPLICATION_TOKEN", key)
    ids = dict(zip(client.IDS, (111, 222, 333, 444), strict=True))
    document = b"%PDF-1.7\n% fixture"
    digest = hashlib.sha256(document).hexdigest()
    pdf = {"mime": "application/pdf", "endpoint": client.PDF_PATH, "maximumBytes": client.MAX_PDF,
           "sha256": digest, "version": digest, "sizeBytes": len(document), "requiresBinding": False}
    order = str(uuid4())
    calls = []

    def remote(request):
        calls.append(request.method)
        assert request.headers["X-API-Key"] == key
        assert dict(request.url.params) == {**{k: str(v) for k, v in ids.items()}, "orderId": order, "pdfVersion": digest}
        return httpx.Response(200, content=document, headers={"Content-Type": "application/pdf",
            "Content-Length": str(len(document)), "Content-Disposition": "attachment; filename=fixture.pdf",
            "X-Content-SHA256": digest, "X-PDF-Version": digest})

    assert client.request("pdf", {**ids, "orderId": order, "pdfVersion": digest}, env,
                          pdf=pdf, transport=httpx.MockTransport(remote)) == document
    assert calls == ["GET"]
    monkeypatch.delenv("SIIE_PREICFES_APPLICATION_TOKEN")
    with pytest.raises(HTTPException, match="siie_credential_invalid"):
        client.request("pdf", {**ids, "orderId": order, "pdfVersion": digest}, env,
                       pdf=pdf, transport=httpx.MockTransport(remote))
    assert calls == ["GET"]


def test_full_registration_binding_choice_assignment_order_and_verified_pdf(pilot):
    p=pilot;body,result=assigned(p)
    assert result['state']=='confirmed'
    p.command('order',installment_id=401)
    assert p.service.pdf(p.id).body==p.pdf
    assert p.service.query(p.id,'payment')['payment']['state']=='pending'
    assert [v[1] for v in p.calls]==['Inscripcion.aspx','Conversacion.aspx','Plan.aspx','Plan.aspx','Volante.aspx','VolantePdf.aspx','PagoEstado.aspx']
    assert p.service.command(p.id,'assign',body)['repeated']
    assert len(p.calls)==7


def test_scoped_case_only_assigns_approved_financing_and_issues_one_initial_voucher(pilot, monkeypatch):
    p = pilot
    private = p.store[("sf", p.id)]["private"]
    approved = {"registration_id": private["ids"]["idInscripcion"], "amount_cop": 220000}
    job_id = str(uuid4())
    job = {**{key: private[key] for key in ("environment", "event_id", "sender")},
           "flow_id": p.id, "case_review": approved}
    p.fail["writes"] = False
    with pytest.raises(HTTPException, match="siie_registration_writes_disabled"):
        p.command("binding")
    private["scoped_job"] = job_id
    with pytest.raises(HTTPException, match="siie_case_permission_required"):
        p.command("binding")
    monkeypatch.setattr(p.service, "scoped_job", lambda _: (job_id, job))
    p.command("binding")
    p.service.query(p.id, "plans")
    choice = {"plan_id": 201, "quote_revision_id": "a" * 64, "choice_message_id": p.choice}
    with pytest.raises(HTTPException, match="siie_case_plan_mismatch"):
        p.command("assign", mode="CONTADO", **choice)
    p.quote.update(mode="FINANCIADO", amountCop=880000, installments=[
        {"concept": "ABONO", "amountCop": 220000, "dueDate": "2027-02-10"},
        {"concept": "CUOTA", "amountCop": 660000, "dueDate": "2027-03-10"},
    ])
    p.assignment["plan"].update(mode="FINANCIADO", installments=[
        {**part, "installmentId": 401 + index} for index, part in enumerate(p.quote["installments"])
    ])
    p.order["amountCop"] = 220000
    monkeypatch.setattr(journey.db, "one", lambda *_: {"Body": "Elijo financiado"})
    p.service.query(p.id, "plans")
    p.command("assign", mode="FINANCIADO", **choice)
    with pytest.raises(HTTPException, match="siie_case_plan_mismatch"):
        p.command("order", installment_id=402)
    p.command("order", installment_id=401)
    with pytest.raises(HTTPException, match="siie_case_permission_required"):
        p.command("order", installment_id=401)
    assert p.service.pdf(p.id).body == p.pdf
    assert [name for method, name in p.calls if method == "POST"] == ["Conversacion.aspx", "Plan.aspx", "Volante.aspx"]


@pytest.mark.parametrize("mode,amount", [("CONTADO", 800000), ("FINANCIADO", 220000)])
def test_production_policy_only_uses_the_chosen_initial_amount_with_general_writes_off(pilot, monkeypatch, mode, amount):
    p = pilot
    private = p.store[("sf", p.id)]["private"]
    job_id = str(uuid4())
    private["scoped_job"] = job_id
    job = {**{key: private[key] for key in ("environment", "event_id", "sender")},
           "flow_id": p.id, "initial_vouchers": True}
    monkeypatch.setattr(p.service, "scoped_job", lambda _: (job_id, job))
    p.fail["writes"] = False
    parts = [{"concept": "CONTADO", "amountCop": amount, "dueDate": "2027-02-10"}] if mode == "CONTADO" else [
        {"concept": "ABONO", "amountCop": amount, "dueDate": "2027-02-10"},
        {"concept": "CUOTA", "amountCop": 660000, "dueDate": "2027-03-10"},
    ]
    p.quote.update(mode=mode, amountCop=sum(item["amountCop"] for item in parts), installments=parts)
    p.assignment["plan"].update(mode=mode, installments=[{**part, "installmentId": 401 + i} for i, part in enumerate(parts)])
    p.order["amountCop"] = amount
    p.command("binding")
    p.service.query(p.id, "plans")
    p.command("assign", mode=mode, plan_id=201, quote_revision_id="a" * 64, choice_message_id=p.choice)
    local_assignment = p.store[("sf", p.id)]["private"]["assignment"]
    local_assignment["plan"]["installments"][0]["amountCop"] += 1
    with pytest.raises(HTTPException, match="siie_case_plan_mismatch"):
        p.command("order", installment_id=401)
    local_assignment["plan"]["installments"][0]["amountCop"] = amount
    p.command("order", installment_id=401)
    assert p.service.pdf(p.id).body == p.pdf
    assert [name for method, name in p.calls if method == "POST"] == ["Conversacion.aspx", "Plan.aspx", "Volante.aspx"]


def test_timeout_preserves_intent_no_post_replay_and_operation_lookup_recovers(pilot):
    p=pilot;p.fail['assign']=True;body,result=assigned(p)
    assert result['state']=='uncertain' and p.service.read(p.id)['pending']==body.operation_id
    before=len(p.calls);assert p.service.command(p.id,'assign',body)['repeated'];assert len(p.calls)==before
    assert p.service.reconcile(p.id)['assignment']['assignmentId']==301
    assert p.calls[-1]==('GET','ConsultaOperacion.aspx')


def test_pending_test_work_never_uses_production_base(pilot,monkeypatch):
    p=pilot;p.fail['assign']=True;assigned(p);before=len(p.calls)
    monkeypatch.setenv('SIIE_BASE_URL','https://siie.example.test/SIIEWEBPLUS/')
    assert not p.service.read(p.id)['environment_current']
    with pytest.raises(HTTPException,match='siie_environment_changed'):p.service.reconcile(p.id)
    assert len(p.calls)==before and p.service.read(p.id)['environment']==p.env


def test_same_event_and_chat_do_not_create_a_second_flow_due_to_uuid_case(pilot):
    p=pilot;private=p.store[('sf',p.id)]['private']
    reopened=p.service.prepare(journey.Prepare(event_id=private['event_id'].upper(),
        conversation_id=private['sender']['conversationId'].upper(),environment=p.env,reviewed=True))
    assert reopened['id']==p.id
    assert len([k for k in p.store if k[0]=='sf'])==1


def test_bad_pdf_never_downloads_and_does_not_confirm_payment(pilot):
    p=pilot;assigned(p);p.command('order',installment_id=401);p.fail['pdf']=True
    with pytest.raises(HTTPException,match='siie_finance_invalid_response'):p.service.pdf(p.id)
    assert 'payment' not in p.service.read(p.id)


def test_order_with_amount_mismatch_keeps_original_intent_until_reconciled(pilot):
    p = pilot
    assigned(p)
    p.order["amountCop"] = 799999

    command, result = p.command("order", installment_id=401)
    assert result["state"] == "uncertain"
    assert result["http_status"] == 200
    work = p.service.read(p.id)
    assert work["pending"] == command.operation_id
    assert "order" not in work

    with pytest.raises(HTTPException, match="siie_finance_invalid_response") as error:
        p.service.reconcile(p.id)
    assert error.value.status_code == 502
    assert p.service.read(p.id)["pending"] == command.operation_id

    p.order["amountCop"] = 800000
    reconciled = p.service.reconcile(p.id)
    assert reconciled["order"]["amountCop"] == 800000
    assert "pending" not in reconciled
    assert p.calls.count(("POST", "Volante.aspx")) == 1
    assert p.calls.count(("GET", "ConsultaOperacion.aspx")) == 2


def test_plan_requires_ready_configuration_and_explicit_choice(pilot):
    p=pilot;p.command('binding');p.fail['configuration']=True
    with pytest.raises(HTTPException,match='siie_finance_configuration_required'):p.service.query(p.id,'plans')
    p.fail['configuration']=False;p.service.query(p.id,'plans');before=len(p.calls)
    with pytest.raises(HTTPException,match='siie_finance_explicit_choice_required'):p.command('assign',plan_id=201,mode='CONTADO',quote_revision_id='a'*64)
    assert len(p.calls)==before


def test_disabled_writes_never_enter_transport(pilot):
    p=pilot;p.fail['writes']=False;before=len(p.calls)
    with pytest.raises(HTTPException,match='siie_registration_writes_disabled'):p.command('binding')
    assert len(p.calls)==before


def test_financed_plan_and_initial_installment_use_source_ids_without_cash_request(pilot):
    p=pilot
    dates=['2026-12-16','2027-02-10','2027-03-10','2027-04-10']
    installments=[{'concept':'ABONO' if i==0 else 'CUOTA','amountCop':220000,'dueDate':day} for i,day in enumerate(dates)]
    p.quote.update(mode='FINANCIADO',amountCop=880000,installments=installments)
    p.assignment['plan'].update(mode='FINANCIADO',installments=[{'installmentId':401+i,**v} for i,v in enumerate(installments)])
    p.order['amountCop']=220000
    p.command('binding')
    plans=p.service.query(p.id,'plans')
    assert plans['plans']['options'][0]['mode']=='FINANCIADO'
    assert plans['plan_readiness']['financed_options']==1 and plans['plan_readiness']['cash_options']==0
    p.command('assign',plan_id=201,mode='FINANCIADO',quote_revision_id='a'*64,choice_message_id=p.choice)
    p.command('order',installment_id=401)
    assert p.service.read(p.id)['order']['amountCop']==220000
    assert p.service.pdf(p.id).body==p.pdf
    assert sum(v==('POST','Plan.aspx') for v in p.calls)==1


def test_blocked_source_readiness_removes_old_quote_and_never_assigns_it(pilot):
    p=pilot;p.command('binding');p.service.query(p.id,'plans')
    p.fail['configuration']=True
    with pytest.raises(HTTPException,match='siie_finance_configuration_required'):
        p.service.query(p.id,'plans')
    work=p.service.read(p.id)
    assert 'plans' not in work
    assert work['plan_readiness']=={'state':'configuration_required','can_assign':False,
        'requires_configuration':True,'reported_options':1,'financed_options':0,'cash_options':1}
    before=len(p.calls)
    with pytest.raises(HTTPException,match='siie_finance_explicit_choice_required'):
        p.command('assign',plan_id=201,mode='CONTADO',quote_revision_id='a'*64,choice_message_id=p.choice)
    assert len(p.calls)==before
    p.fail['configuration']=False
    assert p.service.query(p.id,'plans')['plan_readiness']['state']=='ready'


@pytest.mark.parametrize('flag',[None,0,1,'true',{},[]])
def test_plan_readiness_never_coerces_invalid_flags_or_copies_source_text(flag):
    raw={'canAssign':flag,'requiresConfiguration':False,'reason':'private@example.invalid',
         'documento':'PRIVATE','options':[{'mode':'FINANCIADO','studentName':'PRIVATE'},
                                        {'mode':'CONTADO'}, {'mode':'PRIVATE'},None]}
    result=client.plan_readiness(raw)
    assert result=={'can_assign':None,'requires_configuration':False,
                    'reported_options':4,'financed_options':1,'cash_options':1}
    assert 'PRIVATE' not in json.dumps(result) and '@' not in json.dumps(result)


def test_plan_readiness_rejects_context_before_collecting_diagnostics():
    with pytest.raises(ValueError):
        client.validate('plans',{'idInscripcion':2,'canAssign':False}, {'idInscripcion':1})
    assert client.plan_readiness({'options':[{}]*101})['reported_options'] is None


def test_saved_operations_show_rejected_order_without_replaying_or_leaking_payload(pilot):
    p=pilot;assigned(p);p.fail['order_rejected']=True
    command,result=p.command('order',installment_id=401)
    assert result['state']=='rejected' and result['http_status']==409
    p.store[('sx',str(uuid4()))]={'revision':1,'metadata':{},'private':{
        'flow_id':str(uuid4()),'kind':'order','result':{'state':'confirmed','data':{'secret':'PRIVATE'}}}}
    before=len(p.calls)
    values=p.service.operations(p.id)
    assert len(values['items'])==3 and len(p.calls)==before
    rejected=next(v for v in values['items'] if v['operation_id']==command.operation_id)
    assert rejected=={'operation_id':command.operation_id,'kind':'order','state':'rejected',
                      'http_status':409,'code':'siie_finance_rejected','reviewable':True}
    assert sum(v['http_status']==200 for v in values['items'])==2
    assert 'PRIVATE' not in json.dumps(values) and 'private@' not in json.dumps(values) and 'payload' not in json.dumps(values)


def test_expired_binding_can_renew_without_losing_uncertain_assignment(pilot):
    p=pilot;p.fail['assign']=True;body,_=assigned(p)
    p.store[('sf',p.id)]['private']['binding']['expiresAtUtc']='2020-01-01T00:00:00Z'
    p.command('binding')
    assert p.service.read(p.id)['pending']==body.operation_id
    assert p.service.reconcile(p.id)['assignment']['assignmentId']==301
    assert sum(v==('POST','Plan.aspx') for v in p.calls)==1


def test_rejected_order_query_recovers_original_without_another_write_and_preserves_rejection(pilot):
    p=pilot;assigned(p);p.fail['order_rejected']=True
    command,_=p.command('order',installment_id=401)
    before=len(p.calls)
    result=p.service.review_order(p.id,command.operation_id)
    assert p.calls[before:]==[('GET','ConsultaOperacion.aspx')]
    assert result['work']['order']=={**p.order,'conversationId':p.proof['conversationId'],
                                     'channelAccountId':p.proof['channelAccountId']}
    assert result['lookup']['state']=='confirmed'
    op=p.store[('sx',command.operation_id)]['private']
    assert op['original_result']['state']=='rejected' and op['result']['state']=='confirmed'
    assert sum(v==('POST','Volante.aspx') for v in p.calls)==1
    assert p.service.pdf(p.id).body==p.pdf


def test_missing_original_order_never_authorizes_or_creates_a_new_order(pilot):
    p=pilot;assigned(p);p.fail['order_rejected']=True
    command,_=p.command('order',installment_id=401)
    p.fail['operation_missing']=True;before=deepcopy(p.store)
    result=p.service.review_order(p.id,command.operation_id)
    assert result['lookup']['state']=='not_found' and p.store==before
    assert 'order' not in result['work'] and p.calls[-1]==('GET','ConsultaOperacion.aspx')


@pytest.mark.parametrize('change',['other_flow','other_environment','other_assignment','pending','expired'])
def test_original_order_review_requires_same_work_environment_assignment_and_live_binding(pilot,change):
    p=pilot;assigned(p);p.fail['order_rejected']=True
    command,_=p.command('order',installment_id=401)
    op=p.store[('sx',command.operation_id)]['private'];work=p.store[('sf',p.id)]['private']
    if change=='other_flow':op['flow_id']=str(uuid4())
    elif change=='other_environment':op['environment']={**p.env,'fingerprint':'b'*64}
    elif change=='other_assignment':work['assignment']['assignmentId']=999
    elif change=='pending':work['pending']=str(uuid4())
    else:work['binding']['expiresAtUtc']='2020-01-01T00:00:00Z'
    before=len(p.calls)
    with pytest.raises(HTTPException):p.service.review_order(p.id,command.operation_id)
    assert len(p.calls)==before


def test_unknown_pending_operation_stays_pending_when_source_explicitly_reports_missing(pilot):
    p=pilot;p.fail['assign']=True;command,_=assigned(p);p.fail['operation_missing']=True
    with pytest.raises(HTTPException,match='siie_finance_operation_not_found'):p.service.reconcile(p.id)
    assert p.service.read(p.id)['pending']==command.operation_id


def test_revoked_authority_preserves_receipt_without_exposing_result(pilot,monkeypatch):
    p=pilot;original=client.request;revoked=[False]
    def remote(*a,**kw):
        result=original(*a,**kw);revoked[0]=True;return result
    def who(*a):
        if revoked[0]:raise HTTPException(403,'permission_denied')
        return {'UserId':str(uuid4())}
    monkeypatch.setattr(client,'request',remote);monkeypatch.setattr(journey,'actor',who)
    with pytest.raises(HTTPException,match='permission_denied'):p.command('binding')
    assert p.store[('sf',p.id)]['private']['binding']['bindingId']
    assert p.calls[-1]==('POST','Conversacion.aspx')


def test_sender_sql_is_bound_to_real_incoming_route_and_unique_identity(env,monkeypatch):
    def rows(c,sql,*args):
        assert sql.count('?')==len(args)
        parse_sql(postgres_sql(sql,layout()['tables']).replace('%s','NULL'))
        assert "r.ActorKind='external'" in sql and "a.Channel='whatsapp'" in sql
        return []
    monkeypatch.setattr(journey.db,'rows',rows)
    settings=SimpleNamespace(ticket={'context':[[1,str(uuid4())]]})
    with pytest.raises(HTTPException,match='siie_finance_verified_sender_required'):journey.sender(None,settings,str(uuid4()))


@pytest.mark.parametrize("phones,expected", [
    (["573010000001"], "573010000001"),
    ([], "CO.FixtureAlias"),
    (["573010000001", "573010000002"], "CO.FixtureAlias"),
    (["invalid"], "CO.FixtureAlias"),
])
def test_finance_resolves_only_unambiguous_live_meta_phone_of_same_chat(monkeypatch, phones, expected):
    institution, identity, account, conversation = (str(uuid4()) for _ in range(4))
    def rows(c, sql, *args):
        assert args == (institution, account, identity, conversation, "CO.FixtureAlias")
        assert "m.Direction='incoming'" in sql and "r.ActorKind='external'" in sql
        assert "$.whatsappUserId" in sql and "wa_history_in" in sql
        parse_sql(postgres_sql(sql, layout()["tables"]).replace("%s", "NULL"))
        return [{"Phone": phone} for phone in phones]
    monkeypatch.setattr(journey.db, "rows", rows)
    settings = SimpleNamespace(ticket={"context": [[1, institution]]})
    assert journey.verified_wa_id(None, settings, identity, account, conversation, "CO.FixtureAlias") == expected


def test_local_catalog_mapping_checks_full_environment_and_parses_pg(env,monkeypatch):
    from app.institutional import siie_local
    class Cursor:
        def execute(self,sql,*args):
            assert sql.count('?')==len(args)
            parse_sql(postgres_sql(sql,layout()['tables']).replace('%s','NULL'))
            assert args[3:]==(env['fingerprint'],env['base_url'],'123')
            return self
        def fetchall(self):return []
    settings=SimpleNamespace(ticket={'context':[[1,str(uuid4())]]})
    assert siie_local.mapped_programs(Cursor(),settings,{'environment':env,'program_id':'123'})==[]
    key=siie_local.source_section(1,'offer',env)
    monkeypatch.setenv('SIIE_BASE_URL','https://siie.example.test/SIIEWEBPLUS/')
    assert key!=siie_local.source_section(1,'offer')
    monkeypatch.setattr(siie_local,'one',lambda *a:{'Document':json.dumps({'environment':env})})
    assert siie_local.local_source(None,settings,1) is None
