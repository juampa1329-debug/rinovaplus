"""Real authorized CRM responses against the old empty-search predicate."""
import json
import os

import pytest
from fastapi.testclient import TestClient

from app.institutional.api import create_app
from app.institutional.auth import cookie_name
from app.institutional.channel_workspace import Workspace
from app.institutional.db import institution
from app.institutional.postgres_dialect import Cursor


LEGACY = ("EXISTS(SELECT 1 FROM crm.Contact f WHERE "
    "(f.ContactId=p.ContactId OR EXISTS(SELECT 1 FROM crm_workspace.Merge g "
    "WHERE g.Active=1 AND g.TargetContactId=p.ContactId AND g.SourceContactId=f.ContactId)) "
    "AND (?='' OR f.Name LIKE ? OR f.Phone LIKE ? OR EXISTS(SELECT 1 FROM "
    "crm_channels2.ExternalIdentity phoneIdentity WHERE phoneIdentity.InstitutionId=? "
    "AND phoneIdentity.ContactId=f.ContactId AND phoneIdentity.ExternalId LIKE ?)))")


@pytest.mark.parametrize("filters", ["", "?stage=Nuevo", "?origin=social", "?origin=siie", "?city=SINTETICA", "?contactType=lead"])
def test_empty_search_preserves_full_crm_results_and_metadata(monkeypatch, filters):
    if os.getenv("RINOVA_P24_LOAD") != "1":
        pytest.skip("requires disposable localhost:55425 fixture")
    from tools.p24_load_rehearsal import PREFIX, SESSIONS, settings
    s = settings()
    owner = json.loads(SESSIONS.read_text(encoding="utf-8"))["users"][0]
    client = TestClient(create_app(s, workspace=Workspace(s)), base_url="http://127.0.0.1:4178", client=("127.0.0.1", 50000),
        headers={"X-CRM-Local": "1"}, cookies={cookie_name(s): owner["token"]})
    before = Cursor.execute
    seen = []
    legacy = False
    marker = "(?='' OR p.Stage=?)"
    def execute(c, sql, *args):
        if marker in sql and "crm.Contact p" in sql:
            assert "SELECT 1 FROM crm.Contact f" not in sql
            seen.append(legacy)
            if legacy:
                index = sql.index(marker)
                offset = sql[:index].count("?")
                sql = sql[:index] + LEGACY + " AND " + sql[index:]
                args = (*args[:offset], "", "%", "%", institution(s), "%", *args[offset:])
        return before(c, sql, *args)
    monkeypatch.setattr(Cursor, "execute", execute)
    try:
        result = client.get(PREFIX + "clients" + filters)
        assert result.status_code == 200, result.text
        legacy = True
        old = client.get(PREFIX + "clients" + filters)
        assert old.status_code == 200, old.text
        assert result.json() == old.json()
        assert seen == [False, False, True, True]
        if not filters:
            assert len(result.json()["items"]) == 25
    finally:
        client.close()


@pytest.mark.parametrize("filters",["","?q=Sintetico+0001","?origin=social"])
def test_client_risk_batch_preserves_complete_authorized_api_response(monkeypatch,filters):
    if os.getenv("RINOVA_P24_LOAD")!="1":pytest.skip("requires disposable localhost:55425 fixture")
    from tools.p24_load_rehearsal import PREFIX,SESSIONS,settings
    from app.institutional import inbox_risk
    from app.institutional.workspace import risk
    s=settings();owner=json.loads(SESSIONS.read_text(encoding="utf-8"))["users"][0]
    client=TestClient(create_app(s,workspace=Workspace(s)),base_url="http://127.0.0.1:4178",client=("127.0.0.1",50000),
        headers={"X-CRM-Local":"1"},cookies={cookie_name(s):owner["token"]})
    try:
        result=client.get(PREFIX+"clients"+filters,headers={"X-CRM-Performance":"1"})
        assert result.status_code==200,result.text
        def legacy(c,items):
            for row in items:row["risk"]=risk(c,row["id"])
        monkeypatch.setattr(inbox_risk,"populate_contacts",legacy)
        old=client.get(PREFIX+"clients"+filters,headers={"X-CRM-Performance":"1"})
        assert old.status_code==200,old.text
        assert result.json()==old.json()
        if not filters:
            assert 'db_queries;desc="42"' in result.headers["Server-Timing"]
            assert 'db_queries;desc="188"' in old.headers["Server-Timing"]
    finally:client.close()
