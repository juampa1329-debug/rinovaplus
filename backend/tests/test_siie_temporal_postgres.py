"""Persistent webhook receipts/order in disposable PostgreSQL, no SIIE calls."""
import hmac
import json
import os
import time
from datetime import datetime,timedelta,timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.institutional import siie_webhook as hook,siie_records as records
from app.institutional.db import institution
from app.institutional.store import transaction


def test_future_event_remains_deduplicated_across_ingress_instances_and_connections(monkeypatch):
    if os.getenv("RINOVA_P24_LOAD")!="1":pytest.skip("requires disposable localhost:55425 fixture")
    from tools.p24_load_rehearsal import settings
    s=settings();base="https://siie.example.test/SIIEWebPlusTest/";key="fixture-persistent-hmac-only-1234567890"
    monkeypatch.setenv("SIIE_BASE_URL",base)
    monkeypatch.setenv("SIIE_API_HOSTS","siie.example.test")
    monkeypatch.setenv("SIIE_WEBHOOK_SECRET",key)
    monkeypatch.setenv("SIIE_WEBHOOK_AUTH_MODE","hmac")
    monkeypatch.setenv("SIIE_TEMPORAL_POLICIES",json.dumps({base:"ignore_remote_clock"}))
    monkeypatch.setattr(hook,"config",lambda *_:{"webhook_enabled":True,"stage_key":"unused"})
    value=dict(schema_version="siie-crm-event-v1",event_id=str(uuid4()),event_type="documents.updated",
        occurred_at=(datetime.now(timezone.utc)+timedelta(days=900)).isoformat(),sequence=10,
        documento="CLOCKTEST01",idEstudiante=900001,idOferta=900002,idPeriodo=900003)
    def send(value,*,wrong=False,pretty=False):
        raw=json.dumps(value,indent=2 if pretty else None).encode();stamp=str(int(time.time())+31536000)
        signature=hmac.digest((key if not wrong else "wrong-test-key").encode(),b"rinovaplus-siie-v1."+stamp.encode()+b"."+raw,"sha256").hex()
        return hook.Ingress(s).receive({"x-siie-timestamp":stamp,"x-siie-signature":"sha256="+signature},raw)
    def counts():
        with transaction(s,anonymous=True) as c:
            return (c.execute("SELECT COUNT(*) FROM crm.Contact").fetchval(),c.execute("SELECT COUNT(*) FROM crm_channels2.SendJob").fetchval())
    original=counts()
    with pytest.raises(HTTPException,match="siie_webhook_signature_rejected"):send(value,wrong=True)
    with transaction(s,anonymous=True) as c:assert records.get(c,s,"se",value['event_id']) is None
    first=send(value);again=send(value,pretty=True)
    assert first['duplicate'] is False and again['duplicate'] is True
    link=hook.person_ref(s,value)
    with transaction(s,anonymous=True) as c:
        receipt=records.get(c,s,"se",value['event_id']);snapshot=records.get(c,s,"sl",link)
        assert receipt['revision']==snapshot['revision']==1
        assert receipt['private']['event']['occurred_at']==value['occurred_at']
        assert snapshot['private']['sequence']==10
    with pytest.raises(HTTPException,match="siie_webhook_event_conflict"):send({**value,"sequence":11})
    old={**value,"event_id":str(uuid4()),"sequence":9}
    assert send(old)['projection']=='stale_ignored'
    assert send(old)['duplicate'] is True
    with transaction(s,anonymous=True) as c:
        assert records.get(c,s,"sl",link)==snapshot
        for identity in [value['event_id'],old['event_id']]:assert records.get(c,s,"se",identity)['revision']==1
        assert c.execute("SELECT COUNT(*) FROM crm_access.Setting WHERE InstitutionId=? AND Section IN(?,?)",institution(s),records.section('se',value['event_id']),records.section('se',old['event_id'])).fetchval()==2
    assert counts()==original
