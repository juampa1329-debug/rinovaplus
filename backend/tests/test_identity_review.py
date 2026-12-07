import json
from datetime import datetime
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pglast import parse_sql
from contextlib import nullcontext

from app.institutional import identity_review as review
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


def test_review_is_paginated_institution_scoped_and_exposes_no_raw_payload(monkeypatch):
    value=dict(EventId=str(uuid4()),IntegrationId=str(uuid4()),ApplicationId=str(uuid4()),
               DisplayName="CBN",CreatedAt=datetime(2026,12,7),RowVersion=bytes.fromhex("00"*8),
               Payload=json.dumps({"text":"Conocer el programa","author":"secret-route","contact_name":"Ejemplo"}))
    def read(c,sql,*args):
        assert sql.count("?")==len(args)
        assert "e.InstitutionId=?" in sql and "identity_conflict" in sql
        assert args[-1]==25
        translated=postgres_sql(sql,layout()["tables"])
        assert '(ProviderName COLLATE "default") ILIKE' in translated
        assert '(DisplayName COLLATE "default") ILIKE' in translated
        parse_sql(translated.replace("%s","NULL"))
        return [value]*26
    monkeypatch.setattr(review.db,"rows",read)
    monkeypatch.setattr(review.db,"institution",lambda _:"inst")
    monkeypatch.setattr(review,"identity_review",lambda *_:{"candidates":[]})
    result=review.listing(None,None,"Ejemplo",25)
    assert result["has_more"] and len(result["items"])==25 and result["read_only"]
    assert "secret-route" not in json.dumps(result)
    assert result["items"][0]["message"]=="Conocer el programa"


def test_crm_reader_without_inbox_permission_cannot_read_messages(monkeypatch):
    monkeypatch.setattr(review,"transaction",lambda *a,**kw:nullcontext(None))
    def allow(c,s,authority,permission):
        if permission=="inbox.read":raise HTTPException(403,"forbidden")
    monkeypatch.setattr(review,"authorize",allow)
    monkeypatch.setattr(review,"listing",lambda *_: (_ for _ in ()).throw(AssertionError("must not read")))
    app=FastAPI();review.install(app,None)
    assert TestClient(app).get("/api/institution/workspace/identity-review").status_code==403
