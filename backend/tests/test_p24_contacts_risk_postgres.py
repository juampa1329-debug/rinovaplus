import psycopg2
import json
import pytest
from uuid import uuid4
from fastapi import HTTPException

from app.institutional.inbox_risk import populate_contacts
from app.institutional.postgres_dialect import Cursor
from app.institutional.workspace import risk
from test_p24_risk_postgres import database as database_fixture,MAP,COLUMNS

database = database_fixture


def test_contact_groups_match_legacy_rules_and_all_evidence_cases(database):
    dsn,items=database
    # More than one conversation per canonical group: preserve fallback and ties.
    with psycopg2.connect(dsn) as conn,conn.cursor() as raw:
        for index in range(5):
            conv=str(uuid4())
            mid=str(uuid4())
            raw.execute("INSERT INTO rinovaplus_crm.p24_conversation VALUES(%s,%s,'open')",(conv,items[index]["id"]))
            raw.execute("INSERT INTO rinovaplus_crm.p24_message VALUES(%s,%s,22,'extra synthetic')",(mid,conv))
            if index==2:
                tied_conversation=conv
                identity=str(uuid4())
                raw.execute("SELECT EvidenceJson FROM rinovaplus_crm.p24_churnassessment WHERE ConversationId=%s",(items[index]["conversationId"],))
                evidence=json.loads(raw.fetchone()[0]);evidence.update(input_sequence=22,evidence_message_ids=[mid])
                raw.execute("INSERT INTO rinovaplus_crm.p24_externalidentity VALUES(%s,%s)",(identity,conv))
                raw.execute("INSERT INTO rinovaplus_crm.p24_messageroute VALUES(%s,%s)",(mid,identity))
                raw.execute("INSERT INTO rinovaplus_crm.p24_churnassessment SELECT %s,%s,RunId,%s,AsOfUtc,CreatedAtUtc,Status,FormulaVersion,22,StageSnapshot,RiskLevel,RiskScore,ReasonsJson,%s FROM rinovaplus_crm.p24_churnassessment WHERE ConversationId=%s",
                    (str(uuid4()),conv,identity,json.dumps(evidence),items[index]["conversationId"]))
        empty=str(uuid4())
        raw.execute("INSERT INTO rinovaplus_crm.p24_contact(ContactId,Stage,CustomValues) VALUES(%s,'Nueva','{}')",(empty,))
    selected=[*items,dict(id=empty)]
    with psycopg2.connect(dsn) as conn,conn.cursor() as raw:
        conn.set_session(readonly=True,isolation_level="REPEATABLE READ")
        c=Cursor(raw,MAP,COLUMNS)
        before=[risk(c,row["id"]) for row in selected]
        after=[dict(row) for row in selected]
        populate_contacts(c,after)
        assert [row["risk"] for row in after]==before
        assert after[0]["risk"]["conversationCount"]==2
        assert after[-1]["risk"]["conversationCount"]==0
        assert before[2]["status"]=="known" and before[2]["score"]==80
        # The legacy lookup has no ORDER BY; preserve its selected tied row,
        # rather than inventing a preference for the older conversation.
        assert before[2]["conversationId"] in {items[2]["conversationId"],tied_conversation}


@pytest.mark.parametrize("case,code",[("deleted",410),("missing",404)])
def test_batch_keeps_missing_and_deleted_contact_rejection(database,case,code):
    dsn,items=database
    contact=items[0]["id"] if case=="deleted" else str(uuid4())
    with psycopg2.connect(dsn) as conn,conn.cursor() as raw:
        if case=="deleted":raw.execute("UPDATE rinovaplus_crm.p24_contact SET CustomValues=%s WHERE ContactId=%s",('{"_rinovaDeleted":true}',contact))
        try:
            c=Cursor(raw,MAP,COLUMNS)
            for check in (lambda:risk(c,contact),lambda:populate_contacts(c,[dict(id=contact)])):
                with pytest.raises(HTTPException) as failure:check()
                assert failure.value.status_code==code
        finally:
            if case=="deleted":raw.execute("UPDATE rinovaplus_crm.p24_contact SET CustomValues='{}' WHERE ContactId=%s",(contact,))
