"""Opt-in real PostgreSQL equivalence/load test, synthetic localhost database only."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from statistics import median
from time import perf_counter
from types import SimpleNamespace
from uuid import uuid4

import psycopg2
import pytest

from app.institutional.inbox_risk import populate
from app.institutional.postgres_dialect import Cursor
from app.institutional.postgres_dialect import postgres_sql
from app.institutional.workspace import risk

NAMES = {
    "crm.Contact": "Contact", "crm.Conversation": "Conversation",
    "crm.Message": "Message", "crm_workspace.Merge": "Merge",
    "crm_identity.Profile": "Profile", "crm_marketing.ChurnAssessment": "ChurnAssessment",
    "crm_marketing.EvaluationRun": "EvaluationRun", "crm_channels.ExternalIdentity": "ExternalIdentity",
    "crm_channels.MessageRoute": "MessageRoute",
    "crm_access.RateBucket": "RateBucket",
}
MAP = {key: "dbo.p24_" + name.lower() for key, name in NAMES.items()}
FIELDS = {
    "Contact": "ContactId uuid PRIMARY KEY,Name text,Phone text,City text,ProgramId int,Program text,Schedule text,Stage text,Tags text,Notes text,Type text,Interests text,CustomValues text",
    "Conversation": "ConversationId uuid PRIMARY KEY,ContactId uuid,State text",
    "Message": "MessageId uuid PRIMARY KEY,ConversationId uuid,Sequence bigint,Body text",
    "Merge": "SourceContactId uuid,TargetContactId uuid,Active int",
    "Profile": "ContactId uuid,GivenNames text,FirstSurname text,SecondSurname text,DocumentTypeId int,Document text,Email text,AspirationPeriodId int",
    "ChurnAssessment": "AssessmentId uuid PRIMARY KEY,ConversationId uuid,RunId uuid,IdentityId uuid,AsOfUtc timestamp,CreatedAtUtc timestamp,Status text,FormulaVersion text,InputSequence bigint,StageSnapshot text,RiskLevel text,RiskScore int,ReasonsJson text,EvidenceJson text",
    "EvaluationRun": "RunId uuid PRIMARY KEY,State text",
    "ExternalIdentity": "IdentityId uuid PRIMARY KEY,ConversationId uuid",
    "MessageRoute": "MessageId uuid,IdentityId uuid",
    "RateBucket": "InstitutionId uuid,BucketHash bytea,WindowAt timestamp NOT NULL,Attempts int NOT NULL,LockedUntil timestamp,PRIMARY KEY(InstitutionId,BucketHash)",
}
COLUMNS = {part.split()[0].lower(): part.split()[0] for fields in FIELDS.values() for part in fields.split(",")}


@pytest.fixture(scope="module")
def database():
    if os.getenv("RINOVA_P24_SYNTHETIC") != "1":
        pytest.skip("requires isolated synthetic PostgreSQL on localhost:55424")
    dsn = "host=127.0.0.1 port=55424 dbname=rinova_p24_synthetic user=postgres password=p24-synthetic-only"
    with psycopg2.connect(dsn) as conn, conn.cursor() as raw:
        assert conn.info.dbname == "rinova_p24_synthetic"
        raw.execute("CREATE SCHEMA IF NOT EXISTS rinovaplus_crm")
        raw.execute("CREATE TABLE rinovaplus_crm.crmcanalinstitucionalcontexto(contextid int,institutionid uuid)")
        raw.execute("INSERT INTO rinovaplus_crm.crmcanalinstitucionalcontexto VALUES(1,'00000000-0000-4000-8000-000000000024')")
        for name, fields in FIELDS.items():
            raw.execute("CREATE TABLE rinovaplus_crm.p24_" + name.lower() + "(" + fields + ")")
        raw.execute("CREATE INDEX p24_message_sequence ON rinovaplus_crm.p24_message(ConversationId,Sequence)")
        raw.execute("CREATE INDEX p24_assessment_current ON rinovaplus_crm.p24_churnassessment(ConversationId,AsOfUtc DESC,CreatedAtUtc DESC,AssessmentId)")
        items = []
        for index in range(25):
            contact, conversation, mid, aid, run, identity = [str(uuid4()) for _ in range(6)]
            stage, state = "Nueva", "closed" if index == 1 else "open"
            raw.execute("INSERT INTO rinovaplus_crm.p24_contact(ContactId,Stage,CustomValues) VALUES(%s,%s,'{}')", (contact, stage))
            raw.execute("INSERT INTO rinovaplus_crm.p24_conversation VALUES(%s,%s,%s)", (conversation, contact, state))
            raw.execute("INSERT INTO rinovaplus_crm.p24_message VALUES(%s,%s,12,'synthetic')", (mid, conversation))
            if index == 2:
                alias = str(uuid4())
                raw.execute("INSERT INTO rinovaplus_crm.p24_merge VALUES(%s,%s,1)", (alias, contact))
                raw.execute("INSERT INTO rinovaplus_crm.p24_contact(ContactId,Stage,CustomValues) VALUES(%s,'Other','{}')", (alias,))
                raw.execute("UPDATE rinovaplus_crm.p24_conversation SET ContactId=%s WHERE ConversationId=%s", (alias, conversation))
            if index != 0:
                at = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=2 if index == 3 else 0)
                ev = dict(status="known", score=80, level="high", formula_version="churn-rubric-v1", input_sequence=12,
                    evidence_message_ids=[str(uuid4()) if index == 4 else mid])
                if index == 5: ev["evidence_message_ids"] = ["bad-id"]
                if index == 6: ev["evidence_message_ids"] = [str(uuid4()) for _ in range(101)]
                raw.execute("INSERT INTO rinovaplus_crm.p24_evaluationrun VALUES(%s,%s)", (run, "pending" if index == 7 else "completed"))
                raw.execute("INSERT INTO rinovaplus_crm.p24_externalidentity VALUES(%s,%s)", (identity, str(uuid4()) if index == 8 else conversation))
                raw.execute("INSERT INTO rinovaplus_crm.p24_messageroute VALUES(%s,%s)", (mid, str(uuid4()) if index == 9 else identity))
                raw.execute("INSERT INTO rinovaplus_crm.p24_churnassessment VALUES(%s,%s,%s,%s,%s,%s,'known','churn-rubric-v1',12,%s,'high',80,%s,%s)",
                    (aid, conversation, run, identity, at, at, "Other" if index == 10 else stage, '["waiting_over_48h"]', json.dumps(ev)))
            items.append(dict(id=contact, conversationId=conversation))
        # Unrelated historical volume must not change page scope/results.
        raw.execute("INSERT INTO rinovaplus_crm.p24_message SELECT md5(n::text)::uuid,md5((n+999999)::text)::uuid,n,'unrelated' FROM generate_series(100,50100) n")
        raw.execute("ANALYZE")
    yield dsn, items
    with psycopg2.connect(dsn) as conn, conn.cursor() as raw:
        for name in reversed(list(FIELDS)):
            raw.execute("DROP TABLE rinovaplus_crm.p24_" + name.lower())
        raw.execute("DROP TABLE rinovaplus_crm.crmcanalinstitucionalcontexto")


def read(dsn, items, batched):
    with psycopg2.connect(dsn) as conn, conn.cursor() as raw:
        conn.set_session(isolation_level="REPEATABLE READ", readonly=True)
        c = Cursor(raw, MAP, COLUMNS)
        count = 0
        execute = c.execute
        def counted(*args):
            nonlocal count
            count += 1
            return execute(*args)
        c.execute = counted
        started = perf_counter()
        if batched:
            result = [dict(row) for row in items]
            populate(c, result)
            result = [row["risk"] for row in result]
        else:
            result = [risk(c, row["id"], row["conversationId"]) for row in items]
        return result, count, (perf_counter() - started) * 1000


def test_page_risk_matches_original_and_remains_bounded(database):
    dsn, items = database
    old = [read(dsn, items, False) for _ in range(3)]
    new = [read(dsn, items, True) for _ in range(3)]
    assert old[0][0] == new[0][0]
    assert new[0][1] == 4 and old[0][1] > 175
    assert new[0][0][0]["status"] == "unknown"
    assert new[0][0][1]["status"] == "not_applicable"
    assert new[0][0][2]["status"] == "known"
    assert all(new[0][0][i]["status"] == "unknown" for i in range(3, 11))
    baseline = new[0][0]
    with ThreadPoolExecutor(max_workers=10) as pool:
        concurrent = list(pool.map(lambda _: read(dsn, items, True), range(20)))
    assert all(row[0] == baseline and row[1] == 4 for row in concurrent)
    print(json.dumps(dict(synthetic=True, rows=25, unrelated_messages=50001,
        original_queries=old[0][1], batch_queries=new[0][1],
        original_median_ms=round(median(x[2] for x in old), 2),
        batch_median_ms=round(median(x[2] for x in new), 2),
        concurrent_reads=20, concurrency=10, failures=0)))


def test_atomic_counter_is_exact_under_concurrency_even_while_crm_writer_is_locked(database):
    from app.institutional.api_rate import consume
    from app.institutional.postgres_rehearsal import api_authentication_transaction
    dsn, _ = database
    institution = "00000000-0000-4000-8000-000000000024"
    settings = SimpleNamespace(postgres_connect=lambda: psycopg2.connect(dsn),
        postgres_user="postgres", postgres_columns=COLUMNS,
        connection={"database": "rinova_p24_synthetic"},
        ticket={"context": [[1, institution]], "table_map": MAP}, review={"session_token": "synthetic-only"})
    def request(reference):
        with api_authentication_transaction(settings) as c:
            return consume(c, settings, reference, 7, 60)
    # A genuine institutional writer is held open throughout the counter test.
    # No timeout increase or advisory lock removal on business writes is needed.
    with psycopg2.connect(dsn) as locker, locker.cursor() as raw:
        raw.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (institution,))
        with ThreadPoolExecutor(max_workers=10) as pool:
            accepted = list(pool.map(lambda _: request("api:synthetic-one"), range(40)))
        assert sum(accepted) == 7
        assert request("api:synthetic-two") is True
    with psycopg2.connect(dsn) as conn, conn.cursor() as raw:
        raw.execute("SELECT Attempts,WindowAt FROM rinovaplus_crm.p24_ratebucket WHERE Attempts=7")
        attempts, initial_window = raw.fetchone()
    assert not request("api:synthetic-one")
    with psycopg2.connect(dsn) as conn, conn.cursor() as raw:
        raw.execute("SELECT Attempts,WindowAt FROM rinovaplus_crm.p24_ratebucket WHERE Attempts=7")
        assert raw.fetchone() == (attempts, initial_window)
        raw.execute("UPDATE rinovaplus_crm.p24_ratebucket SET WindowAt=WindowAt-INTERVAL '2 minutes',LockedUntil=WindowAt")
    assert request("api:synthetic-one")
    with psycopg2.connect(dsn) as conn, conn.cursor() as raw:
        raw.execute("SELECT Attempts,LockedUntil FROM rinovaplus_crm.p24_ratebucket")
        assert all(row == (1, None) or row[0] == 1 for row in raw.fetchall())
    print(json.dumps(dict(synthetic=True, counter_requests=40, concurrency=10, allowed=7, denied=33,
        crm_writer_locked=True, separate_user_allowed=True, expired_bucket_reset=True)))


def test_risk_query_plan_reads_message_index_for_only_the_selected_page(database):
    dsn, items = database
    with psycopg2.connect(dsn) as conn, conn.cursor() as raw:
        c = Cursor(raw, MAP, COLUMNS)
        captured = []
        execute = c.execute
        def record(sql, *args):
            captured.append((sql, args))
            return execute(sql, *args)
        c.execute = record
        populate(c, [dict(row) for row in items])
        statement, args = captured[0]
        raw.execute("EXPLAIN(ANALYZE,BUFFERS,FORMAT JSON) " + postgres_sql(statement, MAP), args)
        report = raw.fetchone()[0][0]
        nodes = []
        def walk(node):
            nodes.append(node)
            for child in node.get("Plans", []): walk(child)
        walk(report["Plan"])
        messages = [node for node in nodes if node.get("Relation Name") == "p24_message"]
        assert messages and all("Index" in node["Node Type"] for node in messages)
        assert report["Plan"]["Actual Rows"] == 25
        print(json.dumps(dict(synthetic=True, selected_rows=25,
            plan_execution_ms=report["Execution Time"],
            message_access=[dict(type=node["Node Type"], rows=node["Actual Rows"], loops=node["Actual Loops"]) for node in messages])))


def test_jit_override_is_transaction_local_and_readonly(database):
    dsn, _ = database
    with psycopg2.connect(dsn) as conn:
        conn.set_session(readonly=True)
        with conn.cursor() as raw:
            c = Cursor(raw, MAP, COLUMNS)
            c.native("SHOW jit")
            original = c.fetchval()
            c.native("SET LOCAL jit=off")
            c.native("SHOW jit")
            assert c.fetchval() == "off"
            c.native("SHOW transaction_read_only")
            assert c.fetchval() == "on"
        conn.commit()
        with conn.cursor() as raw:
            raw.execute("SHOW jit")
            assert raw.fetchone()[0] == original
