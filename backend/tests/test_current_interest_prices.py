"""Campaign buttons must resolve reviewed prices without assigning enrollment."""
import json
from types import SimpleNamespace

import pytest

from app.institutional import agent_catalog, grounded_replies as replies
from app.modules.agents.skill_policy import for_turn, project_facts


def test_generic_first_step_in_campaign_is_not_a_preschool_program_reference():
    from app.institutional.sales_context import matches
    programs = [{"program_id": 1, "name": "ATENCION INTEGRAL A PRIMERA INFANCIA / PREESCOLAR", "schedule": "DIURNA"}]
    body = "Aprender algo nuevo puede ser el primer paso para ese proyecto que tienes en mente. Tu formación de interés es MASTERCLASS GASTRONOMIA."
    assert matches(programs, {}, body) == []
    assert matches(programs, {}, "Quiero conocer el primer semestre") == []
    assert matches(programs, {}, "Me interesa primera infancia") == programs
    assert matches(programs, {}, "Quiero preescolar") == programs


def test_a_later_shift_choice_focuses_the_latest_program():
    from app.institutional.sales_context import interest

    programs = [
        {"program_id": 17, "name": "Repostería y Pastelería", "schedule": "Diurna"},
        {"program_id": 11, "name": "Cocina Nacional e Internacional", "schedule": "Diurna"},
        {"program_id": 15, "name": "Cocina Nacional e Internacional", "schedule": "Nocturna"},
    ]
    messages = [
        ("incoming", "Hola, quiero información sobre Repostería y Pastelería"),
        ("incoming", "Quiero información sobre gastronomía nacional e internacional"),
        ("outgoing", "¿Prefieres la jornada diurna o nocturna?"),
        ("incoming", "Nocturna"),
        ("outgoing", "¿Te gustaría conocer las opciones de pago y financiación vigentes?"),
        ("incoming", "Sí"),
    ]
    history = [
        {"Direction": direction, "Body": body, "Sequence": n, "MessageId": str(n)}
        for n, (direction, body) in enumerate(messages, 1)
    ]
    result = interest(programs, {}, history)
    assert result["program_id"] == 15
    assert [p["program_id"] for p in result["candidates"]] == [15]
    assert result["academic_confirmation"] is False


def test_price_reply_uses_same_shift_amounts_only_after_comparing_current_fiches():
    from app.institutional.program_commercial import agent_facts, reviewed_price_reply

    programs = [
        {"program_id": 11, "name": "Cocina Nacional e Internacional", "schedule": "Diurna"},
        {"program_id": 15, "name": "Cocina Nacional e Internacional", "schedule": "Nocturna"},
    ]
    daytime = {
        "price_cop": 4796000,
        "price_concept": "Primer semestre",
        "price_valid_until": "2099-12-17",
        "financial_plans": [{
            "external_id": "day-plan", "initial_payment_cop": 1300000,
            "total_cost_cop": 5200000, "initial_payment_due_date": "2099-12-17",
            "installments": [
                {"number": n, "amount_cop": 1300000, "due_date": f"2100-0{n+2}-08"}
                for n in (1, 2, 3)
            ],
        }],
    }
    night = {**daytime, "financial_plans": [
        {**daytime["financial_plans"][0], "external_id": "same-night-plan"}
    ]}
    selected = {**programs[1], "commercial": agent_facts(night)}
    agent_catalog.mark_shared_shift_tariffs(programs, {11: daytime, 15: night}, [selected])
    material = {"selected": selected}
    prior = [{"direction": "outgoing",
              "text": "¿Te gustaría conocer las opciones de pago y financiación vigentes?"}]
    answer = reviewed_price_reply("Sii", prior, material)
    assert "$4.796.000" in answer and "$5.200.000" in answer
    assert "iguales en jornada diurna y nocturna" in answer
    assert reviewed_price_reply("Quiero mi volante de Cocina", prior, material) is None
    assert reviewed_price_reply("¿Cuánto cuesta el uniforme?", prior, material) is None
    changed = {**night, "price_cop": 4900000}
    other = {**programs[1], "commercial": agent_facts(changed)}
    agent_catalog.mark_shared_shift_tariffs(programs, {11: daytime, 15: changed}, [other])
    assert "shared_day_night_tariff" not in other
    combined = {**programs[0], "schedule": "DIURNA Y NOCTURNA · Presencial"}
    agent_catalog.mark_shared_shift_tariffs([combined], {11: daytime}, [combined])
    assert combined["shared_day_night_tariff"] is True


@pytest.mark.parametrize("customer,reset,expected", [
    ("cual es el valor", 0, 1),
    ("YA TERMINE", 0, 1),
    ("cual es el valor", 9, None),
    ("ahora quiero Software", 0, 2),
    ("quiero otro programa", 0, None),
])
def test_crm_interest_recovers_short_question_without_overriding_change_or_reset(monkeypatch, customer, reset, expected):
    from uuid import uuid4
    from app.institutional import sales_context, sales_contact, masterclass_interests, broadcast_conversation, sales_referrals, conversation_scope
    programs = [{"program_id": 1, "name": "PRE-ICFES CBN · Alta Competencia", "schedule": "G2", "school": "PRE-ICFES"},
                {"program_id": 2, "name": "Desarrollo de Software", "schedule": "Diurna", "school": "TIC"}]
    monkeypatch.setattr(sales_context, "catalog_data", lambda *_: (programs, {}))
    monkeypatch.setattr(sales_context, "history", lambda *_: [{"Direction": "incoming", "Body": customer, "Sequence": 10, "MessageId": str(uuid4())}])
    monkeypatch.setattr(sales_contact, "contact", lambda *_: {"Interests": programs[0]["name"]})
    monkeypatch.setattr(masterclass_interests, "orientation", lambda *_: None)
    monkeypatch.setattr(broadcast_conversation, "origin", lambda *_: None)
    monkeypatch.setattr(sales_referrals, "origin", lambda *_: None)
    monkeypatch.setattr(conversation_scope, "configure", lambda c, s: setattr(c, "context_cutoff", lambda _: reset))
    monkeypatch.setattr(sales_context, "resolve", lambda *a: {"binding": "server", "context": a[3]})
    c = SimpleNamespace(execute=lambda *_: SimpleNamespace(fetchval=lambda: 10))
    settings = SimpleNamespace()
    sales_context.configure(c, settings)
    guide = {"level": "guide", "state": "active", "enabled": True, "configuration": {"sales_routing_enabled": True}}
    selected = c.agent_commercial_resolution({"guide": guide}, {}, {}, "whatsapp", str(uuid4()))
    interest = selected.get("commercial_interest") or {}
    assert interest.get("program_id") == expected
    if expected == 1:
        assert interest["status"] == "crm_interest_context" and interest["academic_confirmation"] is False
        monkeypatch.setattr(replies, "setting", lambda *_: {"document": {}, "revision": 1})
        monkeypatch.setattr(replies, "search", lambda *_: [])
        monkeypatch.setattr(replies, "effective", lambda *_: {"shared": [], "conversation": []})
        monkeypatch.setattr(replies, "rows", lambda *_: [])
        def retrieve(_c, query, program):
            assert program == 1 and "PRE-ICFES" in query
            return {"material": {"selected_program": {"program_id": 1, "commercial": {
                "price_cop": 800000, "financial_plans": [{"initial_payment_cop": 220000, "total_cop": 880000}],
            }}}}
        monkeypatch.setattr(replies, "Catalog", lambda *_: SimpleNamespace(read_context=retrieve))
        selected["configuration"] = {}
        result = replies.context(None, settings, "cual es el valor", conversation="own", selection=selected)
        assert json.loads(result["query"])["catalogo"]["selected_program"]["commercial"]["price_cop"] == 800000


@pytest.mark.parametrize("current,old,question", [
    ("INGLÉS", "", "Ver plan de pagos"),
    ("INGLÉS", "", "Diurna"),
    ("COCINA NACIONAL E INTERNACIONAL", "INGLÉS", "Ver plan de pagos"),
])
def test_campaign_button_retrieves_current_candidate_family_not_old_advertisement(monkeypatch, current, old, question):
    programs = [{"program_id": i, "name": name, "schedule": schedule}
                for i, (name, schedule) in enumerate([
                    ("INGLÉS", "DIURNA"), ("INGLÉS", "NOCTURNA"),
                    ("COCINA NACIONAL E INTERNACIONAL", "DIURNA"),
                    ("COCINA NACIONAL E INTERNACIONAL", "NOCTURNA"),
                ], 1)]
    candidates = [p for p in programs if p["name"] == current]
    monkeypatch.setattr(replies, "setting", lambda *_: {"document": {}, "revision": 1})
    monkeypatch.setattr(replies, "search", lambda *_: [])
    monkeypatch.setattr(replies, "effective", lambda *_: {"shared": [], "conversation": []})
    monkeypatch.setattr(replies, "rows", lambda *_: list(reversed([
        {"Direction": "incoming", "Body": "Información " + old},
        {"Direction": "incoming", "Body": "Ver plan de pagos"},
        {"Direction": "incoming", "Body": question},
    ])))
    seen = []
    def retrieve(cursor, query, program):
        seen.append(query)
        assert program is None  # Retrieval does not invent a jornada assignment.
        found = agent_catalog.relevant_programs(programs, {}, query)
        assert found == candidates
        return {"material": {"queried_programs": [{**p, "commercial": {
            "price_cop": 1250000, "financial_plans": [{"initial_payment_cop": 440000}],
        }} for p in found]}}
    monkeypatch.setattr(replies, "Catalog", lambda *_: SimpleNamespace(read_context=retrieve))
    result = replies.context(SimpleNamespace(), SimpleNamespace(), question, conversation="own", selection={
        "configuration": {}, "commercial_interest": {"program_id": None, "candidates": candidates},
        "campaign_reply": {"program_hint": old, "sequence": 0},
    })
    payload = json.loads(result["query"])
    assert all(p["commercial"]["financial_plans"][0]["initial_payment_cop"] == 440000
               for p in payload["catalogo"]["queried_programs"])
    if old and old != current:
        assert old not in seen[0]
        assert old in result["query"]  # Original history is retained for continuity.


@pytest.mark.parametrize("public", [False, True])
def test_unresolved_campaign_fallback_and_public_isolation(monkeypatch, public):
    monkeypatch.setattr(replies, "setting", lambda *_: {"document": {}, "revision": 1})
    monkeypatch.setattr(replies, "search", lambda *_: [])
    monkeypatch.setattr(replies, "effective", lambda *_: {"shared": [], "conversation": []})
    queries = []
    def retrieve(_cursor, query, _program):
        queries.append(query)
        return {"material": {}}
    monkeypatch.setattr(replies, "Catalog", lambda *_: SimpleNamespace(read_context=retrieve))
    replies.context(SimpleNamespace(), SimpleNamespace(), "Precio", public=public, post="PRE-ICFES" if public else "",
                    selection={"configuration": {}, "campaign_reply": {"program_hint": "INGLÉS", "sequence": 0},
                               "commercial_interest": {"candidates": [{"name": "COCINA"}]} if public else {}})
    assert ("INGLÉS" in queries[0]) is (not public)
    assert "COCINA" not in queries[0]


@pytest.mark.parametrize("public,question", [
    (False, "¿Hay precio especial para hermanos?"),
    (False, "¿Mi hija y yo tenemos descuento si estudiamos juntas?"),
    (False, "¿Tienen tarifa familiar para padres e hijos?"),
    (False, "¿Qué valor especial manejan para cónyuges?"),
    (True, "¿Hay descuento para esposos?"),
])
def test_family_rate_uses_shared_guidance_instead_of_the_standard_tariff(monkeypatch, public, question):
    from app.institutional.cbn_profile import ADMISSIONS_LOCATION, FAMILY_RATE_POLICY
    from app.institutional.program_commercial import price_request

    monkeypatch.setattr(replies, "setting", lambda *_: {"document": {}, "revision": 1})
    monkeypatch.setattr(replies, "search", lambda *_: [])
    monkeypatch.setattr(replies, "effective", lambda *_: {"shared": [], "conversation": []})
    material = {"selected": {"name": "Cocina", "commercial": {
        "price_cop": 1200000, "price_concept": "Primer semestre",
    }}}
    monkeypatch.setattr(replies, "Catalog", lambda *_: SimpleNamespace(read_context=lambda *_: {"material": material}))
    result = replies.context(SimpleNamespace(), SimpleNamespace(), question, public=public,
                             selection={"configuration": {"instructions": "Orienta sobre Cocina."}})
    facts = json.loads(result["query"])["institucion_revisada"]["facts"]
    source = next(fact for fact in facts if fact["topic"] == "tarifa_especial_familiar")
    assert FAMILY_RATE_POLICY in result["system"]
    assert ADMISSIONS_LOCATION in source["text"] and "diligenciar el formulario" in source["text"]
    assert "reviewed_price_reply" not in result
    assert not price_request(question, [])
    assert price_request("¿Cuál es el precio del semestre para mi hijo?", [])


@pytest.mark.parametrize("answer,expected", [("Sí", True), ("Sí por favor", True), ("No", False),
                                             ("Gracias", False), ("Ahora quiero Turismo", False)])
def test_accepting_assistant_payment_offer_keeps_prices(answer, expected):
    history = [{"direction": "incoming", "text": "Conocer el programa"},
               {"direction": "outgoing", "text": "¿Quieres revisar las opciones de pago?"}]
    policy = for_turn(answer, history=history)
    assert policy["turn_plan"]["money_relevant"] is expected
    facts = project_facts({"commercial": {"financial_plans": [{"initial_payment_cop": 440000}]}}, policy)
    if expected:
        assert facts["commercial"]["financial_plans"][0]["initial_payment_cop"] == 440000
    assert for_turn(answer, history=history, public=True)["turn_plan"]["money_relevant"] is False


@pytest.mark.parametrize("second,expected", [
    ("¿Y en horarios de la tarde?", True),
    ("¿Cuáles son los requisitos?", True),
    ("No quiero saber los precios, sólo quiero conocer los horarios.", False),
])
def test_payment_acceptance_and_followup_stay_in_the_same_reply(monkeypatch, second, expected):
    history = [
        {"MessageId": "last", "Direction": "incoming", "Body": second},
        {"MessageId": "first", "Direction": "incoming", "Body": "Sii"},
        {"MessageId": "offer", "Direction": "outgoing",
         "Body": "¿Te gustaría conocer las opciones de pago y financiación para el primer semestre?"},
    ]
    material = {"selected": {
        "name": "Turismo", "schedule": "Diurna",
        "commercial": {"price_concept": "Primer semestre", "price_cop": 1860000,
                       "financial_plans": [{"initial_payment_cop": 490000, "total_cost_cop": 1960000,
                                            "installments": [{"amount_cop": 490000}],
                                            "conditions": "Fechas sujetas a cambio. Fuente: anotación interna."}]},
    }}
    monkeypatch.setattr(replies, "rows", lambda *_: history)
    monkeypatch.setattr(replies, "setting", lambda *_: {"document": {}, "revision": 1})
    monkeypatch.setattr(replies, "search", lambda *_: [])
    monkeypatch.setattr(replies, "effective", lambda *_: {"shared": [], "conversation": []})
    monkeypatch.setattr(replies, "Catalog", lambda *_: SimpleNamespace(read_context=lambda *_: {"material": material}))
    value = replies.context(SimpleNamespace(), SimpleNamespace(), second, conversation="thread", sequence=3,
                            reply_turn={"pending": ["Sii", second], "incoming_ids": ["first", "last"]})
    assert json.loads(value["query"])["mensajes_pendientes"] == ["Sii", second]
    assert "reviewed_price_reply" not in value
    assert bool(value.get("reviewed_price_followup")) is expected
    if expected:
        assert value["skill_policy"]["turn_plan"]["money_relevant"]
        assert "$1.860.000" in value["reviewed_price_followup"]
        assert "$490.000" in value["reviewed_price_followup"]
        assert "anotación interna" not in value["reviewed_price_followup"]
        assert "responde las demás preguntas" in value["system"]


def test_payment_rules_reach_general_and_specialists_without_inventing_bank_details():
    from app.institutional.cbn_profile import PAYMENT_POLICY, facts_for
    from app.modules.agents.conversation_style import instructions
    from app.modules.ai.application.admissions_prompt import INSTITUTIONAL_SAFETY
    assert PAYMENT_POLICY in instructions() and PAYMENT_POLICY in INSTITUTIONAL_SAFETY
    assert any(v["topic"] == "pagos_y_tarifas_por_semestre" for v in facts_for("Addi"))
    assert "no multipliques" in PAYMENT_POLICY and "PRE-ICFES" in PAYMENT_POLICY


@pytest.mark.parametrize("tourism_available", [True, False])
def test_comparison_combines_exact_program_facts_and_available_specialist_sources(monkeypatch, tourism_available):
    from app.institutional import sales_context, masterclass_interests, broadcast_conversation, sales_referrals, conversation_scope
    from app.institutional import institution_contacts, sales_contact
    from app.modules.ai.infrastructure.providers import AiError

    programs = [{"program_id": 7, "name": "Inglés", "schedule": "Diurna"},
                {"program_id": 8, "name": "Turismo", "schedule": "Diurna"}]
    question = "¿Cuánto cuestan Inglés y Turismo?"
    messages = [{"Direction": "incoming", "Body": question, "Sequence": 4, "MessageId": "query"}]
    monkeypatch.setattr(sales_context, "catalog_data", lambda *_: (programs, {}))
    monkeypatch.setattr(sales_context, "history", lambda *_: messages)
    monkeypatch.setattr(masterclass_interests, "orientation", lambda *_: None)
    monkeypatch.setattr(broadcast_conversation, "origin", lambda *_: None)
    monkeypatch.setattr(sales_referrals, "origin", lambda *_: None)
    monkeypatch.setattr(institution_contacts, "directory", lambda *_: {"items": []})
    monkeypatch.setattr(sales_contact, "personalization", lambda *_: None)
    monkeypatch.setattr(conversation_scope, "configure", lambda c, _: setattr(c, "context_cutoff", lambda _: 0))

    def resolver(agents, stages, assignment, scope, channel):
        assert assignment["mode"] == "automatic" and channel == "whatsapp"
        pid = scope["program_id"] if scope else None
        if pid == 8 and not tourism_available:
            raise AiError("agents_parent_or_agent_unavailable", 409)
        return {
            "agent_id": pid or "guide", "binding": str(pid),
            "configuration": {"document_ids": [pid] if pid else [],
                              "capabilities": ["program.read", "sources.read"],
                              "memories": ["knowledge"]},
        }

    monkeypatch.setattr(sales_context, "resolve", resolver)
    monkeypatch.setattr(replies, "setting", lambda *_: {"document": {}, "revision": 1})
    monkeypatch.setattr(replies, "effective", lambda *_: {"shared": [], "conversation": []})
    monkeypatch.setattr(replies, "rows", lambda *_: messages)
    seen = []

    def search(cursor, settings, query, scope, stage, allowed):
        seen.append((scope, allowed))
        return [{"id": f"source-{scope}", "title": f"Ficha {scope}"}] if allowed else []

    prices = {7: 1_250_000, 8: 1_450_000}

    def retrieve(cursor, query, program, *, queried_program_ids):
        assert program is None
        assert queried_program_ids == (7, 8)
        return {"material": {"queried_programs": [
            {**p, "commercial": {"price_cop": prices[p["program_id"]]}} for p in programs
        ]}}

    monkeypatch.setattr(replies, "search", search)
    monkeypatch.setattr(replies, "Catalog", lambda *_: SimpleNamespace(read_context=retrieve))
    c = SimpleNamespace(execute=lambda *_: SimpleNamespace(fetchval=lambda: 4))
    settings = SimpleNamespace()
    sales_context.configure(c, settings)
    guide = {"level": "guide", "state": "active", "enabled": True, "configuration": {"sales_routing_enabled": True}}
    selected = c.agent_commercial_resolution({"guide": guide}, {}, {"mode": "automatic"}, "whatsapp", "own")
    assert selected["agent_id"] == "guide" and not selected["commercial_interest"]["academic_confirmation"]

    reply = replies.context(c, settings, question, conversation="own", selection=selected)
    payload = json.loads(reply["query"])
    assert {p["program_id"]: p["commercial"]["price_cop"] for p in payload["catalogo"]["queried_programs"]} == prices
    assert seen == [(None, []), (7, [7]), (8, [8] if tourism_available else [])]
    assert [(v["program_id"], v["agent_id"]) for v in payload["fuentes_revisadas"]] == (
        [(7, 7), (8, 8)] if tourism_available else [(7, 7)]
    )


def test_owner_schedule_and_internships_supersede_old_counts_without_changing_english_or_pre():
    from app.institutional.cbn_profile import SCHEDULE_PRACTICE_POLICY, facts_for
    from app.modules.agents.conversation_style import instructions
    from app.modules.ai.application.admissions_prompt import INSTITUTIONAL_SAFETY
    assert SCHEDULE_PRACTICE_POLICY in instructions() and SCHEDULE_PRACTICE_POLICY in INSTITUTIONAL_SAFETY
    facts = {v["topic"]: v for v in facts_for("prácticas")}
    assert "más de 600" in facts["convenios"]["text"]
    assert "remuneradas" in facts["practicas"]["text"]
    assert "7:00 a. m. a 6:00 p. m." in SCHEDULE_PRACTICE_POLICY
    assert "No extrapoles" in SCHEDULE_PRACTICE_POLICY and "PRE-ICFES" in SCHEDULE_PRACTICE_POLICY
    assert "8 de cada 10 estudiantes aptos" in SCHEDULE_PRACTICE_POLICY
    assert "meritorias" in SCHEDULE_PRACTICE_POLICY and "no lo conviertas en 80 %" in SCHEDULE_PRACTICE_POLICY


def test_agent_preview_deduplicates_only_exact_shared_policies():
    from app.institutional.cbn_profile import PAYMENT_POLICY, SCHEDULE_PRACTICE_POLICY
    from app.modules.ai.application.admissions_prompt import AdmissionsPolicy, assemble_prompt
    messages = assemble_prompt(AdmissionsPolicy(system_prompt="Regla específica del especialista." + PAYMENT_POLICY + SCHEDULE_PRACTICE_POLICY),
                               "Ver plan de pagos", {}, [], [], max_chars=60000)
    assert messages[0]["content"].count(PAYMENT_POLICY) == 1
    assert messages[0]["content"].count(SCHEDULE_PRACTICE_POLICY) == 1
    assert "Regla específica del especialista." in messages[0]["content"]


@pytest.mark.parametrize("question", ["Ver plan de pagos", "[unsupported]"])
def test_conversation_preview_carries_server_candidates_without_fabricating_customer_history(monkeypatch, question):
    import asyncio
    from contextlib import nullcontext
    from uuid import uuid4
    from app.institutional import agents
    names = [{"name": "PROEFICIENCIA EN INGLES", "program_id": 1},
             {"name": "PROEFICIENCIA EN INGLES", "program_id": 2}]
    monkeypatch.setattr(agents, "resolve_conversation", lambda *_a, **_kw: {
        "assignment": {"revision": 1}, "context": None,
        "commercial_interest": {"program_id": None, "candidates": names},
        "ad_referral": {"authority": "signed_ad_referral_not_program_facts"},
        "agent_id": uuid4(), "version": 1})
    monkeypatch.setattr(agents, "rows", lambda *_: [{"Direction": "incoming", "Body": "Ver plan de pagos"}])
    captured = []
    async def simulate(request, **kw):
        captured.append((request, kw))
        return {}
    target = SimpleNamespace(transaction=lambda: nullcontext(None),
                             conversation_state=lambda *_: {"Epoch": 1}, simulate=simulate)
    body = SimpleNamespace(channel="whatsapp", revision=1, question=question, request_id=uuid4(),
                           call_provider=False, acknowledge_consumption=False)
    result = asyncio.run(agents.Agents.draft_conversation(target, str(uuid4()), body))
    request, kw = captured[0]
    assert request.program_id is None and request.history[0].content == "Ver plan de pagos"
    assert kw["conversation_binding"]["retrieval_names"] == [names[0]["name"]]
    if question == "[unsupported]":
        assert "No pidas reenviar toda la consulta" in kw["conversation_binding"]["transport_notice"]
    else:
        assert "transport_notice" not in kw["conversation_binding"]
    assert result["automatic_send"] is False
