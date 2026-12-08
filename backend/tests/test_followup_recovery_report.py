"""Recovery delivery counts must never include old sends from migrated runs."""

import json
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

from pglast import parse_sql
import pytest

from app.institutional import followup_recovery_report as report
from app.institutional.campaign_metrics import attempts_query
from app.institutional.operations_policy import layout
from app.institutional.postgres_dialect import postgres_sql


@pytest.mark.parametrize("materialized", [False, True])
def test_recovery_attempt_query_is_bounded_to_reviewed_runs_and_ports(materialized):
    query = attempts_query(materialized=materialized, recovery_scope=True)
    assert query.count("?") == 2 and "e.FlowId=?" not in query
    assert "e.EnrollmentId IN(SELECT CONVERT(uniqueidentifier,value) FROM OPENJSON(?))" in query
    assert "step.StepIndex IN(2,4)" in query
    parse_sql(postgres_sql(query, layout()["tables"]).replace("%s", "NULL"))


def test_report_excludes_old_36h_receipt_and_keeps_future_and_failed_work(monkeypatch):
    moment = datetime(2026, 12, 7, 23)
    cohort, target = str(uuid4()), str(uuid4())
    ids = [str(uuid4()) for _ in range(4)]
    document = dict(cohort=cohort, items=[dict(enrollment_id=i) for i in ids], index=4,
                    outcomes=[dict(enrollment_id=i, outcome="resumed_closure", reason=None) for i in ids])
    states = ["completed", "waiting", "cancelled", "failed"]
    steps = [dict(EnrollmentId=i, EnrollmentState=states[n], EnrollmentDueAt=moment+timedelta(hours=9),
                  EnrollmentReason="no_contact" if n == 2 else None, StepId=f"step-{n}", StepIndex=4)
             for n, i in enumerate(ids)]
    steps.append(dict(steps[0], StepId="old-36h", StepIndex=2))
    def job(step, key, state, external, replied=0, error=None):
        return dict(StepId=step, EnrollmentId=key, QueueId=step, State=state, ExternalId=external,
                    Replied=replied, DispatchAttempts=1, LastErrorCode=error)
    jobs = [job("old-36h", ids[0], "read", "historical", 1),
            job("step-0", ids[0], "delivered", "new-message"),
            job("step-3", ids[3], "failed", None, error="provider_delivery_failed")]
    def rows(c, sql, *args):
        assert sql.count("?") == len(args)
        parse_sql(postgres_sql(sql, layout()["tables"]).replace("%s", "NULL"))
        if "crm_access.Setting" in sql:
            return [dict(Document=json.dumps(document))]
        if "WITH base AS" in sql:
            return jobs
        return steps
    monkeypatch.setattr(report.db, "rows", rows)
    monkeypatch.setattr(report.db, "institution", lambda _: "institution")
    monkeypatch.setattr(report, "now", lambda: moment)
    cursor = Mock()
    result = report.report(cursor, SimpleNamespace(postgres_deployment=True), target, [cohort])
    assert result["registered"] == result["resumed"] == 4
    assert result["accepted"] == result["delivered"] == result["accepted_contacts"] == 1
    assert result["read"] == result["replied"] == 0
    assert result["failed"] == 1
    assert result["without_acceptance"] == dict(scheduled_future=1, excluded_after_recovery=1, failed=1)
    assert result["errors"] == dict(no_contact=1, provider_delivery_failed=1)
    assert result["read_only"]
    assert all(key not in json.dumps(result) for key in ids)
    cursor.execute.assert_not_called()


def test_late_36h_recovery_includes_its_closure_and_counts_reply_person_once(monkeypatch):
    cohort, identity = str(uuid4()), str(uuid4())
    doc = dict(cohort=cohort, items=[dict(enrollment_id=identity, recovery_step=2)], index=1,
               outcomes=[dict(enrollment_id=identity, outcome="resumed_36h", reason=None)])
    run = dict(EnrollmentId=identity, EnrollmentState="completed", EnrollmentDueAt=datetime(2026, 12, 7), EnrollmentReason=None)
    steps = [dict(run, StepId=str(n), StepIndex=n) for n in (2, 4)]
    jobs = [dict(EnrollmentId=identity, StepId=str(n), QueueId=str(n), State="read", ExternalId=str(n),
                 DispatchAttempts=1, LastErrorCode=None, Replied=1) for n in (2, 4)]
    monkeypatch.setattr(report.db, "rows", lambda c, sql, *args: [dict(Document=json.dumps(doc))]
                        if "crm_access.Setting" in sql else jobs if "WITH base AS" in sql else steps)
    monkeypatch.setattr(report.db, "institution", lambda _: "institution")
    result = report.report(None, None, str(uuid4()), [cohort])
    assert result["registered"] == result["accepted_contacts"] == result["replied"] == 1
    assert result["expected_message_steps"] == result["accepted"] == result["read"] == 2
    assert result["without_acceptance"] == {}
