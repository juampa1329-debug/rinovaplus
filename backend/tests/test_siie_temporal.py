"""Synthetic clock exceptions, cryptography and unchanged expiry rules."""
import hmac
import json
from datetime import datetime, timedelta, timezone

import httpx2 as httpx
import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.institutional import siie_api as api, siie_temporal as temporal, siie_webhook as hook
from app.institutional import siie_preicfes_client as finance
from test_siie_registration import event

BASE="https://siie.example.test/SIIEWebPlusTest/"
KEY="fixture-clock-signature-not-a-real-key-12345678"
NOW=1796418000


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setenv("SIIE_BASE_URL",BASE)
    monkeypatch.setenv("SIIE_API_HOSTS","siie.example.test")
    monkeypatch.setenv("SIIE_API_TOKEN","fixture-clock-outbound-key-not-real-123456789")
    monkeypatch.setenv("SIIE_WEBHOOK_SECRET",KEY)
    monkeypatch.delenv("SIIE_TEMPORAL_POLICIES",raising=False)


def exception(monkeypatch):
    monkeypatch.setenv("SIIE_TEMPORAL_POLICIES",json.dumps({BASE:"ignore_remote_clock"}))


def headers(raw,stamp,key=KEY):
    stamp=str(stamp)
    return {"x-siie-timestamp":stamp,"x-siie-signature":"sha256="+hmac.digest(key.encode(),b"rinovaplus-siie-v1."+stamp.encode()+b"."+raw,"sha256").hex()}


def stamped(value):
    return dict(schema_version="siie-crm-commercial-v1",source_system="DBSIIE",source_revision="sha256:"+"a"*64,generated_at=value)


def test_exception_has_no_expiration_and_never_inherits_to_other_bases(env,monkeypatch):
    assert temporal.current().mode=="strict"
    exception(monkeypatch)
    assert temporal.current().ignore_remote_clock
    for base in ["https://siie.example.test/SIIEWEBPLUS/",BASE.lower(),BASE+"child/"]:
        monkeypatch.setenv("SIIE_BASE_URL",base)
        assert temporal.current().mode=="strict"
    monkeypatch.setenv("SIIE_BASE_URL",BASE)
    assert temporal.current().ignore_remote_clock
    monkeypatch.setenv("SIIE_TEMPORAL_POLICIES",json.dumps({BASE:"strict"}))
    assert temporal.current().mode=="strict"


@pytest.mark.parametrize("raw",['','[]','null','{"x":true}',json.dumps({BASE:{"mode":"ignore_remote_clock","until":"2099"}}),json.dumps({BASE:"temporary"}),'{"'+BASE+'":"strict","'+BASE+'":"ignore_remote_clock"}',json.dumps({BASE[:-1]:"ignore_remote_clock"}),json.dumps({BASE+"?x=/":"ignore_remote_clock"})," "*16385])
def test_invalid_policy_cannot_silently_enable_an_exception(env,monkeypatch,raw):
    monkeypatch.setenv("SIIE_TEMPORAL_POLICIES",raw)
    with pytest.raises(HTTPException,match="siie_temporal_policy_invalid"):temporal.current()


@pytest.mark.parametrize("days",[-730,730])
def test_generated_metadata_clock_is_ignored_without_changing_the_value(env,monkeypatch,days):
    text=(datetime.now(timezone.utc)+timedelta(days=days)).isoformat()
    value=stamped(text)
    with pytest.raises(HTTPException,match="siie_catalog_stale_or_mismatched"):api._fresh(value)
    exception(monkeypatch)
    api._fresh(value)
    assert value['generated_at']==text


@pytest.mark.parametrize("value",["2030-01-01","2030-01-01T01:02:03","invalid",None,42])
def test_date_format_and_timezone_are_required_even_with_exception(env,monkeypatch,value):
    exception(monkeypatch)
    with pytest.raises(HTTPException,match="siie_catalog_stale_or_mismatched"):api._fresh(stamped(value))
    with pytest.raises(ValidationError):hook.Event.model_validate(event(occurred_at=value),context=temporal.current())


def test_event_ignores_future_only_when_exact_environment_authorizes_it(env,monkeypatch):
    text=(datetime.now(timezone.utc)+timedelta(days=900)).isoformat()
    for context in [None,"shared_token",temporal.current()]:
        with pytest.raises(ValidationError):hook.Event.model_validate(event(occurred_at=text),context=context)
    exception(monkeypatch)
    assert hook.Event.model_validate(event(occurred_at=text),context=temporal.current()).occurred_at==text
    monkeypatch.setenv("SIIE_BASE_URL","https://siie.example.test/SIIEWEBPLUS/")
    with pytest.raises(ValidationError):hook.Event.model_validate(event(occurred_at=text),context=temporal.current())


@pytest.mark.parametrize("shift",[-31536000,-301,301,31536000])
def test_hmac_window_only_is_ignored_and_original_bytes_are_still_signed(env,monkeypatch,shift):
    raw=b'{ "synthetic": 1 }\n';stamp=NOW+shift
    with pytest.raises(HTTPException,match="siie_webhook_signature_rejected"):hook.verify(headers(raw,stamp),raw,now=NOW)
    exception(monkeypatch)
    assert hook.verify(headers(raw,stamp),raw,now=NOW).ignore_remote_clock
    for supplied,body in [(headers(raw,stamp,"different-credential"),raw),(headers(raw,stamp),raw+b' '),({**headers(raw,stamp),"x-siie-timestamp":str(stamp+1)},raw),({**headers(raw,stamp),"x-siie-signature":"sha256="+"0"*64},raw)]:
        with pytest.raises(HTTPException,match="siie_webhook_signature_rejected"):hook.verify(supplied,body,now=NOW)


@pytest.mark.parametrize("change",[{"x-siie-timestamp":"1796418000000"},{"x-siie-signature":"SHA256="+"a"*64}])
def test_header_format_is_not_relaxed(env,monkeypatch,change):
    exception(monkeypatch);raw=b'{}'
    with pytest.raises(HTTPException,match="siie_webhook_signature_rejected"):hook.verify({**headers(raw,NOW),**change},raw,now=NOW)


def test_token_mode_remains_separate_and_requires_the_original_credential(env,monkeypatch):
    exception(monkeypatch)
    monkeypatch.setenv("SIIE_WEBHOOK_TOKEN","fixture-only-current-shared-token-123456789")
    hook.verify_token({"authorization":"Bearer fixture-only-current-shared-token-123456789"})
    with pytest.raises(HTTPException,match="siie_webhook_token_rejected"):hook.verify_token({"authorization":"Bearer wrong-token"})


def test_existing_get_preserves_remote_time_and_cannot_switch_policy_during_io(env,monkeypatch):
    exception(monkeypatch);text=(datetime.now(timezone.utc)+timedelta(days=365)).isoformat();calls=[]
    def remote(request):
        calls.append(request)
        assert request.method=="GET" and str(request.url).startswith(BASE)
        assert request.headers['X-API-Key']=="fixture-clock-outbound-key-not-real-123456789"
        monkeypatch.setenv("SIIE_BASE_URL","https://siie.example.test/SIIEWEBPLUS/")
        return httpx.Response(200,json={**stamped(text),"items":[],"pagination":"keyset_live_catalog","next_cursor":None})
    result=api.read('programs',transport=httpx.MockTransport(remote))
    assert len(calls)==1 and result['data']['generated_at']==text and result['environment']['base_url']==BASE
    assert temporal.current().mode=="strict"


@pytest.mark.parametrize("status",[401,403])
def test_existing_get_access_refusal_cannot_fall_back_to_other_credentials(env,monkeypatch,status):
    exception(monkeypatch);calls=[]
    def remote(request):calls.append(request);return httpx.Response(status)
    with pytest.raises(HTTPException,match="siie_catalog_access_rejected"):api.read('programs',transport=httpx.MockTransport(remote))
    assert len(calls)==1


def test_binding_quote_and_local_expiry_stays_active(env,monkeypatch):
    exception(monkeypatch)
    for text in ['2020-01-01T00:00:00Z','2035-01-01T00:00:00']:
        with pytest.raises(HTTPException,match="siie_finance_expired"):finance.future(text)
    assert finance.future((datetime.now(timezone.utc)+timedelta(minutes=1)).isoformat())
