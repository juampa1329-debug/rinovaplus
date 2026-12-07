"""Delivery evidence, calendar, canonical replies and bounded SQL contracts."""

import json
from datetime import datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pglast import parse_sql
from pydantic import ValidationError

from app.institutional import campaign_inactivity as f, campaigns, contact_preference
from app.institutional.campaign_models import Flow
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


def flow(**overrides):
    data = dict(integration_id=str(uuid4()), followup_only=True,
                followup_origin="delivered_campaign", quiet_hours={"enabled": True},
                entry_conditions={"program_ids": [8]}, expires_local="2026-12-17T23:59",
                steps=[{"kind": "send", "meta_template_id": str(uuid4())},
                       {"kind": "wait", "wait_minutes": 1680},
                       {"kind": "send", "meta_template_id": str(uuid4())},
                       {"kind": "wait", "wait_minutes": 1440},
                       {"kind": "send", "meta_template_id": str(uuid4())}])
    return {**data, **overrides}


@pytest.mark.parametrize("changes", [{"contact_basis": "customer_request"}, {"followup_only": False},
    {"channel": "instagram"}, {"entry_conditions": {}}, {"expires_local": None},
    {"steps": [{"kind": "wait"}]}, {"entry_conditions": {"program_ids": [8], "followup_states": ["form_sent"]}}])
def test_delivery_mode_cannot_expand_to_service_window_or_unreviewed_flow(changes):
    with pytest.raises(ValidationError):
        Flow(**flow(**changes))


def test_delivery_mode_preserves_default_conversation_behavior():
    assert Flow(**flow()).followup_origin == "delivered_campaign"
    assert f.needs_inbound({"followup_only": True})
    assert not f.needs_inbound(flow())
    assert not f.campaign_origin({})


@pytest.mark.parametrize("elapsed,index,delta", [(0,0,8),(8,0,8),(35,0,35),(36,2,36),(59,2,59),(60,4,60),(100,4,100)])
def test_late_campaign_starts_at_current_milestone_without_catchup_burst(elapsed,index,delta):
    stamp = datetime(2026, 11, 26, 12)
    assert f.entry_phase(stamp, stamp + timedelta(hours=elapsed)) == (index, stamp + timedelta(hours=delta))


def test_waits_remain_at_absolute_original_delivery_milestones():
    stamp = datetime(2026, 11, 26, 12)
    run = {"Context": json.dumps({"source_delivered_at": stamp.isoformat()})}
    assert f.absolute_wait(run, 1) == stamp + timedelta(hours=36)
    assert f.absolute_wait(run, 3) == stamp + timedelta(hours=60)
    assert f.absolute_wait(run, 0) is None
    assert f.absolute_wait({"Context": "{}"}, 1) is None


@pytest.mark.parametrize("delivery", [False, True])
def test_exact_bounded_receipt_query_parses_and_retains_delivery_reply_dedupe_guards(monkeypatch, delivery):
    settings = SimpleNamespace(postgres_profile=True)
    doc = flow(followup_origin="delivered_campaign" if delivery else "conversation")
    monkeypatch.setattr(f, "institution", lambda _: "institution")
    def capture(c, sql, *args):
        assert sql.count("?") == len(args)
        translated = postgres_sql(sql, layout()["tables"]).replace("%s", "NULL")
        parse_sql(translated)
        assert "MATERIALIZED" in translated
        assert "q.QueueId IN" in sql and json.loads(args[2]) == ["one", "two"]
        assert ("received.CreatedAt<=q.CreatedAt" in sql) is not delivery
        assert ("crm_broadcast7.Campaign b" in sql) is delivery
        assert ("im.CreatedAt>=q.CreatedAt" in sql) is delivery
        assert "q.ExternalId" in sql and "receipt.Status='processed'" in sql
        assert "inactivity_queue_id" in sql and "trigger_version" not in sql
        if delivery:
            assert "q.State IN('delivered','read')" in sql
            assert "COALESCE(rg.TargetContactId,ri.ContactId)=p.ContactId" in sql
        return None
    monkeypatch.setattr(f, "one", capture)
    f.eligible_job(None, settings, doc, {"RecordId": "trigger", "idle_minutes": 480}, ["one", "two"])
    with pytest.raises(ValueError):
        f.eligible_job(None, settings, doc, {}, ["bad"] * 25)


def test_frontier_uses_keyset_and_programs_before_bounded_receipt_check(monkeypatch):
    monkeypatch.setattr(f, "institution", lambda _: "inst")
    monkeypatch.setattr(f, "catalog_programs", lambda *_: [{"ProgramId":8,"Name":"Cocina"}])
    def capture(c, sql, *args):
        assert sql.count("?") == len(args)
        translated = postgres_sql(sql, layout()["tables"]).replace("%s", "NULL")
        parse_sql(translated)
        assert "CONVERT(" not in translated.upper()
        assert "TOP(24)" in sql and "WebhookEvent" not in sql
        assert "q.CreatedAt>?" in sql and "p.ProgramId IN" in sql
        assert "LOWER(p.Interests)" in sql
        assert "newer_grant.VersionNo>cg.VersionNo" in sql
        assert "cg.ExpiresAt>SYSUTCDATETIME()" in sql and "cv.ControlMode='ai'" in sql
        return []
    monkeypatch.setattr(f, "rows", capture)
    assert f.frontier(None, None, flow(), (datetime(2026,11,26), str(uuid4()))) == []


def test_frozen_anchor_needs_real_delivery_and_canonical_no_reply(monkeypatch):
    monkeypatch.setattr(f, "institution", lambda _: "inst")
    def capture(c, sql, *args):
        assert sql.count("?") == len(args)
        parse_sql(postgres_sql(sql, layout()["tables"]).replace("%s", "NULL"))
        assert args[-1] == "frozen-queue" and "q.QueueId=?" in sql
        assert "q.State IN('delivered','read')" in sql and "a.QueueId=q.QueueId" in sql
        assert "im.CreatedAt>=q.CreatedAt" in sql and "p.ContactId" in sql
        assert "JSON_VALUE(b.Document,'$.flow_id') IS NULL" in sql
        return None
    monkeypatch.setattr(f, "one", capture)
    assert f.anchor(None, None, flow(), {"IdentityId": "identity"}, "frozen-queue") is None


@pytest.mark.parametrize("has_delivery,consent,blocked,expected", [
    (True,True,False,None), (False,True,False,"campaign_delivered_without_reply_required"),
    (True,False,False,"marketing_consent_required"), (True,True,True,"no_contact")])
def test_cold_followup_keeps_consent_and_optout_without_inventing_inbound(monkeypatch,has_delivery,consent,blocked,expected):
    from app.institutional import siie_classification
    monkeypatch.setattr(siie_classification, "blocked", lambda *_: False)
    monkeypatch.setattr(campaigns, "marketing_allowed", lambda *_: consent)
    monkeypatch.setattr(campaigns, "filters_for", lambda *_: [])
    monkeypatch.setattr(contact_preference, "blocked", lambda *_: blocked)
    monkeypatch.setattr(f, "anchor", lambda *_: {"QueueId": "source"} if has_delivery else None)
    p = dict(IntegrationId="account", IdentityId="identity", CanonicalContactId="person",
             ControlMode="ai", ConversationState="open", IncomingCount=0, LastIncomingAt=None)
    doc = dict(integration_id="account", followup_only=True, followup_origin="delivered_campaign")
    assert campaigns.reasons(None, None, doc, p) == ([expected] if expected else [])
    assert p["IncomingCount"] == 0 and p["LastIncomingAt"] is None


@pytest.mark.parametrize("scenario,eligible", [("delivered",True),("read",True),("accepted",False),
    ("missing_receipt",False),("reply",False),("alias_reply",False),("reply_before",True),
    ("wrong_program",False),("flow_source",False),("other_account",False),("forged_identity",False)])
def test_actual_anchor_relations_reject_non_delivery_foreign_sources_and_canonical_replies(monkeypatch,scenario,eligible):
    import sqlite3
    db=sqlite3.connect(":memory:")
    for schema in ("crm","crm_channels2","crm_workspace","crm_broadcast7","crm_campaign8"):
        db.execute(f"ATTACH DATABASE ':memory:' AS {schema}")
    db.executescript("""
      CREATE TABLE crm.Contact(ContactId TEXT,Program TEXT);
      CREATE TABLE crm_workspace.Merge(SourceContactId TEXT,TargetContactId TEXT,Active INT);
      CREATE TABLE crm_channels2.ExternalIdentity(InstitutionId TEXT,IntegrationId TEXT,IdentityId TEXT,ContactId TEXT);
      CREATE TABLE crm_channels2.SendJob(InstitutionId TEXT,IntegrationId TEXT,QueueId TEXT,IdentityId TEXT,State TEXT,CreatedAt TEXT,ExternalId TEXT);
      CREATE TABLE crm_channels2.WebhookEvent(InstitutionId TEXT,IntegrationId TEXT,ProviderEventId TEXT,Kind TEXT,Status TEXT,Payload TEXT,CreatedAt TEXT);
      CREATE TABLE crm_channels2.MessageRoute(InstitutionId TEXT,IdentityId TEXT,MessageId TEXT,ActorKind TEXT);
      CREATE TABLE crm.Message(MessageId TEXT,Direction TEXT,CreatedAt TEXT);
      CREATE TABLE crm_broadcast7.Attempt(InstitutionId TEXT,QueueId TEXT,RecipientId TEXT);
      CREATE TABLE crm_broadcast7.Recipient(InstitutionId TEXT,RecipientId TEXT,CampaignId TEXT,IdentityId TEXT,Snapshot TEXT);
      CREATE TABLE crm_broadcast7.Campaign(InstitutionId TEXT,CampaignId TEXT,IntegrationId TEXT,Document TEXT);
      CREATE TABLE crm_campaign8.Step(InstitutionId TEXT,NativeCampaignId TEXT);
    """)
    db.execute("INSERT INTO crm.Contact VALUES('canonical','Cocina')")
    db.execute("INSERT INTO crm_workspace.Merge VALUES('alias','canonical',1)")
    db.executemany("INSERT INTO crm_channels2.ExternalIdentity VALUES('inst','account',?,?)",[("identity","canonical"),("sibling","alias")])
    state="accepted" if scenario=="accepted" else "read" if scenario=="read" else "delivered"
    db.execute("INSERT INTO crm_channels2.SendJob VALUES('inst','account','queue','identity',?,'2026-11-26T12:00','wamid')",(state,))
    if scenario!="missing_receipt":
        db.execute("INSERT INTO crm_channels2.WebhookEvent VALUES('inst','account','wamid','status','processed',?,'2026-11-26T12:01')",(json.dumps({"text":state}),))
    db.execute("INSERT INTO crm_broadcast7.Attempt VALUES('inst','queue','recipient')")
    db.execute("INSERT INTO crm_broadcast7.Recipient VALUES('inst','recipient','campaign',?,?)",(
        "forged" if scenario=="forged_identity" else "identity",
        json.dumps({"audience_profile":{"program":"Otro" if scenario=="wrong_program" else "Cocina"}})))
    db.execute("INSERT INTO crm_broadcast7.Campaign VALUES('inst','campaign',?,?)",(
        "foreign" if scenario=="other_account" else "account",json.dumps({"flow_id":"synthetic"} if scenario=="flow_source" else {})))
    if scenario in {"reply","alias_reply","reply_before"}:
        db.execute("INSERT INTO crm_channels2.MessageRoute VALUES('inst',?,'message','external')",("sibling" if scenario=="alias_reply" else "identity",))
        db.execute("INSERT INTO crm.Message VALUES('message','incoming',?)",("2026-11-25T12:00" if scenario=="reply_before" else "2026-11-26T12:02",))
    monkeypatch.setattr(f,"institution",lambda _:"inst")
    def read(c,sql,*args):
        converted=sql.replace("TOP(1) ","").replace("COLLATE Latin1_General_100_BIN2","COLLATE BINARY").replace("JSON_VALUE(","json_extract(")
        cursor=db.execute(converted,args)
        row=cursor.fetchone()
        return dict(zip([x[0] for x in cursor.description],row,strict=True)) if row else None
    monkeypatch.setattr(f,"one",read)
    assert bool(f.anchor(None,None,{"integration_id":"account"},{"IdentityId":"identity", "Program":"Cocina"},"queue")) is eligible
    db.close()


def test_declared_import_interest_projects_only_exact_current_catalog_without_writes(monkeypatch):
    monkeypatch.setattr(f, "institution", lambda _: "inst")
    monkeypatch.setattr(f, "rows", lambda *_: [{"ProgramId":8,"Name":"Cocina"}, {"ProgramId":9,"Name":"Cocina"}, {"ProgramId":10,"Name":"Turismo"}])
    p = {"ProgramId":None,"Program":"","Interests":"COCINA"}
    f.project_program(None,None,flow(entry_conditions={"program_ids":[8,9]}),p)
    assert p["ProgramId"] == 8 and p["DeclaredFollowupProgram"]
    assert f.offered_program(p,{"SourceSnapshot":json.dumps({"audience_profile":{"program":"Sin dato"},"body":"Conoce Cocina. Una oportunidad."})})
    assert not f.offered_program(p,{"SourceSnapshot":json.dumps({"body":"Conoce Turismo"})})
    assert not f.offered_program(p,{"SourceSnapshot":json.dumps({"body":"Conoce Cocinando"})})
    for interest in ("Cocina | Turismo", "Otro", ""):
        ambiguous = {"ProgramId":None,"Program":"","Interests":interest}
        f.project_program(None,None,flow(),ambiguous)
        assert ambiguous["ProgramId"] is None
    existing = {"ProgramId":10,"Program":"Turismo","Interests":"Cocina"}
    f.project_program(None,None,flow(),existing)
    assert existing["ProgramId"] == 10


def test_reviewed_alias_for_merged_barismo_routes_without_fuzzy_or_cross_program_match(monkeypatch):
    monkeypatch.setattr(f,"catalog_programs",lambda *_:[
        {"ProgramId":8,"Name":"Barismo y Bartender","Profile":json.dumps({"aliases":"Barismo, Bartender"})},
        {"ProgramId":10,"Name":"Otro","Profile":json.dumps({"aliases":"Compartido"})},
        {"ProgramId":11,"Name":"Distinto","Profile":json.dumps({"aliases":"Compartido"})}])
    for alias in ("BARISMO","BARTENDER"):
        p={"ProgramId":None,"Interests":alias}
        f.project_program(None,None,flow(),p)
        assert p["ProgramId"] == 8
        assert f.offered_program(p,{"SourceSnapshot":json.dumps({"body":"Conoce Barismo y Bartender."})})
        assert not f.offered_program(p,{"SourceSnapshot":json.dumps({"body":"Conoce Cocina."})})
    ambiguous={"ProgramId":None,"Interests":"Compartido"}
    f.project_program(None,None,flow(entry_conditions={"program_ids":[10,11]}),ambiguous)
    assert ambiguous["ProgramId"] is None


def test_native_broadcast_uses_verified_declared_program_without_mutating_approved_flow():
    from copy import deepcopy
    doc = Flow(**flow()).model_dump(mode="json")
    step = doc["steps"][0]
    step["variables"] = {"body.1":{"source":"customer_first_name","value":""},
                         "body.2":{"source":"program","value":""},
                         "body.3":{"source":"literal","value":"Beca opcional"}}
    original = deepcopy(step)
    projected = {"Program":"Cocina", "DeclaredFollowupProgram":True}
    selected = campaigns.send_document(doc,step,"A",person=projected)
    assert selected["variables"]["body.2"] == {"source":"literal","value":"Cocina"}
    assert selected["variables"]["body.1"] == original["variables"]["body.1"]
    assert selected["variables"]["body.3"] == original["variables"]["body.3"]
    assert step == original
    assert campaigns.send_document(doc,step,"A")["variables"]["body.2"]["source"] == "program"
    doc["followup_origin"] = "conversation"
    assert campaigns.send_document(doc,step,"A",person=projected)["variables"]["body.2"] == {"source":"literal","value":"Cocina"}
