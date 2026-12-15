"""Financial orientation on shared prompts and the actual worker, without payments."""

import json
from types import SimpleNamespace

import pytest

from app.institutional import financial_guidance as guide, grounded_replies as grounding
from app.institutional.cbn_profile import PAYMENT_POLICY, reviewed_sources
from app.modules.agents.conversation_style import instructions
from app.modules.ai.application.admissions_prompt import AdmissionsPolicy, assemble_prompt
from test_grounded_social_replies import test_message_worker_sends_generated_text_or_hands_off as run_worker


JOHNNY = "Gracias donde debo pagar este volante, se puede en cualquier banco? Y que debo hacer una vez que lo pague?"


def test_registered_preicfes_contact_is_guided_to_identity_before_payment():
    program = {"name": "PRE-ICFES CBN ALTA COMPETENCIA"}
    history = [{"direction": "incoming", "text": "Sí, yo me inscribí para estudiar los sábados en la tarde"}]
    for question in ("Voy a tomar la opción de financiado", "¿Me podrían enviar el volante de pago?",
                     "Quisiera que me colaboraran con las formas de pago para avanzar con mi proceso"):
        context = {"payment_guidance": {**guide.for_turn(question),
                   "preicfes_intake": guide.preicfes_intake_context(history, program, [])}}
        reply = guide.preicfes_intake_notice(context, question)
        assert "tipo y número de documento" in reply["text"]
        assert "mañana" not in reply["text"] and not reply["review"]
        assert guide.preicfes_intake_notice({**context, "siie_tool_context": {"flow_id": "verified"}}, question) is None
        assert guide.preicfes_intake_notice({**context, "siie_preparation_pending": True}, question) is None
        assert guide.preicfes_intake_notice(context, "Quiero un asesor para elegir financiado") is None
    assert guide.preicfes_intake_context(history, {"name": "Aduanas"}, []) == {}


def test_declared_document_without_matched_receipt_is_reviewed_without_repeating_data():
    program = {"name": "PRE ICFES SABADO G2"}
    history = [{"direction": "outgoing", "text": "¿Me confirmas el tipo y número de documento que usaste?"}]
    context = {"payment_guidance": {**guide.for_turn("TI 9900111222"),
               "preicfes_intake": guide.preicfes_intake_context(history, program, [])}}
    pending = guide.preicfes_intake_notice(context, "TI 9900111222")
    assert pending["review"] and "9900111222" not in pending["text"]
    missing_type = guide.preicfes_intake_notice(context, "9900111222")
    assert not missing_type["review"] and "sólo el tipo" in missing_type["text"]
    assert guide.preicfes_intake_notice({**context, "siie_document_declared": True}, "9900111222")["review"]
    assert "sólo el número" in guide.preicfes_intake_notice(context, "Cédula de ciudadanía")["text"]
    direct = guide.preicfes_intake_notice({}, "¿Me podrían enviar el volante de pago?")
    assert "tipo y número de documento" in direct["text"]


def test_worker_requests_preicfes_identity_without_calling_language_or_finance(monkeypatch):
    run_worker(monkeypatch, answer="Mañana te enviarán el volante", with_backup=False,
               with_projection=False, interrupted=False,
               payment_case=("Voy a tomar la opción de financiado", None),
               preicfes_intake={"declared_registration": True, "document_requested": False})


@pytest.mark.parametrize("voucher_request", [
    "Quisiera generar un volante de pago para el curso de pre-icfes",
    "Quisiera que me faciliten el volante de pago",
    "Buenos días. Ya realicé la inscripción. Deseo el volante de consignación",
])
def test_preicfes_voucher_conversation_advances_after_confirming_enrollment(voucher_request):
    program = {"name": "PRE-ICFES CBN"}
    history = [
        {"direction": "incoming", "text": voucher_request},
        {"direction": "outgoing", "text": "¿Ya habías diligenciado este formulario?"},
    ]
    context = {"payment_guidance": {"preicfes_intake": guide.preicfes_intake_context(history, program, [])}}
    for message in (voucher_request, "Ya hice la inscripción", "La consignación"):
        answer = guide.preicfes_intake_notice(context, message)
        assert answer and "tipo y número de documento" in answer["text"] and not answer["review"]
    for message in ("Todavía no me inscribí", "No quiero mi volante", "Hola"):
        assert guide.preicfes_intake_notice(context, message) is None
    assert guide.preicfes_intake_notice({**context, "siie_preparation_pending": True}, voucher_request) is None


@pytest.mark.parametrize("question,prior", [
    ("Envíame el volante de pago", ""),
    ("Sí", "¿Deseas que gestionemos tu volante de consignación para que puedas realizar el pago?"),
    ("Cédula de ciudadanía", "Indícame el tipo y número de documento para ayudarte con el volante."),
    ("9900111222", "Indícame el número de tu cédula para ayudarte con el volante."),
])
def test_other_program_voucher_has_service_guidance_even_after_a_document_prompt(question, prior):
    program = {"name": "Proeficiencia en Inglés"}
    history = [{"direction": "outgoing", "text": prior}]
    assert guide.other_program_voucher_context(question, history, program, [])
    assert not guide.other_program_voucher_context(question, history, {"name": "PRE-ICFES"}, [])
    assert not guide.other_program_voucher_context(question, history, None, [program, {"name": "PRE-ICFES"}])
    answer = guide.other_program_voucher_notice()
    assert "tesoreria@cbn.edu.co" in answer and "9900111222" not in answer


def test_document_without_a_voucher_question_keeps_normal_conversation():
    program = {"name": "Proeficiencia en Inglés"}
    assert not guide.other_program_voucher_context("9900111222", [], program, [])
    assert not guide.other_program_voucher_context("Envíame mi volante de PRE-ICFES", [], program, [])
    assert not guide.other_program_voucher_context("¿Dónde puedo pagar?", [], program, [])


@pytest.mark.parametrize("question", ["¿Cuál es el siguiente paso?", "¿Cómo puedo pagar?", "¿Qué hago ahora?"])
def test_commercial_payment_guidance_can_continue_a_declared_registration(question):
    program = {"name": "Proeficiencia en Inglés"}
    start = [{"direction": "incoming", "text": "Hola, ya me inscribí."}]
    assert guide.other_program_voucher_context(question, start, program, [])
    assert not guide.other_program_voucher_context(question, [], program, [])
    assert not guide.other_program_voucher_context(question, start + [
        {"direction": "incoming", "text": "No llené el formulario."}
    ], program, [])


def test_commercial_status_keeps_the_intent_through_document_confirmation():
    program = {"name": "Inglés Nocturno"}
    first = "¿Cómo va mi volante de Inglés?"
    assert guide.other_program_voucher_context(first, [], program, [])
    assert guide.other_program_voucher_status(first, [])
    prompt = [
        {
            "direction": "outgoing",
            "text": "Para consultar el estado de tu volante, dime el tipo de documento.",
        }
    ]
    assert guide.other_program_voucher_context("Cédula de ciudadanía", prompt, program, [])
    assert guide.other_program_voucher_status("Cédula de ciudadanía", prompt)
    assert not guide.other_program_voucher_status("Quiero mi volante de Inglés", prompt)
    assert not guide.other_program_voucher_context(first, [], {"name": "PRE-ICFES"}, [])


def test_worker_sends_other_program_voucher_guidance_without_inference_or_handoff(monkeypatch):
    run_worker(monkeypatch, answer=None, with_backup=False, with_projection=False,
               interrupted=False, payment_case=("9900111222", None), other_program_voucher=True)

@pytest.mark.parametrize("question", [
    JOHNNY,
    "¿En qué banco debo pagar?",
    "¿Dónde puedo consignar?",
    "¿Cómo pagar el volante?",
    "¿Qué debo hacer después de pagar?",
    "Después de pagar, ¿qué sigue?",
])
def test_procedural_questions_can_receive_orientation_without_a_payment_decision(question):
    assert guide.for_turn(question)["informational_only"] is True


@pytest.mark.parametrize("question", [
    "Ya pagué. ¿Dónde verifico mi pago?",
    "¿Me confirmas el pago? ¿En qué banco?",
    "Quiero hablar con una persona. ¿Dónde pago?",
    "Necesito un asesor humano para saber dónde pagar",
    "Quiero un reembolso. ¿En qué banco debo pagar?",
    "Quiero cambiar el plan y bajar las cuotas. ¿Dónde pago?",
    "¿Se aplicó mi pago?",
    "hola",
])
def test_actual_payment_verification_exceptions_and_human_requests_keep_review(question):
    assert guide.for_turn(question)["informational_only"] is False


def test_public_or_mixed_pending_requests_cannot_be_silently_downgraded_to_orientation():
    assert guide.for_turn(JOHNNY, public=True)["informational_only"] is False
    assert guide.for_turn(JOHNNY, reply_turn={"pending": [
        "Quiero que una persona verifique mi pago",
    ]})["informational_only"] is False
    assert guide.for_turn(JOHNNY, reply_turn={"pending": [12]})["informational_only"] is False
    assert guide.for_turn(JOHNNY + "x" * 6000)["informational_only"] is False


def test_verified_test_context_never_sends_the_customer_to_a_bank():
    context = {"payment_guidance": guide.for_turn(JOHNNY),
               "siie_tool_context": {"public": {"entorno": "test"}}}
    reply = guide.review_fallback(context)
    assert "SIIE Test" in reply and "no debes pagarlo" in reply
    assert "Davivienda" not in reply and "cuenta" not in reply


def test_unknown_environment_is_not_inferred_from_global_test_configuration(monkeypatch):
    monkeypatch.setenv("SIIE_BASE_URL", "https://siieplus.online/SIIEWebPlusTest/")
    reply = guide.review_fallback({"payment_guidance": guide.for_turn(JOHNNY)})
    assert "Si el volante" in reply and "está marcado como SIIE Test, no lo pagues" in reply
    assert "Davivienda" in reply and "Buenavista" in reply and "Las Olas" in reply
    assert "ya contiene los datos necesarios" in reply and "conserva el comprobante" in reply
    assert not any(v in reply for v in ("cuenta", "convenio", "NIT", "por confirmar"))
    assert not any(char.isdigit() for char in reply)


def test_real_context_uses_pending_message_strings_and_tracks_procedure_in_fingerprint(monkeypatch):
    monkeypatch.setattr(grounding, "setting", lambda *_: {"revision": 1, "document": {}})
    monkeypatch.setattr(grounding, "Catalog", lambda *_: SimpleNamespace(read_context=lambda *_: {"material": {}}))
    monkeypatch.setattr(grounding, "search", lambda *_args, **_kwargs: [])
    monkeypatch.setattr(grounding, "effective", lambda *_: {"shared": [], "conversation": []})
    monkeypatch.setattr(grounding, "rows", lambda *_: [])
    turn = {"pending": [JOHNNY], "can_wait": False}
    value = grounding.context(None, SimpleNamespace(), JOHNNY, reply_turn=turn)
    assert value["payment_guidance"]["informational_only"] is True
    assert json.loads(value["query"])["orientacion_financiera"] == value["payment_guidance"]
    assert "orientacion_financiera" in value["components"]
    mixed = grounding.context(None, SimpleNamespace(), JOHNNY,
                              reply_turn={"pending": [JOHNNY, "Quiero un reembolso"], "can_wait": False})
    assert mixed["payment_guidance"]["informational_only"] is False
    assert mixed["fingerprint"] != value["fingerprint"]


@pytest.mark.parametrize("base,expected", [
    ("https://siieplus.online/SIIEWebPlusTest/", "test"),
    ("https://siieplus.online/SIIEWEBPLUS/", "produccion"),
    ("https://siieplus.online/other-test/", "desconocido"),
])
def test_environment_comes_from_the_scoped_workflow(base, expected):
    assert guide.environment_name({"base_url": base}) == expected


@pytest.mark.parametrize("agent", ["Orientador institucional", "Especialista PRE-ICFES", "Especialista Turismo"])
def test_general_and_specialist_prompts_inherit_reviewed_bank_and_same_procedure(agent):
    messages = assemble_prompt(AdmissionsPolicy(system_prompt=agent), JOHNNY, {}, [], [], structured=True)
    assert PAYMENT_POLICY in messages[0]["content"]
    assert guide.POLICY in messages[0]["content"]
    assert "Davivienda" in instructions({"advisor_name": "Juan"})
    assert "no la derives sólo por mencionar pago" in messages[0]["content"]
    sources = reviewed_sources([])
    payment = next(v for v in sources if "pagos_y_tarifas_por_semestre" in v["title"])
    assert payment["id"]
    assert "owner_reviewed:2026-12-04" in json.dumps(payment)
    assert "sólo tarjeta débito o crédito" in payment["text"] and "impresora láser" in payment["text"]


@pytest.mark.parametrize("case", [
    (JOHNNY, None),
    (JOHNNY, "test"),
    ("Quiero hablar con un asesor humano. ¿Dónde pago?", None),
    ("Ya pagué, ¿pueden confirmar mi pago? ¿En qué banco?", None),
])
@pytest.mark.parametrize("backup", [False, "rejected"])
@pytest.mark.parametrize("interrupted", [False, True])
def test_real_worker_recovers_only_orientation_and_still_fences_human_history_changes(monkeypatch, case, backup, interrupted):
    run_worker(monkeypatch, answer=None, with_backup=backup, with_projection=False,
               interrupted=interrupted, payment_case=case)


@pytest.mark.parametrize("backup", [False, "rejected"])
def test_financial_orientation_does_not_override_a_permitted_wait(monkeypatch, backup):
    run_worker(monkeypatch, answer="__wait__", with_backup=backup, with_projection=False,
               interrupted=False, payment_case=(JOHNNY, None))


@pytest.mark.parametrize("action", ["enviar_volante", "elegir_financiado", "consultar_planes"])
@pytest.mark.parametrize("backup", [False, "rejected"])
def test_procedure_question_cannot_trigger_tools_even_when_the_model_requests_them(monkeypatch, action, backup):
    from app.institutional import siie_agent

    monkeypatch.setattr(siie_agent, "AgentFinance", lambda *_a, **_k: pytest.fail("Orientation must not execute tools"))
    run_worker(monkeypatch, answer="Te envío otro volante.", with_backup=backup, with_projection=False,
               interrupted=False, payment_case=(JOHNNY, None, action))


@pytest.mark.parametrize("backup", [False, "rejected"])
def test_verified_test_warning_overrides_generated_bank_instructions(monkeypatch, backup):
    run_worker(monkeypatch, answer="Puedes pagar ese volante en Davivienda.", with_backup=backup,
               with_projection=False, interrupted=False, payment_case=(JOHNNY, "test"))
