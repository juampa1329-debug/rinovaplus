"""A signed ad identifies catalogue facts; its copy never supplies prices."""

from types import SimpleNamespace

import pytest

from app.institutional import sales_context


def selection(monkeypatch, *, headline="Estudia Aduanas", body="", messages=None,
              mapping=None, reset=0, authority="signed_ad_referral_not_program_facts"):
    from app.institutional import (
        broadcast_conversation, conversation_scope, masterclass_interests,
        sales_contact, sales_referrals,
    )
    programs = [
        {"program_id": 1, "name": "ADUANAS Y PROCESOS LOGÍSTICOS Y AUTOMATIZACIÓN", "schedule": "NOCTURNA", "school": "LOGÍSTICA"},
        {"program_id": 2, "name": "PROEFICIENCIA EN INGLES", "schedule": "DIURNA", "school": "IDIOMAS"},
        {"program_id": 3, "name": "PROEFICIENCIA EN INGLES", "schedule": "NOCTURNA", "school": "IDIOMAS"},
        {"program_id": 4, "name": "LOGISTICA PORTUARIA Y MARITIMA", "schedule": "DIURNA", "school": "LOGÍSTICA"},
    ]
    profiles = {1: {"aliases": "Aduanas; Procesos Logísticos"},
                2: {"aliases": "Inglés"}, 3: {"aliases": "Inglés"},
                4: {"aliases": "Logística Portuaria; Logística"}}
    messages = messages or [{"Direction": "incoming", "Body": "¿Cuánto vale la matrícula y qué facilidades de pago hay?", "Sequence": 8, "MessageId": "latest"}]
    monkeypatch.setattr(sales_context, "catalog_data", lambda *_: (programs, profiles))
    monkeypatch.setattr(sales_context, "history", lambda *_: messages)
    monkeypatch.setattr(sales_context, "resolve", lambda *a: {"binding": "server", "context": a[3]})
    monkeypatch.setattr(sales_contact, "contact", lambda *_: {"Interests": ""})
    monkeypatch.setattr(masterclass_interests, "orientation", lambda *_: None)
    monkeypatch.setattr(broadcast_conversation, "origin", lambda *_: None)
    monkeypatch.setattr(conversation_scope, "configure", lambda c, _: setattr(c, "context_cutoff", lambda _: reset))
    monkeypatch.setattr(sales_referrals, "origin", lambda *_: {
        "source_id": "12345", "source_type": "ad", "headline": headline, "body": body,
        "program_id": mapping, "source_message_id": "ad-entry", "sequence": 1, "authority": authority,
    })
    cursor = SimpleNamespace(execute=lambda *_: SimpleNamespace(fetchval=lambda: 8))
    sales_context.configure(cursor, SimpleNamespace())
    guide = {"level": "guide", "state": "active", "enabled": True, "configuration": {"sales_routing_enabled": True}}
    return cursor.agent_commercial_resolution({"guide": guide}, {}, {}, "whatsapp", "thread")


def test_generic_ad_price_question_keeps_customs_catalogue(monkeypatch):
    result = selection(monkeypatch, body="Abono inventado de 99 pesos")
    assert result["context"]["program_id"] == 1
    interest = result["commercial_interest"]
    assert interest["status"] == "ad_catalogue_context"
    assert interest["academic_confirmation"] is False
    assert "99" not in str(interest)


def test_specific_ad_headline_wins_over_related_program_in_body(monkeypatch):
    result = selection(monkeypatch, body="Podrás trabajar en logística portuaria y marítima.")
    assert result["context"]["program_id"] == 1
    assert len(result["commercial_interest"]["candidates"]) == 1


def test_body_is_checked_when_ad_headline_is_generic(monkeypatch):
    result = selection(monkeypatch, headline="Construye tu futuro", body="Estudia Aduanas")
    assert result["context"]["program_id"] == 1


def test_general_school_ad_does_not_route_to_an_alias_but_customer_choice_does(monkeypatch):
    ad = {"headline": "Corporación Bolivariana del Norte", "body": "Escuelas de Salud, Tecnología, Logística, Gastronomía y Centro de Idiomas"}
    assert selection(monkeypatch, **ad)["context"] is None
    chosen = selection(monkeypatch, **ad, messages=[
        {"Direction": "incoming", "Body": "Quiero conocer Aduanas", "Sequence": 8, "MessageId": "latest"},
    ])
    assert chosen["context"]["program_id"] == 1


@pytest.mark.parametrize("text,expected", [("ahora quiero Inglés", None), ("quiero otro programa", None)])
def test_customer_change_or_clarification_wins_over_old_ad(monkeypatch, text, expected):
    result = selection(monkeypatch, messages=[{"Direction": "incoming", "Body": text, "Sequence": 8, "MessageId": "latest"}])
    assert (result["context"] or {}).get("program_id") == expected
    assert result["commercial_interest"]["status"] == "needs_clarification"


def test_preicfes_interest_survives_payment_followup_without_matching_aduanas():
    programs = [
        {"program_id": 1, "name": "ADUANAS Y PROCESOS LOGÍSTICOS Y AUTOMATIZACIÓN"},
        {"program_id": 2, "name": "PRE-ICFES CBN ALTA COMPETENCIA"},
    ]
    profiles = {1: {"aliases": "Aduanas; Procesos Logísticos"}}
    messages = ["Estoy interesada en preicfes", "Voy a tomar la opción de financiado",
                "Quisiera que me ayudarán colavorandome con las formas de pago para avanzar con mi proceso"]
    history = [{"Direction": "incoming", "Body": body, "Sequence": i, "MessageId": str(i)}
               for i, body in enumerate(messages, start=1)]
    assert sales_context.interest(programs, profiles, history)["program_id"] == 2
    assert not sales_context.matches(programs, profiles, messages[-1])
    assert sales_context.matches(programs, profiles, "Costos de Procesos Logísticos") == programs[:1]
    assert not sales_context.matches(programs, profiles, "¿Exigen resultados del ICFES?")


@pytest.mark.parametrize("headline,body", [
    ("Estudia en CBN", ""), ("", "Prácticas, formación y financiación"),
    ("Sé un profesional logístico", ""),
])
def test_generic_ad_words_cannot_invent_a_programme(monkeypatch, headline, body):
    assert selection(monkeypatch, headline=headline, body=body)["context"] is None


def test_two_programmes_in_ad_require_clarification(monkeypatch):
    result = selection(monkeypatch, headline="Aduanas e Inglés")
    assert result["context"] is None
    assert {p["program_id"] for p in result["commercial_interest"]["candidates"]} == {1, 2, 3}


def test_native_schedule_reply_refines_same_ad_family(monkeypatch):
    result = selection(monkeypatch, headline="Inglés", messages=[
        {"Direction": "incoming", "Body": "Jornada nocturna", "Sequence": 4, "MessageId": "schedule"},
        {"Direction": "incoming", "Body": "Si puedes confirmarme el valor", "Sequence": 8, "MessageId": "latest"},
    ])
    assert result["context"]["program_id"] == 3


def test_non_native_schedule_is_not_a_customer_choice(monkeypatch):
    result = selection(monkeypatch, headline="Inglés", messages=[
        {"Direction": "outgoing", "Body": "Jornada nocturna", "Sequence": 4, "MessageId": "bot"},
        {"Direction": "incoming", "Body": "precio", "Sequence": 8, "MessageId": "latest"},
    ])
    assert result["context"] is None


def test_admin_ad_mapping_keeps_precedence_over_ad_copy(monkeypatch):
    result = selection(monkeypatch, headline="Aduanas", mapping=3)
    assert result["context"]["program_id"] == 3
    assert result["commercial_interest"]["status"] == "ad_program_mapping"


@pytest.mark.parametrize("changes", [{"reset": 3}, {"authority": "untrusted"}, {"mapping": 999}])
def test_reset_untrusted_or_missing_mapped_program_does_not_restore_old_ad(monkeypatch, changes):
    assert selection(monkeypatch, **changes)["context"] is None


def test_weekdays_and_exceptions_reach_general_and_specialist_prompts():
    from app.institutional.cbn_profile import SCHEDULE_PRACTICE_POLICY
    from app.modules.agents.conversation_style import instructions
    from app.modules.ai.application.admissions_prompt import INSTITUTIONAL_SAFETY
    assert SCHEDULE_PRACTICE_POLICY in instructions()
    assert SCHEDULE_PRACTICE_POLICY in INSTITUTIONAL_SAFETY
    assert "lunes a viernes" in SCHEDULE_PRACTICE_POLICY
    assert "Inglés: martes y jueves" in SCHEDULE_PRACTICE_POLICY
    assert "Repostería: sábados" in SCHEDULE_PRACTICE_POLICY
    assert "teoría los sábados o entre semana" not in SCHEDULE_PRACTICE_POLICY
    assert "PRE-ICFES" in SCHEDULE_PRACTICE_POLICY


@pytest.mark.parametrize("commercial,state", [
    ({"price_cop": 1374500, "pending_confirmation": ["price_valid_from"]}, "amounts_available"),
    ({"price_cop": 0}, "amounts_available"),
    ({"financial_plans": [{"initial_payment_cop": 365000}]}, "amounts_available"),
    ({"financial_plans": [{"installments": [{"amount_cop": 253000}]}]}, "amounts_available"),
    ({"financial_plans": [{"conditions": "Por confirmar"}]}, "no_current_reviewed_amounts"),
    ({}, "no_current_reviewed_amounts"),
])
def test_prices_are_checked_before_missing_claim_even_with_pending_dates(commercial, state):
    from app.institutional.agent_catalog import verify_price_context
    value = verify_price_context({"program_id": 1, "name": "Aduanas", "commercial": commercial}, [])
    checked = value["programs"][0]
    assert value["performed"] is True and value["ad_copy_is_price_source"] is False
    assert checked["state"] == state
    assert checked["can_state_prices_missing"] is (state == "no_current_reviewed_amounts")


def test_price_check_distinguishes_unknown_paused_and_context_limit():
    from app.institutional.agent_catalog import verify_price_context
    assert verify_price_context(None, [])["state"] == "program_not_identified"
    checked = verify_price_context(None, [
        {"program_id": 1, "name": "Pausado", "available": False},
        {"program_id": 2, "name": "Omitido", "commercial_details_omitted": True},
    ])["programs"]
    assert [v["state"] for v in checked] == ["offering_unavailable", "focused_lookup_required"]
    assert all(v["can_state_prices_missing"] is False for v in checked)


def test_selected_price_check_is_not_overwritten_by_deduplicated_summary():
    from app.institutional.agent_catalog import verify_price_context
    selected = {"program_id": 1, "name": "Aduanas", "commercial": {"price_cop": 1374500}}
    result = verify_price_context(selected, [{"program_id": 1, "name": "Aduanas", "commercial_in_selected": True}])
    assert len(result["programs"]) == 1
    assert result["programs"][0]["state"] == "amounts_available"


def test_catalogue_price_check_reaches_generation_before_model(monkeypatch):
    import json
    from app.institutional import grounded_replies as replies
    monkeypatch.setattr(replies, "setting", lambda *_: {"document": {}, "revision": 1})
    monkeypatch.setattr(replies, "rows", lambda *_: [])
    monkeypatch.setattr(replies, "search", lambda *_: [])
    monkeypatch.setattr(replies, "effective", lambda *_: {"shared": [], "conversation": []})
    check = {"performed": True, "state": "checked", "programs": [{"state": "amounts_available"}]}
    monkeypatch.setattr(replies, "Catalog", lambda *_: SimpleNamespace(read_context=lambda *_: {"material": {"price_verification": check}}))
    value = replies.context(None, SimpleNamespace(), "Cuánto vale Aduanas", selection={"configuration": {}})
    assert json.loads(value["query"])["catalogo"]["price_verification"] == check
    assert replies.PRICE_VERIFICATION_RULES in value["system"]


def test_fresh_catalogue_read_checks_available_amounts_even_without_start_date(monkeypatch):
    import json
    from app.institutional import agent_catalog
    program = {"program_id": 1, "name": "Aduanas", "schedule": "NOCTURNA", "school": "Logística",
               "revision": 7, "authority": "declared_CRM_catalog"}
    catalog = agent_catalog.Catalog(SimpleNamespace(ticket={"context": [[1, "00000000-0000-0000-0000-000000000001"]]}))
    monkeypatch.setattr(catalog, "programs", lambda *_: {"items": [program], "has_more": False, "authority": "declared_CRM_catalog"})
    monkeypatch.setattr(agent_catalog, "rows", lambda *_: [{"Section": "program-commercial-1", "Document": json.dumps({
        "price_cop": 1374500, "price_concept": "Primer semestre", "price_valid_until": "2099-12-17",
    })}])
    value = catalog.read_context(None, "Cuánto vale Aduanas", None)["material"]
    checked = value["price_verification"]["programs"][0]
    assert checked["state"] == "amounts_available" and checked["cash_available"] is True
    assert checked["can_state_prices_missing"] is False
    assert "price_valid_from" in checked["pending_confirmation"]
    assert value["queried_programs"][0]["commercial"]["price_cop"] == 1374500
