"""PRE-ICFES preparation invariants; synthetic stores and mock HTTP only."""

from copy import deepcopy
from contextlib import nullcontext
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.institutional import siie_onboarding as intake, siie_agent as agent
from app.institutional import siie_classification
from test_siie_environment_finance import env, pilot  # noqa: F401


@pytest.mark.parametrize("body,expected", [
    ("999999999", "999999999"), ("Mi cédula es 999999999", "999999999"),
    ("documento: FIXTURE123", "FIXTURE123"), ("  fixture123. ", "FIXTURE123"),
    ("La imagen dice 999999999", None), ("¿Es mi cédula 999999999?", None),
    ("[imagen]", None), ("Hola", None), ("123", None),
    ("999999999 y quiero descuento", None), ("\"999999999\"", None),
])
def test_document_proof_requires_unambiguous_plain_text(body, expected):
    assert intake.document_input(body) == expected


@pytest.mark.parametrize("body,expected", [
    ("CC 999999999", {"type": "CC", "number": "999999999"}),
    ("Cc. 999999999", {"type": "CC", "number": "999999999"}),
    ("Ti. 123456789", {"type": "TI", "number": "123456789"}),
    ("Buen día, CC: 999999999", {"type": "CC", "number": "999999999"}),
    ("Buenas tardes. TI\n123456789", {"type": "TI", "number": "123456789"}),
    ("Tipo documento T I 123456789", {"type": "TI", "number": "123456789"}),
    ("Tipo documento T I\n123456789", {"type": "TI", "number": "123456789"}),
    ("Tipo de documento:\r\nTI\r\n123456789", {"type": "TI", "number": "123456789"}),
    ("Tipo de documento: C C 123456789", {"type": "CC", "number": "123456789"}),
    ("Tarjeta de identidad 123456789", {"type": "TI", "number": "123456789"}),
    ("Qué pena, fue con la tarjeta indentidad 123456789", {"type": "TI", "number": "123456789"}),
    ("Pasaporte FIXTURE123", {"type": "PASAPORTE", "number": "FIXTURE123"}),
    ("999999999", None), ("¿Es CC 999999999?", None), ('"CC 999999999"', None),
    ("CC 999999999 o TI 123456789", None),
    ("Cc. 999999999 o TI. 123456789", None),
    ("Buen día, CC 999999999 o TI 123456789", None),
    ("Hola, la cédula de mi prima es CC 999999999", None),
    ("¿Fue con la tarjeta indentidad 123456789?", None),
    ("No fue con la tarjeta indentidad 123456789", None),
    ("Tipo documento T I 123456789 o CC 999999999", None),
    ("TI 123456789\nCC 999999999", None),
    ("Mi nota dice:\nTI 123456789", None),
])
def test_identity_requires_both_type_and_number(body, expected):
    assert intake.identity_input(body) == expected


@pytest.mark.parametrize("body", ["Mi cédula es 1.234.567.890", "C.C. 1234567890", "CC:1234567890",
                                  "Mi número de cédula es 1234567890", "1234567890 es mi cédula",
                                  "Mi documento es cédula de ciudadanía 1234567890"])
def test_natural_identity_declaration_never_needs_a_prescribed_format(body):
    assert intake.identity_input(body) == {"type": "CC", "number": "1234567890"}


@pytest.mark.parametrize("body,expected", [("cédula", "CC"), ("es tarjeta de identidad", "TI"),
                                          ("TI", "TI"), ("mi cédula", "CC"), ("pasaporte", "PASAPORTE"),
                                          ("¿cédula?", None), ("CC o TI", None), ("[imagen]", None)])
def test_document_type_can_arrive_in_its_own_answer(body, expected):
    assert intake.type_input(body) == expected


def test_number_then_type_captures_two_authenticated_messages_without_guessing_type(memory, monkeypatch):
    p = memory
    job, first, second = (str(uuid4()) for _ in range(3))
    sender = {"conversationId": str(uuid4()), "identity_id": str(uuid4()), "channelAccountId": str(uuid4())}
    p.values[("se", p.event)]["private"]["event"]["documento"] = "1234567890"
    p.values[("so", job)] = {"revision": 1, "metadata": {"state": "identity_requested"}, "private": {
        "event_id": p.event, "environment": p.environment, "policy_revision": 1, "sender": sender,
        "outputs": {"challenge": {"queue": str(uuid4()), "epoch": 3}}}}
    current = {"MessageId": first, "Body": "1.234.567.890", "Sequence": 2}
    monkeypatch.setattr(intake.db, "rows", lambda *args: [{"Section": "so:" + job.replace("-", "")}])
    monkeypatch.setattr(intake.db, "one", lambda *args: {"State": "delivered"})
    monkeypatch.setattr(intake, "chat", lambda *args: (None, {"Epoch": 3}, current))
    monkeypatch.setattr(intake, "prior_number", lambda *args: "1234567890")
    monkeypatch.setattr(intake.db, "bound_hash", lambda *args: b"synthetic-proof")
    item, linked = {"Channel": "whatsapp", "IntegrationId": sender["channelAccountId"]}, {
        "ConversationId": sender["conversationId"], "IdentityId": sender["identity_id"]}
    assert intake.capture(None, p.settings, item, linked, first)
    private = p.values[("so", job)]["private"]
    assert private["pending_number"] == {"number": "1234567890", "message": first}
    assert not private.get("proof") and not private.get("identity_attempts")
    current.update(MessageId=second, Body="es cédula", Sequence=3)
    assert intake.capture(None, p.settings, item, linked, second)
    private = p.values[("so", job)]["private"]
    assert private["proof"]["number_message"] == first
    assert private["proof"]["message"] == second and private["proof"]["document_type"] == "CC"
    assert "pending_number" not in private
    assert not any(kind == "sf" for kind, _ in p.values)


def test_manual_identification_is_one_encrypted_declared_value_and_cannot_replace_verified(memory):
    p = memory
    contact = str(uuid4())
    body = intake.IdentificationEdit(revision=0, type="TI", number="1.234.567.890")
    result = intake.edit_identification(None, p.settings, contact, body)
    assert result["revision"] == 1
    assert result["identification"] == {"type": "TI", "number": "1234567890", "type_status": "declared", "number_status": "declared"}
    assert p.values[("sg", contact)]["metadata"] == {"source": "crm"}
    assert "1234567890" not in str(p.values[("sg", contact)]["metadata"])
    with pytest.raises(HTTPException, match="revision_conflict"):
        intake.edit_identification(None, p.settings, contact, body)
    p.values[("sg", contact)]["private"]["identification"]["number_status"] = "matched_siie"
    with pytest.raises(HTTPException, match="verified_conflict"):
        intake.edit_identification(None, p.settings, contact, intake.IdentificationEdit(revision=1, type="CC", number="OTHER123"))
    assert intake.edit_identification(None, p.settings, contact, intake.IdentificationEdit(revision=1, type="TI", number="1234567890"))["identification"]["number_status"] == "matched_siie"


@pytest.mark.parametrize("blocked", [None, "test_receipt", "other_phone", "uncorroborated_document", "not_reviewed"])
def test_reviewed_case_requires_one_production_receipt_and_preserves_old_proof(memory, monkeypatch, blocked):
    p = memory
    monkeypatch.setenv("SIIE_BASE_URL", "https://siie.example.test/SIIEWEBPLUS/")
    production = intake.environments.current().document()
    old_policy = deepcopy(p.values[("sp", intake.policy_id(p.environment))])
    contact, message, prior, actor = (str(uuid4()) for _ in range(4))
    sender = {"conversationId": str(uuid4()), "identity_id": str(uuid4()),
              "channelAccountId": str(uuid4()), "contact_id": contact,
              "waId": "573010000002" if blocked == "other_phone" else "573010000001"}
    declaration = "CC OTHER123" if blocked == "uncorroborated_document" else "CC PROD123"
    receipt = p.values[("se", p.event)]["private"]
    receipt.pop("received_environment", None)
    receipt["event"].update(documento="PROD123", idInscripcion=400,
                            persona={"celular": "3010000001"})
    if blocked == "test_receipt":
        receipt["received_environment"] = p.environment
    old = {"type": "CC", "number": "FIXTURE123", "type_status": "declared", "number_status": "matched_siie"}
    p.values[("se", prior)] = {"private": {"received_environment": p.environment, "event": {"documento": "FIXTURE123"}}}
    p.values[("sg", contact)] = {"revision": 1, "metadata": {}, "private": {"event_id": prior, "identification": old}}
    monkeypatch.setattr(intake.finance, "sender", lambda *_: sender)
    monkeypatch.setattr(intake, "chat", lambda *_: None)
    monkeypatch.setattr(intake.db, "institution", lambda *_: "fixture")
    monkeypatch.setattr(intake.db, "rows", lambda *_: [{"MessageId": message, "Body": declaration}])
    monkeypatch.setattr(intake.db, "bound_hash", lambda *_: b"synthetic-proof")
    audits = []
    monkeypatch.setattr(intake.db, "audit", lambda c, settings, user, action, ref, **meta: audits.append((user, action, ref, meta)))
    body = intake.CaseReview(event_id=p.event, conversation_id=sender["conversationId"],
                             environment=production, reviewed=blocked != "not_reviewed", registration_id=400, amount_cop=220000)
    if blocked:
        with pytest.raises(HTTPException):
            intake.queue_reviewed_case(None, p.settings, body, actor)
        assert not audits and not any(kind == "so" for kind, _ in p.values)
        return
    result = intake.queue_reviewed_case(None, p.settings, body, actor)
    assert intake.queue_reviewed_case(None, p.settings, body, actor) == result
    assert p.values[("sg", contact)]["private"]["identification"] == old
    assert len(audits) == 1 and not any(kind in {"sf", "sx"} for kind, _ in p.values)
    assert p.values[("sp", intake.policy_id(p.environment))] == old_policy
    assert ("sp", intake.policy_id(production)) not in p.values
    job = p.values[("so", result["id"])]["private"]
    intake.save_identification(None, p.settings, contact, job, receipt["event"])
    saved = p.values[("sg", contact)]["private"]
    assert saved["identification"]["number"] == "PROD123"
    assert saved["identification_review"]["previous"] == old
    assert saved["identification_review"]["source_message"] == message
    assert audits[-1][:3] == (actor, "siie.identification.reviewed", contact)


@pytest.mark.parametrize("kind,number", [("CC", ""), ("", "123456789"), ("OTRO", "123456789"), ("CC", "[imagen]")])
def test_invalid_crm_identification_never_writes_a_record(memory, kind, number):
    p = memory
    contact = str(uuid4())
    with pytest.raises(HTTPException, match="identification_invalid"):
        intake.edit_identification(None, p.settings, contact, intake.IdentificationEdit(revision=0, type=kind, number=number))
    assert ("sg", contact) not in p.values


@pytest.fixture
def recovery_case(memory, monkeypatch):
    from app.institutional import siie_webhook
    p = memory
    sender = {"conversationId": str(uuid4()), "identity_id": str(uuid4()), "channelAccountId": str(uuid4()),
              "contact_id": str(uuid4()), "waId": "573000000000"}
    incoming = {"MessageId": str(uuid4()), "Body": "Envíame mi volante", "Sequence": 4}
    event = p.values[("se", p.event)]["private"]["event"]
    event.update(event_id=p.event, documento="FIXTURE123", persona={"celular": "3000000000"})
    source_link = str(uuid4())
    p.values[("sl", source_link)] = {"revision": 1, "metadata": {"state": "linked"}, "private": {
        "snapshot": event.copy(), "contact_id": str(uuid4())}}
    p.values[("sg", sender["contact_id"])] = {"revision": 1, "metadata": {}, "private": {"event_id": p.event}}
    monkeypatch.setattr(intake.finance, "sender", lambda *args: sender)
    monkeypatch.setattr(intake, "chat", lambda *args: (None, {"Epoch": 3}, incoming))
    monkeypatch.setattr(intake.db, "one", lambda *args: {"Body": incoming["Body"]})
    monkeypatch.setattr(agent, "granted_flows", lambda *args: [])
    monkeypatch.setattr(siie_webhook, "person_ref", lambda settings, event: source_link if event.get("documento") == "FIXTURE123" else str(uuid4()))
    p.sender, p.incoming, p.source_link = sender, incoming, source_link
    p.start = lambda: intake.begin_recovery(None, p.settings,
        {"IntegrationId": sender["channelAccountId"]}, {"IdentityId": sender["identity_id"], "ConversationId": sender["conversationId"]},
        incoming["MessageId"], p.environment, p.values[("sp", intake.policy_id(p.environment))])
    return p


def test_missing_work_is_located_by_current_phone_but_only_a_challenge_is_prepared(recovery_case):
    p = recovery_case
    assert p.start()
    saved = [value for (kind, _), value in p.values.items() if kind == "so"]
    assert len(saved) == 1 and saved[0]["private"]["recovery"]["basis"] == "phone"
    assert not saved[0]["private"].get("proof") and not saved[0]["private"].get("flow_id")
    assert not p.start()
    assert not any(kind == "sf" for kind, _ in p.values)


def test_document_policy_voucher_request_does_not_lookup_by_phone(recovery_case, monkeypatch):
    p = recovery_case
    monkeypatch.setenv("SIIE_PREICFES_DOCUMENT_IDENTITY_URLS", p.environment["base_url"])
    monkeypatch.setattr(intake, "receipt_for_route", lambda *args: pytest.fail("Do not look up a request by phone"))
    assert not p.start()


def test_application_document_recovery_works_without_receipt_or_form_phone(recovery_case, monkeypatch):
    p = recovery_case
    p.values.pop(("se", p.event))
    p.values[("sp", intake.policy_id(p.environment))]["private"]["initial_vouchers"] = True
    monkeypatch.setenv("SIIE_PREICFES_DOCUMENT_IDENTITY_URLS", p.environment["base_url"])
    monkeypatch.setenv("SIIE_PREICFES_APPLICATION_TOKEN", "siie_app_" + "a" * 32)
    monkeypatch.setattr(intake.db, "bound_hash", lambda *args: bytes(32))
    monkeypatch.setattr(intake, "receipt_for_route", lambda *args: pytest.fail("No phone lookup"))
    p.sender["waId"] = "573111111111"
    p.incoming["Body"] = "Cédula de ciudadanía"
    notes = [
        p.incoming,
        {"MessageId": str(uuid4()), "Body": "FIXTURE123"},
        {"MessageId": str(uuid4()), "Body": "Envíame el volante de consignación de PRE-ICFES"},
    ]
    monkeypatch.setattr(intake.db, "rows", lambda *_: notes)
    assert p.start()
    assert not p.start()
    job = next(v["private"] for k, v in p.values.items() if k[0] == "so")
    assert job["application_access"] and job["event_id"] is None
    assert job["voucher_request"] == notes[-1]["MessageId"]
    assert intake.proof_valid(None, p.settings, job)
    notes[0]["Body"] = "tarjeta de identidad"
    assert not intake.proof_valid(None, p.settings, job)


def test_preicfes_catalogue_uses_decimal_string_ids_for_document_lookup(monkeypatch):
    from app.institutional import siie_document_voucher as direct

    pages = {"programs": [{"name": "PRE-ICFES", "program_id": 5}],
             "offers": [{"active": True, "source_offer_id": "1232", "period_id": "129"}]}
    monkeypatch.setattr(direct, "catalogue_pages", lambda route, *_: [{"items": pages[route]}])
    monkeypatch.setattr(direct.source, "document_type_id", lambda *_: 2)
    registration = {"idInscripcion": 10, "idEstudiante": 11, "idOferta": 1232,
                    "idPeriodo": 129, "documento": "FIXTURE123", "programa": "PRE-ICFES G1",
                    "programName": "PRE-ICFES G1"}

    def request(kind, values, _environment):
        if kind == "document_lookup":
            assert values == {"idOferta": 1232, "idPeriodo": 129, "tipoId": 2, "documento": "FIXTURE123"}
        return {"data": registration}

    ids, verified = direct.lookup(SimpleNamespace(request=request), {}, {"type": "TI", "number": "FIXTURE123"})
    assert ids["idOferta"] == 1232 and verified is registration


@pytest.mark.parametrize("changed", [None, "amount", "due", "new_preference", "different_document", "not_delivered"])
def test_reviewed_document_can_resume_a_financed_choice_after_internal_failure(recovery_case, monkeypatch, changed):
    p = recovery_case
    p.values.pop(("se", p.event))
    policy = p.values[("sp", intake.policy_id(p.environment))]
    policy["private"]["initial_vouchers"] = True
    monkeypatch.setattr(intake.db, "bound_hash", lambda *_: bytes(32))
    latest = {**p.incoming, "Body": "TI FIXTURE123", "Sequence": 5}
    choice = {"MessageId": str(uuid4()), "Body": "Financiado", "Sequence": 3}
    later = {"MessageId": str(uuid4()), "Body": "Por el momento quedo atenta al volante para más tardar mañana hacer el pago", "Sequence": 4}
    if changed == "new_preference":
        later["Body"] = "Ahora prefiero contado"
    elif changed == "different_document":
        later["Body"] = "TI FIXTURE456"
    messages = [latest, later, choice]
    monkeypatch.setattr(intake, "recent_declarations", lambda *_: messages)
    monkeypatch.setattr(intake, "chat", lambda *_: ({}, {"Epoch": 1}, latest))
    assert intake.start_document_job(None, p.settings, p.sender, p.environment, policy, offers=[[10, 11]])
    identity, job = next((ref, value) for (kind, ref), value in p.values.items() if kind == "so")
    notice = str(uuid4())
    job["metadata"].update(state="review_required", code="siie_preparation_internal_error")
    job["private"]["outputs"] = {"review": {"message": notice, "epoch": 1, "anchor": 5}}
    timeline = [
        {"MessageId": notice, "Sequence": 6, "Direction": "outgoing", "ActorKind": "bot",
         "State": "failed" if changed == "not_delivered" else "read"},
        *[{**msg, "Direction": "incoming", "ActorKind": "external"} for msg in messages],
        {"MessageId": str(uuid4()), "Sequence": 2, "Direction": "outgoing", "ActorKind": "bot",
         "State": "delivered", "Body": "• **Financiado:** total de 880.000 pesos, iniciando con un abono de "
         "220.000 pesos y tres cuotas de 220.000 pesos (la siguiente cuota queda para el 10 de febrero de 2027)."},
    ]
    monkeypatch.setattr(intake.db, "rows", lambda *_: timeline)
    resumed = intake.reopen_document_job(None, p.settings, identity, job, p.sender, p.environment, policy, [[10, 11]])
    assert resumed is (changed in {None, "amount", "due"})
    if not resumed:
        return
    private = p.values[("so", identity)]["private"]
    assert private["reviewed_choice"]["message"] == choice["MessageId"]
    assert private["proof"]["message"] == latest["MessageId"]
    schedule = [{"concept": "ABONO INICIAL", "amountCop": 220000, "dueDate": "2026-12-15", "installmentId": 1}]
    schedule += [{"concept": "CUOTA", "amountCop": 220000, "dueDate": f"2027-0{n}-10", "installmentId": n}
                 for n in (2, 3, 4)]
    option = {"mode": "FINANCIADO", "installments": schedule}
    work = {"plans": {"options": [option]}}
    if changed in {"amount", "due"}:
        schedule[1].update({"amountCop": 240000} if changed == "amount" else {"dueDate": "2027-02-15"})
        with pytest.raises(HTTPException, match="siie_case_plan_mismatch"):
            intake.reviewed_financed_plan(work, private["reviewed_choice"])
    else:
        assert intake.reviewed_financed_plan(work, private["reviewed_choice"]) == option


@pytest.mark.parametrize("receipt", ["delivered", "cancelled"])
def test_split_preicfes_form_and_document_prompt_scope_the_lookup(recovery_case, monkeypatch, receipt):
    p = recovery_case
    p.values.pop(("se", p.event))
    p.values[("sp", intake.policy_id(p.environment))]["private"]["initial_vouchers"] = True
    monkeypatch.setenv("SIIE_PREICFES_DOCUMENT_IDENTITY_URLS", p.environment["base_url"])
    monkeypatch.setenv("SIIE_PREICFES_APPLICATION_TOKEN", "siie_app_" + "a" * 32)
    monkeypatch.setattr(intake.db, "bound_hash", lambda *args: bytes(32))
    p.incoming["Body"] = "FIXTURE123"
    request = {"MessageId": str(uuid4()), "Body": "Ya me registre como hago para pagar?"}
    notes = [p.incoming, {"MessageId": str(uuid4()), "Body": "Tarjeta identidad"}, request]
    monkeypatch.setattr(intake, "recent_declarations", lambda *_: notes)
    monkeypatch.setattr(intake.db, "rows", lambda *_: [
        {"Direction": "incoming", "Body": "FIXTURE123"},
        {"Direction": "outgoing", "SendState": receipt,
         "Body": "Compárteme el tipo y número de documento para gestionar tu volante."},
        {"Direction": "outgoing", "SendState": "delivered",
         "Body": p.environment["base_url"] + "PreIcfes/Inscripcion.html"},
    ])
    assert p.start() is (receipt == "delivered")
    if receipt == "delivered":
        assert not p.start()
        job = next(v["private"] for k, v in p.values.items() if k[0] == "so")
        assert job["declaration"] == {"type": "TI", "number": "FIXTURE123"}
        assert job["voucher_request"] == request["MessageId"]


def test_document_worker_uses_verified_application_flow_and_preserves_form_phone(recovery_case, monkeypatch):
    import json
    from contextlib import nullcontext
    from app.institutional import siie_classification, siie_document_voucher as direct

    p = recovery_case
    p.values.pop(("se", p.event))
    saved = p.values[("sp", intake.policy_id(p.environment))]
    saved["private"]["initial_vouchers"] = True
    identifier = p.incoming["MessageId"]
    notes = [{"MessageId": identifier, "Body": "CC FIXTURE123"}]
    monkeypatch.setattr(intake, "recent_declarations", lambda *_: notes)
    monkeypatch.setattr(intake.db, "bound_hash", lambda *_: bytes(32))
    c = SimpleNamespace(execute=lambda *_: None)
    p.sender["waId"] = "573111111111"
    assert intake.start_document_job(c, p.settings, p.sender, p.environment, saved, offers=[[10, 11]])
    identity = next(ref for kind, ref in p.values if kind == "so")
    job = p.values[("so", identity)]
    job["metadata"].update(state="running", lease="lease")

    ids = dict(zip(intake.finance.source.IDS, (12, 13, 10, 11), strict=True))
    registration = {**ids, "programName": "PRE-ICFES", "documento": "FIXTURE123", "celular": "3000000000"}
    monkeypatch.setattr(direct, "lookup", lambda *_args, **_kwargs: (ids, registration))
    crm = {"Phone": registration["celular"], "CustomValues": '{"city":"Santa Marta"}'}
    def update(sql, *args):
        if "SET CustomValues" in sql:
            crm["CustomValues"] = args[0]
    c.execute = update
    monkeypatch.setattr(intake.db, "one", lambda *_: crm)
    monkeypatch.setattr(intake.db, "audit", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(siie_classification, "phone_hash", lambda *_: "")
    monkeypatch.setattr(siie_classification, "one", lambda *_: crm)
    monkeypatch.setattr(siie_classification, "institution", lambda *_: "fixture")
    monkeypatch.setattr(intake.PreparationFinance, "read", lambda _, identity: {"id": identity})
    worker = intake.Worker(p.settings)
    worker.identity, worker.lease, worker.tx = identity, "lease", lambda *_: nullcontext(c)
    offered = []
    worker.offer_plans = lambda _, work, private, number: offered.append((work, number))
    worker.advance_document(job["private"])
    flow = next(v["private"] for k, v in p.values.items() if k[0] == "sf")
    assert flow["application_access"] and flow["event_id"] is None
    assert intake.finance.payload(flow) == ids
    assert offered[0][1] == "FIXTURE123"
    assert crm["Phone"] == registration["celular"]
    assert json.loads(crm["CustomValues"]) == {"city": "Santa Marta", "telefono_2": "+573111111111"}


def test_split_declaration_in_the_same_chat_links_a_different_whatsapp(recovery_case, monkeypatch):
    p = recovery_case
    monkeypatch.setenv("SIIE_PREICFES_DOCUMENT_IDENTITY_URLS", p.environment["base_url"])
    p.sender["waId"] = "573111111111"
    p.incoming["Body"] = "FIXTURE123"
    message, type_message, earlier = p.incoming["MessageId"], str(uuid4()), str(uuid4())
    declarations = [{"MessageId": identity, "Body": body} for identity, body in
                    [(message, "FIXTURE123"), (type_message, "Cédula de ciudadanía"), (earlier, "FIXTURE123")]]
    monkeypatch.setattr(intake, "recent_declarations", lambda *args: declarations)
    monkeypatch.setattr(intake.db, "bound_hash", lambda *args: bytes(32))
    assert p.start()
    work = next(value["private"] for (kind, _), value in p.values.items() if kind == "so")
    assert work["recovery"] == {"basis": "document", "source_message": message}
    assert work["proof"]["document_type"] == "CC" and work["proof"]["type_message"] == type_message
    assert intake.proof_valid(None, p.settings, work)
    declarations[1]["Body"] = "TI"
    assert not intake.proof_valid(None, p.settings, work)


@pytest.mark.parametrize("blocked", [None, "other_document", "wrong_name", "attempted", "unreviewed"])
def test_reviewed_resume_uses_prior_native_document_without_grant_or_replay(recovery_case, monkeypatch, blocked):
    p = recovery_case
    p.sender["waId"] = "573111111111"
    event = p.values[("se", p.event)]["private"]["event"]
    event.update(idInscripcion=400, idEstudiante=500, idOferta=600, idPeriodo=700,
                 documento="1234567890", persona={
                     "celular": "3000000000", "nombres": "Persona Ejemplo",
                     "primerApellido": "Prueba", "segundoApellido": "Fixture",
                 })
    identity = intake.enqueue(None, p.settings, p.event)
    waiting = p.values[("so", identity)]
    waiting["metadata"]["state"] = "waiting_chat"
    if blocked == "attempted":
        waiting["private"]["outputs"] = {"challenge": {"queue": str(uuid4())}}
    message = str(uuid4())
    body = "Tarjeta identidad 1234567890 Persona Prueba"
    declarations = [{"MessageId": message, "Body": body}]
    if blocked == "wrong_name":
        declarations[0]["Body"] = "Tarjeta identidad 1234567890 Otro Nombre"
    elif blocked == "other_document":
        declarations.insert(0, {"MessageId": str(uuid4()), "Body": "TI 999999999"})
    monkeypatch.setattr(intake.db, "rows", lambda *_: declarations)
    audits = []
    monkeypatch.setattr(intake.db, "audit", lambda *args: audits.append(args))
    scope = intake.ResumeVerification(event_id=p.event, conversation_id=p.sender["conversationId"],
                                      environment=p.environment, reviewed=blocked != "unreviewed")
    before = deepcopy(p.values)
    if blocked:
        with pytest.raises(HTTPException):
            intake.resume_verification(None, p.settings, scope, "reviewer")
        assert p.values == before and not audits
        return
    assert intake.resume_verification(None, p.settings, scope, "reviewer") == {"id": identity, "state": "pending"}
    private = p.values[("so", identity)]["private"]
    assert private["pending_number"] == {"number": "1234567890", "message": message}
    assert private["recovery"] == {"basis": "document", "source_message": message, "reviewed": True}
    assert private["sender"] == p.sender and private["outputs"] == {}
    assert not any(private.get(k) for k in ("proof", "flow_id", "case_review"))
    monkeypatch.setattr(intake.db, "one", lambda *_: {"Body": body})
    assert intake.recovery_receiver(None, p.settings, private)[1] == p.sender
    assert intake.prior_number(None, p.settings, p.sender, message, str(uuid4()), event) == "1234567890"
    assert intake.resume_verification(None, p.settings, scope, "reviewer")["state"] == "pending"
    assert len(audits) == 1 and not any(kind in {"sf", "sx"} for kind, _ in p.values)


def test_document_mode_reuses_a_recent_typed_message_after_an_old_challenge(recovery_case, monkeypatch):
    p = recovery_case
    monkeypatch.setenv("SIIE_PREICFES_DOCUMENT_IDENTITY_URLS", p.environment["base_url"])
    p.sender["waId"] = "573111111111"
    event = p.values[("se", p.event)]["private"]["event"]
    event.update(idInscripcion=400, idEstudiante=500, idOferta=600, idPeriodo=700,
                 documento="1234567890", persona={"celular": "3000000000", "nombres": "Persona", "primerApellido": "Prueba"})
    identity = intake.enqueue(None, p.settings, p.event)
    waiting = p.values[("so", identity)]
    waiting["metadata"]["state"] = "identity_requested"
    waiting["private"].update(sender=p.sender, recovery={"reviewed": True},
                              outputs={"challenge": {"queue": str(uuid4())}})
    message = str(uuid4())
    body = "Tarjeta identidad 1234567890 Persona Prueba"
    monkeypatch.setattr(intake.db, "rows", lambda *_: [{"MessageId": message, "Body": body}])
    monkeypatch.setattr(intake.db, "one", lambda *_: {"Body": body})
    monkeypatch.setattr(intake.db, "audit", lambda *args: None)
    monkeypatch.setattr(intake.db, "bound_hash", lambda *args: bytes(32))
    scope = intake.ResumeVerification(event_id=p.event, conversation_id=p.sender["conversationId"],
                                      environment=p.environment, reviewed=True)
    assert intake.resume_verification(None, p.settings, scope, "reviewer") == {"id": identity, "state": "pending"}
    current = p.values[("so", identity)]["private"]
    assert current["proof"]["message"] == message
    assert current["proof"]["document_type"] == "TI"
    assert intake.proof_valid(None, p.settings, current)
    assert list(current["outputs"]) == ["challenge"]
    assert not any(kind in {"sf", "sx"} for kind, _ in p.values)


@pytest.mark.parametrize("newer_document", [False, True])
def test_worker_recovers_already_reviewed_document_without_another_type_question(recovery_case, monkeypatch, newer_document):
    p = recovery_case
    message = str(uuid4())
    current = {"environment": p.environment, "event_id": p.event, "sender": p.sender,
               "resuming_state": "identity_requested", "pending_number": {"number": "FIXTURE123", "message": message},
               "recovery": {"basis": "document", "source_message": message, "reviewed": True}}
    event = p.values[("se", p.event)]["private"]["event"]
    rows = [{"MessageId": message, "Body": "TI FIXTURE123"}]
    if newer_document:
        rows.insert(0, {"MessageId": str(uuid4()), "Body": "CC OTHER001"})
    monkeypatch.setenv("SIIE_PREICFES_DOCUMENT_IDENTITY_URLS", p.environment["base_url"])
    monkeypatch.setattr(intake, "recent_declarations", lambda *args: rows)
    monkeypatch.setattr(intake, "recovery_receiver", lambda *args: (event, p.sender))
    monkeypatch.setattr(intake.db, "bound_hash", lambda *args: bytes(32))
    recovered = intake.recover_pending_proof(None, p.settings, current)
    if newer_document:
        assert recovered is None
    else:
        assert recovered["message"] == message and recovered["document_type"] == "TI"


@pytest.mark.parametrize("state,code", [
    ("waiting_chat", None), ("waiting_message", None),
    ("review_required", "siie_automation_recipient_ambiguous"),
    ("review_required", "siie_automation_channel_window_closed"),
])
@pytest.mark.parametrize("legacy_reviewed", [False, True])
def test_first_message_resumes_same_unstarted_webhook_without_magic_words(
    recovery_case, monkeypatch, state, code, legacy_reviewed,
):
    p = recovery_case
    p.incoming["Body"] = "Ya terminé el formulario"
    review = None
    if legacy_reviewed:
        monkeypatch.setenv("SIIE_BASE_URL", "https://siie.example.test/SIIEWEBPLUS/")
        p.environment = intake.environments.current().document()
        p.values[("sp", intake.policy_id(p.environment))] = {"revision": 2, "private": {
            "enabled": True, "environment": p.environment, "initial_vouchers": True,
        }}
        source = p.values[("se", p.event)]["private"]
        source["event"]["idInscripcion"] = 123
        source.pop("received_environment")
        source["digest"] = "a" * 64
        review = {"policy_revision": 2, "receipt_digest": source["digest"]}
    identity = intake.enqueue(None, p.settings, p.event, adopt=legacy_reviewed, legacy_review=review)
    job = p.values[("so", identity)]
    job["metadata"].update(state=state, **({"code": code} if code else {}))
    before_receipt = deepcopy(p.values[("se", p.event)])
    p.values.pop(("sg", p.sender["contact_id"]))  # Form arrived before this new chat.
    monkeypatch.setattr(intake, "receipt_for_route", lambda *args: deepcopy(p.values[("se", p.event)]), raising=False)
    assert p.start()
    assert [key for key in p.values if key[0] == "so"] == [("so", identity)]
    saved = p.values[("so", identity)]
    assert saved["metadata"]["state"] == "pending" and "code" not in saved["metadata"]
    assert saved["private"]["sender"] == p.sender
    assert not saved["private"].get("proof") and not saved["private"].get("flow_id")
    assert saved["private"]["outputs"] == {}
    assert p.values[("se", p.event)] == before_receipt
    assert not any(kind in {"sf", "sx"} for kind, _ in p.values)
    before = deepcopy(p.values)
    assert not p.start()
    assert p.values == before


@pytest.mark.parametrize("change", ["policy", "outputs", "proof", "flow", "human_review", "finished", "environment", "phone"])
def test_arbitrary_first_message_cannot_resume_revoked_touched_or_other_registration(recovery_case, monkeypatch, change):
    p = recovery_case
    p.incoming["Body"] = "Ya terminé"
    identity = intake.enqueue(None, p.settings, p.event)
    job = p.values[("so", identity)]
    job["metadata"]["state"] = "waiting_chat"
    if change == "policy": job["private"]["policy_revision"] = 0
    if change == "outputs": job["private"]["outputs"] = {"challenge": {"queue": str(uuid4())}}
    if change == "proof": job["private"]["proof"] = {"message": str(uuid4())}
    if change == "flow": job["private"]["flow_id"] = str(uuid4())
    if change == "human_review": job["metadata"].update(state="review_required", code="siie_automation_human_or_closed")
    if change == "finished": job["metadata"]["state"] = "completed"
    if change == "environment": p.values[("se", p.event)]["private"]["received_environment"] = {"fingerprint": "other"}
    if change == "phone": p.sender["waId"] = "573111111111"
    monkeypatch.setattr(intake, "receipt_for_route", lambda *args: deepcopy(p.values[("se", p.event)]), raising=False)
    before = deepcopy(p.values)
    assert not p.start()
    assert p.values == before


@pytest.mark.parametrize("code,state", [("siie_automation_waiting_chat", "waiting_chat"),
                                        ("siie_automation_channel_window_closed", "waiting_message")])
def test_worker_waits_for_authentic_chat_without_review_task_or_retry_loop(memory, monkeypatch, code, state):
    p = memory
    identity = intake.enqueue(None, p.settings, p.event)
    worker = intake.Worker(p.settings)
    worker.tx = lambda write=False: nullcontext(None)
    monkeypatch.setattr(intake.db, "one", lambda *args: {"Section": "so:" + identity.replace("-", "")})
    def unavailable():
        raise HTTPException(409, code)
    monkeypatch.setattr(worker, "advance", unavailable)
    reviews = []
    monkeypatch.setattr(worker, "review", reviews.append)
    assert worker.once()
    assert p.values[("so", identity)]["metadata"]["state"] == state
    assert "lease" not in p.values[("so", identity)]["metadata"]
    assert not reviews and not any(kind in {"sf", "sx"} for kind, _ in p.values)


@pytest.mark.parametrize("routes,code", [([], "siie_automation_waiting_chat"),
                                        ([{}, {}], "siie_automation_recipient_ambiguous")])
def test_no_chat_is_waiting_but_multiple_whatsapp_routes_remain_ambiguous(recovery_case, monkeypatch, routes, code):
    p = recovery_case
    monkeypatch.setattr(intake.db, "rows", lambda *args: routes)
    with pytest.raises(HTTPException, match=code):
        intake.receiver(None, p.settings, p.event)


@pytest.mark.parametrize("change", [None, "ambiguous", "retired", "environment", "phone", "foreign_route", "opaque_route"])
def test_phone_discovery_is_bounded_authenticated_and_never_confirms_identity(recovery_case, monkeypatch, change):
    p = recovery_case
    from app.institutional import siie_classification
    queries = []
    source = p.values[("sg", p.sender["contact_id"])]
    before = deepcopy(p.values)
    def one(c, query, *params):
        queries.append((query, params))
        return (None if change == "foreign_route" else {"ExternalId": "opaque-id" if change == "opaque_route" else p.sender["waId"]})
    def rows(c, query, *params):
        queries.append((query, params))
        found = {"Section": "sg:" + p.sender["contact_id"].replace("-", "")}
        return [] if change == "retired" else [found, found] if change == "ambiguous" else [found]
    monkeypatch.setattr(intake.db, "one", one)
    monkeypatch.setattr(intake.db, "rows", rows)
    monkeypatch.setattr(siie_classification, "phone_hash", lambda *args: "keyed-fixture")
    if change == "environment": p.values[("se", p.event)]["private"]["received_environment"] = {"fingerprint": "other"}
    if change == "phone": p.values[("se", p.event)]["private"]["event"]["persona"]["celular"] = "3111111111"
    before = deepcopy(p.values)
    result = intake.receipt_for_route(None, p.settings, {"IntegrationId": p.sender["channelAccountId"]},
                                     {"IdentityId": p.sender["identity_id"], "ConversationId": p.sender["conversationId"]}, p.environment)
    assert bool(result) is (change is None)
    assert p.values == before and source["private"]["event_id"] == p.event
    assert p.sender["identity_id"] in queries[0][1] and p.sender["channelAccountId"] in queries[0][1]
    assert p.sender["conversationId"] in queries[0][1]
    if len(queries) > 1:
        assert "TOP(2)" in queries[1][0] and "p.Phone<>''" in queries[1][0]
        assert queries[1][1][-1] == "keyed-fixture" and p.sender["waId"] not in queries[1][1]


@pytest.mark.parametrize("event_phone", ["3000000000", "3111111111", ""])
def test_document_takes_precedence_over_phone_without_replacing_the_source_owner(recovery_case, event_phone):
    p = recovery_case
    p.values[("se", p.event)]["private"]["event"]["persona"]["celular"] = event_phone
    p.incoming["Body"] = "Mi cédula es FIXTURE123"
    original = deepcopy(p.values[("sl", p.source_link)])
    assert p.start()
    saved = next(value for (kind, _), value in p.values.items() if kind == "so")
    assert saved["private"]["recovery"]["basis"] == "document"
    assert saved["private"]["pending_number"]["number"] == "FIXTURE123"
    assert saved["private"]["sender"] == p.sender
    assert p.values[("sl", p.source_link)] == original
    assert not saved["private"].get("proof")


@pytest.mark.parametrize("change", ["phone", "document", "environment", "finished_same_chat", "already_authorized"])
def test_recovery_never_guesses_matches_or_renews_an_existing_grant(recovery_case, monkeypatch, change):
    p = recovery_case
    if change == "phone": p.sender["waId"] = "573111111111"
    if change == "document": p.incoming["Body"] = "CC WRONG123"
    if change == "environment": p.values[("se", p.event)]["private"]["received_environment"] = {"fingerprint": "other"}
    if change == "already_authorized": monkeypatch.setattr(agent, "granted_flows", lambda *args: [str(uuid4())])
    if change == "finished_same_chat":
        identity = intake.stable("event", intake.db.institution(p.settings), p.environment["fingerprint"], p.event)
        p.values[("so", identity)] = {"revision": 1, "metadata": {"state": "completed"}, "private": {"sender": p.sender.copy()}}
    before = deepcopy(p.values)
    assert not p.start()
    assert p.values == before


def test_split_identity_proof_rechecks_both_message_routes_and_values(memory, monkeypatch):
    p = memory
    sender = {"conversationId": str(uuid4()), "identity_id": str(uuid4()), "channelAccountId": str(uuid4())}
    first, second = str(uuid4()), str(uuid4())
    p.values[("se", p.event)]["private"]["event"]["documento"] = "FIXTURE123"
    monkeypatch.setattr(intake.db, "bound_hash", lambda s, data, purpose: __import__("hashlib").sha256(str(data).encode()).digest())
    private = {"sender": sender, "event_id": p.event, "proof": {"message": second, "number_message": first, "document_type": "CC",
        "digest": intake.db.bound_hash(p.settings, {"document": {"type": "CC", "number": "FIXTURE123"}, "event": p.event, "sender": sender}, intake.VERSION).hex()}}
    seen = []
    def one(c, query, *args):
        seen.append((query, args))
        return {"Body": "FIXTURE123"} if "JOIN crm.Message input" in query else {"Body": "es cédula"}
    monkeypatch.setattr(intake.db, "one", one)
    assert intake.proof_valid(None, p.settings, private)
    number_query, parameters = seen[-1]
    assert sender["channelAccountId"] in parameters and sender["identity_id"] in parameters
    assert sender["conversationId"] in parameters and first in parameters and second in parameters
    assert "m.Sequence<input.Sequence" in number_query and "input.CreatedAt<=DATEADD(hour,24,m.CreatedAt)" in number_query
    monkeypatch.setattr(intake.db, "one", lambda *args: {"Body": "TI"} if "JOIN crm.Message input" not in args[1] else None)
    assert not intake.proof_valid(None, p.settings, private)


def test_identification_api_requires_crm_permissions_and_never_enables_a_financial_grant(memory, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    p = memory
    contact = str(uuid4())
    permissions = []
    monkeypatch.setattr(intake, "transaction", lambda *args, **kwargs: nullcontext(None))
    monkeypatch.setattr(intake, "identification_contact", lambda c, value: contact)
    monkeypatch.setattr(intake, "authorize", lambda c, s, a, permission: permissions.append(permission) or {"UserId": str(uuid4())})
    monkeypatch.setattr(intake.db, "audit", lambda *args: None)
    app = FastAPI()
    intake.install(app, p.settings)
    client = TestClient(app)
    path = intake.finance.PREFIX + "/automation/identification/" + contact
    assert client.get(path).json() == {"identification": None, "revision": 0}
    response = client.put(path, json={"revision": 0, "type": "CC", "number": "FIXTURE123"})
    assert response.status_code == 200 and response.json()["identification"]["number_status"] == "declared"
    assert permissions == ["crm.read", "crm.write"]
    assert not any(kind in {"so", "sf", "sx"} for kind, _ in p.values)


def test_identification_is_saved_encrypted_and_conflicts_require_review(memory):
    p = memory
    contact = str(uuid4())
    p.values[("sg", contact)] = {"revision": 1, "metadata": {"classification": "registered"}, "private": {"event_id": p.event}}
    private = {"proof": {"document_type": "TI"}}
    event = {"documento": "FIXTURE123"}
    intake.save_identification(None, p.settings, contact, private, event)
    value = p.values[("sg", contact)]
    assert value["private"]["identification"] == {"type": "TI", "number": "FIXTURE123", "type_status": "declared", "number_status": "matched_siie"}
    assert "FIXTURE123" not in str(value["metadata"])
    with pytest.raises(HTTPException, match="contact_link_changed"):
        intake.save_identification(None, p.settings, contact, private, {"documento": "OTHER123"})


def test_new_academic_classification_preserves_verified_identification(memory, monkeypatch):
    p = memory
    contact = str(uuid4())
    original = {"type": "TI", "number": "FIXTURE123", "type_status": "declared", "number_status": "matched_siie"}
    p.values[("sg", contact)] = {"revision": 1, "metadata": {"classification": "registered"}, "private": {"identification": original}}
    monkeypatch.setattr(siie_classification, "one", lambda *args: None)
    siie_classification.mark(None, p.settings, contact, True, p.event)
    assert p.values[("sg", contact)]["private"]["identification"] == original


@pytest.mark.parametrize("code", ["siie_automation_human_or_closed", "contact_opted_out", "siie_finance_sender_changed"])
def test_identity_capture_never_rejects_real_ingress_when_preparation_is_paused(memory, monkeypatch, code):
    p = memory
    identity = str(uuid4())
    p.values[("so", identity)] = {"revision": 1, "metadata": {"state": "identity_requested"}, "private": {
        "environment": p.environment, "policy_revision": 1, "sender": {}, "outputs": {}, "event_id": p.event}}
    monkeypatch.setattr(intake.db, "rows", lambda *args: [{"Section": "so:" + identity.replace("-", "")}])
    def paused(*args):
        raise HTTPException(409, code)
    monkeypatch.setattr(intake, "chat", paused)
    assert intake.capture(None, p.settings, {"Channel": "whatsapp"}, {"ConversationId": str(uuid4())}, str(uuid4())) is False
    assert p.values[("so", identity)]["revision"] == 1


@pytest.mark.parametrize("change", ["epoch", "account", "identity", "body", "queue", "history", "policy", "proof"])
def test_preparation_dispatch_rechecks_control_identity_history_and_policy(memory, monkeypatch, change):
    p = memory
    identity, queue, message = [str(uuid4()) for _ in range(3)]
    sender = {"channelAccountId": str(uuid4()), "identity_id": str(uuid4()), "conversationId": str(uuid4())}
    output = {"message": message, "queue": queue, "epoch": 4, "body": "Synthetic challenge", "anchor": 10, "requires_proof": True}
    p.values[("so", identity)] = {"revision": 1, "metadata": {}, "private": {
        "environment": p.environment, "policy_revision": 1, "sender": sender, "outputs": {"challenge": output}}}
    monkeypatch.setattr(intake, "chat", lambda *args: (None, {"Epoch": 5 if change == "epoch" else 4}, None))
    monkeypatch.setattr(intake, "proof_valid", lambda *args: change != "proof")
    job = {"MessageId": message, "QueueId": queue, "IdentityId": sender["identity_id"], "IntegrationId": sender["channelAccountId"]}
    payload = {"siiePreparation": identity, "automationId": message, "body": output["body"]}
    if change == "account": job["IntegrationId"] = str(uuid4())
    if change == "identity": job["IdentityId"] = str(uuid4())
    if change == "body": payload["body"] = "Changed text"
    if change == "queue": job["QueueId"] = str(uuid4())
    if change == "policy": p.values[("sp", intake.policy_id(p.environment))]["private"]["enabled"] = False
    cursor = SimpleNamespace(execute=lambda *args: SimpleNamespace(fetchone=lambda: (1,) if change == "history" else None))
    with pytest.raises(HTTPException):
        intake.authorize_dispatch(cursor, p.settings, job, payload)


@pytest.mark.parametrize("mode,body", [
    ("CONTADO", "contado"), ("CONTADO", "contando"), ("CONTADO", "todo de una"),
    ("CONTADO", "todo de una vez"), ("CONTADO", "Pago de contado"),
    ("FINANCIADO", "financiado"), ("FINANCIADO", "Elijo financiado"),
    ("FINANCIADO", "Si por favor es financiado"),
])
def test_financial_choice_aliases_are_explicit(mode, body):
    assert agent.explicit_mode(body, mode)
    assert not agent.explicit_mode(body, "CONTADO" if mode == "FINANCIADO" else "FINANCIADO")


@pytest.mark.parametrize("body", ["¿Puedo pagar todo de una?", "Si pago todo de una, ¿hay descuento?",
                                  "Financiado o contado", "No quiero financiado", "Me dijo: financiado"])
def test_questions_quotes_and_ambiguity_do_not_assign(body):
    assert not any(agent.explicit_mode(body, mode) for mode in ("CONTADO", "FINANCIADO"))


@pytest.fixture
def memory(monkeypatch, env):  # noqa: F811
    values = {}
    monkeypatch.setattr(intake.db, "institution", lambda _: "11111111-1111-4111-8111-111111111111")
    monkeypatch.setattr(intake.records, "get", lambda c, s, k, i: deepcopy(values.get((k, i))))
    def put(c, s, k, i, metadata, private, previous=None):
        if previous:
            assert values[(k, i)]["revision"] == previous["revision"]
        else:
            assert (k, i) not in values
        values[(k, i)] = {"revision": (previous or {}).get("revision", 0) + 1,
                          "metadata": deepcopy(metadata), "private": deepcopy(private)}
    monkeypatch.setattr(intake.records, "put", put)
    event = str(uuid4())
    values[("se", event)] = {"revision": 1, "metadata": {}, "private": {
        "received_environment": env, "event": {"event_type": "registration.created", "programa": "PRE ICFES SABADO G2"}}}
    values[("sp", intake.policy_id(env))] = {"revision": 1, "metadata": {}, "private": {"enabled": True, "environment": env}}
    return SimpleNamespace(values=values, settings=SimpleNamespace(), event=event, environment=env)


def test_authenticated_event_creates_only_one_environment_pinned_local_intent(memory):
    p = memory
    first = intake.enqueue(None, p.settings, p.event)
    assert first == intake.enqueue(None, p.settings, p.event)
    jobs = [v for (k, _), v in p.values.items() if k == "so"]
    assert len(jobs) == 1
    assert jobs[0]["private"]["environment"] == p.environment
    assert jobs[0]["metadata"]["state"] == "pending"
    assert "documento" not in jobs[0]["metadata"]
    assert not any(k in {"sf", "sx"} for k, _ in p.values)


def test_disabled_policy_never_creates_a_grant_or_job(memory):
    p = memory
    p.values[("sp", intake.policy_id(p.environment))]["private"]["enabled"] = False
    assert intake.enqueue(None, p.settings, p.event) is None
    assert not any(k == "so" for k, _ in p.values)


def test_previous_event_requires_explicit_adoption_and_never_crosses_known_environments(memory):
    p = memory
    p.values[("se", p.event)]["private"].pop("received_environment")
    with pytest.raises(HTTPException, match="event_environment_mismatch"):
        intake.enqueue(None, p.settings, p.event)
    assert intake.enqueue(None, p.settings, p.event, adopt=True)
    p.values[("se", p.event)]["private"]["received_environment"] = {"base_url": "https://siie.example.test/SIIEWEBPLUS/", "fingerprint": "other"}
    with pytest.raises(HTTPException, match="event_environment_mismatch"):
        intake.enqueue(None, p.settings, p.event, adopt=True)


def test_production_initial_vouchers_queue_only_confirmed_preicfes_receipts(memory, monkeypatch):
    p = memory
    monkeypatch.setenv("SIIE_BASE_URL", "https://siie.example.test/SIIEWEBPLUS/")
    environment = intake.environments.current().document()
    key = ("sp", intake.policy_id(environment))
    p.values[key] = {"revision": 3, "metadata": {}, "private": {
        "enabled": True, "environment": environment, "initial_vouchers": True}}
    receipt = p.values[("se", p.event)]["private"]
    with pytest.raises(HTTPException, match="siie_automation_event_environment_mismatch"):
        intake.enqueue(None, p.settings, p.event, adopt=True)
    receipt.pop("received_environment", None)
    with pytest.raises(HTTPException, match="siie_automation_event_environment_mismatch"):
        intake.enqueue(None, p.settings, p.event, adopt=True)
    receipt["received_environment"] = environment
    receipt["event"]["event_type"] = "pre_registration.created"
    assert intake.enqueue(None, p.settings, p.event) is None
    receipt["event"]["event_type"] = "registration.created"
    receipt["event"]["programa"] = "COCINA"
    assert intake.enqueue(None, p.settings, p.event) is None
    receipt["event"]["programa"] = "PRE-ICFES"
    receipt["event"]["idInscripcion"] = 123
    job = intake.enqueue(None, p.settings, p.event)
    assert intake.enqueue(None, p.settings, p.event) == job
    second = str(uuid4())
    p.values[("se", second)] = deepcopy(p.values[("se", p.event)])
    assert intake.enqueue(None, p.settings, second) == job
    private = p.values[("so", job)]["private"]
    assert private["event_id"] == p.event
    assert private["initial_vouchers"] is True
    intake.require_job_authority(None, p.settings, private)
    p.values[key]["private"]["initial_vouchers"] = False
    with pytest.raises(HTTPException, match="siie_automation_policy_disabled"):
        intake.require_job_authority(None, p.settings, private)


def test_test_policy_does_not_enable_production(memory, monkeypatch):
    p = memory
    test_id = intake.policy_id(p.environment)
    monkeypatch.setenv("SIIE_BASE_URL", "https://siie.example.test/SIIEWEBPLUS/")
    production = intake.environments.current().document()
    assert test_id != intake.policy_id(production)
    assert intake.policy(None, p.settings, production) is None
    with pytest.raises(HTTPException, match="environment_changed"):
        intake.require_policy(None, p.settings, p.environment)


def test_policy_revision_revokes_outstanding_work(memory):
    p = memory
    intake.require_policy(None, p.settings, p.environment, 1)
    p.values[("sp", intake.policy_id(p.environment))]["revision"] = 2
    with pytest.raises(HTTPException, match="policy_disabled"):
        intake.require_policy(None, p.settings, p.environment, 1)


@pytest.mark.parametrize("code", ["siie_automation_human_or_closed", "siie_automation_history_changed"])
def test_reviewed_identity_resume_keeps_old_outputs_and_requires_new_challenge(memory, monkeypatch, code):
    p = memory
    identity = intake.enqueue(None, p.settings, p.event)
    old = p.values[("so", identity)]
    old["metadata"].update(state="review_required", code=code)
    output = {"queue": str(uuid4()), "message": str(uuid4()), "epoch": 1}
    old["private"].update(challenge_key="challenge-r0", outputs={"challenge-r0": output}, replans=0)
    before = deepcopy(old)
    assert intake.enqueue(None, p.settings, p.event) == identity
    assert p.values[("so", identity)] == before  # Webhook duplicates cannot resume a human pause.
    assert intake.enqueue(None, p.settings, p.event, adopt=True) == identity
    saved = p.values[("so", identity)]
    assert saved["metadata"]["state"] == "pending"
    assert saved["private"]["replans"] == 1
    assert saved["private"]["outputs"] == before["private"]["outputs"]
    assert not saved["private"].get("proof") and not saved["private"].get("flow_id")
    saved["metadata"].update(lease="resume-lease", state="running")
    saved["private"].update(registration={"corroborated": True}, sender={"conversationId": str(uuid4())})
    worker = intake.Worker(p.settings)
    worker.identity, worker.lease = identity, "resume-lease"
    worker.tx = lambda write=False: nullcontext(None)
    monkeypatch.setattr(intake, "receiver", lambda *a: ({}, saved["private"]["sender"]))
    calls = []
    worker.notify = lambda phase, body, state, **kw: calls.append((phase, state))
    worker.advance()
    assert len(calls) == 1 and calls[0][1] == "identity_requested"
    assert calls[0][0] not in before["private"]["outputs"]


def test_reviewed_identity_resume_is_bounded_and_never_changes_a_financial_flow(memory):
    p = memory
    identity = intake.enqueue(None, p.settings, p.event)
    old = p.values[("so", identity)]
    old["metadata"].update(state="review_required", code="siie_automation_human_or_closed")
    old["private"].update(challenge_key="challenge-r3", outputs={}, replans=3)
    before = deepcopy(old)
    with pytest.raises(HTTPException, match="siie_automation_delivery_review"):
        intake.enqueue(None, p.settings, p.event, adopt=True)
    assert p.values[("so", identity)] == before
    old["private"].update(flow_id=str(uuid4()), proof={"message": str(uuid4())})
    intake.enqueue(None, p.settings, p.event, adopt=True)
    saved = p.values[("so", identity)]["private"]
    assert saved["replans"] == 3
    assert saved["proof"] == old["private"]["proof"]
    assert saved["flow_id"] == old["private"]["flow_id"]


@pytest.mark.parametrize("kind", ["pre_registration.created", "registration.updated", "documents.updated"])
def test_only_new_preicfes_registrations_start_preparation(memory, kind):
    p = memory
    p.values[("se", p.event)]["private"]["event"]["event_type"] = kind
    assert intake.enqueue(None, p.settings, p.event) is None


def test_other_programs_do_not_start_preicfes_finance(memory):
    p = memory
    p.values[("se", p.event)]["private"]["event"]["programa"] = "COCINA NACIONAL E INTERNACIONAL"
    assert intake.enqueue(None, p.settings, p.event) is None


@pytest.mark.parametrize("mode,body", [("CONTADO", "Todo de una"), ("CONTADO", "Contando"), ("FINANCIADO", "Elijo financiado"),
                                      ("CONTADO", "Opción 1"), ("FINANCIADO", "2"), ("FINANCIADO", "Plan B")])
def test_one_choice_assigns_and_returns_the_right_pdf_without_extra_confirmation(pilot, mode, body):  # noqa: F811
    p = pilot
    p.service.scope = {"flow_id": p.id, "public": {"auto_issue_on_choice": True}}
    p.service.data = {"incoming": p.choice}
    p.service.automatic_voucher_choice = lambda **kwargs: True
    if mode == "FINANCIADO":
        p.quote.update(mode=mode, amountCop=880000, installments=[
            {"concept": "ABONO INICIAL", "amountCop": 220000, "dueDate": "2026-12-16"},
            *[{"concept": f"CUOTA {n}", "amountCop": 220000, "dueDate": f"2027-0{n+1}-10"} for n in range(1, 4)],
        ])
        p.assignment["plan"].update(mode=mode, installments=[{"installmentId": 401+i, **v} for i, v in enumerate(p.quote["installments"])])
        p.order["amountCop"] = 220000
    p.command("binding")
    p.service.query(p.id, "plans")
    action = "elegir_financiado" if mode == "FINANCIADO" else "elegir_contado"
    result = agent.invoke(p.service, action, body)
    assert result["pdf"] == p.pdf
    assert result["order"]["amountCop"] == (220000 if mode == "FINANCIADO" else 800000)
    assert ("abono inicial" if mode == "FINANCIADO" else "pago completo") in result["text"]
    assert p.calls.count(("POST", "Plan.aspx")) == 1
    assert p.calls.count(("POST", "Volante.aspx")) == 1
    agent.invoke(p.service, action, body)
    assert p.calls.count(("POST", "Plan.aspx")) == 1
    assert p.calls.count(("POST", "Volante.aspx")) == 1
    assert not any(verb == "POST" and name in {"Pago.aspx", "Inscripcion.aspx"} for verb, name in p.calls)


def test_no_assignment_before_the_payment_options_are_accepted_by_the_channel(pilot):  # noqa: F811
    p = pilot
    p.service.scope = {"flow_id": p.id, "public": {"auto_issue_on_choice": True}}
    p.service.data = {"incoming": p.choice}
    p.service.automatic_voucher_choice = lambda: False
    p.command("binding")
    p.service.query(p.id, "plans")
    result = agent.invoke(p.service, "elegir_contado", "Todo de una")
    assert "recibiste las opciones" in result["text"]
    assert ("POST", "Plan.aspx") not in p.calls
    assert ("POST", "Volante.aspx") not in p.calls


def test_stale_financed_choice_requests_one_fresh_quote_without_writing_to_siie(pilot):  # noqa: F811
    p = pilot
    p.service.scope = {"flow_id": p.id, "public": {"auto_issue_on_choice": True}}
    p.service.data = {"incoming": p.choice}
    p.service.automatic_voucher_choice = lambda: False
    refresh = []
    p.service.queue_quote_refresh = lambda: refresh.append(p.choice) or True
    p.command("binding")
    p.service.query(p.id, "plans")
    before = list(p.calls)
    result = agent.invoke(p.service, "elegir_financiado", "Si por favor es financiado")
    assert refresh == [p.choice]
    assert "actualizar las opciones del plan en SIIE" in result["text"]
    assert p.calls == before


def test_quote_refresh_reuses_same_job_and_keeps_delivered_evidence(memory, monkeypatch):
    p = memory
    flow, job, message = (str(uuid4()) for _ in range(3))
    proof = {"message": str(uuid4())}
    outputs = {"ready-r0": {"epoch": 4, "queue": str(uuid4())}}
    p.values[("sf", flow)] = {"private": {"agent_permission": {"preparation_job": job}}}
    p.values[("so", job)] = {"revision": 1, "metadata": {"state": "completed"}, "private": {
        "flow_id": flow, "ready_key": "ready-r0", "outputs": outputs, "proof": proof,
    }}
    monkeypatch.setattr(agent.finance, "flow", lambda c, s, identity: p.values[("sf", identity)])
    monkeypatch.setattr(intake.db, "audit", lambda *args: None)
    service = agent.AgentFinance(p.settings, {"flow_id": flow, "public": {"auto_issue_on_choice": True}},
                                 None, None, {"epoch": 4, "incoming": message}, None)
    service.actor = lambda c: None
    service.tx = lambda *args: nullcontext(None)
    assert service.queue_quote_refresh()
    assert service.queue_quote_refresh()
    saved = p.values[("so", job)]
    assert saved["revision"] == 2
    assert saved["metadata"]["state"] == "pending"
    assert saved["private"]["quote_refresh"] == {"message": message, "epoch": 4}
    assert saved["private"]["outputs"] == outputs
    assert saved["private"]["proof"] == proof


def test_leased_work_cannot_advance_after_policy_revocation(memory):
    p = memory
    identity = intake.enqueue(None, p.settings, p.event)
    job = p.values[("so", identity)]
    job["metadata"].update(state="running", lease="owned")
    worker = intake.Worker(p.settings)
    worker.identity, worker.lease = identity, "owned"
    assert worker.active(None)
    p.values[("sp", intake.policy_id(p.environment))]["private"]["enabled"] = False
    with pytest.raises(HTTPException, match="policy_disabled"):
        worker.active(None)
    worker.lease = "another-worker"
    with pytest.raises(HTTPException, match="claim_changed"):
        worker.active(None)


@pytest.mark.parametrize("body,valid", [("CC FIXTURE123", True), ("CC otro123", False),
                                       ("Mi cédula es FIXTURE123", True), ("TI FIXTURE123", False),
                                       ("FIXTURE123", False), ("[imagen]", False)])
def test_identity_proof_is_bound_to_document_event_and_actual_sender(memory, monkeypatch, body, valid):
    p = memory
    sender = {"conversationId": str(uuid4()), "identity_id": str(uuid4()), "channelAccountId": str(uuid4())}
    p.values[("se", p.event)]["private"]["event"]["documento"] = "FIXTURE123"
    monkeypatch.setattr(intake.db, "institution", lambda _: str(uuid4()))
    monkeypatch.setattr(intake.db, "bound_hash", lambda s, data, purpose: __import__("hashlib").sha256(str(data).encode()).digest())
    private = {"event_id": p.event, "sender": sender,
               "proof": {"message": str(uuid4()), "document_type": "CC", "digest": intake.db.bound_hash(p.settings,
                   {"document": {"type": "CC", "number": "FIXTURE123"}, "event": p.event, "sender": sender}, intake.VERSION).hex()}}
    monkeypatch.setattr(intake.db, "one", lambda *args: {"Body": body})
    assert intake.proof_valid(None, p.settings, private) is valid
    private["sender"] = {**sender, "identity_id": str(uuid4())}
    assert intake.proof_valid(None, p.settings, private) is False


def test_preparation_corroborates_and_binds_before_grant_without_assigning_or_ordering(pilot, monkeypatch):  # noqa: F811
    p = pilot
    event_id = next(i for k, i in p.store if k == "se")
    event = p.store[("se", event_id)]["private"]["event"]
    event.update(persona={"celular": "3000000000"}, programa="PRE ICFES SABADO G1")
    job_id, lease = str(uuid4()), str(uuid4())
    p.store[("sp", intake.policy_id(p.env))] = {"revision": 1, "metadata": {}, "private": {"enabled": True, "environment": p.env}}
    p.store[("so", job_id)] = {"revision": 1, "metadata": {"state": "running", "lease": lease}, "private": {
        "event_id": event_id, "environment": p.env, "policy_revision": 1,
        "sender": p.proof, "proof": {"message": p.choice}, "outputs": {}, "attempts": 1}}
    worker = intake.Worker(p.service.settings)
    worker.identity, worker.lease = job_id, lease
    monkeypatch.setattr(worker, "tx", lambda write=False: p.service.tx(write))
    monkeypatch.setattr(intake.PreparationFinance, "tx", intake.finance.Finance.tx)
    monkeypatch.setattr(intake, "proof_valid", lambda *args: True)
    monkeypatch.setattr(intake, "chat", lambda *args: (None, {"Epoch": 2}, None))
    monkeypatch.setattr(intake, "receiver", lambda *args: (event, p.proof))
    monkeypatch.setattr(worker, "link", lambda: None)
    monkeypatch.setattr(agent, "granted_flows", lambda *args: [])
    notices = []
    monkeypatch.setattr(worker, "notify", lambda phase, body, state, **kw: notices.append((phase, body, state)))
    before = len(p.calls)
    worker.advance()
    assert p.calls[before:].count(("POST", "Conversacion.aspx")) == 1
    assert ("GET", "Plan.aspx") in p.calls[before:]
    assert not any(verb == "POST" and name != "Conversacion.aspx" for verb, name in p.calls[before:])
    grant = p.store[("sf", p.id)]["private"]["agent_permission"]
    assert grant["sender"] == p.proof and grant["environment"] == p.env
    assert grant["auto_issue_on_choice"] is True
    assert notices[0][2] == "ready" and "800.000" in notices[0][1]
    assert "no debes realizar pagos" in notices[0][1]


@pytest.mark.parametrize("separate_number", [False, True])
@pytest.mark.parametrize("recovery_basis", [None, "document"])
def test_challenge_is_sent_only_after_read_only_source_corroboration(
    pilot, monkeypatch, separate_number, recovery_basis,  # noqa: F811
):
    p = pilot
    event_id = next(i for k, i in p.store if k == "se")
    event = p.store[("se", event_id)]["private"]["event"]
    event.update(persona={"celular": "3000000000"}, programa="PRE ICFES SABADO G1")
    job_id, lease = str(uuid4()), str(uuid4())
    p.store[("sp", intake.policy_id(p.env))] = {"revision": 1, "metadata": {}, "private": {"enabled": True, "environment": p.env}}
    p.store[("so", job_id)] = {"revision": 1, "metadata": {"state": "running", "lease": lease}, "private": {
        "event_id": event_id, "environment": p.env, "policy_revision": 1, "outputs": {}, "attempts": 1}}
    if recovery_basis:
        p.proof["waId"] = "573111111111"
        event["persona"]["celular"] = "3222222222"
        p.store[("so", job_id)]["private"].update(
            sender=p.proof, recovery={"basis": recovery_basis, "source_message": p.choice},
        )
    if separate_number:
        p.store[("so", job_id)]["private"]["pending_number"] = {"message": p.choice, "number": "FIXTURE123"}
    worker = intake.Worker(p.service.settings)
    worker.identity, worker.lease = job_id, lease
    monkeypatch.setattr(worker, "tx", lambda write=False: p.service.tx(write))
    monkeypatch.setattr(intake, "chat", lambda *args: (None, {"Epoch": 2}, None))
    monkeypatch.setattr(intake, "receiver", lambda *args: (event, p.proof))
    monkeypatch.setattr(intake, "recovery_receiver", lambda *args: (event, p.proof))
    notices = []
    monkeypatch.setattr(worker, "notify", lambda phase, body, state, **kw: notices.append((phase, body, state)))
    before = len(p.calls)
    worker.advance()
    assert p.calls[before:] == [("GET", "Inscripcion.aspx")]
    assert notices[0][2] == "identity_requested"
    if separate_number:
        assert "no necesitas repetir el número" in notices[0][1]
    assert "FIXTURE123" not in notices[0][1] and "Synthetic Person" not in notices[0][1]
    assert not p.store[("sf", p.id)]["private"].get("agent_permission")


def test_different_phone_never_gets_plans_or_a_grant_if_siie_rejects_the_binding(pilot, monkeypatch):  # noqa: F811
    from app.institutional import siie_webhook
    p = pilot
    event_id = next(i for k, i in p.store if k == "se")
    event = p.store[("se", event_id)]["private"]["event"]
    event.update(event_id=event_id, persona={"celular": "3000000000"}, programa="PRE ICFES SABADO G1")
    p.store[("se", event_id)]["private"]["contact_id"] = str(uuid4())
    p.proof["waId"] = "573111111111"
    del p.store[("sf", p.id)]
    link_id, job_id, lease = str(uuid4()), str(uuid4()), "owned"
    p.store[("sl", link_id)] = {"revision": 1, "metadata": {}, "private": {"verified_contacts": [p.proof["contact_id"]]}}
    p.store[("sp", intake.policy_id(p.env))] = {"revision": 1, "metadata": {}, "private": {"enabled": True, "environment": p.env}}
    p.store[("so", job_id)] = {"revision": 1, "metadata": {"state": "running", "lease": lease}, "private": {
        "event_id": event_id, "environment": p.env, "policy_revision": 1, "outputs": {}, "sender": p.proof,
        "proof": {"message": p.choice}, "recovery": {"basis": "document", "source_message": p.choice}}}
    worker = intake.Worker(p.service.settings)
    worker.identity, worker.lease = job_id, lease
    monkeypatch.setattr(worker, "tx", lambda write=False: p.service.tx(write))
    monkeypatch.setattr(intake.PreparationFinance, "tx", intake.finance.Finance.tx)
    monkeypatch.setattr(intake, "proof_valid", lambda *args: True)
    monkeypatch.setattr(intake, "chat", lambda *args: (None, {"Epoch": 3}, None))
    monkeypatch.setattr(intake, "recovery_receiver", lambda *args: (event, p.proof))
    monkeypatch.setattr(siie_webhook, "person_ref", lambda *args: link_id)
    monkeypatch.setattr(worker, "link", lambda: None)
    request = intake.finance.source.request
    def rejects(kind, values, environment, **kwargs):
        if kind == "binding":
            p.calls.append(("POST", "Conversacion.aspx"))
            assert values["waId"] == "573111111111"
            return {"state": "rejected", "http_status": 409, "code": "siie_finance_rejected"}
        return request(kind, values, environment, **kwargs)
    monkeypatch.setattr(intake.finance.source, "request", rejects)
    before = len(p.calls)
    with pytest.raises(HTTPException, match="pending_reconciliation"):
        worker.advance()
    assert p.calls[before:].count(("POST", "Conversacion.aspx")) == 1
    assert ("GET", "Plan.aspx") not in p.calls[before:]
    assert not any(name in {"Plan.aspx", "Volante.aspx"} for method, name in p.calls[before:] if method == "POST")
    assert not p.store[("sf", p.id)]["private"].get("agent_permission")


def test_api_policy_requires_admin_review_and_old_receipt_adoption_is_explicit(memory, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    p = memory
    monkeypatch.setattr(intake, "transaction", lambda *args, **kwargs: nullcontext(None))
    seen = []
    def auth(c, settings, actor, permission, **kwargs):
        seen.append((permission, kwargs.get("recent", False)))
        return {"UserId": str(uuid4())}
    monkeypatch.setattr(intake, "authorize", auth)
    monkeypatch.setattr(intake.db, "audit", lambda *args, **kwargs: None)
    app = FastAPI()
    intake.finance.install(app, p.settings)
    client = TestClient(app)
    prefix = intake.finance.PREFIX + "/automation"
    response = client.post(prefix + "/policy", json={"revision": 1, "environment": p.environment, "enabled": False, "reviewed": False})
    assert response.status_code == 422
    response = client.post(prefix + "/policy", json={"revision": 1, "environment": p.environment, "enabled": False, "reviewed": True})
    assert response.status_code == 200 and response.json()["enabled"] is False
    assert ("settings.webhooks.write", True) in seen
    assert not any(k == "so" for k, _ in p.values)
    assert client.post(prefix + "/events", json={"event_id": p.event, "environment": p.environment, "reviewed": True}).status_code == 409


@pytest.mark.parametrize("enabled", [True, False])
def test_policy_save_uses_real_audit_contract(memory, monkeypatch, enabled):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    import json

    p = memory
    writes = []

    class Cursor:
        def execute(self, sql, *params):
            writes.append((sql, params))
            return self

    monkeypatch.setattr(intake, "transaction", lambda *a, **kw: nullcontext(Cursor()))
    monkeypatch.setattr(intake, "authorize", lambda *a, **kw: {"UserId": str(uuid4())})
    app = FastAPI()
    intake.finance.install(app, p.settings)
    response = TestClient(app).post(intake.finance.PREFIX + "/automation/policy", json={
        "revision": 1, "environment": p.environment, "enabled": enabled, "reviewed": True,
    })
    assert response.status_code == 200
    assert response.json()["enabled"] is enabled
    assert response.json()["revision"] == 2
    audit = [params for sql, params in writes if "crm_access.Audit" in sql]
    assert len(audit) == 1 and audit[0][2] == "siie.automation.policy"
    assert json.loads(audit[0][-1]) == {"reason": "enabled" if enabled else "disabled"}


def test_reviewed_historic_production_receipt_preserves_provenance_and_deduplicates(memory, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    p = memory
    monkeypatch.setenv("SIIE_BASE_URL", "https://siie.example.test/SIIEWEBPLUS/")
    environment = intake.environments.current().document()
    p.values[("sp", intake.policy_id(environment))] = {"revision": 2, "metadata": {}, "private": {
        "enabled": True, "environment": environment, "initial_vouchers": True,
    }}
    receipt = p.values[("se", p.event)]
    ids = dict(zip(intake.finance.source.IDS, (19, 29, 39, 49)))
    event = {**receipt["private"]["event"], **ids, "event_id": p.event, "documento": "123456789",
             "persona": {"celular": "3000000000"}}
    receipt["private"] = {"event": event, "digest": "a" * 64}
    upstream = {**ids, "programName": "PRE-ICFES", "documento": event["documento"], "celular": "+573000000001"}
    calls = []

    def request(kind, args, selected_environment):
        calls.append((kind, args, selected_environment))
        assert kind == "registration"
        return {"data": upstream}

    monkeypatch.setattr(intake.finance.source, "request", request)
    monkeypatch.setattr(intake, "transaction", lambda *a, **kw: nullcontext(None))
    monkeypatch.setattr(intake, "authorize", lambda *a, **kw: {"UserId": str(uuid4())})
    monkeypatch.setattr(intake.db, "audit", lambda *a, **kw: None)
    app = FastAPI()
    intake.finance.install(app, p.settings)
    client = TestClient(app)
    path = intake.finance.PREFIX + "/automation/events"
    body = {"event_id": p.event, "environment": environment, "reviewed": True}
    assert not intake.receipt_in_scope(None, p.settings, receipt, environment)
    assert client.post(path, json=body).status_code == 409
    assert not any(k == "so" for k, _ in p.values)
    upstream["celular"] = "3000000000"
    first = client.post(path, json=body)
    assert first.status_code == 200
    assert client.post(path, json=body).json() == first.json()
    assert calls == [("registration", ids, environment)] * 3
    assert "received_environment" not in receipt["private"]
    assert intake.receipt_in_scope(None, p.settings, receipt, environment)
    job = p.values[("so", first.json()["id"])]
    assert job["private"]["outputs"] == {}
    assert not job["private"].get("proof")
    assert not any(k in {"sf", "sx"} for k, _ in p.values)
    intake.require_job_authority(None, p.settings, job["private"])
    receipt["private"]["digest"] = "b" * 64
    assert not intake.receipt_in_scope(None, p.settings, receipt, environment)
    with pytest.raises(HTTPException, match="siie_finance_registration_mismatch"):
        intake.require_job_authority(None, p.settings, job["private"])


def test_all_literal_sql_added_by_preparation_parses_in_postgres():
    import ast
    from pathlib import Path
    from pglast import parse_sql
    from app.institutional.postgres_dialect import postgres_sql
    from app.institutional.operations_policy import layout
    parsed = ast.parse(Path(intake.__file__).read_text(encoding="utf-8"))
    queries = [n.value for n in ast.walk(parsed) if isinstance(n, ast.Constant) and isinstance(n.value, str)
               and n.value.startswith(("SELECT ", "INSERT ", "UPDATE "))]
    assert len(queries) >= 12
    for query in queries:
        parse_sql(postgres_sql(query, layout()["tables"]).replace("%s", "NULL"))
