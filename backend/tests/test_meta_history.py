import json
import sqlite3
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pglast import parse_sql

from app.institutional import meta_history, channel_events, channel_workspace
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql
from app.institutional.reply_delivery import confirmed_meta_echo, diagnose_meta_echoes


def echo_race_database():
    c = sqlite3.connect(':memory:')
    c.execute("ATTACH DATABASE ':memory:' AS crm")
    c.execute("ATTACH DATABASE ':memory:' AS crm_channels2")
    c.create_collation('Latin1_General_100_BIN2', lambda a, b: (a > b) - (a < b))
    c.create_function('JSON_VALUE', 2, lambda raw, path:
                      'true' if json.loads(raw).get(path[2:]) is True else None)
    c.executescript('''
      CREATE TABLE crm.Message(MessageId TEXT,ConversationId TEXT,Direction TEXT,Body TEXT,Sequence INT);
      CREATE TABLE crm_channels2.ExternalMessage(InstitutionId TEXT,IntegrationId TEXT,MessageId TEXT,ExternalId TEXT,Payload TEXT);
      CREATE TABLE crm_channels2.MessageRoute(InstitutionId TEXT,IntegrationId TEXT,IdentityId TEXT,MessageId TEXT,QueueId TEXT,ActorKind TEXT);
      CREATE TABLE crm_channels2.Integration(InstitutionId TEXT,IntegrationId TEXT,Channel TEXT);
      CREATE TABLE crm_channels2.SendJob(InstitutionId TEXT,IntegrationId TEXT,IdentityId TEXT,MessageId TEXT,QueueId TEXT,ExternalId TEXT,State TEXT);
      INSERT INTO crm.Message VALUES('input','chat','incoming','Envíame el formulario',1);
      INSERT INTO crm.Message VALUES('part','chat','outgoing','Aquí tienes el formulario',2);
      INSERT INTO crm.Message VALUES('echo','chat','outgoing','Aquí tienes el formulario',3);
      INSERT INTO crm_channels2.Integration VALUES('institution','account','instagram');
      INSERT INTO crm_channels2.MessageRoute VALUES('institution','account','person','part','queue','bot');
      INSERT INTO crm_channels2.MessageRoute VALUES('institution','account','person','echo',NULL,'external');
      INSERT INTO crm_channels2.ExternalMessage VALUES('institution','account','echo','mid.same','{"meta_outgoing":true}');
      INSERT INTO crm_channels2.SendJob VALUES('institution','account','person','part','queue',NULL,'sending');
    ''')
    return c


def test_early_echo_only_stops_being_a_new_turn_after_matching_acceptance_commits():
    with echo_race_database() as c:
        fence = "SELECT MessageId FROM crm.Message other WHERE ConversationId='chat' AND Sequence>1 AND MessageId<>'part' AND NOT " + confirmed_meta_echo('other')
        # Echo arrived first: no identity is guessed from text or an active send.
        assert c.execute(fence).fetchall() == [('echo',)]
        c.execute("UPDATE crm_channels2.SendJob SET State='accepted',ExternalId='mid.same'")
        assert c.execute(fence).fetchall() == []
        # A genuinely new incoming message still invalidates the old answer.
        c.execute("INSERT INTO crm.Message VALUES('new','chat','incoming','Ahora prefiero Inglés',4)")
        assert c.execute(fence).fetchall() == [('new',)]
        c.execute("DELETE FROM crm.Message WHERE MessageId='new'")
        # A native human answer has no accepted canonical send and still fences.
        c.execute("INSERT INTO crm.Message VALUES('native','chat','outgoing','Interviene Admisiones',4)")
        assert c.execute(fence).fetchall() == [('native',)]
        assert c.execute("SELECT COUNT(*) FROM crm.Message WHERE MessageId='echo'").fetchone() == (1,)


@pytest.mark.parametrize('mutation', [
    "UPDATE crm_channels2.SendJob SET State='uncertain'",
    "UPDATE crm_channels2.SendJob SET ExternalId='MID.SAME'",
    "UPDATE crm_channels2.SendJob SET InstitutionId='other'",
    "UPDATE crm_channels2.SendJob SET IntegrationId='other'",
    "UPDATE crm_channels2.SendJob SET IdentityId='other'",
    "UPDATE crm_channels2.SendJob SET QueueId='other'",
    "UPDATE crm_channels2.MessageRoute SET ActorKind='external' WHERE MessageId='part'",
    "UPDATE crm_channels2.MessageRoute SET ActorKind='human' WHERE MessageId='echo'",
    "UPDATE crm_channels2.ExternalMessage SET Payload='{}'",
    "UPDATE crm.Message SET Direction='incoming' WHERE MessageId='echo'",
    "UPDATE crm.Message SET ConversationId='other' WHERE MessageId='part'",
    "UPDATE crm.Message SET Body='Otro contenido' WHERE MessageId='echo'",
    "UPDATE crm_channels2.Integration SET Channel='whatsapp'",
])
def test_echo_deduplication_never_guesses_across_scope_content_direction_or_receipts(mutation):
    with echo_race_database() as c:
        c.execute("UPDATE crm_channels2.SendJob SET State='accepted',ExternalId='mid.same'")
        assert c.execute('SELECT MessageId FROM crm.Message m WHERE ' + confirmed_meta_echo()).fetchall() == [('echo',)]
        c.execute(mutation)
        assert c.execute('SELECT MessageId FROM crm.Message m WHERE ' + confirmed_meta_echo()).fetchall() == []


def test_echo_guard_is_valid_in_production_postgres_and_rejects_untrusted_sql_alias():
    for alias in ('m', 'other'):
        parse_sql(postgres_sql('SELECT * FROM crm.Message ' + alias + ' WHERE NOT ' + confirmed_meta_echo(alias), layout()['tables']))
    with pytest.raises(ValueError):
        confirmed_meta_echo('input;DELETE')


def test_scoped_echo_diagnostic_runs_read_only_sql_and_logs_only_bounded_flags(monkeypatch,caplog):
    from app.institutional import reply_delivery
    context=SimpleNamespace(ticket={'context':[[1,str(uuid4())]]})
    conversation=str(uuid4())
    def flags(c,sql,*params):
        assert sql.startswith('SELECT TOP(12)') and params[-1]==conversation
        parse_sql(postgres_sql(sql,layout()['tables']).replace('%s','NULL'))
        with echo_race_database() as db:
            # Run the actual predicate/joins against a synthetic accepted echo.
            db.execute("UPDATE crm_channels2.SendJob SET State='accepted',ExternalId='mid.same'")
            sql=sql.replace('SELECT TOP(12)','SELECT')+' LIMIT 12'
            # The private fields never leave the database in the selected columns.
            result=db.execute(sql,('institution','chat'))
            names=[v[0] for v in result.description]
            return [dict(zip(names,row)) for row in result.fetchall()]
    monkeypatch.setattr(reply_delivery,'rows',flags)
    diagnose_meta_echoes(None,context,conversation)
    assert 'sampled=1 provider_id=1 accepted=1 identity=1 route=1 conversation=1 body=1 exact=1' in caplog.text
    assert conversation not in caplog.text and 'Aquí' not in caplog.text and 'mid.same' not in caplog.text


@pytest.mark.parametrize(
    "name",
    ["", "123456", "Contacto de Instagram", "Contacto de Messenger", "DM sender"],
)
def test_generated_social_names_are_candidates_for_background_resolution(name):
    assert channel_workspace.generic_social_name(name)
    assert not channel_workspace.generic_social_name("Karen Gutiérrez")


@pytest.mark.parametrize("channel", ["messenger", "instagram"])
def test_echo_normalization_keeps_actual_recipient_and_does_not_schedule_incoming(
    channel,
):
    data = {
        "object": "instagram" if channel == "instagram" else "page",
        "entry": [
            {
                "id": "123",
                "messaging": [
                    {
                        "sender": {"id": "123"},
                        "recipient": {"id": "456"},
                        "timestamp": 1795459200000,
                        "message": {
                            "mid": "mid.echo",
                            "text": "Información de PRE-ICFES",
                            "is_echo": True,
                            "app_id": "native",
                        },
                    }
                ],
            }
        ],
    }
    value = channel_events.normalize("meta", data)[0]
    assert value["kind"] == "message_echo" and value["author"] == "456"
    assert (
        value["provider"]["message"]["is_echo"]
        and value["provider"]["message"]["app_id"] == "native"
    )


@pytest.mark.parametrize("existing", [False, "imported", "owned_queue"])
def test_outgoing_projection_is_idempotent_and_never_opens_incoming_window(
    monkeypatch, existing
):
    from app.institutional import contact_lifecycle
    monkeypatch.setattr(contact_lifecycle, "retired_identity", lambda *a: None)
    inst, integration, conversation, contact, identity = [
        str(uuid4()) for _ in range(5)
    ]
    settings = SimpleNamespace(ticket={"context": [[1, inst]]})
    item = {"Channel": "messenger", "IntegrationId": integration}
    statements = []

    class Cursor:
        def execute(self, sql, *params):
            assert sql.count("?") == len(params)
            parse_sql(postgres_sql(sql, layout()["tables"]).replace("%s", "NULL"))
            statements.append((sql, params))
            return self

        def fetchone(self):
            return (1,) if existing == "owned_queue" else None

    def one(_c, sql, *_):
        return (
            ({"MessageId": "already"} if existing == "imported" else None)
            if "ExternalMessage" in sql
            else {
                "IdentityId": identity,
                "ConversationId": conversation,
                "ContactId": contact,
            }
        )

    monkeypatch.setattr(meta_history.db, "one", one)
    assert meta_history.project(
        Cursor(),
        settings,
        item,
        "456",
        "mid.native",
        "PRE-ICFES",
        datetime.now(timezone.utc).isoformat(),
        program=27,
    ) == (not existing)
    inserts = [v for v in statements if v[0].startswith("INSERT")]
    if existing:
        assert not inserts
    else:
        assert len(inserts) == 3
        assert "'outgoing'" in inserts[0][0]
        metadata = json.loads(inserts[1][1][-1])
        assert (
            metadata["meta_outgoing"] and metadata["comment_source"]["program_id"] == 27
        )
        assert not any(
            "LastIncomingAt" in sql
            or "Unread=" in sql
            or "INSERT crm_channels2.SendJob" in sql
            for sql, _ in statements
        )


def test_own_app_echo_is_not_imported_again_while_acceptance_is_committing(monkeypatch):
    monkeypatch.setattr(
        meta_history,
        "project",
        lambda *_: pytest.fail("must not duplicate our own outbox"),
    )
    meta_history.echo(
        None,
        None,
        {"ExternalAccountId": "page", "ClientId": "our-app"},
        {
            "route": "page",
            "provider": {
                "sender": {"id": "page"},
                "message": {"is_echo": True, "app_id": "our-app"},
            },
        },
    )
    with pytest.raises(HTTPException):
        meta_history.echo(
            None,
            None,
            {"ExternalAccountId": "page"},
            {
                "route": "page",
                "provider": {
                    "sender": {"id": "someone-else"},
                    "message": {"is_echo": True},
                },
            },
        )


@pytest.mark.parametrize("protected", [False, True])
def test_verified_profile_name_persists_over_placeholder_but_not_manual_name(
    monkeypatch, protected
):
    from contextlib import nullcontext
    from app.institutional import sales_contact

    integration, contact = str(uuid4()), str(uuid4())
    statements = []

    class Cursor:
        def execute(self, sql, *params):
            statements.append(sql)
            return self

    service = SimpleNamespace(
        profile=SimpleNamespace(ticket={"context": [[1, str(uuid4())]]}),
        transaction=lambda *_: nullcontext(Cursor()),
    )
    monkeypatch.setattr(
        channel_workspace.db,
        "one",
        lambda _c, sql, *_: {
            "ExternalId": "123",
            "IntegrationId": integration,
            "ContactId": contact,
        }
        if "ExternalIdentity" in sql
        else {"Name": "Contacto de Instagram"},
    )
    monkeypatch.setattr(
        channel_workspace, "account", lambda *_: {"Channel": "instagram"}
    )
    monkeypatch.setattr(channel_workspace, "provider_account", lambda *_: ({}, None))
    monkeypatch.setattr(
        channel_workspace.providers,
        "request",
        lambda *_a, **_k: {"name": "Ana Ejemplo", "username": "ana.ejemplo"},
    )
    monkeypatch.setattr(
        sales_contact,
        "read",
        lambda *_: (
            {"fields": {"name": {"authority": "manual"}} if protected else {}},
            1,
        ),
    )
    value = channel_workspace.Workspace.social_profile(service, str(uuid4()))
    assert value["profile"]["name"] == "Ana Ejemplo"
    assert any(sql.startswith("UPDATE crm.Contact") for sql in statements) == (
        not protected
    )
