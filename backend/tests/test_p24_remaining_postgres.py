"""Range-first plans must preserve page boundaries and authenticated origins."""
import json
import os
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.institutional import broadcast_conversation as entry, campaign_inactivity as inactivity
from app.institutional.db import institution
from app.institutional.postgres_dialect import Cursor
from test_p24_query_equivalence_postgres import FIELDS as COMMON_FIELDS


@pytest.fixture
def database():
    if os.getenv("RINOVA_P24_LOAD") != "1":
        pytest.skip("requires disposable localhost:55425 fixture")
    from tools.p24_load_rehearsal import connect_admin, settings
    s=settings()
    fields={**COMMON_FIELDS,
        "crm.Conversation":"ConversationId uuid PRIMARY KEY,ContactId uuid,State text,ControlMode text",
        "crm.Contact":"ContactId uuid PRIMARY KEY,ProgramId int,Interests text",
        "crm_channels2.ExternalMessage":"InstitutionId uuid,IntegrationId uuid,MessageId uuid,ExternalId text",
        "crm_broadcast7.Consent":"InstitutionId uuid,IdentityId uuid,IntegrationId uuid,State text,ExpiresAt timestamp,VersionNo int",
        "crm_agents5.Program":"InstitutionId uuid,ProgramId int,Name text,Active int",
        "crm_access.Setting":"InstitutionId uuid,Section text,Document text",
        "crm_broadcast7.Recipient":"InstitutionId uuid,RecipientId uuid,CampaignId uuid,IdentityId uuid,CurrentQueueId uuid,Snapshot text",
        "crm_broadcast7.Campaign":"InstitutionId uuid,CampaignId uuid,IntegrationId uuid,Document text,Name text"}
    conn=connect_admin();raw=conn.cursor()
    mapping={name:"dbo.p24remaining_"+str(n) for n,name in enumerate(fields)}
    columns={p.split()[0].lower():p.split()[0] for value in fields.values() for p in value.split(",")}
    try:
        for name,definition in fields.items():
            raw.execute("CREATE TABLE rinovaplus_crm."+mapping[name].split(".")[1]+"("+definition+")")
        yield Cursor(raw,mapping,columns),s
    finally:
        conn.rollback();raw.close();conn.close()


@pytest.mark.parametrize("origin",["conversation","delivered_campaign"])
@pytest.mark.parametrize("after",[False,True])
@pytest.mark.parametrize("case",["normal","expired_consent","revoked_latest","human","closed","synthetic_campaign",
    "wrong_recipient","canonical_merge","other_program","declared_alias","sent","wrong_integration","excluded"])
def test_frontier_keeps_qualified_pages_and_range_ties(database,origin,after,case):
    c,s=database
    inst=institution(s);account=str(uuid4());other=str(uuid4())
    at=datetime.now(timezone.utc).replace(tzinfo=None)-timedelta(hours=2)
    c.execute("INSERT crm_agents5.Program VALUES(?,13,'Turismo',1)",inst)
    c.execute("INSERT crm_access.Setting VALUES(?,'program-commercial-13',?)",inst,json.dumps(dict(aliases="Hoteleria")))
    for j in range(60):
        contact,conv,identity,recipient,campaign=[str(uuid4()) for _ in range(5)]
        queue=str(UUID(int=1000+j))
        c.execute("INSERT crm.Contact VALUES(?,13,'')",contact)
        c.execute("INSERT crm.Conversation VALUES(?,?,'open','ai')",conv,contact)
        c.execute("INSERT crm_channels2.ExternalIdentity VALUES(?,?,?,?,?,NULL)",inst,identity,account,contact,conv)
        c.execute("INSERT crm_channels2.SendJob VALUES(?,?,?,?,NULL,NULL,'delivered',?)",inst,queue,account,identity,at+timedelta(seconds=j//2))
        c.execute("INSERT crm_broadcast7.Consent VALUES(?,?,?,'granted',?,1)",inst,identity,account,at+timedelta(days=2))
        c.execute("INSERT crm_broadcast7.Attempt VALUES(?,?,?)",inst,queue,recipient)
        c.execute("INSERT crm_broadcast7.Recipient(InstitutionId,RecipientId,CampaignId,IdentityId) VALUES(?,?,?,?)",inst,recipient,campaign,identity)
        c.execute("INSERT crm_broadcast7.Campaign(InstitutionId,CampaignId,IntegrationId,Document) VALUES(?,?,?,'{}')",inst,campaign,account)
        if j>=12: continue
        if case=="expired_consent": c.execute("UPDATE crm_broadcast7.Consent SET ExpiresAt=? WHERE IdentityId=?",at,identity)
        elif case=="revoked_latest": c.execute("INSERT crm_broadcast7.Consent VALUES(?,?,?,'revoked',?,2)",inst,identity,account,at+timedelta(days=2))
        elif case=="human": c.execute("UPDATE crm.Conversation SET ControlMode='human' WHERE ConversationId=?",conv)
        elif case=="closed": c.execute("UPDATE crm.Conversation SET State='closed' WHERE ConversationId=?",conv)
        elif case=="synthetic_campaign": c.execute("INSERT crm_campaign8.Step VALUES(?,?)",inst,campaign)
        elif case=="wrong_recipient": c.execute("UPDATE crm_broadcast7.Recipient SET IdentityId=? WHERE RecipientId=?",other,recipient)
        elif case=="canonical_merge":
            target=str(uuid4())
            c.execute("UPDATE crm.Contact SET ProgramId=26 WHERE ContactId=?",contact)
            c.execute("INSERT crm.Contact VALUES(?,13,'')",target)
            c.execute("INSERT crm_workspace.Merge VALUES(?,?,1)",contact,target)
        elif case in {"other_program","excluded"}: c.execute("UPDATE crm.Contact SET ProgramId=26 WHERE ContactId=?",contact)
        elif case=="declared_alias": c.execute("UPDATE crm.Contact SET ProgramId=NULL,Interests='hoteleria' WHERE ContactId=?",contact)
        elif case=="sent": c.execute("UPDATE crm_channels2.SendJob SET State='sent' WHERE QueueId=?",queue)
        elif case=="wrong_integration": c.execute("UPDATE crm_channels2.SendJob SET IntegrationId=? WHERE QueueId=?",other,queue)
    conditions=dict(program_ids=[13])
    if case=="excluded": conditions["excluded_program_ids"]=[26]
    doc=dict(integration_id=account,followup_origin=origin,entry_conditions=conditions)
    old=SimpleNamespace(ticket=s.ticket,postgres_profile=False)
    first=inactivity.frontier(c,old,doc)
    cursor=(first[-1]["CreatedAt"],str(first[-1]["QueueId"])) if after else None
    assert inactivity.frontier(c,s,doc,cursor)==inactivity.frontier(c,old,doc,cursor)
    # No early TOP may hide late eligible rows, and tied timestamps must advance.
    seen=[];cursor=None
    while page:=inactivity.frontier(c,s,doc,cursor):
        assert len(page)<=24
        seen.extend(str(row["QueueId"]) for row in page)
        cursor=(page[-1]["CreatedAt"],str(page[-1]["QueueId"]))
    assert len(seen)==len(set(seen)) and 0<len(seen)<=60
    assert inactivity.frontier(c,s,doc)==first


@pytest.mark.parametrize("case",["valid","context_older","wrong_context","unprocessed","wrong_account",
    "wrong_identity","not_current","unsent","wrong_conversation","wrong_title","not_incoming"])
def test_origin_keeps_exact_message_account_recipient_and_context(database,case):
    c,s=database;inst=institution(s)
    account,identity,conv,incoming=[str(uuid4()) for _ in range(4)]
    at=datetime.now(timezone.utc).replace(tzinfo=None)
    c.execute("INSERT crm.Message VALUES(?,?,10,'incoming',?)",incoming,conv,at)
    c.execute("INSERT crm_channels2.ExternalMessage VALUES(?,?,?,'inbound')",inst,account,incoming)
    c.execute("INSERT crm_channels2.MessageRoute VALUES(?,?,?,?,'external')",inst,account,identity,incoming)
    provider=dict(type="button",button=dict(text=entry.LABEL))
    if case in {"context_older","wrong_context"}: provider["context"]={"id":"out-0" if case=="context_older" else "other"}
    if case=="wrong_title": provider["button"]["text"]="Otra acción"
    c.execute("INSERT crm_channels2.WebhookEvent VALUES(?,?,?,'message','processed',?,?)",inst,account,"inbound",json.dumps(dict(provider=provider)),at)
    for j in range(2):
        out,queue,recipient,campaign=[str(uuid4()) for _ in range(4)]
        c.execute("INSERT crm.Message VALUES(?,?,?,'outgoing',?)",out,conv,j+1,at-timedelta(minutes=1))
        c.execute("INSERT crm_channels2.SendJob VALUES(?,?,?,?,?,?,'delivered',?)",inst,queue,account,identity,out,"out-"+str(j),at)
        c.execute("INSERT crm_broadcast7.Attempt VALUES(?,?,?)",inst,queue,recipient)
        snapshot=json.dumps(dict(audience_profile=dict(program="Turismo"),body="Turismo vigente"))
        c.execute("INSERT crm_broadcast7.Recipient VALUES(?,?,?,?,?,?)",inst,recipient,campaign,identity,queue,snapshot)
        c.execute("INSERT crm_broadcast7.Campaign VALUES(?,?,?,'{}','Turismo')",inst,campaign,account)
    if case=="unprocessed": c.execute("UPDATE crm_channels2.WebhookEvent SET Status='quarantined'")
    elif case=="wrong_account": c.execute("UPDATE crm_broadcast7.Campaign SET IntegrationId=?",str(uuid4()))
    elif case=="wrong_identity": c.execute("UPDATE crm_broadcast7.Recipient SET IdentityId=?",str(uuid4()))
    elif case=="not_current": c.execute("UPDATE crm_broadcast7.Recipient SET CurrentQueueId=?",str(uuid4()))
    elif case=="unsent": c.execute("UPDATE crm_channels2.SendJob SET State='queued'")
    elif case=="wrong_conversation": c.execute("UPDATE crm.Message SET ConversationId=? WHERE Direction='outgoing'",str(uuid4()))
    elif case=="not_incoming": c.execute("UPDATE crm.Message SET Direction='outgoing' WHERE MessageId=?",incoming)
    history=[dict(MessageId=incoming,Sequence=10,Direction="incoming",Body=entry.LABEL)]
    old=SimpleNamespace(ticket=s.ticket,postgres_profile=False)
    before=entry.origin(c,old,conv,history)
    assert entry.origin(c,s,conv,history)==before
    assert bool(before) is (case in {"valid","context_older"})
