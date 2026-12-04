"""P24 HTTP/SQL load rehearsal. Only disposable localhost:55425 is permitted."""
import argparse
import base64
import hashlib
import json
import secrets
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median
from threading import Event
from time import perf_counter
from uuid import uuid4

import psycopg2
from fastapi.testclient import TestClient
from psycopg2.extras import execute_values

from app.institutional.api import create_app
from app.institutional.auth import cookie_name, start_session, user as auth_user
from app.institutional.channel_workspace import Workspace
from app.institutional.crypto import password_hash
from app.institutional.db import institution
from app.institutional.db import bound_hash
from app.institutional.inbox_counts import unread_counts
from app.institutional.postgres_rehearsal import load
from app.institutional.store import transaction
from tools.verify_postgres_backend import DIGEST, FIXTURE_ROLE, seed_catalog, seed_institution, seed_channel

ADMIN = "postgresql://postgres:p24-local-only@127.0.0.1:55425/rinovaplus_rehearsal"
STATE = Path(__file__).resolve().parents[2] / ".local/p24-load-settings.json"
SESSIONS = STATE.with_name("p24-load-sessions.json")
BASE = "http://127.0.0.1:4178"
PREFIX = "/api/institution/workspace/"


def connect_admin():
    conn = psycopg2.connect(ADMIN)
    assert conn.info.host == "127.0.0.1" and conn.info.port == 55425 and conn.info.dbname == "rinovaplus_rehearsal"
    return conn


def settings():
    value = json.loads(STATE.read_text(encoding="utf-8"))
    assert value["CRM_POSTGRES_URL"] == "postgresql://127.0.0.1:55425/rinovaplus_rehearsal"
    return load(value)


def prepare():
    with closing(connect_admin()) as conn, conn, conn.cursor() as raw:
        raw.execute("SELECT to_regnamespace('rinovaplus_crm')")
        if raw.fetchone()[0]: raise RuntimeError("Fresh disposable container required")
    runtime_password = secrets.token_urlsafe(32)
    seed_catalog(ADMIN, "rinovaplus_rehearsal", FIXTURE_ROLE, runtime_password)
    seed_institution(ADMIN, str(uuid4()), secrets.token_urlsafe(32))
    value = dict(CRM_POSTGRES_URL="postgresql://127.0.0.1:55425/rinovaplus_rehearsal",
        CRM_POSTGRES_USER=FIXTURE_ROLE, CRM_POSTGRES_PASSWORD=runtime_password,
        CRM_POSTGRES_SNAPSHOT_SHA256=DIGEST, CRM_SECURITY_KEY=base64.b64encode(secrets.token_bytes(32)).decode())
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(value), encoding="utf-8")
    s = load(value)
    print(json.dumps(dict(prepared=True, tables=len(s.ticket["table_map"]), runtime_role_privileged=False)))


def physical(s, name):
    return "rinovaplus_crm." + s.ticket["table_map"][name].split(".", 1)[1].lower()


def seed():
    s = settings()
    with closing(connect_admin()) as conn, conn, conn.cursor() as raw:
        raw.execute("SELECT COUNT(*) FROM " + physical(s, "crm.Contact"))
        if raw.fetchone()[0]: raise RuntimeError("Empty synthetic fixture required")
        raw.execute("SELECT Document FROM " + physical(s, "crm_config.Configuration"))
        document = raw.fetchone()[0]
    from app.modules.crm_configuration.application.service import Configuration
    config = Configuration.model_validate_json(document)
    stage = next(x for x in config.stages if x.active)
    integrations = []
    for channel in ["whatsapp", "instagram", "messenger"]:
        with transaction(s, anonymous=True) as c:
            existing = c.execute("SELECT TOP(1) IntegrationId FROM crm_channels2.Integration WHERE Channel=?", channel).fetchval()
        integration = str(existing) if existing else seed_channel(s, stage, hashlib.sha256(document.encode()).digest(), channel="facebook" if channel == "messenger" else channel)[-1]
        with transaction(s, True, anonymous=True) as c:
            c.execute("UPDATE crm_channels2.Integration SET ExternalNamespace=? WHERE InstitutionId=? AND IntegrationId=?",
                secrets.token_bytes(32), institution(s), integration)
            if channel == "messenger":
                c.execute("UPDATE crm_channels2.Integration SET Channel='messenger' WHERE InstitutionId=? AND IntegrationId=?", institution(s), integration)
            c.execute("UPDATE crm_channels2.Application SET ClientId=? WHERE InstitutionId=? AND ApplicationId=(SELECT ApplicationId FROM crm_channels2.Integration WHERE InstitutionId=? AND IntegrationId=?)",
                "990" + str(len(integrations)), institution(s), institution(s), integration)
        integrations.append(integration)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    contacts, conversations, messages, identities, legacy, routes = [], [], [], [], [], []
    for n in range(4500):
        contact, conversation, identity = [str(uuid4()) for _ in range(3)]
        contact_name = "P24 Sintetico " + str(n).zfill(4)
        contacts.append((contact, contact_name, "199900" + str(n).zfill(8), "", "Programa de prueba", "", "Nuevo", "", "", "", "", "{}"))
        conversations.append((conversation, contact, "closed" if n % 29 == 0 else "open", "normal", "human" if n % 5 == 0 else "ai", int(n < 900), now + timedelta(seconds=n)))
        connected = n % 10 != 0
        integration = integrations[n % 3]
        if connected:
            identities.append((institution(s), identity, integration, "p24-" + str(n), contact, conversation, now))
            if n % 17 == 0:
                identities.append((institution(s), str(uuid4()), integrations[(n+1) % 3], "p24-secondary-" + str(n), contact, conversation, now))
        if n % 7 == 0:
            legacy.append((str(uuid4()), "whatsapp", "p24-legacy-" + str(n), contact, conversation))
        for j in range(12):
            mid = str(uuid4())
            incoming = j % 2 == 0
            messages.append((mid, conversation, n * 12 + j + 1, "Consulta sintética " + str(j), "incoming" if incoming else "outgoing", now + timedelta(seconds=n, microseconds=j)))
            if connected and incoming:
                routes.append((institution(s), mid, integration, identity, "external"))
    with closing(connect_admin()) as conn, conn, conn.cursor() as raw:
        raw.execute("INSERT INTO " + physical(s, "crm_channels.Account") + "(Channel,Configuration) VALUES('whatsapp','{}')")
        for name, fields, values in [
            ("crm.Contact", "ContactId,Name,Phone,City,Program,Schedule,Stage,Tags,Notes,Type,Interests,CustomValues", contacts),
            ("crm.Conversation", "ConversationId,ContactId,State,Priority,ControlMode,Unread,UpdatedAt", conversations),
            ("crm.Message", "MessageId,ConversationId,Sequence,Body,Direction,CreatedAt", messages),
            ("crm_channels2.ExternalIdentity", "InstitutionId,IdentityId,IntegrationId,ExternalId,ContactId,ConversationId,CreatedAt", identities),
            ("crm_channels.ExternalIdentity", "IdentityId,Channel,ExternalId,ContactId,ConversationId", legacy),
            ("crm_channels2.MessageRoute", "InstitutionId,MessageId,IntegrationId,IdentityId,ActorKind", routes),
        ]:
            execute_values(raw, "INSERT INTO " + physical(s, name) + "(" + fields + ") VALUES %s", values, page_size=500)
        raw.execute("ANALYZE")
    users = []
    with transaction(s, True, anonymous=True) as c:
        c.execute("UPDATE crm_channels4.Configuration SET OutboundEnabled=0 WHERE InstitutionId=?", institution(s))
        for role, actions in [("p24_viewer", ["inbox.read", "crm.read"]), ("p24_denied", ["crm.read"])]:
            c.execute("INSERT crm_access.Role(InstitutionId,RoleKey,Name,Actions,Protected,Active,Revision) VALUES(?,?,?,?,0,1,1)",
                institution(s), role, role, json.dumps(actions))
        encoded = password_hash("synthetic-p24-local-account-only")
        for n in range(21):
            uid = str(uuid4())
            role = "owner" if n < 2 else "p24_denied" if n == 20 else "p24_viewer"
            login = "p24-user-" + str(n) + "@example.invalid"
            c.execute("INSERT crm_access.AccessUser(InstitutionId,UserId,Login,NormalizedLogin,DisplayName,Profile,PasswordHash,RoleKey,Active,AuthVersion,Revision) VALUES(?,?,?,?,?,'{}',?,?,1,1,1)",
                institution(s), uid, login, login, "Synthetic " + str(n), encoded, role)
            value = start_session(c, s, auth_user(c, s, uid))
            # Actual authorize() always reloads the user's current role/actions.
            users.append(dict(token=value["_token"], csrf=value["csrf_token"], role=role, user=uid))
    SESSIONS.write_text(json.dumps(dict(users=users, conversation=conversations[1][0], contact=contacts[1][0], message_sequence="24")), encoding="utf-8")
    print(json.dumps(dict(seeded=True, contacts=len(contacts), messages=len(messages), users=len(users), unread=900, outbound_enabled=False)))


def stats(values):
    ordered = sorted(values)
    return dict(n=len(values), median_ms=round(median(ordered), 2), p95_ms=round(ordered[max(0, (95 * len(ordered) + 99) // 100 - 1)], 2),
        min_ms=round(ordered[0], 2), max_ms=round(ordered[-1], 2))


def run_load():
    s = settings()
    document = json.loads(SESSIONS.read_text(encoding="utf-8"))
    users = document["users"]
    with transaction(s, anonymous=True) as c:
        c.native("SET LOCAL jit=off")
        channel = Workspace(s).inbox_channel_expression()
        previous = "SELECT sources.Channel,COUNT(*) FROM (SELECT " + channel + " AS Channel FROM crm.Conversation v WHERE v.Unread=1) sources GROUP BY sources.Channel"
        before_times, after_times = [], []
        for _ in range(3):
            started = perf_counter()
            before = dict(c.execute(previous).fetchall())
            before_times.append((perf_counter() - started) * 1000)
            started = perf_counter()
            after = unread_counts(c, operational=True)
            after_times.append((perf_counter() - started) * 1000)
            assert before == after and sum(after.values()) == 900
        count_sql = dict(equal=True, rows=900, before=stats(before_times), after=stats(after_times))
    # TestClient without lifespan does not start channel workers. It still uses
    # the production middleware, session/role checks, workspace and real DB role.
    app = create_app(s, workspace=Workspace(s))
    clients = []
    for user in users:
        client = TestClient(app, base_url=BASE, client=("127.0.0.1", 50000))
        client.headers.update({"X-CRM-Local": "1"})
        client.cookies.set(cookie_name(s), user["token"])
        clients.append(client)
    def request(user_index, path):
        started = perf_counter()
        response = clients[user_index].get(PREFIX + path)
        elapsed = (perf_counter() - started) * 1000
        assert response.status_code == 200, (path.split("?")[0], response.status_code, response.json().get("detail"))
        assert response.headers.get("cache-control") == "no-store"
        return response.json(), elapsed
    paths = ["inbox", "inbox?q=Sintetico+0001", "inbox?channel=instagram&control=human",
        "clients?q=Sintetico+00", "conversations/" + document["conversation"] + "/messages"]
    results = []
    for concurrency in [1, 5, 10, 20]:
        def user_journey(index):
            times = []
            for repeat in range(2):
                for path in paths:
                    value, elapsed = request(index, path)
                    assert isinstance(value["items"], list)
                    if path.startswith("inbox"):
                        assert sum(value["unreadByChannel"].values()) == 900
                    name = "messages" if path.startswith("conversations/") else path.split("?")[0]
                    times.append((name, elapsed))
            return times
        with ThreadPoolExecutor(max_workers=concurrency) as pool:
            journeys = list(pool.map(user_journey, range(concurrency)))
        readings = [item for journey in journeys for item in journey]
        by_path = {name: stats([ms for path, ms in readings if path == name]) for name in sorted({path for path, _ in readings})}
        result = dict(users=concurrency, requests=len(readings), errors=0, timings=by_path)
        results.append(result)
        print(json.dumps(result), flush=True)
    # Users with no Inbox rights and viewers may not write or borrow sessions.
    assert clients[20].get(PREFIX + "inbox").status_code == 403
    denied = clients[2].put(PREFIX + "conversations/" + document["conversation"] + "/read",
        headers={"X-CSRF-Token": users[2]["csrf"]}, json={"operationId": str(uuid4()), "expectedEpoch": "0", "mode": "ai"})
    assert denied.status_code == 403
    assert clients[0].put(PREFIX + "conversations/" + document["conversation"] + "/read",
        json={"operationId": str(uuid4()), "expectedEpoch": "0", "mode": "ai"}).status_code == 403
    assert clients[0].get(PREFIX + "inbox", headers={"Origin": "https://other.example.invalid"}).status_code == 403
    # Real sessions/roles, including revocation, are checked for each request.
    with transaction(s, True, anonymous=True) as c:
        extra = start_session(c, s, auth_user(c, s, users[2]["user"]))
    revoked = TestClient(app, base_url=BASE, client=("127.0.0.1", 50000))
    try:
        revoked.headers.update({"X-CRM-Local": "1"})
        revoked.cookies.set(cookie_name(s), extra["_token"])
        assert revoked.get(PREFIX + "inbox").status_code == 200
        with transaction(s, True, anonymous=True) as c:
            c.execute("UPDATE crm_access.Session SET RevokedAt=SYSUTCDATETIME() WHERE InstitutionId=? AND TokenHash=?",
                institution(s), bound_hash(s, extra["_token"], "session"))
        assert revoked.get(PREFIX + "inbox").status_code == 401
    finally:
        revoked.close()
    held, release = Event(), Event()
    def writer():
        with closing(connect_admin()) as conn, conn, conn.cursor() as c:
            c.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (institution(s),))
            held.set()
            assert release.wait(10), "rehearsal reader exceeded bounded writer window"
    with ThreadPoolExecutor(max_workers=21) as pool:
        lock = pool.submit(writer)
        assert held.wait(3)
        try:
            futures = [pool.submit(request, index, "inbox") for index in range(20)]
            concurrent = [task.result(timeout=5) for task in futures]
            assert all(sum(value["unreadByChannel"].values()) == 900 for value, _ in concurrent)
            assert not lock.done(), "readers must finish while the CRM writer is held"
        finally:
            release.set()
        lock.result(timeout=3)
    with transaction(s, anonymous=True) as c:
        assert c.execute("SELECT COUNT(*) FROM crm_channels2.SendJob").fetchval() == 0
        assert c.execute("SELECT COUNT(*) FROM crm.Conversation WHERE ControlMode='human'").fetchval() == 900
    output = dict(scope="in-process HTTP ASGI + real PostgreSQL; excludes TCP/browser/render", runs=results, count_sql=count_sql,
        writer_held_reads=dict(requests=20, errors=0, timings=stats([ms for _, ms in concurrent])),
        guards=dict(denied_inbox=True, viewer_write_denied=True, csrf_required=True, cross_origin_denied=True,
            revoked_session_denied=True, human_modes_unchanged=900), provider_sends=0)
    (STATE.parent / "p24-load-results.json").write_text(json.dumps(output, indent=2)+"\n", encoding="utf-8")
    for client in clients: client.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "seed", "run"])
    args = parser.parse_args()
    if args.command == "prepare": prepare()
    elif args.command == "seed": seed()
    else: run_load()


if __name__ == "__main__": main()
