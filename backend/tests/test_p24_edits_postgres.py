"""Exact positive/negative projection equivalence on disposable PostgreSQL."""
import json
import os
from uuid import uuid4

import pytest

from app.institutional import channel_edits as edits
from app.institutional.db import institution
from app.institutional.postgres_dialect import Cursor

FIELDS={
    "crm.Message":"MessageId uuid PRIMARY KEY,ConversationId uuid,Body text,Direction text,Sequence bigint",
    "crm_channels2.ExternalMessage":"InstitutionId uuid,IntegrationId uuid,MessageId uuid,ExternalId text",
    "crm_channels2.MessageRoute":"InstitutionId uuid,IntegrationId uuid,MessageId uuid,IdentityId uuid,ActorKind text",
    "crm_channels2.WebhookEvent":"InstitutionId uuid,IntegrationId uuid,ProviderEventId text,Kind text,Payload text,ReceiptId uuid",
    "crm_channels2.WebhookReceipt":"InstitutionId uuid,ReceiptId uuid,EndpointId uuid,Authentication text,BodyNonce bytea,BodyCiphertext bytea",
}


@pytest.fixture
def database():
    if os.getenv("RINOVA_P24_LOAD")!="1":pytest.skip("requires disposable localhost:55425 fixture")
    from tools.p24_load_rehearsal import connect_admin,settings
    s=settings();conn=connect_admin();raw=conn.cursor()
    mapping={name:"dbo.p24edit_"+str(i) for i,name in enumerate(FIELDS)}
    columns={part.split()[0].lower():part.split()[0] for fields in FIELDS.values() for part in fields.split(',')}
    try:
        for name,fields in FIELDS.items():raw.execute("CREATE TABLE rinovaplus_crm."+mapping[name].split('.')[1]+"("+fields+")")
        yield Cursor(raw,mapping,columns),s
    finally:conn.rollback();raw.close();conn.close()


@pytest.mark.parametrize("case",["valid","unverified_receipt","missing_receipt","wrong_account","wrong_institution",
    "wrong_event_id","binary_case","different_conversation","invalid_edit_reference","missing_original",
    "different_identity","original_outgoing","wrong_original_actor","unrelated_edit","ambiguous_original","outgoing_request"])
def test_projection_matches_previous_query_and_authentication(database,monkeypatch,case):
    c,s=database;inst=institution(s)
    conv,other,account,identity,mid,original,receipt,endpoint=[str(uuid4()) for _ in range(8)]
    c.execute("INSERT crm.Message VALUES(?,?,?,'incoming',1)",original,conv,"previous")
    c.execute("INSERT crm.Message VALUES(?,?,?,'incoming',2)",mid,conv,"[edit]")
    c.execute("INSERT crm_channels2.ExternalMessage VALUES(?,?,?,?)",inst,account,mid,"edit-id")
    if case!="missing_original":c.execute("INSERT crm_channels2.ExternalMessage VALUES(?,?,?,?)",inst,account,original,"original-id")
    c.execute("INSERT crm_channels2.MessageRoute VALUES(?,?,?,?,'external')",inst,account,mid,identity)
    c.execute("INSERT crm_channels2.MessageRoute VALUES(?,?,?,?,?)",inst,account,original,other if case=="different_identity" else identity,"human" if case=="wrong_original_actor" else "external")
    payload=json.dumps({"provider":{"type":"edit","edit":{"original_message_id":"" if case=="invalid_edit_reference" else "original-id","message":{"text":{"body":"new text"}}}}})
    c.execute("INSERT crm_channels2.WebhookEvent VALUES(?,?,?,?,?,?)",other if case=="wrong_institution" else inst,
        other if case=="wrong_account" else account,"other-id" if case=="wrong_event_id" else "EDIT-ID" if case=="binary_case" else "edit-id","message",payload,receipt)
    if case!="missing_receipt":c.execute("INSERT crm_channels2.WebhookReceipt VALUES(?,?,?,?,NULL,NULL)",inst,receipt,endpoint,"failed" if case=="unverified_receipt" else "verified")
    if case=="original_outgoing":c.execute("UPDATE crm.Message SET Direction='outgoing' WHERE MessageId=?",original)
    if case=="different_conversation":c.execute("UPDATE crm.Message SET ConversationId=? WHERE MessageId=?",other,mid)
    if case=="unrelated_edit":c.execute("INSERT crm_channels2.WebhookEvent VALUES(?,?,?,'message',?,?)",inst,account,"unrelated",payload,receipt)
    if case=="ambiguous_original":
        duplicate=str(uuid4())
        c.execute("INSERT crm.Message VALUES(?,?,?,'incoming',3)",duplicate,conv,"ambiguous")
        c.execute("INSERT crm_channels2.ExternalMessage VALUES(?,?,?,'original-id')",inst,account,duplicate)
        c.execute("INSERT crm_channels2.MessageRoute VALUES(?,?,?,?,'external')",inst,account,duplicate,identity)
    messages=[dict(id=mid,direction="outgoing" if case=="outgoing_request" else "incoming")]
    old=[];real_rows=edits.rows
    def legacy(cursor,sql,*args):
        if sql.startswith("WITH base AS"):
            sql=("WITH base AS MATERIALIZED (SELECT x.MessageId,x.InstitutionId,x.IntegrationId,x.ExternalId,r.IdentityId FROM crm_channels2.ExternalMessage x JOIN crm.Message m ON m.MessageId=x.MessageId JOIN crm_channels2.MessageRoute r ON r.InstitutionId=x.InstitutionId AND r.IntegrationId=x.IntegrationId AND r.MessageId=x.MessageId WHERE x.InstitutionId=? AND m.ConversationId=? AND x.MessageId IN(?)) SELECT x.MessageId,x.IntegrationId,x.IdentityId,e.Payload,w.ReceiptId,w.EndpointId,w.BodyNonce,w.BodyCiphertext FROM base x JOIN crm_channels2.WebhookEvent e ON e.InstitutionId=x.InstitutionId AND e.IntegrationId=x.IntegrationId AND e.ProviderEventId COLLATE Latin1_General_100_BIN2=x.ExternalId AND e.Kind='message' JOIN crm_channels2.WebhookReceipt w ON w.InstitutionId=e.InstitutionId AND w.ReceiptId=e.ReceiptId AND w.Authentication='verified' WHERE JSON_VALUE(e.Payload,'$.provider.type')='edit'")
            args=(inst,conv,mid)
        return real_rows(cursor,sql,*args)
    with monkeypatch.context() as scope:
        scope.setattr(edits,"rows",legacy)
        old=edits.project(c,s,conv,messages)
    new=edits.project(c,s,conv,messages)
    assert new==old
    if case in {"valid","unrelated_edit"}:assert new[mid]["messageEdit"]["verified"] and new[mid]["body"]=="new text"
    elif case in {"invalid_edit_reference","missing_original","different_identity","original_outgoing","wrong_original_actor","ambiguous_original"}:assert new[mid]["messageEdit"]=={"verified":False}
    else:assert new=={}
