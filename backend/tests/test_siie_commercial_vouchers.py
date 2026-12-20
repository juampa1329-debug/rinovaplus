import json
import sqlite3
from contextlib import nullcontext
from types import SimpleNamespace
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx2 as httpx
import pytest
from fastapi import HTTPException

from app.institutional import siie_commercial_agent as agent
from app.institutional import reply_delivery, siie_api, siie_chat_test, siie_environment
from app.institutional.siie_commercial_client import CommercialClient, pdf_location, plan
from app.institutional.siie_commercial_vouchers import VoucherFlow, enrollment_key
from app.institutional.siie_identity import document_declarations

ENGLISH = {"idInscripcion": 610, "idEstudiante": 320, "idOferta": 111, "idPeriodo": 129}
TOURISM = {"idInscripcion": 611, "idEstudiante": 320, "idOferta": 112, "idPeriodo": 129}
PLAN = {
    "idPlan": 15,
    "nombre": "Financiado",
    "detalles": [
        {"concepto": "Matrícula", "fechaPago": "2027-02-15", "valor": 410000},
        {"concepto": "Cuota 1", "fechaPago": "2027-03-08", "valor": 410000},
    ],
}


@pytest.fixture
def chat_pilot(monkeypatch):
    data = {key: str(uuid4()) for key in ("conversation", "integration", "identity")}
    declaration = {"type": "CC", "number": "FIXTURE42"}
    config = {
        "integration": data["integration"],
        "identity": data["identity"],
        "expires_at": (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat(),
        "document_sha256": siie_chat_test.document_hash(declaration),
        "registration_ids": [ENGLISH["idInscripcion"], TOURISM["idInscripcion"]],
    }
    monkeypatch.setenv("SIIE_BASE_URL", "https://siieplus.online/SIIEWEBPLUS/")
    monkeypatch.setenv("SIIE_API_TOKEN", "production-fixture-credential-not-a-key")
    monkeypatch.setenv("SIIE_COMMERCIAL_TEST_API_TOKEN", "test-fixture-credential-not-a-key")

    def configure():
        monkeypatch.setenv("SIIE_COMMERCIAL_TEST_CHATS", json.dumps({data["conversation"]: config}))

    configure()
    data["siie_chat_test"] = siie_chat_test.selected(data)["tag"]
    return data, declaration, config, configure


def test_test_chat_uses_its_own_origin_and_credential(chat_pilot):
    data, _, _, _ = chat_pilot
    calls = []

    def handle(request):
        calls.append((request.url.path, request.headers["X-API-Key"]))
        return httpx.Response(200, json={"data": {"ofertas": []}})

    primary = siie_environment.current()
    with siie_environment.chat_test(siie_chat_test.require(data)):
        CommercialClient(siie_environment.current(), transport=httpx.MockTransport(handle)).catalogs()
    CommercialClient(siie_environment.current(), transport=httpx.MockTransport(handle)).catalogs()
    assert siie_environment.current() == primary
    assert calls == [
        ("/SIIEWebPlusTest/Api/CRM/v1/CatalogosInscripcion.aspx", "test-fixture-credential-not-a-key"),
        ("/SIIEWEBPLUS/Api/CRM/v1/CatalogosInscripcion.aspx", "production-fixture-credential-not-a-key"),
    ]
    assert enrollment_key(primary, ENGLISH) != enrollment_key(siie_environment.Environment(siie_environment.TEST_ORIGIN), ENGLISH)


def test_commercial_plan_lookup_is_active_in_test_and_explicit_in_production(monkeypatch):
    monkeypatch.delenv("SIIE_COMMERCIAL_PLAN_LOOKUP_PRODUCTION", raising=False)
    production = CommercialClient(siie_environment.Environment("https://siieplus.online/SIIEWEBPLUS/"))
    test = CommercialClient(siie_environment.Environment(siie_environment.TEST_ORIGIN))
    assert test.plan_lookup_enabled and not production.plan_lookup_enabled
    monkeypatch.setenv("SIIE_COMMERCIAL_PLAN_LOOKUP_PRODUCTION", "true")
    assert production.plan_lookup_enabled


def test_unselected_chat_and_expired_test_jobs_cannot_cross_environments(chat_pilot, monkeypatch):
    data, _, config, configure = chat_pilot
    other = {key: value for key, value in data.items() if key != "siie_chat_test"}
    assert siie_chat_test.require({**other, "conversation": str(uuid4())}) is None
    for altered in (other, {**data, "identity": str(uuid4())}, {**data, "integration": str(uuid4())}):
        with pytest.raises(HTTPException, match="siie_commercial_test_route_changed"):
            siie_chat_test.require(altered)
    monkeypatch.delenv("SIIE_COMMERCIAL_TEST_API_TOKEN")
    with siie_environment.chat_test(siie_chat_test.require(data)):
        assert not siie_api.configured("admissions")
    config["expires_at"] = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
    configure()
    for altered in (data, other):
        with pytest.raises(HTTPException, match="siie_commercial_test_route_changed"):
            siie_chat_test.require(altered)


def test_test_chat_rejects_real_document_before_contacting_siie(chat_pilot, monkeypatch):
    data, _, _, _ = chat_pilot
    monkeypatch.setattr(agent, "registered_programs", lambda *args: pytest.fail("unexpected SIIE lookup"))
    result = agent.run(None, data, {"declaration": {"type": "CC", "number": "123456"}}, lambda: None)
    assert "SIIE Test. No realices pagos." in result
    assert data["siie_tool_error_code"] == "siie_commercial_test_document_mismatch"


def test_catalog_pilot_accepts_new_documents_and_rejects_the_previous_quote(chat_pilot, monkeypatch):
    data, _, config, configure = chat_pilot
    config.pop("registration_ids")
    config.pop("document_sha256")
    config["search_test_catalog"] = True
    configure()
    assert siie_chat_test.selected(data) is None
    config["allow_test_document"] = True
    configure()
    data["siie_chat_test"] = siie_chat_test.selected(data)["tag"]
    data["epoch"] = 5
    monkeypatch.setenv("SIIE_COMMERCIAL_VOUCHERS_ENABLED", "true")
    monkeypatch.delenv("SIIE_COMMERCIAL_VOUCHER_PILOT_CHAT", raising=False)
    monkeypatch.setattr(agent.db, "institution", lambda *_: "institution")
    monkeypatch.setattr(agent.db, "bound_hash", lambda _, value, purpose: json.dumps(value).encode())
    monkeypatch.setattr(agent, "delivered_parts", lambda *_: True)
    notes = []
    monkeypatch.setattr(agent, "recent_declarations", lambda *_: notes)

    def inbound(message, body):
        notes.insert(0, {"MessageId": message, "Body": body})
        data["incoming"] = message
        return agent.request(None, None, data, body, {})

    assert inbound("request", "Quiero mi volante de prueba") == {"document_required": "both"}
    first = inbound("first", "CC FIXTURE42")
    quote = {
        "epoch": 5, "siie_chat_test": data["siie_chat_test"], "response_parts": [{"id": "quote"}],
        "siie_commercial_quote": {
            "environment": siie_environment.Environment(siie_environment.TEST_ORIGIN).document(),
            "test_document": first["test_document"],
            "choices": [{"registration": ENGLISH, "label": "Inglés",
                         "plan": {**PLAN, "nombre": "Plan B1: G-1 General 2026"}}],
        },
    }
    monkeypatch.setattr(agent.db, "one", lambda _, query, *args: (
        {"ResultMetadata": json.dumps(quote)} if "ProviderOperation" in query
        else {"CreatedAt": datetime.now(timezone.utc)}
    ))
    assert inbound("choice-one", "Plan C1")["choice"]["registration"] == ENGLISH
    assert inbound("choice-native", "Plan B1")["choice"]["registration"] == ENGLISH
    assert inbound("choice-natural", "Es el plan B1")["choice"]["registration"] == ENGLISH
    assert inbound("choice-words", "Sí, prefiero en cuotas")["choice"]["registration"] == ENGLISH
    assert inbound("number", "FIXTURE99") == {"document_required": "type"}
    assert inbound("stale-choice", "Plan C1") == {"quote_required": True}
    # Complete the second declaration together after the intervening choice.
    second = inbound("second", "TI FIXTURE99")
    assert second["declaration"] == {"type": "TI", "number": "FIXTURE99"}
    assert inbound("old-choice", "Plan C1") == {"quote_required": True}
    with pytest.raises(HTTPException, match="siie_commercial_test_document_mismatch"):
        agent.require_document_binding(None, None, data, first["test_document"])
    agent.require_document_binding(None, None, data, second["test_document"])


def test_commercial_test_catalog_discovers_existing_programs_without_matching_a_phone(monkeypatch, chat_pilot):
    data, declaration, config, configure = chat_pilot
    config.update(allow_test_document=True, search_test_catalog=True)
    configure()
    pilot = siie_chat_test.selected(data)
    calls = []

    def handle(request):
        assert request.headers["X-API-Key"] == "test-fixture-credential-not-a-key"
        assert request.url.path.startswith("/SIIEWebPlusTest/")
        if request.method == "GET":
            return httpx.Response(200, json={"data": {
                "tiposDocumento": [{"nombre": "CC", "valor": 1}], "idPeriodo": 129,
                "ofertas": [
                    {"nombre": "Inglés", "valor": 111, "jornada": "DIURNA"},
                    {"nombre": "Turismo", "valor": 112},
                    {"nombre": "PRE ICFES G1", "valor": 113},
                    {"nombre": "Cocina", "valor": 114},
                    {"nombre": "Turismo", "valor": 112},
                ],
            }})
        sent = json.loads(request.content)
        assert sent["documento"] == declaration["number"]
        offer = sent["idOferta"]
        calls.append(offer)
        matches = {111: ENGLISH, 112: TOURISM}
        return httpx.Response(200, json={"data": matches[offer]}) if offer in matches else httpx.Response(404)

    monkeypatch.setattr(siie_api, "read", lambda *_: pytest.fail("unexpected phone query"))
    with siie_environment.chat_test(pilot):
        env = siie_environment.current()
        client = CommercialClient(env, transport=httpx.MockTransport(handle))
        verified, unresolved = agent.registered_test_programs(
            client, declaration, lambda registration: agent.owner_matches(
                {"route_phone": None, "existing_match": False}, registration, env.document(), pilot=pilot,
            ),
        )
    assert calls == [111, 112, 114]
    assert verified == [(ENGLISH, "Inglés · DIURNA"), (TOURISM, "Turismo")]
    assert not unresolved


def test_native_commands_switch_only_the_allowlisted_route_and_fence_pending_jobs(chat_pilot, monkeypatch):
    static_data, _, config, configure = chat_pilot
    data = {key: static_data[key] for key in ("conversation", "integration", "identity")}
    config.update(allow_test_document=True, search_test_catalog=True, chat_commands=True)
    config.pop("expires_at")
    configure()
    records = {}

    def get(_, __, kind, conversation):
        return records.get((kind, conversation))

    def put(_, __, kind, conversation, metadata, private, previous):
        assert previous == get(None, None, kind, conversation)
        records[kind, conversation] = {"metadata": metadata, "private": private, "revision": 1}

    monkeypatch.setattr(siie_chat_test.siie_records, "get", get)
    monkeypatch.setattr(siie_chat_test.siie_records, "put", put)
    monkeypatch.setenv("SIIE_COMMERCIAL_VOUCHERS_ENABLED", "true")
    monkeypatch.delenv("SIIE_COMMERCIAL_VOUCHER_PILOT_CHAT", raising=False)
    cursor = object()
    stamp = datetime.now(timezone.utc).replace(tzinfo=None)

    def command(text, message, *, route=data, observed=stamp):
        return siie_chat_test.receive_command(cursor, None, route, text, observed, message)

    assert siie_chat_test.require(data, cursor) is None
    assert command("activar modo test", "wrong", route={**data, "identity": str(uuid4())}) is None
    assert command("activar modo test", "old", observed=stamp - timedelta(minutes=6)) is None
    assert command("ayer dije activa modo test", "quote") is None
    assert not records
    assert command("Activar modo Test", "start") == "test"
    active = {**data, "siie_chat_test": "start", "siie_chat_test_generation": "start"}
    assert siie_chat_test.require(active, cursor)["search_test_catalog"]
    with pytest.raises(HTTPException, match="siie_commercial_test_route_changed"):
        siie_chat_test.require(data, cursor)
    assert command("test finalizado", "stop") == "production"
    production = {**data, "siie_chat_test_generation": "stop"}
    assert siie_chat_test.require(production, cursor) is None
    with pytest.raises(HTTPException, match="siie_commercial_test_route_changed"):
        siie_chat_test.require(active, cursor)
    assert command("activar modo test", "late", observed=stamp - timedelta(seconds=1)) is None
    assert command("activar modo test", "second") == "test"
    with pytest.raises(HTTPException, match="siie_commercial_test_route_changed"):
        siie_chat_test.require(production, cursor)
    session = records["tc", data["conversation"]]["private"]
    session["expires_at"] = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
    assert siie_chat_test.require({**data, "siie_chat_test_generation": "second"}, cursor) is None
    assert siie_chat_test.require({**data, "conversation": str(uuid4())}, cursor) is None


@pytest.fixture
def source(monkeypatch):
    monkeypatch.setattr(CommercialClient, "plan_lookup_enabled", property(lambda self: False))
    monkeypatch.setenv("SIIE_BASE_URL", "https://siieplus.online/SIIEWebPlusTest/")
    monkeypatch.setenv("SIIE_API_TOKEN", "fixture-value-that-is-not-a-real-key")
    calls = []
    routes = {}

    def handle(request):
        route = request.url.path.split("/Api/CRM/v1/")[-1]
        assert request.headers["X-API-Key"] == "fixture-value-that-is-not-a-real-key"
        sent = (
            json.loads(request.content)
            if request.method == "POST"
            else dict(request.url.params)
        )
        calls.append((request.method, route, sent))
        status, body = routes[route](sent)
        if isinstance(body, bytes):
            return httpx.Response(
                status, content=body, headers={"content-type": "application/pdf"}
            )
        return httpx.Response(status, json=body)

    client = CommercialClient(
        siie_environment.current(), transport=httpx.MockTransport(handle)
    )
    return client, calls, routes


@pytest.fixture
def flow(monkeypatch, source):
    client, _, _ = source
    records = {}
    monkeypatch.setattr(
        "app.institutional.siie_records.get", lambda c, s, k, i: records.get(i)
    )

    def put(c, settings, kind, identity, metadata, private, old):
        assert old == records.get(identity)
        records[identity] = {
            "revision": 1 if old is None else old["revision"] + 1,
            "metadata": metadata,
            "private": private,
        }

    monkeypatch.setattr("app.institutional.siie_records.put", put)
    monkeypatch.setattr(
        "app.institutional.siie_commercial_vouchers.transaction",
        lambda *a, **kw: nullcontext(),
    )
    return VoucherFlow(None, client, lambda c: None, lambda: None), records


def test_student_with_two_registrations_gets_separate_vouchers_and_reuses_each_pdf(
    source, flow
):
    client, calls, routes = source
    workflow, records = flow
    routes.update(
        {
            "CatalogosInscripcion.aspx": lambda sent: (
                200,
                {
                    "data": {
                        "idPeriodo": 129,
                        "tiposDocumento": [
                            {"valor": 8, "nombre": "Cédula de ciudadanía"}
                        ],
                        "ofertas": [
                            {"valor": 111, "nombre": "Inglés Nocturno"},
                            {
                                "valor": 112,
                                "nombre": "Servicios Hoteleros y Agencias Turísticas",
                            },
                            {"valor": 113, "nombre": "PRE-ICFES SÁBADO"},
                        ],
                    }
                },
            ),
            "ConsultaInscripcion.aspx": lambda sent: (
                200,
                {"data": {111: ENGLISH, 112: TOURISM}[sent["idOferta"]]},
            ),
            "Commercial/FinancialPlans.aspx": lambda sent: (
                200,
                {
                    "alcance": "financial_plan_catalog",
                    "idPeriodo": "129",
                    "idProgramaOfrecido": sent["idProgramaOfrecido"],
                    "planes": [
                        {
                            "idPlan": "15",
                            "nombrePlan": PLAN["nombre"],
                            "cronograma": [
                                {
                                    **row,
                                    "fechaPago": row["fechaPago"] + "T00:00:00",
                                    "idDetallePlan": "17",
                                }
                                for row in PLAN["detalles"]
                            ],
                        }
                    ],
                },
            ),
            "Commercial/AsignarPlan.aspx": lambda sent: (
                201,
                {
                    "data": {
                        "planes": [
                            {
                                **PLAN,
                                "idPlanEstudiante": sent["idProgramaOfrecido"] + 800,
                            }
                        ]
                    }
                },
            ),
            "Commercial/GenerarVolante.aspx": lambda sent: (
                201,
                {
                    "data": {
                        "idVolante": sent["idPlanEstudiante"] + 1000,
                        "idDetallePlanEst": sent["idPlanEstudiante"] + 2000,
                        "pdfUrl": "Commercial/VolantePdf.aspx?id="
                        + str(sent["idPlanEstudiante"] + 1000),
                    }
                },
            ),
            "Commercial/VolantePdf.aspx": lambda sent: (
                200,
                b"%PDF-1.7\n" + sent["id"].encode(),
            ),
        }
    )
    verified, unresolved = agent.registered_programs(
        client,
        {"type": "CC", "number": "0009991122"},
        ["Proeficiencia en Inglés", "Servicios Hoteleros y Agencias Turísticas"],
        lambda registration: True,
    )
    options, unresolved = agent.quote_options(client, verified, unresolved)
    assert not unresolved
    assert [item["registration"] for item in options] == [ENGLISH, TOURISM]
    message = agent.quote_message(options, unresolved)
    parts = reply_delivery.chunks(message)
    assert len(parts) == 4
    assert "Opción 1 · Inglés Nocturno" in parts[1]
    assert "Opción 2 · Servicios Hoteleros" in parts[2]
    assert "15 de febrero de 2027" in parts[1]
    assert "en cuotas" in parts[3]
    for option, pdf in zip(options, [b"1911", b"1912"], strict=True):
        found, assigned_plan = workflow.issue(option["registration"], option["plan"])
        assert assigned_plan == option["plan"]
        assert workflow.pdf(found).endswith(pdf)
        assert workflow.issue(option["registration"], option["plan"]) == (found, assigned_plan)
    assert len(records) == 2
    lookup = [
        sent for method, path, sent in calls if path == "ConsultaInscripcion.aspx"
    ]
    assert lookup == [
        {"tipoId": 8, "documento": "0009991122", "idOferta": offer, "idPeriodo": 129}
        for offer in [111, 112]
    ]
    assign = [
        sent for method, path, sent in calls if path == "Commercial/AsignarPlan.aspx"
    ]
    assert assign == [
        {
            "idEstudiante": 320,
            "idProgramaOfrecido": offer,
            "plan": {"idPlan": 15, "detalles": PLAN["detalles"]},
        }
        for offer in [111, 112]
    ]
    vouchers = [
        sent for method, path, sent in calls if path == "Commercial/GenerarVolante.aspx"
    ]
    assert vouchers == [
        {"idEstudiante": 320, "idPlanEstudiante": plan_id} for plan_id in [911, 912]
    ]


def test_assignment_conflict_reuses_only_exact_program_period_and_plan(source):
    client, _, routes = source
    correct = {
        **PLAN,
        "idPlanEstudiante": 901,
        "idProgramaOfrecido": 111,
        "idPeriodo": 129,
    }
    other = {**correct, "idPlanEstudiante": 902, "idProgramaOfrecido": 112}
    routes["Commercial/AsignarPlan.aspx"] = lambda sent: (
        409,
        {"code": "plan_existente", "data": {"planes": [other, correct]}},
    )
    assert client.assign(ENGLISH, PLAN) == {"idPlanEstudiante": 901}
    routes["Commercial/AsignarPlan.aspx"] = lambda sent: (
        409,
        {"code": "plan_existente", "planes": [other]},
    )
    with pytest.raises(HTTPException, match="siie_commercial_assignment_review"):
        client.assign(ENGLISH, PLAN)


def test_localized_conflict_uses_the_native_program_only_for_a_unique_offer(source):
    client, calls, routes = source
    offers = [{"valor": 111, "idPrograma": "125"}, {"valor": 112, "idPrograma": 145}]
    routes["CatalogosInscripcion.aspx"] = lambda _: (200, {"data": {"idPeriodo": 129, "ofertas": offers}})
    routes["Commercial/AsignarPlan.aspx"] = lambda _: (409, {
        "codigo": "plan_existente",
        "planes": [{**PLAN, "idPlanEstudiante": "901", "idPrograma": "125", "idPeriodo": "129"}],
    })
    assert client.assign(ENGLISH, PLAN) == {"idPlanEstudiante": 901}
    assert [method for method, _, _ in calls] == ["POST", "GET"]
    offers.append({"valor": 113, "idPrograma": 125})
    with pytest.raises(HTTPException, match="siie_commercial_assignment_review"):
        client.assign(ENGLISH, PLAN)


@pytest.mark.parametrize("schedule_returned", [True, False])
def test_assignment_conflict_keeps_a_verified_existing_plan_when_catalog_changed(source, flow, schedule_returned):
    client, calls, routes = source
    workflow, records = flow
    previous_schedule = [{**PLAN["detalles"][0], "valor": 250000}, PLAN["detalles"][1]] if schedule_returned else []
    existing = {
        "idPlanEstudiante": "901",
        "idEstudiante": "320",
        "idInscripcion": "610",
        "idProgramaOfrecido": "111",
        "idPeriodo": "129",
        "idPlan": "18",
        "detalles": previous_schedule,
    }
    results = [existing, {**existing, "idInscripcion": "611", "idPlanEstudiante": "903"}]
    routes["Commercial/AsignarPlan.aspx"] = lambda _: (409, {"codigo": "plan_existente", "planes": results})
    assert client.assign(ENGLISH, PLAN) == {
        "idPlanEstudiante": 901,
        "existing_plan": {"idPlan": 18, "detalles": previous_schedule},
    }
    routes["Commercial/FinancialPlans.aspx"] = lambda _: (200, {"planes": [PLAN]})
    routes["Commercial/GenerarVolante.aspx"] = lambda _: (200, {"reutilizado": True,
        "idPlanEstudiante": "901", "idVolante": "1911", "idDetallePlanEst": "2911",
        "pdfUrl": "Commercial/VolantePdf.aspx?id=1911"})
    calls.clear()
    voucher, assigned_plan = workflow.issue(ENGLISH, PLAN)
    assert assigned_plan == {"idPlan": 18, "detalles": previous_schedule}
    assert workflow.issue(ENGLISH, PLAN) == (voucher, assigned_plan)
    assert records[enrollment_key(client.environment, ENGLISH)]["private"]["assignment"]["existing_plan"]["idPlan"] == 18
    assert [(path, sent) for method, path, sent in calls if path == "Commercial/GenerarVolante.aspx"] == [
        ("Commercial/GenerarVolante.aspx", {"idEstudiante": 320, "idPlanEstudiante": 901}),
    ]
    assert sum(path == "Commercial/AsignarPlan.aspx" for _, path, _ in calls) == 1
    results.append({**existing, "idPlanEstudiante": "902"})
    with pytest.raises(HTTPException, match="siie_commercial_assignment_review"):
        client.assign(ENGLISH, PLAN)
    routes["Commercial/AsignarPlan.aspx"] = lambda _: (201, {"planes": [existing]})
    error = "siie_commercial_assignment_review" if schedule_returned else "siie_commercial_invalid_response"
    with pytest.raises(HTTPException, match=error):
        client.assign(ENGLISH, PLAN)


def test_voucher_conflict_reports_assigned_plan_without_repeating_assignment(source, flow, monkeypatch):
    client, calls, routes = source
    routes["Commercial/FinancialPlans.aspx"] = lambda _: (200, {"planes": [PLAN]})
    routes["Commercial/AsignarPlan.aspx"] = lambda _: (409, {"code": "plan_existente", "planes": [{
        "idPlan": 18, "idPlanEstudiante": 901, "idProgramaOfrecido": 111, "idPeriodo": 129, "detalles": [],
    }]})
    routes["Commercial/GenerarVolante.aspx"] = lambda _: (409, {"code": "accounting_review_required"})
    monkeypatch.setenv("SIIE_COMMERCIAL_TEST_API_TOKEN", "fixture-value-that-is-not-a-real-key")
    monkeypatch.setattr(agent.siie_chat_test, "require", lambda *_: {"registration_ids": [610]})
    monkeypatch.setattr(agent, "CommercialClient", lambda _: client)
    monkeypatch.setattr(agent, "actor", lambda *_: None)
    monkeypatch.setattr(agent, "transaction", lambda *args, **kwargs: nullcontext())
    choice = {"registration": ENGLISH, "plan": PLAN, "label": "Inglés"}
    monkeypatch.setattr(agent, "accepted_quote", lambda *_: choice)
    data = {"incoming": "confirmed-option"}
    reply = agent.run(None, data, {"choice": choice, "index": 1}, lambda: None)
    assert "Tu plan está asignado" in reply
    assert "SIIE Test aún no permite emitir el volante" in reply
    assert "siie_document" not in data
    assert data["siie_tool_error_code"] == "siie_commercial_voucher_review"
    state = agent.current_voucher_states(None, data, client.environment, [(ENGLISH, "Inglés")])
    assert state[0]["assigned"] and state[0]["state"] == "pending"
    assert "el plan está asignado y SIIE tiene pendiente confirmar el volante" in agent.voucher_status_message(state, [])
    assert sum(path == "Commercial/AsignarPlan.aspx" for _, path, _ in calls) == 1
    assert sum(path == "Commercial/GenerarVolante.aspx" for _, path, _ in calls) == 1


def test_uncertain_assignment_blocks_only_that_registration(source, flow):
    client, calls, routes = source
    workflow, records = flow
    routes["Commercial/FinancialPlans.aspx"] = lambda sent: (200, {"planes": [PLAN]})
    routes["Commercial/AsignarPlan.aspx"] = lambda sent: (500, {"code": "unknown"})
    with pytest.raises(HTTPException, match="siie_commercial_operation_unconfirmed"):
        workflow.issue(ENGLISH, PLAN)
    with pytest.raises(
        HTTPException, match="siie_commercial_operation_needs_reconciliation"
    ):
        workflow.issue(ENGLISH, PLAN)
    with pytest.raises(HTTPException, match="siie_commercial_operation_unconfirmed"):
        workflow.issue(TOURISM, PLAN)
    assert [row[2]["idProgramaOfrecido"] for row in calls if row[0] == "POST"] == [
        111,
        112,
    ]
    assert (
        records[enrollment_key(client.environment, ENGLISH)]["private"]["pending"]
        == "assignment"
    )


@pytest.mark.parametrize(
    ("stored", "status_only", "expected", "expected_remote"),
    [
        ({"pending": "assignment"}, False, "pendiente de confirmación", []),
        ({"assignment": {"idPlanEstudiante": 901}}, True, "el plan está asignado", []),
        ({}, False, "opciones de pago vigentes", ["Commercial/FinancialPlans.aspx"]),
        (
            {"assignment": {
                "idPlanEstudiante": 901,
                "existing_plan": {
                    "idPlan": 18,
                    "detalles": [{**PLAN["detalles"][0], "valor": 250000}],
                },
            }},
            False,
            "Aquí tienes el volante",
            ["Commercial/GenerarVolante.aspx", "Commercial/VolantePdf.aspx"],
        ),
        (
            {
                "assignment": {"idPlanEstudiante": 901},
                "voucher": {
                    "idVolante": 1911,
                    "idDetallePlanEst": 2911,
                    "pdfUrl": "Commercial/VolantePdf.aspx",
                },
            },
            False,
            "Aquí tienes el volante",
            ["Commercial/VolantePdf.aspx"],
        ),
    ],
)
def test_document_lookup_checks_and_reuses_the_same_enrollment(
    monkeypatch, source, flow, stored, status_only, expected, expected_remote
):
    client, calls, routes = source
    _, records = flow
    monkeypatch.setattr(agent, "CommercialClient", lambda environment: client)
    monkeypatch.setattr(agent, "actor", lambda *args: None)
    monkeypatch.setattr(agent, "owner_matches", lambda *args, **kwargs: True)
    monkeypatch.setattr(agent, "transaction", lambda *args, **kw: nullcontext())
    monkeypatch.setattr(agent.Catalog, "programs", lambda *args: {"items": []})
    routes["CatalogosInscripcion.aspx"] = lambda _: (
        200,
        {
            "idPeriodo": 129,
            "tiposDocumento": [{"valor": 8, "nombre": "Cédula de ciudadanía"}],
            "ofertas": [{"valor": 111, "nombre": "Inglés Nocturno"}],
        },
    )
    routes["ConsultaInscripcion.aspx"] = lambda _: (200, ENGLISH)
    routes["Commercial/FinancialPlans.aspx"] = lambda _: (200, {"planes": [PLAN]})
    routes["Commercial/GenerarVolante.aspx"] = lambda sent: (
        200,
        {
            **sent,
            "reutilizado": True,
            "idVolante": 1911,
            "idDetallePlanEst": 2911,
            "pdfUrl": "Commercial/VolantePdf.aspx",
        },
    )
    routes["Commercial/VolantePdf.aspx"] = lambda _: (200, b"%PDF-1.7\n")
    records[enrollment_key(client.environment, ENGLISH)] = {
        "revision": 1,
        "private": {"registration": ENGLISH, "plan": PLAN, **stored},
    }

    def attachment(settings, data, tx, actor, guard, result, *, filename, reserve_exact_size=False):
        assert result["order"]["orderId"] == "1911"
        assert result["pdf"] == b"%PDF-1.7\n"
        assert not reserve_exact_size
        return {"media_id": "verified"}

    monkeypatch.setattr("app.institutional.siie_agent.store_verified_pdf", attachment)
    data = {}
    answer = agent.run(
        None,
        data,
        {
            "declaration": {"type": "CC", "number": "0009991122"},
            "programs": ["Inglés"],
            "status_only": status_only,
            "owner": {},
        },
        lambda: None,
    )
    assert expected in answer
    assert [path for _, path, _ in calls] == [
        "CatalogosInscripcion.aspx", "ConsultaInscripcion.aspx", *expected_remote,
    ]
    expect_document = "Commercial/VolantePdf.aspx" in expected_remote
    assert bool(data.get("siie_document")) == expect_document
    assert bool(data.get("siie_commercial_quote")) == (
        "Commercial/FinancialPlans.aspx" in expected_remote
    )
    preface = data.get("siie_document_preface", "")
    assert bool(preface) == expect_document
    if expect_document:
        assert "Plan asignado en SIIE · Inglés Nocturno" in preface
        existing_plan = stored["assignment"].get("existing_plan")
        assert ("Plan 18" in preface) == bool(existing_plan)
        assert ("$250.000 COP" if existing_plan else "$410.000 COP") in preface
        assert "15 de febrero de 2027" in preface
        parts = reply_delivery.plan_document(
            answer, [], {"fragment_delay_ms": 3000}, "whatsapp", preface=preface,
        )
        assert [(part["kind"], part["index"], part["total"]) for part in parts] == [
            ("text", 0, 2), ("document", 1, 2),
        ]
        assert [part["text"] for part in parts] == [preface, answer]
        assert parts[1]["delay_ms"] - parts[0]["delay_ms"] == 3000


def test_existing_assignment_path_never_creates_a_plan(source, flow):
    _, calls, _ = source
    workflow, _ = flow
    with pytest.raises(HTTPException, match="siie_commercial_assignment_review"):
        workflow.issue(ENGLISH, PLAN, require_assignment=True)
    assert not calls


@pytest.fixture
def consulted_source(source, monkeypatch):
    monkeypatch.setattr(CommercialClient, "plan_lookup_enabled", property(lambda self: True))
    return source


def consult_response(*, existing=True, allowed=False, compatible=True, voucher=None):
    return {
        "idEstudiante": "320", "idProgramaOfrecidoSolicitado": "111",
        "idProgramaSolicitado": "145", "idPeriodo": "129", "tienePlan": existing, "puedeAsignar": allowed,
        "planes": [{"idPlanEstudiante": "901", "idEstudiante": "320", "idPlan": "15",
                    "idPrograma": "145", "idPeriodo": "129", "coincidePrograma": compatible,
                    "detalles": [{**term, "idDetallePlanEst": str(2911 + i),
                                  "volantes": [{"idVolante": str(voucher)}] if i == 0 and voucher else None}
                                 for i, term in enumerate(PLAN["detalles"])]}] if existing else [],
    }


def test_consulted_voucher_recovers_existing_pdf_and_settles_a_pending_receipt(consulted_source, flow):
    client, calls, routes = consulted_source
    workflow, records = flow
    identity = enrollment_key(client.environment, ENGLISH)
    records[identity] = {"revision": 1, "private": {"registration": ENGLISH, "plan": PLAN,
                         "assignment": {"idPlanEstudiante": 901}, "pending": "voucher"}}
    routes["Commercial/ConsultarPlan.aspx"] = lambda _: (200, consult_response(voucher=1911))
    routes["Commercial/VolantePdf.aspx"] = lambda _: (200, b"%PDF-1.7\n")

    receipt, assigned = workflow.issue(ENGLISH, PLAN)
    assert assigned == PLAN
    assert workflow.pdf(receipt) == b"%PDF-1.7\n"
    assert records[identity]["private"]["voucher"] == receipt
    assert "pending" not in records[identity]["private"]
    assert calls == [
        ("GET", "Commercial/ConsultarPlan.aspx", {"idEstudiante": "320", "idProgramaOfrecido": "111"}),
        ("GET", "Commercial/VolantePdf.aspx", {"idEstudiante": "320", "idPlanEstudiante": "901",
                                                "idDetallePlanEst": "2911", "idVolante": "1911"}),
    ]


def test_consults_once_before_assignment_and_again_before_generation(consulted_source, flow):
    _, calls, routes = consulted_source
    workflow, _ = flow
    states = iter([consult_response(existing=False, allowed=True), consult_response()])
    routes["Commercial/ConsultarPlan.aspx"] = lambda _: (200, next(states))
    routes["Commercial/FinancialPlans.aspx"] = lambda _: (200, {"planes": [PLAN]})
    routes["Commercial/AsignarPlan.aspx"] = lambda _: (201, {"planes": [{**PLAN, "idPlanEstudiante": 901}]})
    routes["Commercial/GenerarVolante.aspx"] = lambda _: (201, {"idVolante": 1911, "idDetallePlanEst": 2911,
                                                              "pdfUrl": "Commercial/VolantePdf.aspx?id=1911"})
    receipt, assigned = workflow.issue(ENGLISH, PLAN)
    assert receipt["idVolante"] == 1911 and assigned == PLAN
    assert [path for _, path, _ in calls] == ["Commercial/ConsultarPlan.aspx", "Commercial/FinancialPlans.aspx",
                                               "Commercial/AsignarPlan.aspx", "Commercial/ConsultarPlan.aspx",
                                               "Commercial/GenerarVolante.aspx"]


@pytest.mark.parametrize("same_installment", [False, True])
def test_next_voucher_uses_the_installment_selected_by_siie(consulted_source, flow, same_installment):
    client, calls, routes = consulted_source
    workflow, records = flow
    state = consult_response(voucher=1911)
    detail_id, voucher_id = (2911, 1911) if same_installment else (2912, 1912)

    def issue(sent):
        assert sent == {"idEstudiante": 320, "idPlanEstudiante": 901}
        state["planes"][0]["detalles"][detail_id - 2911]["volantes"] = [{"idVolante": voucher_id}]
        return (200 if same_installment else 201), {
            "idVolante": voucher_id, "idDetallePlanEst": detail_id, "reutilizado": same_installment,
            "pdfUrl": f"Commercial/VolantePdf.aspx?id={voucher_id}",
        }

    routes["Commercial/ConsultarPlan.aspx"] = lambda _: (200, state)
    routes["Commercial/GenerarVolante.aspx"] = issue
    receipt, _ = workflow.issue(ENGLISH, PLAN, require_assignment=True, next_installment=True)
    assert receipt["previous_detail"] == 2911
    assert receipt["idDetallePlanEst"] == detail_id
    assert records[enrollment_key(client.environment, ENGLISH)]["private"]["voucher"]["idVolante"] == voucher_id
    assert workflow.issue(ENGLISH, PLAN)[0]["idVolante"] == voucher_id
    assert [path for method, path, _ in calls if method == "POST"] == ["Commercial/GenerarVolante.aspx"]


def test_no_pending_installment_with_null_details_has_a_specific_answer(consulted_source, flow, monkeypatch):
    client, calls, routes = consulted_source
    _, records = flow
    state = consult_response()
    state["planes"][0]["detalles"] = None
    routes["Commercial/ConsultarPlan.aspx"] = lambda _: (200, state)
    routes["Commercial/GenerarVolante.aspx"] = lambda _: (409, {"codigo": "plan_pagado"})
    monkeypatch.setattr(agent, "CommercialClient", lambda environment: client)
    monkeypatch.setattr(agent, "registered_programs", lambda *args: ([(ENGLISH, "Inglés")], []))
    monkeypatch.setattr(agent, "actor", lambda *args: None)

    data = {}
    reply = agent._run(None, data, {"declaration": {"type": "CC", "number": "FIXTURE42"},
                                  "programs": ["Inglés"], "owner": {}, "next_installment": True,
                                  "next_voucher_requested": True},
                       lambda: None, {"registration_ids": [ENGLISH["idInscripcion"]],
                                      "document_sha256": siie_chat_test.document_hash({"type": "CC", "number": "FIXTURE42"})})
    assert "SIIE no encontró una cuota pendiente" in reply
    assert not data.get("siie_document")
    assert "pending" not in records[enrollment_key(client.environment, ENGLISH)]["private"]
    assert [path for method, path, _ in calls if method == "POST"] == ["Commercial/GenerarVolante.aspx"]


def test_uncertain_next_voucher_reconciles_the_later_native_receipt(consulted_source, flow):
    client, calls, routes = consulted_source
    workflow, records = flow
    state = consult_response(voucher=1911)
    routes["Commercial/ConsultarPlan.aspx"] = lambda _: (200, state)
    routes["Commercial/GenerarVolante.aspx"] = lambda _: (503, {"codigo": "service_unavailable"})
    with pytest.raises(HTTPException, match="siie_commercial_operation_unconfirmed"):
        workflow.issue(ENGLISH, PLAN, next_installment=True)
    with pytest.raises(HTTPException, match="siie_commercial_operation_needs_reconciliation"):
        workflow.issue(ENGLISH, PLAN, next_installment=True)
    state["planes"][0]["detalles"][1]["volantes"] = [{"idVolante": 1912}]
    assert workflow.issue(ENGLISH, PLAN, next_installment=True)[0]["idVolante"] == 1912
    assert "pending" not in records[enrollment_key(client.environment, ENGLISH)]["private"]
    assert [path for method, path, _ in calls if method == "POST"] == ["Commercial/GenerarVolante.aspx"]


@pytest.mark.parametrize("storage_full", [False, True])
def test_delivery_attaches_the_next_test_voucher(consulted_source, flow, monkeypatch, storage_full):
    client, _, routes = consulted_source
    declaration = {"type": "CC", "number": "FIXTURE42"}
    pilot = {"registration_ids": [ENGLISH["idInscripcion"]],
             "document_sha256": siie_chat_test.document_hash(declaration)}
    monkeypatch.setattr(agent, "CommercialClient", lambda environment: client)
    monkeypatch.setattr(agent, "registered_programs", lambda *args: ([(ENGLISH, "Inglés")], []))
    monkeypatch.setattr(agent, "actor", lambda *args: None)
    def attach(*args, reserve_exact_size, **kwargs):
        assert reserve_exact_size
        if storage_full:
            raise HTTPException(413, "media_storage_quota")
        return {"order_id": args[-1]["order"]["orderId"]}

    monkeypatch.setattr("app.institutional.siie_agent.store_verified_pdf", attach)
    state = consult_response(voucher=1911)
    routes["Commercial/ConsultarPlan.aspx"] = lambda _: (200, state)
    routes["Commercial/GenerarVolante.aspx"] = lambda _: (201, {
        "idVolante": 1912, "idDetallePlanEst": 2912, "pdfUrl": "Commercial/VolantePdf.aspx?id=1912",
    })
    routes["Commercial/VolantePdf.aspx"] = lambda _: (200, b"%PDF-1.7\n")

    data = {}
    response = agent._run(None, data, {"declaration": declaration, "programs": ["Inglés"], "owner": {},
                                      "next_installment": True, "next_voucher_requested": True}, lambda: None, pilot)
    if storage_full:
        assert "Tu volante ya está disponible en SIIE Test" in response
        assert data["siie_tool_error_code"] == "media_storage_quota"
        assert "siie_document" not in data
    else:
        assert "cuota pendiente que indicó SIIE" in response
        assert data["siie_document"]["order_id"] == "1912"


@pytest.mark.parametrize("case", ["blocked", "other_program", "other_period", "lookup_unavailable", "ambiguous_pdf"])
def test_consultation_fences_unsafe_assignment_or_issuance(consulted_source, flow, case, monkeypatch):
    monkeypatch.setattr("time.sleep", lambda _: None)
    _, calls, routes = consulted_source
    workflow, _ = flow
    status, response = 200, consult_response()
    if case == "blocked":
        response = consult_response(existing=False, allowed=False)
    elif case == "other_program":
        response = consult_response(compatible=False)
    elif case == "other_period":
        response["planes"][0]["idPeriodo"] = "128"
    elif case == "lookup_unavailable":
        status = 503
    else:
        response["planes"][0]["detalles"][0]["volantes"] = [{"idVolante": "1910"}, {"idVolante": "1911"}]
    routes["Commercial/ConsultarPlan.aspx"] = lambda _: (status, response)
    with pytest.raises(HTTPException):
        workflow.issue(ENGLISH, PLAN)
    assert [path for _, path, _ in calls] == ["Commercial/ConsultarPlan.aspx"] * (2 if case == "lookup_unavailable" else 1)


def test_consultation_does_not_retry_an_unconfirmed_assignment_after_an_empty_lookup(consulted_source, flow):
    client, calls, routes = consulted_source
    workflow, records = flow
    identity = enrollment_key(client.environment, ENGLISH)
    records[identity] = {"revision": 1, "private": {"registration": ENGLISH, "plan": PLAN, "pending": "assignment"}}
    routes["Commercial/ConsultarPlan.aspx"] = lambda _: (200, consult_response(existing=False, allowed=True))
    with pytest.raises(HTTPException, match="siie_commercial_operation_needs_reconciliation"):
        workflow.issue(ENGLISH, PLAN)
    assert records[identity]["revision"] == 1
    assert [path for _, path, _ in calls] == ["Commercial/ConsultarPlan.aspx"]


def test_chat_uses_the_remote_assignment_without_a_local_receipt(consulted_source, flow, monkeypatch):
    client, calls, routes = consulted_source
    monkeypatch.setattr(agent, "CommercialClient", lambda environment: client)
    monkeypatch.setattr(agent, "actor", lambda *args: None)
    monkeypatch.setattr(agent, "registered_programs", lambda *args: ([(ENGLISH, "Inglés Nocturno")], []))
    monkeypatch.setattr("app.institutional.siie_agent.store_verified_pdf",
                        lambda *args, **kw: {"order_id": args[-1]["order"]["orderId"]})
    routes["Commercial/ConsultarPlan.aspx"] = lambda _: (200, consult_response(voucher=1911))
    routes["Commercial/VolantePdf.aspx"] = lambda _: (200, b"%PDF-1.7\n")
    data = {}
    response = agent.run(None, data, {"declaration": {"type": "CC", "number": "FIXTURE42"},
                                     "programs": ["Inglés"], "owner": {}}, lambda: None)
    assert "Aquí tienes el volante" in response
    assert data["siie_document"]["order_id"] == "1911"
    assert not data.get("siie_commercial_quote")
    assert all(method == "GET" for method, _, _ in calls)


def test_mixed_enrollments_only_show_payment_plans_for_the_unassigned_program(source):
    client, calls, routes = source
    routes["Commercial/FinancialPlans.aspx"] = lambda _: (200, {"planes": [PLAN]})
    assigned = {"registration": ENGLISH, "label": "Inglés Nocturno", "plan": PLAN, "assigned": True}
    options, unresolved = agent.quote_options(
        client, [(TOURISM, "Servicios Hoteleros")], [], assigned=[assigned],
    )
    message = agent.quote_message(options, unresolved)
    assert options[0] == assigned
    assert options[1]["registration"] == TOURISM
    assert "Inglés Nocturno*\nYa tiene plan asignado." in message
    assert "Servicios Hoteleros*\nFinanciado" in message
    assert calls == [
        ("GET", "Commercial/FinancialPlans.aspx", {"idProgramaOfrecido": "112"}),
    ]


@pytest.mark.parametrize(
    "url",
    [
        "https://another.invalid/x.pdf",
        "//another.invalid/x.pdf",
        "https://siieplus.online/SIIEWebPlus/Api/CRM/v1/x.pdf",
        "Commercial/%2e%2e/VolantePdf.aspx",
    ],
)
def test_pdf_url_cannot_send_the_key_outside_the_configured_environment(source, url):
    client, calls, _ = source
    with pytest.raises(HTTPException, match="siie_commercial_invalid_response"):
        pdf_location(client.environment, url)
    assert not calls


def test_split_document_accepts_a_known_transposition_without_guessing_type():
    text = [
        {"MessageId": "number", "Body": "0009991122"},
        {"MessageId": "type", "Body": "Cedula de ciuadadania"},
    ]
    assert list(document_declarations(text)) == [
        ({"type": "CC", "number": "0009991122"}, "number", "type")
    ]
    assert list(document_declarations(text[:1])) == []


def test_commercial_voucher_waits_for_the_new_documents_type_in_the_same_chat(monkeypatch):
    monkeypatch.setattr(agent, "enabled", lambda _: True)
    monkeypatch.setattr(agent, "quote_selection", lambda *args: None)
    notes = [{"MessageId": "previous", "Body": "CC FIXTURE42"}]
    monkeypatch.setattr(agent, "recent_declarations", lambda *args: notes)
    owner_checks = []
    monkeypatch.setattr(agent, "owner_evidence", lambda _c, _s, _d, declaration: owner_checks.append(declaration))
    data = {"conversation": "chat", "integration": "account", "identity": "contact"}
    grounded = {"payment_guidance": {"other_program_voucher": True}, "commercial_voucher_programs": ("Inglés",)}

    def inbound(message, body):
        notes.insert(0, {"MessageId": message, "Body": body})
        return agent._request(None, None, {**data, "incoming": message}, body, grounded, None)

    assert inbound("number", "0009991122")["document_required"] == "type"
    assert not owner_checks
    assert agent._request(None, None, data, "Envíame mi volante", grounded, None)["document_required"] == "both"
    assert not owner_checks
    assert inbound("type", "Es tarjeta de identidad")["declaration"] == {"type": "TI", "number": "0009991122"}
    assert owner_checks == [{"type": "TI", "number": "0009991122"}]


def test_english_quote_explains_book_only_for_the_verified_plan():
    choice = {
        "label": "Inglés nocturno",
        "registration": {**ENGLISH, "idOferta": 1207},
        "plan": {
            **PLAN,
            "idPlan": 745,
            "detalles": [
                {
                    "concepto": "ABONO INICIAL",
                    "fechaPago": "2026-12-17",
                    "valor": 700_000,
                },
                *PLAN["detalles"][1:],
            ],
        },
    }
    quote = agent.quote_message([choice], [])
    assert "$700.000 COP" in quote
    assert "$440.000 de matrícula y $260.000 del libro" in quote
    assert "Interchange Cambridge" not in agent.quote_message(
        [{**choice, "registration": TOURISM}], []
    )


@pytest.mark.parametrize("all_in_siie", [False, True])
def test_voucher_quote_compares_the_current_program_card_with_the_siie_offer(monkeypatch, all_in_siie):
    from app.institutional import reply_delivery

    scope = {"idOferta": 1191, "idPeriodo": 129}
    label = "ADUANAS, PROCESOS LOGISTICOS Y AUTOMATIZACIÓN · NOCTURNA"
    dates = ["2026-12-17", "2027-03-08", "2027-04-12", "2027-05-11"]

    def plan(plan_id, amounts):
        return {
            "idPlan": plan_id, "nombre": "Financiado",
            "detalles": [{"concepto": "ABONO INICIAL" if index == 0 else f"CUOTA {index}",
                          "valor": value, "fechaPago": dates[index]} for index, value in enumerate(amounts)],
        }

    def local(name, amounts):
        return {"external_id": name, "name": name, "initial_payment_cop": amounts[0],
                "initial_payment_due_date": dates[0], "total_cost_cop": sum(amounts),
                "installments": [{"number": index, "amount_cop": value, "due_date": dates[index]}
                                 for index, value in enumerate(amounts[1:], 1)]}

    a1, a2 = [688000, 253000, 253000, 253000], [365000] * 4
    card = {"price_concept": "Primer semestre 2027 - Plan A de contado", "price_cop": 1374500,
            "financial_plans": [local("Plan A1", a1), local("Plan A2", a2),
                                {**local("Plan vencido", [99001] * 4), "valid_until": "2000-12-17"}]}
    monkeypatch.setattr(agent, "transaction", lambda *args, **kwargs: nullcontext())
    monkeypatch.setattr(agent, "actor", lambda *args: None)
    monkeypatch.setattr(agent.Catalog, "programs", lambda *args: {"items": [{
        "name": "ADUANAS Y PROCESOS LOGÍSTICOS Y AUTOMATIZACIÓN", "schedule": "NOCTURNA",
        "authority": "declared", "program_id": 26,
    }]})
    monkeypatch.setattr(agent, "read_profile", lambda _c, _settings, program_id: card if program_id == 26 else None)
    native = [plan(749, a1)]
    if all_in_siie:
        native.extend([plan(750, a2), {**plan(751, [1374500]), "nombre": "Contado"}])
    client = SimpleNamespace(plans=lambda registration: native if registration == scope else [])
    options, unresolved = agent.quote_options(client, [(scope, label)], [])
    agent.apply_program_financial_labels(None, {}, [(scope, label)], options)
    answer = agent.quote_message(options, unresolved)
    assert "$1.447.000 COP" in answer
    assert ("$1.374.500 COP" in answer) is all_in_siie
    assert ("$1.460.000 COP" in answer) is all_in_siie
    assert "Plan vencido" not in answer
    assert len(options) == (3 if all_in_siie else 1)
    assert "Ficha del programa" not in answer
    assert ("Opción 2 ·" in answer) is all_in_siie
    parts = reply_delivery.plan(answer, {}, "whatsapp")
    assert any("Opción 1*" in part["text"] for part in parts)

    monkeypatch.setattr(agent, "accepted_quote", lambda _c, _s, _d, index: options[index - 1] if index else options)
    selection = agent.quote_selection(None, None, {}, "financiado")
    assert selection == ({"choice_unclear": True} if all_in_siie else {"choice": options[0], "index": 1})
    assert agent.quote_selection(None, None, {}, "Opción 1")["choice"]["plan"]["idPlan"] == 749
    assert agent.quote_selection(None, None, {}, "Elijo el Plan A1")["choice"] == options[0]
    assert options[0]["crm_plan"] == {"program_id": 26, "external_id": "Plan A1", "name": "Plan A1"}
    assert "Opción 1 · " + label + "*\nPlan A1" in answer
    assert options[0]["plan"] == native[0]
    if not all_in_siie:
        for reply in ("de contado", "Plan A2"):
            assert agent.quote_selection(None, None, {}, reply) == {"choice_unavailable": True}
    else:
        assert agent.quote_selection(None, None, {}, "Plan A2")["choice"]["plan"]["idPlan"] == 750
        assert agent.quote_selection(None, None, {}, "de contado")["choice"]["plan"]["idPlan"] == 751


@pytest.mark.parametrize("case", ["same_total", "changed_date", "two_ids", "two_cards", "incomplete_card"])
def test_card_plan_matching_requires_unique_compatible_financial_terms(case):
    rows = [{"concepto": "Abono", "valor": 100000, "fechaPago": "2026-12-17"},
            {"concepto": "Cuota", "valor": 400000, "fechaPago": "2027-03-08"}]
    native_plan = {"idPlan": 17, "nombre": "Financiado", "detalles": rows}
    local = {"mode": "financiado", "name": "Plan A1", "external_id": "A1", "total": 500000,
             "schedule": ((100000, "2026-12-17"), (400000, "2027-03-08"))}
    options, choices = [local], [{"plan": native_plan}]
    if case == "same_total":
        rows[0]["valor"], rows[1]["valor"] = 200000, 300000
    elif case == "changed_date":
        rows[1]["fechaPago"] = "2027-04-08"
    elif case == "two_ids":
        choices.append({"plan": {**native_plan, "idPlan": 18}})
    elif case == "two_cards":
        options.append({**local, "name": "Plan A2", "external_id": "A2"})
    else:
        local["schedule"] = ((None, "2026-12-17"), (400000, "2027-03-08"))
    assert agent.match_card_options(26, options, choices) == options
    assert all("crm_plan" not in choice for choice in choices)


def test_ordinary_cash_choice_preserves_the_siie_id_without_inventing_a_schedule(monkeypatch):
    scope = {"idOferta": 1191, "idPeriodo": 129}
    raw = {"idPlan": "749", "nombrePlan": "Plan B1: G-2 FS 2026", "valorOrdinario": 1374500,
           "cronograma": [
               {"concepto": "ABONO INICIAL", "valor": 688000, "fechaPago": "2026-12-17T00:00:00"},
               {"concepto": "CUOTA 1", "valor": 253000, "fechaPago": "2027-03-08T00:00:00"},
           ]}
    siie_plan = plan(raw)
    assert siie_plan["valorOrdinario"] == 1374500
    assert [item["valor"] for item in siie_plan["detalles"]] == [688000, 253000]
    assert "valorOrdinario" not in plan({**raw, "valorOrdinario": True})
    label = "ADUANAS, PROCESOS LOGISTICOS Y AUTOMATIZACIÓN · NOCTURNA"
    options, unresolved = agent.quote_options(SimpleNamespace(plans=lambda _: [siie_plan]), [(scope, label)], [])
    monkeypatch.setattr(agent, "transaction", lambda *args, **kwargs: nullcontext())
    monkeypatch.setattr(agent, "actor", lambda *args: None)
    monkeypatch.setattr(agent.Catalog, "programs", lambda *args: {"items": [{
        "name": "ADUANAS Y PROCESOS LOGÍSTICOS Y AUTOMATIZACIÓN", "schedule": "NOCTURNA",
        "authority": "declared", "program_id": 26,
    }]})
    monkeypatch.setattr(agent, "read_profile", lambda *_: {"price_concept": "Primer semestre de contado",
                                                           "price_cop": 1374500})
    agent.apply_program_financial_labels(None, {}, [(scope, label)], options)
    quote = agent.quote_message(options, unresolved)
    assert quote.count("$1.374.500 COP") == 1
    assert "Contado · $1.374.500 COP" in quote and "consultaré el detalle del pago único" in quote
    assert "Opción 2 ·" in quote
    monkeypatch.setattr(agent, "accepted_quote", lambda _c, _s, _d, index: options[index - 1] if index else options)
    selection = agent.quote_selection(None, None, {}, "De contado")
    assert selection == {"choice": options[1], "index": 2}
    assert selection == agent.quote_selection(None, None, {}, "Opción 2")
    assert selection["choice"]["cash_request"] == {"idPlan": 749, "amount_cop": 1374500}
    assert "plan" not in selection["choice"]
    assert agent.resolve_cash_plan([siie_plan], selection["choice"]["cash_request"]) is None

    payable = plan({**raw, "cronograma": [
        {"concepto": "PAGO ÚNICO", "valor": 1374500, "fechaPago": "2026-12-17"},
    ]})
    assert agent.resolve_cash_plan([siie_plan, payable], selection["choice"]["cash_request"]) == payable
    options, _ = agent.quote_options(SimpleNamespace(plans=lambda _: [siie_plan, payable]), [(scope, label)], [])
    assert not agent.cash_catalog_references(options)
    assert agent.quote_selection(None, None, {}, "De contado")["choice"]["plan"] == payable


@pytest.mark.parametrize("case", ["accepted", "rejected_concept", "production", "changed_date"])
def test_customs_cash_uses_the_confirmed_deposit_date_in_test_only(source, flow, monkeypatch, caplog, case):
    client, calls, routes = source
    if case == "production":
        monkeypatch.setenv("SIIE_BASE_URL", "https://siieplus.online/SIIEWEBPLUS/")
        client = CommercialClient(siie_environment.current(), transport=client.transport)
    registration = {**ENGLISH, "idOferta": 1191}
    raw = {
        "idPlan": "749", "nombrePlan": "Plan B1: G-2 FS 2026", "valorOrdinario": 1374500,
        "cronograma": [
            {"concepto": "ABONO INICIAL", "valor": 688000,
             "fechaPago": "2026-12-18T00:00:00" if case == "changed_date" else "2026-12-17T00:00:00"},
            {"concepto": "1/3 CUOTA", "valor": 253000, "fechaPago": "2027-03-08T00:00:00"},
            {"concepto": "2/3 CUOTA", "valor": 253000, "fechaPago": "2027-04-12T00:00:00"},
            {"concepto": "3/3 CUOTA", "valor": 253000, "fechaPago": "2027-05-11T00:00:00"},
        ],
    }
    routes["Commercial/FinancialPlans.aspx"] = lambda _: (200, {
        "idProgramaOfrecido": "1191", "idPeriodo": "129", "planes": [raw],
    })
    options, unresolved = agent.quote_options(client, [(registration, "Aduanas")], [])
    assert unresolved == []
    assert options[0]["plan"] == plan(raw)
    if case in {"production", "changed_date"}:
        assert options[1]["cash_request"] == {"idPlan": 749, "amount_cop": 1374500}
        assert len(calls) == 1 and calls[0][0] == "GET"
        return

    detail = {"concepto": "MATRICULA", "fechaPago": "2026-12-17", "valor": 1374500}
    assert options[1]["plan"]["detalles"] == [detail]
    assert "17 de diciembre de 2026" in agent.quote_message(options, unresolved)
    # A quote delivered before this change can still be answered by modality.
    previous_cash_choice = {
        "registration": registration, "label": "Aduanas",
        "cash_request": {"idPlan": 749, "amount_cop": 1374500},
    }
    monkeypatch.setattr(agent, "accepted_quote",
                        lambda *args: [options[0], previous_cash_choice] if args[-1] is None else previous_cash_choice)
    intent = agent.quote_selection(None, None, {}, "De contado")
    routes["Commercial/AsignarPlan.aspx"] = lambda sent: (
        (422, {"code": "concepto_incompatible"}) if case == "rejected_concept"
        else (201, {"planes": [{**sent["plan"], "idPlanEstudiante": 901}]})
    )
    routes["Commercial/GenerarVolante.aspx"] = lambda _: (201, {
        "idVolante": 1911, "idDetallePlanEst": 211, "pdfUrl": "Commercial/VolantePdf.aspx",
        "valor": 1374500, "moneda": "COP",
    })
    routes["Commercial/VolantePdf.aspx"] = lambda _: (200, b"%PDF-1.7\n")
    monkeypatch.setattr(agent, "CommercialClient", lambda _: client)
    monkeypatch.setattr(agent, "actor", lambda *_: None)
    monkeypatch.setenv("SIIE_COMMERCIAL_TEST_API_TOKEN", "fixture-value-that-is-not-a-real-key")
    monkeypatch.setattr(agent.siie_chat_test, "require",
                        lambda *_: {"registration_ids": [registration["idInscripcion"]]})
    monkeypatch.setattr("app.institutional.siie_agent.store_verified_pdf",
                        lambda *args, **kwargs: {"media_id": "verified"})
    data = {"incoming": "cash-request"}
    response = agent.run(None, data, intent, lambda: None)
    assignment = next(body for _, path, body in calls if path == "Commercial/AsignarPlan.aspx")
    assert assignment == {
        "idEstudiante": registration["idEstudiante"], "idProgramaOfrecido": 1191,
        "plan": {"idPlan": 749, "detalles": [detail]},
    }
    last_route = calls[-1][1]
    if case == "accepted":
        assert last_route == "Commercial/VolantePdf.aspx"
        assert data["siie_document"]["media_id"] == "verified"
    else:
        assert last_route == "Commercial/AsignarPlan.aspx"
        assert "siie_document" not in data
        assert "El PDF del volante sigue pendiente" in response
        assert "Revisa que la inscripción" not in response
        assert "endpoint=Commercial/AsignarPlan.aspx status=422 provider_code=concepto_incompatible" in caplog.text
        agent.run(None, data, intent, lambda: None)
        assert sum(path == "Commercial/AsignarPlan.aspx" for _, path, _ in calls) == 1


@pytest.mark.parametrize("provider", ["financed_only", "cash_confirmed", "wrong_voucher_amount"])
def test_cash_selection_checks_siie_then_assigns_only_the_exact_confirmation(source, flow, monkeypatch, provider):
    client, calls, routes = source
    financed = {**PLAN, "valorOrdinario": 800000}
    cash = {**financed, "detalles": [{"concepto": "PAGO ÚNICO", "fechaPago": "2027-02-15", "valor": 800000}]}
    options, _ = agent.quote_options(SimpleNamespace(plans=lambda _: [financed]), [(ENGLISH, "Inglés")], [])
    choice = options[1]
    routes["Commercial/FinancialPlans.aspx"] = lambda _: (
        200, {"planes": [financed] if provider == "financed_only" else [financed, cash]},
    )
    routes["Commercial/AsignarPlan.aspx"] = lambda sent: (201, {"planes": [
        {**sent["plan"], "idPlanEstudiante": 901},
    ]})
    routes["Commercial/GenerarVolante.aspx"] = lambda _: (201, {
        "idVolante": 1911, "idDetallePlanEst": 211,
        "pdfUrl": "Commercial/VolantePdf.aspx", "valor": 410000 if provider == "wrong_voucher_amount" else 800000,
        "moneda": "COP",
    })
    routes["Commercial/VolantePdf.aspx"] = lambda _: (200, b"%PDF-1.7\n")
    monkeypatch.setattr(agent, "CommercialClient", lambda _: client)
    monkeypatch.setattr(agent, "actor", lambda *_: None)
    monkeypatch.setattr(agent, "accepted_quote", lambda *_: choice)
    monkeypatch.setattr("app.institutional.siie_agent.store_verified_pdf", lambda *args, **kw: {"media_id": "verified"})
    data = {"incoming": "cash-request"}
    response = agent.run(None, data, {"choice": choice, "index": 2}, lambda: None)
    assert data["siie_commercial_cash_choice"]["idPlan"] == PLAN["idPlan"]
    paths = [path for _, path, _ in calls]
    if provider == "financed_only":
        assert paths == ["Commercial/FinancialPlans.aspx"]
        assert "Registré tu elección de contado" in response
        assert "siie_document" not in data
    else:
        assert calls[2][2]["plan"] == {"idPlan": PLAN["idPlan"], "detalles": cash["detalles"]}
        if provider == "cash_confirmed":
            assert paths[-1] == "Commercial/VolantePdf.aspx"
            assert data["siie_document"]["media_id"] == "verified"
        else:
            assert paths[-1] == "Commercial/GenerarVolante.aspx"
            assert "siie_document" not in data


@pytest.mark.parametrize("change", ["name", "id", "schedule"])
def test_assignment_rechecks_the_siie_plan_id_and_terms_without_relying_on_its_label(source, flow, change):
    _, calls, routes = source
    workflow, records = flow
    live = {**PLAN, "nombre": "Nombre cambiado en SIIE"}
    if change == "id":
        live["idPlan"] += 1
    elif change == "schedule":
        live["detalles"] = [{**PLAN["detalles"][0], "valor": 420000}, *PLAN["detalles"][1:]]
    routes["Commercial/FinancialPlans.aspx"] = lambda _: (200, {"planes": [live]})
    routes["Commercial/AsignarPlan.aspx"] = lambda sent: (
        201, {"planes": [{**live, "idPlanEstudiante": 901}]},
    )
    routes["Commercial/GenerarVolante.aspx"] = lambda sent: (
        201, {"idVolante": 1001, "idDetallePlanEst": 701, "pdfUrl": "Commercial/VolantePdf.aspx"},
    )
    if change == "name":
        receipt, _ = workflow.issue(ENGLISH, PLAN)
        assert receipt["idVolante"] == 1001
        assert calls[1][2]["plan"] == {"idPlan": 15, "detalles": PLAN["detalles"]}
        workflow.issue(ENGLISH, live)
        assert len(calls) == 3
    else:
        with pytest.raises(HTTPException, match="siie_commercial_quote_changed"):
            workflow.issue(ENGLISH, PLAN)
        assert [method for method, _, _ in calls] == ["GET"]
        assert not records


def test_refresh_uses_only_the_document_sent_after_test_activation(monkeypatch):
    declaration = ({"type": "CC", "number": "FIXTURE123"}, "document", None)
    monkeypatch.setattr(agent, "catalog_document", lambda *_: declaration)
    context = {"conversation": "chat", "siie_chat_test_generation": "activation"}

    def source(_c, sql, *params):
        assert "m.Sequence>activation.Sequence" in sql
        assert params == ("chat", "activation", "document", "document")
        return {"Matches": 1}

    monkeypatch.setattr(agent.db, "one", source)
    assert agent.test_financial_refresh(None, None, context, "Muéstrame todos los planes de pago") == declaration
    assert agent.test_financial_refresh(None, None, context, "quiero un volante") is None
    monkeypatch.setattr(agent.db, "one", lambda *_: {"Matches": 0})
    assert agent.test_financial_refresh(None, None, context, "Muéstrame todos los planes") is None


def test_test_audio_can_request_a_voucher_from_the_document_already_in_chat(monkeypatch):
    declaration = ({"type": "CC", "number": "FIXTURE123"}, "document", None)
    monkeypatch.setattr(agent, "enabled", lambda _: True)
    monkeypatch.setattr(agent, "catalog_document", lambda *_: declaration)
    monkeypatch.setattr(agent, "document_binding", lambda *_: "same-document")
    context = {"conversation": "chat", "siie_chat_test_generation": "activation"}
    spoken = {"audio_transcribed": True, "siie_request_body": "¿Me puedes enviar el PDF de mi volante?"}
    pilot = {"search_test_catalog": True}
    monkeypatch.setattr(agent.db, "one", lambda *_: {"Matches": 1})
    assert agent._request(None, None, context, "[audio]", spoken, pilot) == {
        "declaration": declaration[0], "test_document": "same-document", "status_only": False,
        "next_installment": False,
    }
    monkeypatch.setattr(agent.db, "one", lambda *_: {"Matches": 0})
    assert agent._request(None, None, context, "[audio]", spoken, pilot) == {"document_required": "both"}


@pytest.mark.parametrize("body,expected", [
    ("Ya pagué la primera cuota, envíame mi volante", True),
    ("Envíame el volante de la siguiente cuota", True),
    ("Ya pagué, no me envíes el volante de la siguiente cuota", False),
])
def test_test_chat_requires_an_explicit_request_to_issue_the_next_voucher(monkeypatch, body, expected):
    monkeypatch.setattr(agent, "enabled", lambda _: True)
    monkeypatch.setattr(agent, "enabled", lambda _: True)
    monkeypatch.setattr(agent, "test_financial_refresh", lambda *a, **kw: ({"type": "CC", "number": "FIXTURE42"}, "doc", None))
    monkeypatch.setattr(agent, "document_binding", lambda *_: "document")
    assert bool(agent._request(None, None, {}, body, {}, {"search_test_catalog": True}).get("next_voucher_requested")) is expected


@pytest.mark.parametrize("transcript", ["Opción 1", "Opción uno"])
def test_test_audio_plan_choice_requires_confirmation_by_text(monkeypatch, transcript):
    monkeypatch.setattr(agent, "enabled", lambda _: True)
    monkeypatch.setattr(agent, "accepted_quote", lambda *_: [{"plan": PLAN}])
    pilot = {"search_test_catalog": True}
    spoken = {"audio_transcribed": True, "siie_request_body": transcript}
    intent = agent._request(None, None, {}, "[audio]", spoken, pilot)
    assert intent == {"written_choice_required": True}
    assert agent._request(None, None, {}, "Opción 1", {}, pilot) == {"choice": {"plan": PLAN}, "index": 1}


def test_selection_uses_only_the_accepted_quote_for_this_chat(monkeypatch, source):
    client, _, _ = source
    monkeypatch.setenv("SIIE_COMMERCIAL_VOUCHERS_ENABLED", "true")
    monkeypatch.setenv("SIIE_COMMERCIAL_VOUCHER_PILOT_CHAT", "chat")
    data = {
        "integration": "account",
        "conversation": "chat",
        "identity": "sender",
        "epoch": 5,
        "incoming": "choice",
    }
    same_named_plan = {**PLAN, "nombre": "Plan B1: G-1 General 2026"}
    second = {"registration": TOURISM, "plan": same_named_plan, "label": "Turismo"}
    quote = {
        "epoch": 5,
        "response_parts": [{"id": "quote", "text": "Terms"},
                           {"id": "reminder", "text": agent.QUOTE_INSTRUCTIONS}],
        "siie_commercial_quote": {
            "environment": client.environment.document(),
            "choices": [
                {"registration": ENGLISH, "plan": same_named_plan, "label": "Inglés"},
                second,
            ],
        },
    }
    received_at = datetime(2026, 12, 14, 21, 47, tzinfo=timezone.utc)
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.executescript("""
        ATTACH ':memory:' AS crm;
        ATTACH ':memory:' AS crm_channels2;
        CREATE TABLE crm.Message (
            MessageId TEXT, ConversationId TEXT, Sequence INTEGER
        );
        CREATE TABLE crm_channels2.SendJob (InstitutionId TEXT, IntegrationId TEXT,
            MessageId TEXT, State TEXT);
        INSERT INTO crm.Message VALUES ('quote', 'chat', 1), ('choice', 'chat', 2);
        INSERT INTO crm.Message VALUES ('reminder', 'chat', 1);
        INSERT INTO crm_channels2.SendJob
            VALUES ('institution', 'account', 'quote', 'failed');
        INSERT INTO crm_channels2.SendJob
            VALUES ('institution', 'account', 'reminder', 'uncertain');
    """)
    monkeypatch.setattr(agent.db, "institution", lambda *_: "institution")

    def one(cursor, query, *args):
        if "ProviderOperation" in query:
            assert args[-2:] == (received_at - timedelta(minutes=30), received_at)
            return {"ResultMetadata": json.dumps(quote)}
        if query.startswith("SELECT CreatedAt"):
            return {"CreatedAt": received_at}
        return connection.execute(query, args).fetchone()

    monkeypatch.setattr(agent.db, "one", one)
    assert agent.request(None, None, data, "Plan C2", {}) == {"quote_required": True}
    connection.execute("UPDATE crm_channels2.SendJob SET State='delivered' WHERE MessageId='quote'")
    assert agent.request(None, None, data, "Elijo Plan C2", {}) == {
        "choice": second,
        "index": 2,
    }
    assert agent.request(None, None, data, "Sí, quiero el plan C2", {}) == {
        "choice": second,
        "index": 2,
    }
    for body in ("No quiero el plan C2", "¿Qué incluye el plan C2?", "Plan C1 y C2", "¿En cuotas?"):
        assert agent.request(None, None, data, body, {}) is None
    assert agent.request(None, None, data, "Elijo financiado", {}) == {"choice_unclear": True}
    assert agent.request(None, None, data, "Elijo Plan B1", {}) == {"choice_unclear": True}
    assert (
        agent.request(None, None, {**data, "conversation": "different"}, "Plan C2", {})
        is None
    )
    assert agent.request(None, None, {**data, "epoch": 6}, "Plan C2", {}) == {
        "quote_required": True
    }
    for body in ("Plan 2", "Opción 2", "2", "Escojo la opción 2, por favor"):
        assert agent.request(None, None, data, body, {}) == {"choice": second, "index": 2}
    assert agent.request(None, None, data, "Opción 3", {}) == {"choice_unclear": True}
    connection.execute(
        "UPDATE crm.Message SET ConversationId='other' WHERE MessageId='choice'"
    )
    assert agent.request(None, None, data, "Plan C2", {}) == {"quote_required": True}
    assert agent.request(None, None, data, "Opción 2", {}) is None
    connection.close()


def test_recover_selection_requires_the_failed_choice_and_its_program(monkeypatch):
    monkeypatch.setenv("SIIE_COMMERCIAL_VOUCHERS_ENABLED", "true")
    monkeypatch.delenv("SIIE_COMMERCIAL_VOUCHER_PILOT_CHAT", raising=False)
    selected, latest = str(uuid4()), str(uuid4())
    data = {
        "conversation": "chat",
        "identity": "sender",
        "integration": "account",
        "incoming": latest,
        "epoch": 7,
        "input_kind": "siie_commercial_resume",
    }
    prior = {"incoming": selected, "epoch": 5, "generated_text": agent.MISSING_QUOTE}
    choice = {
        "registration": ENGLISH,
        "label": "Proeficiencia en Inglés · Nocturna",
        "plan": PLAN,
    }
    monkeypatch.setattr(agent.db, "institution", lambda *_: "institution")

    def previous(c, query, *args):
        assert "LEFT JOIN crm_channels2.ProviderOperation" in query
        assert args[-2:] == ("chat", latest)
        return {
            "MessageId": selected,
            "Body": "Plan C1",
            "ResultMetadata": json.dumps(prior),
        }

    def verify(c, settings, value, index):
        assert (value["incoming"], value["epoch"], index) == (selected, 5, 1)
        return choice

    monkeypatch.setattr(agent.db, "one", previous)
    monkeypatch.setattr(agent, "accepted_quote", verify)
    assert agent.request(None, None, data, "EL DE INGLES", {}) == {
        "choice": choice,
        "index": 1,
        "recovered_selection": selected,
        "recovery_reply": "EL DE INGLES",
    }
    assert agent.recover_choice(None, None, data, "EL DE TURISMO") is None
    prior["generated_text"] = "Ya envié tu volante"
    assert agent.recover_choice(None, None, data, "EL DE INGLES") is None


def test_yes_resumes_only_a_delivered_voucher_confirmation(monkeypatch):
    monkeypatch.setenv("SIIE_COMMERCIAL_VOUCHERS_ENABLED", "true")
    monkeypatch.delenv("SIIE_COMMERCIAL_VOUCHER_PILOT_CHAT", raising=False)
    selected, latest, prompt = (str(uuid4()) for _ in range(3))
    data = {
        "conversation": "chat",
        "identity": "sender",
        "integration": "account",
        "incoming": latest,
        "epoch": 7,
    }
    prior = {
        "incoming": selected,
        "epoch": 7,
        "generated_text": "¿Deseas que solicite la generación de tu volante?",
        "response_parts": [{"id": prompt}],
    }
    choice = {"registration": ENGLISH, "label": "Inglés", "plan": PLAN}
    receipt = {"State": "read"}
    most_recent = {"MessageId": prompt}

    monkeypatch.setattr(agent.db, "institution", lambda *_: "institution")

    def one(cursor, query, *args):
        if "LEFT JOIN crm_channels2.ProviderOperation" in query:
            assert args[-4:] == ("account", "sender", "chat", latest)
            return {
                "MessageId": selected,
                "Body": "Si quiero el plan C1",
                "ResultMetadata": json.dumps(prior),
            }
        if "TOP(1) previous.MessageId" in query:
            assert args == ("chat", latest)
            return most_recent
        assert "FROM crm_channels2.SendJob" in query
        assert args == ("institution", "account", prompt, latest)
        return receipt

    def accepted(c, settings, selection, index):
        assert (selection["incoming"], selection["epoch"], index) == (selected, 7, 1)
        return choice

    monkeypatch.setattr(agent.db, "one", one)
    monkeypatch.setattr(agent, "accepted_quote", accepted)
    assert agent.request(None, None, data, "Sí", {}) == {
        "choice": choice,
        "index": 1,
        "recovered_selection": selected,
        "recovery_reply": "Sí",
    }
    assert agent.request(None, None, {**data, "epoch": 8}, "Sí", {}) is None
    most_recent["MessageId"] = str(uuid4())
    assert agent.request(None, None, data, "Sí", {}) is None
    most_recent["MessageId"] = prompt
    receipt["State"] = "failed"
    assert agent.request(None, None, data, "Sí", {}) is None
    receipt["State"] = "read"
    prior["generated_text"] = "¿Te interesa conocer los plazos?"
    assert agent.request(None, None, data, "Sí", {}) is None


def test_signed_identity_corroborates_only_the_same_document_and_live_route():
    environment = {"base_url": "https://siieplus.online/SIIEWebPlus/"}
    declaration = {"type": "CC", "number": "0009991122"}
    verified = {**declaration, "number_status": "matched_siie"}
    event = {
        "event_type": "registration.created",
        "documento": declaration["number"],
        "persona": {"celular": "3005550123"},
    }
    receipt = {"private": {"event": event, "received_environment": environment}}
    assert agent.source_confirms_owner(
        receipt, {}, declaration, "+573005550123", environment
    )
    assert not agent.source_confirms_owner(
        receipt, verified, declaration, "+573005550124", environment
    )
    receipt["private"]["received_environment"] = None
    assert agent.source_confirms_owner(
        receipt, verified, declaration, "+573005550123", environment
    )
    assert not agent.source_confirms_owner(
        receipt, {}, declaration, "+573005550123", environment
    )
    receipt["private"]["received_environment"] = {
        "base_url": "https://siieplus.online/test/"
    }
    assert not agent.source_confirms_owner(
        receipt, verified, declaration, "+573005550123", environment
    )


def test_official_student_with_other_phone_does_not_confirm_ownership(
    monkeypatch, source
):
    client, _, _ = source
    environment = client.environment.document()
    evidence = {"existing_match": False, "route_phone": "+573005550123"}
    student = {"celular": "3005550124"}
    monkeypatch.setattr(
        agent.siie_api,
        "read",
        lambda *_: {
            "environment": environment,
            "data": {"estudiante": student},
        },
    )
    assert not agent.owner_matches(evidence, ENGLISH, environment)
    student["celular"] = "3005550123"
    assert agent.owner_matches(evidence, ENGLISH, environment)


def test_document_authorization_applies_only_to_the_pinned_test_registration(monkeypatch, chat_pilot):
    data, _, config, configure = chat_pilot
    config["allow_test_document"] = True
    configure()
    pilot = siie_chat_test.selected(data)
    data["siie_chat_test"] = pilot["tag"]
    evidence = {"existing_match": False, "route_phone": None}
    monkeypatch.setattr(siie_api, "read", lambda *_: pytest.fail("test pairing must not query a phone"))

    with siie_environment.chat_test(siie_chat_test.require(data)):
        test_environment = siie_environment.current().document()
        assert agent.owner_matches(evidence, ENGLISH, test_environment, pilot=pilot)
        assert not agent.owner_matches(evidence, ENGLISH, test_environment)
        assert not agent.owner_matches(evidence, {**ENGLISH, "idInscripcion": 800}, test_environment, pilot=pilot)
    assert not agent.owner_matches(evidence, ENGLISH, siie_environment.current().document(), pilot=pilot)
