import json
import sqlite3

import pytest
from pglast import parse_sql

from app.institutional.broadcast_inbox import BROADCAST_PENDING, remarketing_view
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


def fixture():
    c = sqlite3.connect(":memory:")
    for schema in ("crm", "crm_channels2", "crm_broadcast7", "crm_campaign8"):
        c.execute(f"ATTACH ':memory:' AS {schema}")
    c.create_function("JSON_VALUE", 2, lambda value, path: json.loads(value).get(path[2:]))
    c.executescript('''
        CREATE TABLE crm.Conversation(ConversationId TEXT);
        CREATE TABLE crm.Message(MessageId TEXT,ConversationId TEXT,Direction TEXT,Sequence INTEGER);
        CREATE TABLE crm_channels2.SendJob(MessageId TEXT,InstitutionId TEXT,QueueId TEXT);
        CREATE TABLE crm_broadcast7.Attempt(InstitutionId TEXT,QueueId TEXT);
        CREATE TABLE crm_campaign8.Event(InstitutionId TEXT,Kind TEXT,Document TEXT);
        INSERT INTO crm.Conversation VALUES('outreach'),('existing'),('ordinary'),('followup'),('foreign');
        INSERT INTO crm.Message VALUES('out','outreach','outgoing',10),
          ('old','existing','incoming',1),('again','existing','outgoing',10),
          ('normal','ordinary','outgoing',1),('follow','followup','outgoing',8),
          ('foreign','foreign','outgoing',8);
        INSERT INTO crm_channels2.SendJob VALUES('out','i','q'),('again','i','q2'),
          ('follow','i','q3'),('foreign','i','q4');
        INSERT INTO crm_broadcast7.Attempt VALUES('i','q'),('i','q2');
        INSERT INTO crm_campaign8.Event VALUES('i','native_chat','{"queue_id":"q3"}'),
          ('other','native_chat','{"queue_id":"q4"}');
    ''')
    return c


def visible(c, predicate):
    # Only the UUID string cast differs in the executable SQLite fixture.
    predicate = predicate.replace("CONVERT(varchar(36),bq.QueueId)", "bq.QueueId")
    return [r[0] for r in c.execute("SELECT v.ConversationId FROM crm.Conversation v WHERE " + predicate + " ORDER BY 1")]


def test_real_reply_promotes_same_outreach_thread_without_receipt_or_echo_promoting_it():
    with fixture() as c:
        pending = remarketing_view("remarketing_pending")
        origin = remarketing_view("remarketing_origin")
        assert visible(c, pending) == ['existing', 'followup', 'outreach']
        assert 'outreach' not in visible(c, "NOT " + BROADCAST_PENDING)
        c.execute("INSERT INTO crm.Message VALUES('echo','outreach','outgoing',11)")
        assert 'outreach' in visible(c, pending)
        c.execute("INSERT INTO crm.Message VALUES('reply','outreach','incoming',12)")
        assert 'outreach' not in visible(c, pending)
        assert 'outreach' in visible(c, origin)
        assert visible(c, "NOT " + BROADCAST_PENDING).count('outreach') == 1
        assert c.execute("SELECT COUNT(*) FROM crm.Conversation WHERE ConversationId='outreach'").fetchone()[0] == 1


def test_remarketing_does_not_hide_a_conversation_that_already_has_an_incoming_message():
    with fixture() as c:
        assert 'existing' in visible(c, "NOT " + BROADCAST_PENDING)
        assert 'existing' in visible(c, remarketing_view("remarketing_pending"))
        c.execute("INSERT INTO crm.Message VALUES('new-reply','existing','incoming',15)")
        assert 'existing' in visible(c, "NOT " + BROADCAST_PENDING)
        assert 'existing' not in visible(c, remarketing_view("remarketing_pending"))


def test_origin_requires_campaign_link_in_same_institution_not_an_ordinary_message():
    with fixture() as c:
        assert visible(c, remarketing_view("remarketing_origin")) == ['existing', 'followup', 'outreach']
        assert visible(c, remarketing_view("remarketing_origin", campaigns=False)) == ['existing', 'outreach']


@pytest.mark.parametrize('queue', ['remarketing_pending', 'remarketing_origin'])
@pytest.mark.parametrize('campaigns', [True, False])
def test_outreach_filters_are_portable_without_new_schema_for_old_channel_profiles(queue, campaigns):
    predicate = remarketing_view(queue, campaigns=campaigns)
    sql = "SELECT v.ConversationId FROM crm.Conversation v WHERE " + predicate
    parse_sql(postgres_sql(sql, layout()['tables']))
    assert ('crm_campaign8.Event' in sql) is campaigns
    assert remarketing_view('all', campaigns=campaigns) is None


@pytest.mark.parametrize("campaigns", [True, False])
@pytest.mark.parametrize("queue", ["remarketing_pending", "remarketing_origin"])
def test_set_membership_matches_original_even_for_duplicate_or_foreign_events(queue, campaigns):
    with fixture() as c:
        c.execute("INSERT INTO crm_broadcast7.Attempt VALUES('i','q')")
        c.execute("""INSERT INTO crm_campaign8.Event VALUES('i','other','{"queue_id":"q4"}'),
                      ('i','native_chat','{"queue_id":"q3"}'),('i','native_chat','{}')""")
        old = remarketing_view(queue, campaigns=campaigns)
        new = remarketing_view(queue, campaigns=campaigns, postgres=True)
        assert visible(c, old) == visible(c, new)
        assert "foreign" not in visible(c, new)
        assert ("crm_campaign8.Event" in new) is campaigns
        parse_sql(postgres_sql("SELECT 1 FROM crm.Conversation v WHERE " + new, layout()["tables"]))
