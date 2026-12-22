from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException

from tools import recover_preicfes_quote as recovery


def test_review_proof_needs_same_document_and_control_epoch(monkeypatch):
    intake = recovery.intake
    sender = {"conversationId": str(uuid4())}
    note = {"MessageId": str(uuid4()), "Body": "TI 1234567890"}
    declared = {"type": "TI", "number": "1234567890"}
    control = {"Epoch": 4}
    monkeypatch.setattr(intake.db, "bound_hash", lambda *_: b"synthetic-proof")
    monkeypatch.setattr(intake.db, "one", lambda *_: control)
    monkeypatch.setattr(
        intake,
        "recent_declarations",
        lambda *_, hours=24: (
            [note] if hours == intake.REVIEWED_QUOTE_DOCUMENT_HOURS else []
        ),
    )
    private = {
        "application_access": True,
        "sender": sender,
        "declaration": declared,
        "proof": intake.document_proof(None, declared, None, sender, note["MessageId"]),
    }
    assert not intake.proof_valid(None, None, private)
    review = {
        "epoch": 4,
        "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
    }
    private["reviewed_quote"] = review
    assert intake.proof_valid(None, None, private)
    control["Epoch"] = 5
    assert not intake.proof_valid(None, None, private)
    control["Epoch"] = 4
    note["Body"] = "CC 1234567890"
    assert not intake.proof_valid(None, None, private)
    note["Body"] = "TI 1234567890"
    review["expires_at"] = "2000-01-01T00:00:00Z"
    assert not intake.proof_valid(None, None, private)


@pytest.fixture
def quote(monkeypatch):
    conversation, flow, job_id, incoming = (str(uuid4()) for _ in range(4))
    ids = {"idInscripcion": 41, "idEstudiante": 5, "idOferta": 6, "idPeriodo": 7}
    private = {"environment": {}, "ids": ids}
    prepared = {"declaration": {"type": "TI", "number": "1234567890"}, "flow_id": flow}
    job = {"private": prepared, "metadata": {"state": "completed"}, "revision": 1}
    value = {"private": private, "revision": 1}
    options = [
        {
            "mode": "FINANCIADO",
            "installments": [
                {
                    "concept": "ABONO INICIAL",
                    "amountCop": 220000,
                    "dueDate": "2027-04-12",
                }
            ],
        }
    ]
    results = {
        "document_lookup": {**ids, "programa": "PRE ICFES"},
        "assignment_state": {"assignments": []},
        "plans": {"options": options},
    }
    requests = []
    writes = []
    audits = []

    def request(kind, payload, environment):
        requests.append(kind)
        assert kind in results
        return {"data": results[kind]}

    def review_target(*_, **__):
        return (
            None
            if "reviewed_quote" in job["private"]
            else (value, job_id, job, 4, incoming)
        )

    def put(c, settings, kind, identity, metadata, data, prior):
        assert (kind, identity, prior) == ("so", job_id, job)
        writes.append(data)
        job.update(private=data, metadata=metadata)

    monkeypatch.setattr(recovery, "transaction", lambda *_, **__: nullcontext(None))
    monkeypatch.setattr(recovery, "review_target", review_target)
    monkeypatch.setattr(recovery.finance.source, "request", request)
    monkeypatch.setattr(recovery.finance.source, "document_type_id", lambda *_: 2)
    monkeypatch.setattr(recovery.records, "put", put)
    monkeypatch.setattr(recovery.db, "audit", lambda *_, **__: audits.append(True))
    return (
        (None, conversation, ids["idInscripcion"], 220000),
        results,
        requests,
        writes,
        audits,
    )


def test_reviewed_recovery_rechecks_siie_and_only_queues_one_quote(quote):
    args, _, requests, writes, audits = quote
    assert recovery.refresh(*args)["state"] == "ready_to_request"
    assert not writes and not audits
    assert recovery.refresh(*args, apply=True)["state"] == "queued"
    assert recovery.refresh(*args, apply=True)["state"] == "already_requested"
    assert requests == ["document_lookup", "assignment_state", "plans"] * 2
    assert len(writes) == len(audits) == 1
    assert writes[0]["reviewed_quote"]["amount_cop"] == 220000
    assert (
        writes[0]["reviewed_quote"]["epoch"] == writes[0]["quote_refresh"]["epoch"] == 4
    )


@pytest.mark.parametrize("case", ["registration", "assignment", "amount"])
def test_reviewed_recovery_does_not_queue_on_siiE_mismatch(quote, case):
    args, results, _, writes, _ = quote
    if case == "registration":
        results["document_lookup"]["idEstudiante"] = 99
    elif case == "assignment":
        results["assignment_state"]["assignments"] = [{"assignmentId": 99}]
    else:
        results["plans"]["options"][0]["installments"][0]["amountCop"] = 230000
    with pytest.raises(HTTPException) as error:
        recovery.refresh(*args, apply=True)
    assert error.value.status_code == 409
    assert not writes
