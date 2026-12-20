"""Lock ownership, stale-read races, fair discovery and projection boundaries."""
import json
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import HTTPException
from pglast import parse_sql

from app.institutional import campaign_runtime as runtime, campaign_inactivity
from app.institutional import channel_edits, channel_reactions
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


@pytest.mark.parametrize("module,body", [(channel_edits,"[edit]"),(channel_reactions,"[reaction]")])
def test_projection_materializes_only_current_thread_ids_before_receipts(monkeypatch,module,body):
    monkeypatch.setattr(module,"institution",lambda _:"institution")
    def read(c,sql,*args):
        assert sql.count("?") == len(args)
        parse_sql(postgres_sql(sql,layout()["tables"]).replace("%s","NULL"))
        base, rest = sql.split("FROM base x",1)
        assert "WITH base AS MATERIALIZED" in base
        assert "m.ConversationId=?" in base and "x.MessageId IN(?)" in base
        assert "x.InstitutionId=?" in base and "r.IntegrationId=x.IntegrationId" in base
        assert "WebhookEvent" not in base
        assert "w.Authentication='verified'" in rest
        assert "e.InstitutionId=x.InstitutionId" in rest and "e.Kind='message'" in rest
        assert args == ("institution","thread","current")
        return []
    monkeypatch.setattr(module,"rows",read)
    assert module.project(None,SimpleNamespace(postgres_profile=True),"thread",
        [{"id":"current","direction":"incoming","body":body},{"id":"out","direction":"outgoing","body":"text"}]) == {}


@pytest.mark.parametrize("current_invalid", [False,True])
def test_snapshot_failure_cannot_cancel_a_concurrently_restored_context(monkeypatch,current_invalid):
    accesses=[]
    @contextmanager
    def tx(s,write=False,**kwargs):
        accesses.append(write)
        yield {"write":write}
    monkeypatch.setattr(runtime,"transaction",tx)
    monkeypatch.setattr(runtime,"enabled",lambda *_:True)
    monkeypatch.setattr(runtime,"institution",lambda _:"institution")
    monkeypatch.setattr(runtime,"rows",lambda *_:[{"EnrollmentId":"candidate","snapshot":True}])
    monkeypatch.setattr(runtime,"one",lambda *_:{"EnrollmentId":"candidate","live":True})
    def guard(c,s,row):
        if row.get("snapshot") or current_invalid:
            raise HTTPException(409,"campaign_response_received")
        assert c["write"] and row["live"]
    monkeypatch.setattr(runtime,"guard",guard)
    stop=Mock()
    monkeypatch.setattr(runtime,"stop",stop)
    assert runtime.Worker(SimpleNamespace()).review_pending() is current_invalid
    assert accesses == [False,True]
    assert stop.call_count == int(current_invalid)


def test_transient_review_failure_does_not_cancel_or_postpone_due_work(monkeypatch):
    from app.institutional import followup_recovery, followup_assignment
    monkeypatch.setattr(followup_recovery,"process_one",Mock(return_value=False))
    monkeypatch.setattr(followup_assignment,"process_one",Mock(return_value=False))
    worker=runtime.Worker(SimpleNamespace())
    order=[]
    worker.advance_due=Mock(side_effect=lambda:order.append("due") or True)
    worker.review_pending=Mock(side_effect=HTTPException(503,"storage_busy"))
    worker.maintenance=Mock()
    stop=Mock()
    monkeypatch.setattr(runtime,"stop",stop)
    assert worker.once() is True
    assert order == ["due"]
    stop.assert_not_called()
    worker.maintenance.assert_called_once_with()


def test_discovery_failure_does_not_block_other_maintenance_stages(monkeypatch):
    @contextmanager
    def tx(*a,**kw): yield Mock()
    monkeypatch.setattr(runtime,"transaction",tx)
    monkeypatch.setattr(runtime,"enabled",lambda *_:True)
    monkeypatch.setattr(runtime,"institution",lambda _:"institution")
    monkeypatch.setattr(runtime,"rows",lambda *_:[{"EventType":"message_in"},{"EventType":"inactivity"}])
    worker=runtime.Worker(SimpleNamespace())
    calls=[]
    def stage(work):
        calls.append(work)
        if work==worker.inactivity: raise HTTPException(503,"general_storage_unavailable")
    worker.maintenance_stage=stage
    worker.maintenance()
    assert calls == [worker.observe,worker.inactivity,worker.triggers]


def test_due_guard_still_stops_response_before_any_native_preparation(monkeypatch):
    @contextmanager
    def tx(*a,**kw): yield Mock()
    monkeypatch.setattr(runtime,"transaction",tx)
    monkeypatch.setattr(runtime,"enabled",lambda *_:True)
    monkeypatch.setattr(runtime,"institution",lambda _:"institution")
    run={"EnrollmentId":"due"}
    monkeypatch.setattr(runtime,"one",lambda *_:run)
    monkeypatch.setattr(runtime,"guard",Mock(side_effect=HTTPException(409,"no_contact")))
    stop,prepare=Mock(),Mock()
    monkeypatch.setattr(runtime,"stop",stop)
    monkeypatch.setattr(runtime,"prepare_native",prepare)
    assert runtime.Worker(SimpleNamespace()).advance_due() is True
    assert stop.call_args.args[-1] == "no_contact"
    prepare.assert_not_called()


def test_discovery_rotates_triggers_without_losing_per_trigger_job_cursors(monkeypatch):
    monkeypatch.setattr(runtime,"institution",lambda _:"institution")
    triggers=[{"RecordId":v,"CurrentVersion":1,"Document":json.dumps({"flow_id":v,"flow_version":1})} for v in "abc"]
    monkeypatch.setattr(runtime,"rows",lambda *_:triggers)
    monkeypatch.setattr(runtime,"get",lambda c,s,i:{"State":"active","CurrentVersion":1,"Document":json.dumps({"integration_id":i})})
    monkeypatch.setattr(runtime,"authority",lambda *_:None)
    visited=[]
    def frontier(c,s,doc,after):
        visited.append((doc["integration_id"],after));return []
    monkeypatch.setattr(campaign_inactivity,"frontier",frontier)
    monkeypatch.setattr(campaign_inactivity,"eligible_job",lambda *_:None)
    c=Mock();c.execute.return_value.fetchval.return_value=0
    worker=runtime.Worker(SimpleNamespace())
    for _ in range(4): worker.inactivity(c,discover=True)
    assert [v[0] for v in visited] == list("abca")
    assert len(worker.inactivity_after)==3
