from datetime import date, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.institutional import channel_outbox as outbox
from app.institutional import channel_reservations as quota


def harness(monkeypatch, *, status="released", total=0, **changes):
    integration, operation, reservation = [str(uuid4()) for _ in range(3)]
    quota_day = date(2026, 12, 8)
    previous = {
        "ReservationId": reservation, "IntegrationId": integration,
        "Status": status, "Action": "outbound", "Units": 1, "DayUtc": quota_day - timedelta(days=1),
    }
    job = {
        "IntegrationId": integration, "OperationId": operation, "State": "queued",
        "ExternalId": None, "LeaseId": None, "LeaseUntil": None,
        "LastErrorCode": "broadcast_cadence_wait", **changes,
    }
    provider = {"Status": "pending", "ResultCode": "broadcast_cadence_wait"}

    class Cursor:
        def __init__(self):
            self.writes = []
            self.increments = 0
            self.rowcount = 0
            self.days = set()
            self.result = None
            self.quota_day = quota_day

        def execute(self, sql, *params):
            if sql == "SELECT CONVERT(date,SYSUTCDATETIME())":
                self.result = self.quota_day
            if sql.startswith("SELECT ISNULL(SUM(Reserved+Committed)"):
                assert params[-1] == quota_day
                self.result = total
            if sql.startswith("UPDATE crm_channels2.QuotaReservation"):
                assert params[0] in self.days  # The foreign key needs today's parent bucket first.
                self.rowcount = int(previous["Status"] == "released")
                if self.rowcount:
                    previous["Status"] = "reserved"
                    previous["DayUtc"] = params[0]
            if sql.startswith(("UPDATE", "INSERT")):
                self.writes.append(sql)
            return self

        def fetchval(self):
            return self.result

        def native(self, sql, *params):
            self.days.add(params[2])
            self.increments += 1
            return self

    c = Cursor()
    monkeypatch.setattr(quota, "institution", lambda _: "institution")
    monkeypatch.setattr(outbox, "institution", lambda _: "institution")
    monkeypatch.setattr(outbox, "setting", lambda *args: {
        "document": {"daily_messages": 100},
    })
    monkeypatch.setattr(outbox, "one", lambda *args: None)
    monkeypatch.setattr(quota, "one", lambda _, sql, *args:
                        previous if "QuotaReservation" in sql else provider)
    return c, job, previous, provider, SimpleNamespace(postgres_profile=True)


def test_known_unsent_cadence_wait_reuses_one_reservation_after_creating_new_day_bucket(monkeypatch):
    c, job, previous, _, settings = harness(monkeypatch)
    assert outbox.reserve(c, settings, job) == previous["ReservationId"]
    assert previous["Status"] == "reserved" and c.increments == 1
    assert len(c.writes) == 1
    assert previous["DayUtc"] == c.quota_day
    assert not any(sql.startswith("INSERT") for sql in c.writes)
    with pytest.raises(HTTPException):
        outbox.reserve(c, settings, job)
    assert c.increments == 1


@pytest.mark.parametrize("postgres", [True, False])
def test_unsent_reservation_can_cross_utc_midnight_before_today_has_a_bucket(monkeypatch, postgres):
    c, job, previous, _, settings = harness(monkeypatch)
    settings.postgres_profile = postgres
    execute = c.execute
    def foreign_key_checked(sql, *params):
        if sql.startswith("UPDATE crm_channels2.QuotaReservation"):
            # Models FK_C11_63: the new UTC day's parent must already exist.
            if not c.increments:
                raise RuntimeError("23503: reservation references absent current-day bucket")
        return execute(sql, *params)
    c.execute = foreign_key_checked
    def increment(c, institution, integration, day):
        c.increments += 1
        c.days.add(day)
    monkeypatch.setattr(outbox, "increment_reservation", increment)
    assert outbox.reserve(c, settings, job) == previous["ReservationId"]
    assert c.increments == 1 and previous["Status"] == "reserved"
    assert not any(sql.startswith("INSERT crm_channels2.QuotaReservation") for sql in c.writes)


@pytest.mark.parametrize("status", ["reserved", "committed", "uncertain"])
def test_effectful_or_inflight_reservations_are_never_reused(monkeypatch, status):
    c, job, _, _, settings = harness(monkeypatch, status=status)
    with pytest.raises(HTTPException, match="outbound_reservation_review_required"):
        outbox.reserve(c, settings, job)
    assert c.writes == [] and c.increments == 0


@pytest.mark.parametrize("changes", [
    {"State": "uncertain"}, {"ExternalId": "wamid.accepted"},
    {"LeaseId": str(uuid4())}, {"LeaseUntil": "2026-11-24T00:00:00Z"},
])
def test_only_a_known_pre_provider_wait_can_be_restored(monkeypatch, changes):
    c, job, _, _, settings = harness(monkeypatch, **changes)
    with pytest.raises(HTTPException):
        outbox.reserve(c, settings, job)
    assert c.writes == [] and c.increments == 0


def test_daily_budget_still_blocks_before_reactivating_reservation(monkeypatch):
    c, job, previous, _, settings = harness(monkeypatch, total=100)
    with pytest.raises(HTTPException, match="outbound_budget_exhausted"):
        outbox.reserve(c, settings, job)
    assert previous["Status"] == "released" and c.writes == []


def test_provider_operation_must_confirm_same_known_wait(monkeypatch):
    c, job, _, provider, settings = harness(monkeypatch)
    provider["ResultCode"] = "provider_result_unknown"
    with pytest.raises(HTTPException):
        outbox.reserve(c, settings, job)
    assert c.writes == [] and c.increments == 0


def test_later_template_refresh_does_not_erase_proof_of_unsent_wait(monkeypatch):
    c, job, previous, _, settings = harness(
        monkeypatch, LastErrorCode="broadcast_template_refresh_required",
    )
    assert outbox.reserve(c, settings, job) == previous["ReservationId"]
    assert c.increments == 1 and previous["Status"] == "reserved"


def test_proven_pre_provider_storage_wait_reuses_released_reservation(monkeypatch):
    c, job, previous, provider, settings = harness(monkeypatch)
    provider["ResultCode"] = "outbound_storage_wait"
    job["LastErrorCode"] = "outbound_storage_wait"
    assert outbox.reserve(c, settings, job) == previous["ReservationId"]
    assert c.increments == 1


def test_old_storage_failure_is_not_automatically_retried(monkeypatch):
    c, job, _, provider, settings = harness(monkeypatch)
    provider.update(Status="failed", ResultCode="storage_busy")
    with pytest.raises(HTTPException):
        outbox.reserve(c, settings, job)
    assert c.increments == 0
