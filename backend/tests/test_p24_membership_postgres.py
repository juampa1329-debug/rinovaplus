"""Exact pending/origin membership on disposable PostgreSQL, never live data."""
import json
import os
from uuid import uuid4

import pytest

from app.institutional.inbox_membership import BROADCASTS_PENDING, filters
from app.institutional.conversation_origins import view_predicate
from app.institutional.broadcast_inbox import BROADCAST_PENDING, remarketing_view
from app.institutional.postgres_dialect import Cursor

FIELDS = {
    "crm.Conversation":"ConversationId uuid PRIMARY KEY",
    "crm.Message":"MessageId uuid PRIMARY KEY,ConversationId uuid,Direction text,Body text,Sequence bigint NOT NULL DEFAULT 1",
    "crm_channels2.ExternalMessage":"InstitutionId uuid,IntegrationId uuid,MessageId uuid,Payload text",
    "crm_channels2.Integration":"InstitutionId uuid,IntegrationId uuid,Channel text",
    "crm_channels2.SendJob":"InstitutionId uuid,QueueId uuid,MessageId uuid",
    "crm_broadcast7.Attempt":"InstitutionId uuid,QueueId uuid",
    "crm_campaign8.Event":"InstitutionId uuid,Kind text,Document text",
}


@pytest.fixture
def cursor():
    if os.getenv("RINOVA_P24_LOAD")!="1":pytest.skip("requires disposable localhost:55425 fixture")
    from tools.p24_load_rehearsal import connect_admin
    conn=connect_admin();raw=conn.cursor()
    mapping={k:"dbo.p24membership"+str(i) for i,k in enumerate(FIELDS)}
    columns={p.split()[0].lower():p.split()[0] for f in FIELDS.values() for p in f.split(',')}
    try:
        for k,fields in FIELDS.items():raw.execute("CREATE TABLE rinovaplus_crm."+mapping[k].split('.')[1]+"("+fields+")")
        yield Cursor(raw,mapping,columns)
    finally:conn.rollback();raw.close();conn.close()


def test_campaign_attempts_are_subtracted_once_per_conversation(cursor):
    # Campaign retries can multiply join rows. An inbound in a different
    # conversation of the same institution must not release the pending one.
    inst, waiting, answered, unrelated = [str(uuid4()) for _ in range(4)]
    for conv in (waiting, answered, unrelated):
        cursor.execute("INSERT crm.Conversation VALUES(?)", conv)
    for conv in (waiting, answered, waiting):
        mid, job = str(uuid4()), str(uuid4())
        cursor.execute("INSERT crm.Message VALUES(?,?,'outgoing','offer')", mid, conv)
        cursor.execute("INSERT crm_channels2.SendJob VALUES(?,?,?)", inst, job, mid)
        for _ in range(2):
            cursor.execute("INSERT crm_broadcast7.Attempt VALUES(?,?)", inst, job)
    for conv in (answered, answered, unrelated):
        cursor.execute("INSERT crm.Message VALUES(?,?,'incoming','question')", str(uuid4()), conv)

    assert cursor.execute(BROADCASTS_PENDING).fetchall() == [(waiting,)]
    cursor.execute("INSERT crm.Message VALUES(?,?,'incoming','reply')", str(uuid4()), waiting)
    assert cursor.execute(BROADCASTS_PENDING).fetchall() == []


@pytest.mark.parametrize("campaigns", [True, False])
def test_remarketing_matches_legacy_after_replies_and_new_sends(cursor, campaigns):
    inst, other, conv, native = [str(uuid4()) for _ in range(4)]
    for chat in (conv, native):
        cursor.execute("INSERT crm.Conversation VALUES(?)", chat)

    def outreach(chat, sequence, *, broadcast=False):
        mid, job = str(uuid4()), str(uuid4())
        cursor.execute("INSERT crm.Message VALUES(?,?,'outgoing','offer',?)", mid, chat, sequence)
        cursor.execute("INSERT crm_channels2.SendJob VALUES(?,?,?)", inst, job, mid)
        if broadcast:
            cursor.execute("INSERT crm_broadcast7.Attempt VALUES(?,?)", inst, job)
        event = json.dumps({"queue_id": job})
        for institution_id, kind in ((other, "native_chat"), (inst, "read"), (inst, "native_chat")):
            cursor.execute("INSERT crm_campaign8.Event VALUES(?,?,?)", institution_id, kind, event)

    def check(queue, expected):
        for postgres in (False, True):
            predicate = remarketing_view(queue, campaigns=campaigns, postgres=postgres)
            rows = cursor.execute("SELECT v.ConversationId FROM crm.Conversation v WHERE " + predicate).fetchall()
            assert sorted(rows) == sorted((key,) for key in expected)

    outreach(conv, 1, broadcast=True)
    outreach(native, 1)
    both = [conv, native] if campaigns else [conv]
    check("remarketing_pending", both)
    cursor.execute("INSERT crm.Message VALUES(?,?,'incoming','reply',2)", str(uuid4()), conv)
    check("remarketing_pending", [native] if campaigns else [])
    check("remarketing_origin", both)
    outreach(conv, 3, broadcast=True)
    check("remarketing_pending", both)
    cursor.execute("INSERT crm.Message VALUES(?,?,'incoming','reply',4)", str(uuid4()), conv)
    check("remarketing_pending", [native] if campaigns else [])


CASES=["none","private_queue","authority","private_id","bad_authority","legacy","wrong_channel",
    "wrong_account","comment_reply","broadcast","broadcast_reply","wrong_institution","incoming_job","duplicates","mixed"]


@pytest.mark.parametrize("case",CASES)
@pytest.mark.parametrize("queue",["all","comment_pending","comment_origin"])
def test_exact_membership_guards_and_inbound_transition(cursor,case,queue):
    c=cursor;inst,account,conv,mid,other,job=[str(uuid4()) for _ in range(6)]
    c.execute("INSERT crm.Conversation VALUES(?)",conv)
    body="Gracias por comentar nuestro video de PRE-ICFES CBN." if case=="legacy" else "synthetic"
    c.execute("INSERT crm.Message VALUES(?,?,'outgoing',?)",mid,conv,body)
    channel="whatsapp" if case=="wrong_channel" else "instagram"
    c.execute("INSERT crm_channels2.Integration VALUES(?,?,?)",inst,account,channel)
    payload={}
    if case in {"private_queue","comment_reply","duplicates","mixed","wrong_channel","wrong_account"}:payload={"private_queue_id":"synthetic"}
    if case in {"authority","private_id","bad_authority"}:payload={"comment_source":{"authority":"other" if case=="bad_authority" else "cbn-comment-private-v1","comment_id":"private:invalid" if case=="private_id" else "comment"}}
    if case=="legacy":payload={"meta_outgoing":True}
    c.execute("INSERT crm_channels2.ExternalMessage VALUES(?,?,?,?)",inst,other if case=="wrong_account" else account,mid,json.dumps(payload))
    if case=="duplicates":c.execute("INSERT crm_channels2.ExternalMessage VALUES(?,?,?,?)",inst,account,mid,json.dumps(payload))
    broadcast=case in {"broadcast","broadcast_reply","wrong_institution","incoming_job","mixed"}
    if broadcast:
        c.execute("INSERT crm_channels2.SendJob VALUES(?,?,?)",inst,job,mid)
        c.execute("INSERT crm_broadcast7.Attempt VALUES(?,?)",other if case=="wrong_institution" else inst,job)
        if case=="incoming_job":c.execute("UPDATE crm.Message SET Direction='incoming' WHERE MessageId=?",mid)
    if case in {"comment_reply","broadcast_reply"}:c.execute("INSERT crm.Message VALUES(?,?,'incoming','reply')",str(uuid4()),conv)
    def legacy():return [view_predicate(queue),"NOT "+BROADCAST_PENDING],[]
    def selected(fn):
        predicates,args=fn()
        return c.execute("SELECT v.ConversationId FROM crm.Conversation v WHERE "+" AND ".join(predicates)+" ORDER BY v.ConversationId",*args).fetchall()
    before=selected(legacy);after=selected(lambda:filters(c,queue))
    assert before==after
    origin=case in {"private_queue","authority","legacy","comment_reply","duplicates","mixed"}
    pending=origin and case!="comment_reply"
    blocked=case in {"broadcast","mixed"}
    assert bool(after)==((origin if queue=="comment_origin" else pending if queue=="comment_pending" else not pending) and not blocked)
    # No cross-request membership cache: an authentic inbound changes the view.
    c.execute("INSERT crm.Message VALUES(?,?,'incoming','new request')",str(uuid4()),conv)
    assert selected(legacy)==selected(lambda:filters(c,queue))


@pytest.mark.parametrize("query",["","?queue=remarketing_origin","?queue=remarketing_pending","?queue=comment_pending","?queue=comment_origin","?q=Sintetico+0001","?control=human","?channel=instagram"])
def test_complete_authorized_inbox_response_is_unchanged(monkeypatch,query):
    if os.getenv("RINOVA_P24_LOAD")!="1":pytest.skip("requires disposable localhost:55425 fixture")
    from tools.p24_load_rehearsal import PREFIX,SESSIONS,settings
    from fastapi.testclient import TestClient
    from app.institutional.api import create_app
    from app.institutional.auth import cookie_name
    from app.institutional.channel_workspace import Workspace
    from app.institutional import broadcast_inbox, inbox_membership
    s=settings();owner=json.loads(SESSIONS.read_text(encoding="utf-8"))["users"][0]
    client=TestClient(create_app(s,workspace=Workspace(s)),base_url="http://127.0.0.1:4178",client=("127.0.0.1",50000),
        headers={"X-CRM-Local":"1"},cookies={cookie_name(s):owner["token"]})
    try:
        new=client.get(PREFIX+"inbox"+query)
        monkeypatch.setattr(inbox_membership,"filters",lambda c,q:([view_predicate(q),"NOT "+BROADCAST_PENDING],[]))
        monkeypatch.setattr(broadcast_inbox, "remarketing_view",
                            lambda queue, *, campaigns, postgres=False: remarketing_view(queue, campaigns=campaigns))
        old=client.get(PREFIX+"inbox"+query)
        assert new.status_code==old.status_code==200,(new.text,old.text)
        assert new.json()==old.json()
    finally:client.close()
