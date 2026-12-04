"""Sustained HTTP/TCP exercise; only the disposable P24 localhost fixture."""
import argparse
import json
import socket
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Event, Thread
from time import monotonic

import httpx2 as httpx
import uvicorn

from app.institutional.api import create_app
from app.institutional.auth import cookie_name
from app.institutional.channel_workspace import Workspace
from app.institutional.store import transaction
from tools.p24_load_rehearsal import PREFIX, SESSIONS, connect_admin, settings, stats


def snapshot(s):
    with transaction(s, anonymous=True) as c:
        return dict(human=c.execute("SELECT COUNT(*) FROM crm.Conversation WHERE ControlMode='human'").fetchval(),
            unread=c.execute("SELECT SUM(Unread) FROM crm.Conversation").fetchval(),
            jobs=c.execute("SELECT COUNT(*) FROM crm_channels2.SendJob").fetchval())


def run(seconds, users, label):
    s = settings()  # Validates exact loopback host, port and disposable DB.
    document = json.loads(SESSIONS.read_text(encoding="utf-8"))
    sessions = document["users"]
    original = snapshot(s)
    assert original == dict(human=900, unread=900, jobs=0)
    app = create_app(s, workspace=Workspace(s))
    # No lifespan means no channel, AI, campaign or financial workers start.
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(("127.0.0.1",0))
    port = listener.getsockname()[1]
    listener.setblocking(False)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port,
        lifespan="off", access_log=False, log_level="warning", proxy_headers=False))
    thread = Thread(target=server.run, kwargs={"sockets":[listener]}, daemon=True)
    thread.start()
    stop = Event()
    counts = []
    paths = [("inbox", "inbox"), ("search", "inbox?q=Sintetico+0001"),
        ("human_filter", "inbox?channel=instagram&control=human"),
        ("crm", "clients?q=Sintetico+00"), ("messages", "conversations/"+document["conversation"]+"/messages")]
    if label in {"final", "coldwarm"}:
        paths.append(("crm_all", "clients"))
    def client(index):
        # An ephemeral loopback socket leaves any user's existing 4178 service
        # untouched. Keep the actual rehearsal Host boundary, like a local proxy.
        c = httpx.Client(base_url="http://127.0.0.1:"+str(port), timeout=8, trust_env=False,
            headers={"X-CRM-Local": "1","Host":"127.0.0.1:4178"},
            cookies={cookie_name(s): sessions[index]["token"]})
        return c
    def guards():
        with client(20) as denied, client(2) as viewer, client(0) as owner:
            assert denied.get(PREFIX+"inbox").status_code == 403
            assert viewer.put(PREFIX+"conversations/"+document["conversation"]+"/read",
                headers={"X-CSRF-Token":sessions[2]["csrf"]}, json={}).status_code == 403
            assert owner.put(PREFIX+"conversations/"+document["conversation"]+"/read", json={}).status_code == 403
            assert owner.get(PREFIX+"inbox", headers={"Origin":"https://other.example.invalid"}).status_code == 403
    def writer():
        while not stop.is_set():
            with transaction(s, True, anonymous=True) as c:
                c.execute("UPDATE crm.Contact SET Notes='P24 synthetic writer' WHERE ContactId=?",document["contact"])
                stop.wait(0.05)
            if stop.wait(2): break
    def observe():
        while not stop.is_set():
            with closing(connect_admin()) as conn, conn.cursor() as c:
                c.execute("SELECT COUNT(*) FROM pg_stat_activity WHERE datname=current_database() AND usename=%s",(s.postgres_user,))
                counts.append(dict(second=round(monotonic()-started,1),runtime_connections=c.fetchone()[0]))
            print(json.dumps(dict(progress=label,elapsed_seconds=round(monotonic()-started),users=users)),flush=True)
            if stop.wait(30): break
    def journey(index):
        records = []
        with client(index) as c:
            counter = 0
            due = monotonic()
            while monotonic() < deadline:
                name,path = paths[(counter+index)%len(paths)]
                tick = monotonic()
                status = None
                try:
                    r = c.get(PREFIX+path)
                    status = r.status_code
                    assert status == 200
                    assert r.headers.get("cache-control") == "no-store"
                    value = r.json()
                    assert isinstance(value["items"],list)
                    if path.startswith("inbox"):
                        assert sum(value["unreadByChannel"].values()) == 900
                    error = None
                except Exception as e:
                    error = type(e).__name__
                records.append(dict(route=name,ms=round((monotonic()-tick)*1000,2),
                    second=round(tick-started,1),status=status,error=error))
                counter += 1
                # <=30 requests/minute/session, preserving real API limits.
                due = max(due+2,monotonic())
                stop.wait(min(max(0,due-monotonic()),max(0,deadline-monotonic())))
        return records
    try:
        ready_deadline = monotonic()+10
        while not server.started and thread.is_alive() and monotonic()<ready_deadline:
            stop.wait(0.05)
        assert server.started, "isolated HTTP server did not start"
        guards()
        started = monotonic()
        deadline = started+seconds
        with ThreadPoolExecutor(max_workers=users+2) as pool:
            background = [pool.submit(writer),pool.submit(observe)]
            try:
                readings = [r for group in pool.map(journey,range(users)) for r in group]
            finally:
                stop.set()
            for task in background: task.result(timeout=10)
        guards()
        after = snapshot(s)
        assert after == original
        elapsed = round(monotonic()-started,2)
        with closing(connect_admin()) as conn,conn.cursor() as c:
            c.execute("SELECT COUNT(*) FROM pg_stat_activity WHERE datname=current_database() AND usename=%s",(s.postgres_user,))
            final_connections=c.fetchone()[0]
        report = dict(scope="HTTP/TCP loopback + Uvicorn + real PostgreSQL; no proxy/browser/render",
            label=label,users=users,requested_seconds=seconds,elapsed_seconds=elapsed,requests=len(readings),
            errors=sum(bool(r["error"]) for r in readings),
            expected_rejections_before_after=True,protected_before=original,protected_after=after,
            runtime_connections=counts,final_runtime_connections=final_connections,
            timings={name:stats([r["ms"] for r in readings if r["route"]==name]) for name,_ in paths},
            per_minute=[dict(minute=minute+1,requests=len(part),errors=sum(bool(r["error"]) for r in part),
                timings=stats([r["ms"] for r in part])) for minute in range((seconds+59)//60)
                if (part:=[r for r in readings if minute*60<=r["second"]<(minute+1)*60])])
        output=Path(SESSIONS.parent)/("p24-soak-"+label+".json")
        output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
        print(json.dumps(report),flush=True)
        assert report["errors"]==0 and final_connections==0
    finally:
        stop.set()
        server.should_exit=True
        thread.join(timeout=10)
        listener.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds",type=int,default=600)
    parser.add_argument("--users",type=int,default=20)
    parser.add_argument("--label",choices=["before","after","smoke","final","coldwarm"],required=True)
    args=parser.parse_args()
    if not 10<=args.seconds<=1800 or not 1<=args.users<=20:
        parser.error("bounded disposable rehearsal: 10–1800 seconds, 1–20 users")
    run(args.seconds,args.users,args.label)
