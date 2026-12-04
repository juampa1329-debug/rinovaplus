"""Opt-in exact SQL equivalence, isolated disposable PostgreSQL only."""
import json
import os
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.institutional import campaign_inactivity as inactivity
from app.institutional.db import institution
from app.institutional.inbox_counts import unread_counts
from app.institutional.postgres_dialect import Cursor
from app.institutional.workspace import Workspace

FIELDS = {
    "crm.Conversation": "ConversationId uuid PRIMARY KEY,Unread int",
    "crm_channels.ExternalIdentity": "IdentityId uuid PRIMARY KEY,ConversationId uuid,Channel text",
    "crm_channels2.Integration": "InstitutionId uuid,IntegrationId uuid,Channel text",
    "crm_channels2.ExternalIdentity": "InstitutionId uuid,IdentityId uuid PRIMARY KEY,IntegrationId uuid,ContactId uuid,ConversationId uuid,LastIncomingAt timestamp",
    "crm_channels2.SendJob": "InstitutionId uuid,QueueId uuid PRIMARY KEY,IntegrationId uuid,IdentityId uuid,MessageId uuid,ExternalId text,State text,CreatedAt timestamp",
    "crm_channels2.WebhookEvent": "InstitutionId uuid,IntegrationId uuid,ProviderEventId text,Kind text,Status text,Payload text,CreatedAt timestamp",
    "crm_channels2.MessageRoute": "InstitutionId uuid,IntegrationId uuid,IdentityId uuid,MessageId uuid,ActorKind text",
    "crm.Message": "MessageId uuid PRIMARY KEY,ConversationId uuid,Sequence bigint,Direction text,CreatedAt timestamp",
    "crm_workspace.Merge": "SourceContactId uuid,TargetContactId uuid,Active int",
    "crm.Contact": "ContactId uuid PRIMARY KEY",
    "crm_broadcast7.Attempt": "InstitutionId uuid,QueueId uuid,RecipientId uuid",
    "crm_broadcast7.Recipient": "InstitutionId uuid,RecipientId uuid,CampaignId uuid,IdentityId uuid",
    "crm_broadcast7.Campaign": "InstitutionId uuid,CampaignId uuid,IntegrationId uuid,Document text",
    "crm_campaign8.Step": "InstitutionId uuid,NativeCampaignId uuid",
    "crm_campaign8.Event": "InstitutionId uuid,RecordId uuid,Kind text,Document text",
    "crm_campaign8.Record": "InstitutionId uuid,RecordId uuid,Kind text,Document text",
}


@pytest.fixture
def database():
    if os.getenv("RINOVA_P24_LOAD") != "1":
        pytest.skip("requires disposable localhost:55425 fixture; no production data")
    from tools.p24_load_rehearsal import connect_admin, settings
    s = settings()
    conn = connect_admin()
    raw = conn.cursor()
    mapping = {name: "dbo.p24eq_"+str(index) for index,name in enumerate(FIELDS)}
    columns = {part.split()[0].lower(): part.split()[0] for fields in FIELDS.values() for part in fields.split(",")}
    try:
        for name,fields in FIELDS.items():
            raw.execute("CREATE TABLE rinovaplus_crm."+mapping[name].split(".")[1]+"("+fields+")")
        yield Cursor(raw,mapping,columns),s
    finally:
        conn.rollback()
        raw.close()
        conn.close()


@pytest.mark.parametrize("operational", [False, True])
def test_unread_matches_scalar_priority_and_freshness(database, operational):
    c,s=database
    inst= institution(s)
    ids=[str(uuid4()) for _ in range(12)]
    for conv in ids[:4]:
        c.execute("INSERT crm.Conversation VALUES(?,1)",conv)
    account,orphan=ids[4:6]
    c.execute("INSERT crm_channels2.Integration VALUES(?,?,'instagram')",inst,account)
    # Orphan has the smallest UUID: it must not mask a valid connected identity.
    for identity,integration in [("00000000-0000-4000-8000-000000000001",orphan),(ids[6],account),(ids[7],account)]:
        c.execute("INSERT crm_channels2.ExternalIdentity(InstitutionId,IdentityId,IntegrationId,ConversationId) VALUES(?,?,?,?)",inst,identity,integration,ids[0])
    for identity,conv,channel in [(ids[8],ids[0],"whatsapp"),(ids[9],ids[1],"whatsapp"),(ids[10],ids[1],"messenger")]:
        c.execute("INSERT crm_channels.ExternalIdentity VALUES(?,?,?)",identity,conv,channel)
    workspace=SimpleNamespace(operational_channels=operational)
    channel=Workspace.inbox_channel_expression(workspace)
    old="SELECT sources.Channel,COUNT(*) FROM (SELECT "+channel+" AS Channel FROM crm.Conversation v WHERE v.Unread=1) sources GROUP BY sources.Channel"
    for step in range(3):
        before=dict(c.execute(old).fetchall())
        assert unread_counts(c,operational=operational)==before
        assert sum(before.values())==4-step
        c.execute("UPDATE crm.Conversation SET Unread=0 WHERE ConversationId=?",ids[step])
    c.execute("UPDATE crm.Conversation SET Unread=0")
    assert unread_counts(c,operational=operational)=={}


@pytest.mark.parametrize("origin",["conversation","delivered_campaign"])
@pytest.mark.parametrize("case",["eligible","duplicate_receipts","unprocessed","sent_only","recent_reply","sibling_reply","newer_job","native_chat","already_signalled","synthetic_campaign"])
def test_campaign_aggregation_preserves_evidence_and_fences(database, origin, case):
    c,s=database
    inst=institution(s)
    account,identity,contact,conv,queue,message,recipient,campaign,trigger,sibling=[str(uuid4()) for _ in range(10)]
    now=datetime.now(timezone.utc).replace(tzinfo=None)
    at=now-timedelta(hours=3)
    observed=at+timedelta(minutes=1)
    c.execute("INSERT crm.Contact VALUES(?)",contact)
    c.execute("INSERT crm_channels2.ExternalIdentity VALUES(?,?,?,?,?,NULL)",inst,identity,account,contact,conv)
    c.execute("INSERT crm.Message VALUES(?,?,1,'outgoing',?)",message,conv,at)
    c.execute("INSERT crm_channels2.SendJob VALUES(?,?,?,?,?,?,'delivered',?)",inst,queue,account,identity,message,"authentic-receipt",at)
    c.execute("INSERT crm_channels2.WebhookEvent VALUES(?,?,?,'status','processed',?,?)",inst,account,"authentic-receipt",'{"text":"delivered"}',observed)
    c.execute("INSERT crm_broadcast7.Attempt VALUES(?,?,?)",inst,queue,recipient)
    c.execute("INSERT crm_broadcast7.Recipient VALUES(?,?,?,?)",inst,recipient,campaign,identity)
    c.execute("INSERT crm_broadcast7.Campaign VALUES(?,?,?,'{}')",inst,campaign,account)
    if case=="duplicate_receipts":
        c.execute("INSERT crm_channels2.WebhookEvent SELECT InstitutionId,IntegrationId,ProviderEventId,Kind,Status,Payload,DATEADD(minute,1,CreatedAt) FROM crm_channels2.WebhookEvent")
    elif case=="unprocessed": c.execute("UPDATE crm_channels2.WebhookEvent SET Status='quarantined'")
    elif case=="sent_only":
        c.execute("UPDATE crm_channels2.WebhookEvent SET Payload=?",'{"text":"sent"}')
        c.execute("UPDATE crm_channels2.SendJob SET State='sent'")
    elif case=="recent_reply": c.execute("UPDATE crm_channels2.ExternalIdentity SET LastIncomingAt=?",now)
    elif case=="sibling_reply":
        c.execute("INSERT crm_channels2.ExternalIdentity VALUES(?,?,?,?,?,?)",inst,sibling,account,contact,conv,now)
        mid=str(uuid4())
        c.execute("INSERT crm.Message VALUES(?,?,2,'incoming',?)",mid,conv,now)
        c.execute("INSERT crm_channels2.MessageRoute VALUES(?,?,?,?,'external')",inst,account,sibling,mid)
    elif case=="newer_job":
        mid=str(uuid4())
        c.execute("INSERT crm.Message VALUES(?,?,2,'outgoing',?)",mid,conv,now)
        c.execute("INSERT crm_channels2.SendJob VALUES(?,?,?,?,?,NULL,'queued',?)",inst,str(uuid4()),account,identity,mid,now)
    elif case=="native_chat": c.execute("INSERT crm_campaign8.Event VALUES(?,NULL,'native_chat',?)",inst,json.dumps(dict(queue_id=queue)))
    elif case=="already_signalled": c.execute("INSERT crm_campaign8.Event VALUES(?,?,'signal',?)",inst,trigger,json.dumps(dict(inactivity_queue_id=queue)))
    elif case=="synthetic_campaign": c.execute("UPDATE crm_broadcast7.Campaign SET Document=?",json.dumps(dict(flow_id=str(uuid4()))))
    doc=dict(followup_origin=origin,integration_id=account)
    event=dict(RecordId=trigger,idle_minutes=60)
    # Only the aggregate path changes; legacy SQL is also executed by PostgreSQL.
    old=SimpleNamespace(ticket=s.ticket,postgres_profile=False)
    expected=inactivity.eligible_job(c,old,doc,event,[queue])
    actual=inactivity.eligible_job(c,s,doc,event,[queue])
    assert actual==expected
    if case in {"eligible","duplicate_receipts"}:
        assert actual and actual["ObservedAt"]==observed
    if case in {"unprocessed","recent_reply","newer_job","native_chat","already_signalled"}:
        assert actual is None
    if origin=="delivered_campaign" and case in {"sent_only","synthetic_campaign","sibling_reply"}:
        assert actual is None
