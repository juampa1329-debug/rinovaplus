"""Exercise the real form parser before the registration service; no remote IO."""

import json
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.institutional import siie_registration as registration
from app.institutional import siie_registration_client as source


@pytest.fixture
def endpoint(monkeypatch):
    calls = []

    def submit(self, identity, command, files, *, documents):
        calls.append((identity, command.model_dump(), files, documents))
        return {"status": "parsed"}

    monkeypatch.setattr(registration.Registration, "submit", submit)
    app = FastAPI()
    registration.install(app, SimpleNamespace())
    with TestClient(app) as browser:
        yield browser, calls, f"{registration.PREFIX}/drafts/{uuid4()}"


def command(**changes):
    body = {"operation_id": str(uuid4()), "revision": 1, "reviewed": True}
    return ("command", (None, json.dumps({**body, **changes})))


def test_applicant_multipart_without_attachments_reaches_reviewed_service(endpoint):
    browser, calls, path = endpoint
    part = command()
    response = browser.post(path + "/submit", files=[part])
    assert response.status_code == 200
    assert response.json() == {"status": "parsed"}
    assert len(calls) == 1
    assert calls[0] == (path.rsplit("/", 1)[1], json.loads(part[1][1]), [], False)


@pytest.mark.parametrize("action,documents", [("submit", False), ("documents", True)])
def test_real_pdf_part_reaches_correct_service_action(endpoint, action, documents):
    browser, calls, path = endpoint
    pdf = b"%PDF-1.7\nSYNTHETIC TEST ONLY\n%%EOF"
    response = browser.post(path + "/" + action, files=[
        command(), ("documentos[1]", ("synthetic.pdf", pdf, "application/pdf")),
    ])
    assert response.status_code == 200
    assert len(calls) == 1
    assert calls[0][2:] == ([(1, "synthetic.pdf", pdf)], documents)


@pytest.mark.parametrize("parts", [
    [("command", (None, "not-json"))],
    [command(revision=0)],
    [("unexpected", (None, "{}"))],
    [command(), command()],
    [command(), ("document", ("synthetic.pdf", b"%PDF-1.7", "application/pdf"))],
])
def test_invalid_multipart_never_reaches_service(endpoint, parts):
    browser, calls, path = endpoint
    response = browser.post(path + "/submit", files=parts)
    assert response.status_code in (400, 422)
    assert calls == []


@pytest.mark.parametrize("parts,status,detail", [
    ([("documentos[1]", ("synthetic.pdf", b"not a PDF", "application/pdf"))],
     415, "siie_document_invalid_type"),
    ([("documentos[1]", ("synthetic.pdf", b"%PDF-1.7", "application/pdf"))] * 2,
     413, "siie_document_limits"),
    ([("documentos[1]", ("synthetic.pdf", b"%PDF-" + b"x" * source.MAX_FILE,
                          "application/pdf"))],
     413, "siie_document_invalid"),
])
def test_multipart_preserves_document_guards(endpoint, parts, status, detail):
    browser, calls, path = endpoint
    response = browser.post(path + "/documents", files=[command(), *parts])
    assert response.status_code == status
    assert response.json() == {"detail": detail}
    assert calls == []
