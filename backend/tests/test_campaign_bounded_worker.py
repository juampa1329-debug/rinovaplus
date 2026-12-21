from contextlib import contextmanager
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock
import json

import pytest
from fastapi import HTTPException
from pglast import parse_sql

from app.institutional import campaign_runtime as runtime, campaigns, campaign_inactivity as frontier
from app.institutional import followup_recovery, followup_assignment
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


@pytest.fixture(autouse=True)
def no_recovery_queue(monkeypatch):
    monkeypatch.setattr(followup_recovery,"process_one",Mock(return_value=False))
    monkeypatch.setattr(followup_assignment,"process_one",Mock(return_value=False))


def test_recovery_timeout_keeps_dispatch_and_other_maintenance_independent(monkeypatch):
    order=[]
    worker=runtime.Worker(SimpleNamespace())
    worker.advance_due=Mock(side_effect=lambda:order.append("dispatch") or True)
    worker.review_pending=Mock(side_effect=lambda:order.append("review"))
    worker.maintenance=Mock(side_effect=lambda:order.append("discover"))
    def fail(_):
        order.append("recovery")
        raise HTTPException(503,"general_storage_unavailable")
    monkeypatch.setattr(followup_recovery,"process_one",fail)
    assert worker.once() is True
    assert order==["dispatch","recovery","review","discover"]


def test_discovery_timeout_does_not_prevent_a_separate_due_work_transaction(monkeypatch):
    accesses=[]
    @contextmanager
    def tx(s,write=False,**kw):
        accesses.append(write)
        yield Mock()
    monkeypatch.setattr(runtime,"transaction",tx)
    monkeypatch.setattr(runtime,"enabled",lambda *_:True)
    monkeypatch.setattr(runtime,"institution",lambda _:"inst")
    query=Mock(return_value=None)
    monkeypatch.setattr(runtime,"one",query)
    worker=runtime.Worker(SimpleNamespace())
    worker.review_pending=Mock(return_value=False)
    worker.maintenance=Mock(side_effect=HTTPException(503,"general_storage_unavailable"))
    assert worker.once() is False
    assert accesses==[True] and "DueAt<=SYSUTCDATETIME()" in query.call_args.args[1]


def test_non_transient_errors_are_not_suppressed(monkeypatch):
    worker=runtime.Worker(SimpleNamespace())
    worker.advance_due=Mock(return_value=False)
    worker.review_pending=Mock(return_value=False)
    worker.maintenance=Mock(side_effect=HTTPException(403,"not_allowed"))
    with pytest.raises(HTTPException):
        worker.once()


def test_assignment_timeout_keeps_due_dispatch_and_other_maintenance_independent(monkeypatch):
    order=[]
    worker=runtime.Worker(SimpleNamespace())
    worker.advance_due=Mock(side_effect=lambda:order.append("dispatch") or True)
    worker.review_pending=Mock(side_effect=lambda:order.append("review"))
    worker.maintenance=Mock(side_effect=lambda:order.append("discover"))
    def fail(_):
        order.append("assignment")
        raise HTTPException(503,"general_storage_unavailable")
    monkeypatch.setattr(followup_assignment,"process_one",fail)
    assert worker.once() is True
    assert order==["dispatch","assignment","review","discover"]


def test_due_writer_timeout_does_not_starve_reviewed_assignment_queue(monkeypatch):
    order=[]
    worker=runtime.Worker(SimpleNamespace())
    def fail():
        order.append("dispatch")
        raise HTTPException(503,"general_storage_unavailable")
    worker.advance_due=Mock(side_effect=fail)
    worker.review_pending=Mock(side_effect=lambda:order.append("review"))
    worker.maintenance=Mock(side_effect=lambda:order.append("discover"))
    monkeypatch.setattr(followup_assignment,"process_one",lambda _:order.append("assignment") or True)
    assert worker.once() is True
    assert order==["dispatch","assignment","review","discover"]


def test_due_authority_error_still_stops_worker_before_maintenance(monkeypatch):
    worker=runtime.Worker(SimpleNamespace())
    worker.advance_due=Mock(side_effect=HTTPException(403,"not_allowed"))
    assigned=Mock()
    monkeypatch.setattr(followup_assignment,"process_one",assigned)
    with pytest.raises(HTTPException):
        worker.once()
    assigned.assert_not_called()


def test_full_capacity_does_not_consume_receipts_or_create_unretryable_signals(monkeypatch):
    monkeypatch.setattr(runtime,"institution",lambda _:"inst")
    c=Mock()
    c.execute.return_value.fetchval.return_value=500
    records=Mock(return_value=[])
    monkeypatch.setattr(runtime,"rows",records)
    assert runtime.Worker(SimpleNamespace()).inactivity(c,discover=True)==[]
    records.assert_not_called()


def test_pending_signal_revalidation_has_one_writer_transaction_per_signal(monkeypatch):
    accesses=[]
    @contextmanager
    def tx(s,write=False,**kw):
        token={"write":write,"handled":[]}
        accesses.append(token)
        yield token
        assert len(token["handled"])<=1
    monkeypatch.setattr(runtime,"transaction",tx)
    monkeypatch.setattr(runtime,"enabled",lambda *_:True)
    monkeypatch.setattr(runtime,"institution",lambda _:"inst")
    monkeypatch.setattr(runtime,"rows",lambda *_:[{"EventType":"message_in"}])
    worker=runtime.Worker(SimpleNamespace())
    worker.observe=Mock()
    def triggers(c,*,discover=False,signal_id=None):
        assert c["write"] is not discover
        if discover:
            return ["first","second"]
        c["handled"].append(signal_id)
    worker.triggers=triggers
    worker.maintenance()
    assert [x["write"] for x in accesses]==[False,True,False,True,True]
    assert [x["handled"] for x in accesses][-2:]==[["first"],["second"]]


def test_short_frontier_advances_past_excluded_first_candidate_before_wrapping(monkeypatch):
    moment=datetime(2026,11,28)
    record={"RecordId":"trigger","CurrentVersion":1,"Document":json.dumps({"flow_id":"flow","flow_version":1,"idle_minutes":480,"conditions":{}})}
    monkeypatch.setattr(runtime,"institution",lambda _:"inst")
    monkeypatch.setattr(runtime,"rows",lambda *_:[record])
    monkeypatch.setattr(runtime,"get",lambda *_:{"State":"active","CurrentVersion":1,"Document":json.dumps({"integration_id":"account"})})
    monkeypatch.setattr(runtime,"authority",lambda *_:None)
    observed=[]
    def batch(c,s,doc,after):
        observed.append(after)
        return [{"QueueId":"candidate","CreatedAt":moment}] if after is None else []
    monkeypatch.setattr(frontier,"frontier",batch)
    monkeypatch.setattr(frontier,"eligible_job",lambda *_:None)
    c=Mock()
    c.execute.return_value.fetchval.return_value=1
    worker=runtime.Worker(SimpleNamespace())
    for _ in range(3):
        worker.inactivity(c,discover=True)
    assert observed==[None,(moment,"candidate"),None]


def test_audience_filter_pushdown_and_page_bound_use_live_person_guards(monkeypatch):
    monkeypatch.setattr(campaigns,"institution",lambda _:"inst")
    monkeypatch.setattr(campaigns,"issues",lambda *a,**kw:[])
    monkeypatch.setattr(campaigns,"filters_for",lambda *_:[{"program_ids":[8],"excluded_program_ids":[9],"stages":["Seguimiento"]}])
    queries=[]
    def rows(c,sql,*args):
        assert sql.count("?")==len(args)
        translated=postgres_sql(sql,layout()["tables"]).replace("%s","NULL")
        parse_sql(translated)
        assert "CONVERT(" not in translated.upper()
        assert "p.ProgramId IN" in sql and "p.ProgramId NOT IN" in sql and "FETCH NEXT 26" in sql
        assert args[-1]==25
        queries.append(sql)
        return [{"IdentityId":str(i)} for i in range(26)]
    monkeypatch.setattr(campaigns,"rows",rows)
    monkeypatch.setattr(campaigns,"person",lambda c,s,i:{"IdentityId":i,"CanonicalContactId":"00000000-0000-0000-0000-"+str(int(i)).zfill(12),"Name":"Ejemplo"})
    monkeypatch.setattr(campaigns,"uid",str)
    guarded=[]
    monkeypatch.setattr(campaigns,"reasons",lambda c,s,doc,p:guarded.append(p["IdentityId"]) or [])
    values,_=campaigns.candidates(None,None,{"Document":json.dumps({"integration_id":"account"})},offset=25,limit=26)
    assert len(values)==26 and len(guarded)==26 and len(queries)==1
