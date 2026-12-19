"""Agent tools on the real finance journal/HTTP adapter; synthetic data only."""

from contextlib import nullcontext
from copy import deepcopy
import json
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pglast import parse_sql

from app.institutional import siie_agent as agent, siie_preicfes as finance
from app.institutional import grounded_replies, whatsapp_gemini
from app.institutional.postgres_dialect import postgres_sql
from app.institutional.operations_policy import layout
from test_siie_environment_finance import env, pilot  # noqa: F401, F811


@pytest.fixture
def tool(pilot):  # noqa: F811
    p = pilot
    p.service.scope = {"flow_id": p.id}
    p.service.data = {"incoming": p.choice}
    p.command("binding")
    p.service.query(p.id, "plans")
    return p


@pytest.mark.parametrize("mode", ["CONTADO", "FINANCIADO"])
def test_agent_chooses_assigns_emits_and_downloads_without_registration_or_payment(
    tool, mode
):
    p = tool
    if mode == "FINANCIADO":
        p.quote.update(
            mode=mode,
            amountCop=880000,
            installments=[
                {
                    "concept": "ABONO INICIAL",
                    "amountCop": 220000,
                    "dueDate": "2026-12-15",
                },
                *[
                    {
                        "concept": f"{i}/3 CUOTA",
                        "amountCop": 220000,
                        "dueDate": f"2027-0{i + 1}-10",
                    }
                    for i in range(1, 4)
                ],
            ],
        )
        p.assignment["plan"].update(
            mode=mode,
            installments=[
                {"installmentId": 401 + i, **v}
                for i, v in enumerate(p.quote["installments"])
            ],
        )
        p.order["amountCop"] = 220000
        p.service.query(p.id, "plans")
    action = "elegir_financiado" if mode == "FINANCIADO" else "elegir_contado"
    text = "Voy a tomar la opción de financiado" if mode == "FINANCIADO" else "Elijo contado"
    chosen = agent.invoke(p.service, action, text)
    assert "SIIE confirmó" in chosen["text"]
    first = agent.invoke(p.service, "enviar_volante", "Mi volante")
    second = agent.invoke(p.service, "enviar_volante", "Mi volante")
    assert first["pdf"] == second["pdf"] == p.pdf
    assert first["order"]["idVolante"] == 501
    assert p.calls.count(("POST", "Plan.aspx")) == 1
    assert p.calls.count(("POST", "Volante.aspx")) == 1
    assert not any(
        name
        in {
            "Inscripcion.aspx",
            "AspiranteRegistro.aspx",
            "Pago.aspx",
            "PagoEstado.aspx",
        }
        and verb == "POST"
        for verb, name in p.calls
    )


def test_rejected_order_does_not_automatically_repeat_post(tool):
    p = tool
    agent.invoke(p.service, "elegir_contado", "Elijo contado")
    p.fail["order_rejected"] = True
    for _ in range(2):
        with pytest.raises(HTTPException):
            agent.invoke(p.service, "enviar_volante", "Mi volante")
    assert p.calls.count(("POST", "Volante.aspx")) == 1


def test_uncertain_assignment_queries_original_instead_of_posting_again(tool):
    p = tool
    p.fail["assign"] = True
    with pytest.raises(HTTPException, match="pending_reconciliation"):
        agent.invoke(p.service, "elegir_contado", "Elijo contado")
    agent.invoke(p.service, "enviar_volante", "Mi volante")
    assert p.calls.count(("POST", "Plan.aspx")) == 1
    assert ("GET", "ConsultaOperacion.aspx") in p.calls


def test_unknown_operation_stays_pending_without_any_new_write(tool):
    p = tool
    p.fail["assign"] = True
    with pytest.raises(HTTPException):
        agent.invoke(p.service, "elegir_contado", "Elijo contado")
    before = deepcopy(p.store["sf", p.id]["private"]["pending"])
    p.fail["operation_missing"] = True
    with pytest.raises(HTTPException, match="operation_not_found"):
        agent.invoke(p.service, "enviar_volante", "Mi volante")
    assert p.store["sf", p.id]["private"]["pending"] == before
    assert p.calls.count(("POST", "Plan.aspx")) == 1
    assert ("POST", "Volante.aspx") not in p.calls


def test_pdf_integrity_error_never_returns_a_document(tool):
    p = tool
    agent.invoke(p.service, "elegir_contado", "Elijo contado")
    p.fail["pdf"] = True
    with pytest.raises(HTTPException):
        agent.invoke(p.service, "enviar_volante", "Mi volante")


def test_write_switch_remains_mandatory_but_existing_pdf_can_be_read_with_it_off(tool):
    p = tool
    p.fail["writes"] = False
    with pytest.raises(HTTPException, match="writes_disabled"):
        agent.invoke(p.service, "elegir_contado", "Elijo contado")
    p.fail["writes"] = True
    agent.invoke(p.service, "elegir_contado", "Elijo contado")
    agent.invoke(p.service, "enviar_volante", "Mi volante")
    p.fail["writes"] = False
    assert agent.invoke(p.service, "enviar_volante", "Mi volante")["pdf"] == p.pdf


def test_existing_plan_cannot_be_changed_by_model_or_new_request(tool):
    agent.invoke(tool.service, "elegir_contado", "Elijo contado")
    with pytest.raises(HTTPException, match="existing_plan_review"):
        agent.invoke(tool.service, "elegir_financiado", "Elijo financiado")
    assert tool.calls.count(("POST", "Plan.aspx")) == 1


@pytest.mark.parametrize("mode,label", [("CONTADO", "cuota única de contado"), ("FINANCIADO", "abono inicial")])
def test_assignment_confirmation_names_the_selected_payment(mode, label):
    assert label in agent.assignment_question(mode)
    assert "primera cuota" not in agent.assignment_question(mode)


@pytest.mark.parametrize("body", ["Sí me gustaría pagar de contado", "Me gustaría pagar de contado", "Quiero pagar de contado"])
def test_natural_cash_choices_are_unambiguous(body):
    assert agent.explicit_mode(body, "CONTADO")
    assert not agent.explicit_mode(body + " si hay descuento", "CONTADO")


@pytest.mark.parametrize("text", ["Envíame el PDF de mi volante de contado", "Envíame mi volante de pago", "Genera el volante", "Por favor envíame el PDF del volante de pago", "Quiero el PDF", "¿Me podrían enviar el volante de pago?",
                                  "Solicitar mi volante", "Quiero mi volante", "Por favor me envía el volante"])
def test_clear_pdf_request_overrides_a_model_omission_only_with_verified_work(text):
    current = {"public": {"plan_asignado": "CONTADO"}}
    assert agent.forced_action(current, "[audio]", text) == "enviar_volante"
    assert agent.forced_action(None, "[audio]", text) is None
    assert agent.forced_action(current, "[audio]", text, orientation=True) is None


def test_natural_financing_choice_still_needs_an_authorized_automatic_flow():
    body = "Voy a tomar la opción de financiado"
    current = {"public": {"auto_issue_on_choice": True}}
    assert agent.explicit_mode(body, "FINANCIADO")
    assert agent.forced_action(current, body, body) == "elegir_financiado"
    assert agent.forced_action(None, body, body) is None
    for undecided in ("¿Voy a tomar la opción de financiado?", body + " si bajo el abono", '"' + body + '"'):
        assert agent.forced_action(current, undecided, undecided) is None


@pytest.mark.parametrize("text", ['"Envíame el PDF"', "La imagen dice envíame el PDF", "¿Dónde pago el volante?", "No me envíes el PDF", "Cuándo me envías el PDF", "Envíame el PDF de otro estudiante"])
def test_non_requests_do_not_force_a_financial_tool(text):
    assert agent.forced_action({"public": {}}, text, text) is None


def test_voice_pdf_request_uses_only_attributable_transcript_and_cannot_choose_a_plan():
    incoming = {"Body": "[audio]"}
    data = {"conversation": str(uuid4()), "incoming": str(uuid4())}
    cursor = SimpleNamespace(audio_history=lambda conversation, messages: [
        {**messages[0], "Body": "Envíame el PDF de mi volante", "body_origin": "automatic_audio_transcription"}])
    assert agent.tool_input(cursor, data, incoming, "enviar_volante") == "Envíame el PDF de mi volante"
    assert agent.tool_input(cursor, data, incoming, "elegir_contado") == "[audio]"
    assert agent.forced_action({"public": {"auto_issue_on_choice": True}}, "[audio]", "Elijo contado") is None
    cursor.audio_history = lambda conversation, messages: [{**messages[0], "Body": "Envíame el PDF", "body_origin": "image_ocr"}]
    assert agent.tool_input(cursor, data, incoming, "enviar_volante") == "[audio]"


@pytest.mark.parametrize("code", ["siie_finance_expired", "ai_processing_deadline", "siie_registration_writes_disabled"])
def test_local_preflight_error_is_retained_without_claiming_siie_rejected(caplog, code):
    from app.institutional.diagnostics import projection
    safe, text = agent.tool_failure(HTTPException(409, code), "enviar_volante")
    assert safe == code
    assert "confirmación válida de SIIE" not in text
    assert projection(json.dumps({"siie_tool_error_code": code}))["siie_tool_error_code"] == code
    assert code in caplog.text
    safe, _ = agent.tool_failure(HTTPException(502, "PRIVATE_RECEIVED_VALUE"), "enviar_volante")
    assert safe == "siie_finance_unavailable"
    assert "PRIVATE_RECEIVED_VALUE" not in caplog.text
    assert projection(json.dumps({"siie_tool_error_code": {"unexpected": "value"}}))["siie_tool_error_code"] is None


def test_expired_binding_requires_review_without_automatic_renewal(tool):
    tool.store["sf", tool.id]["private"]["binding"]["expiresAtUtc"] = (
        "2000-01-01T00:00:00Z"
    )
    with pytest.raises(HTTPException, match="siie_finance_expired"):
        agent.invoke(tool.service, "enviar_volante", "Mi volante")
    assert tool.calls.count(("POST", "Conversacion.aspx")) == 1


@pytest.mark.parametrize(
    "body",
    [
        "¿Cuánto cuesta financiado?",
        "No quiero financiado",
        "Si fuera financiado",
        "Contado o financiado",
        "Prefiero contado",
        "Mi volante",
    ],
)
def test_model_cannot_authorize_financing_without_explicit_choice(tool, body):
    assert (
        "elección expresa"
        in agent.invoke(tool.service, "elegir_financiado", body)["text"]
    )
    assert ("POST", "Plan.aspx") not in tool.calls


@pytest.mark.parametrize(
    "body", ["Elijo financiado", "Quiero financiado", "Prefiero a cuotas"]
)
def test_explicit_financing_vocabulary(body):
    assert agent.explicit_mode(body, "FINANCIADO")


@pytest.mark.parametrize("body,mode", [
    ("1", "CONTADO"), ("Opción 1", "CONTADO"), ("Elijo la opción 1", "CONTADO"),
    ("Plan A", "CONTADO"), ("2", "FINANCIADO"), ("opcion 2", "FINANCIADO"),
    ("Prefiero el plan B", "FINANCIADO"), ("la segunda opción", "FINANCIADO"),
])
def test_numbered_choices_are_proposals_only_for_an_authorized_automatic_flow(body, mode):
    assert agent.option_mode(body) == mode
    current = {"public": {"auto_issue_on_choice": True}}
    assert agent.forced_action(current, body, body) == (
        "elegir_contado" if mode == "CONTADO" else "elegir_financiado")
    assert agent.forced_action(None, body, body) is None
    assert agent.forced_action({"public": {}}, body, body) is None
    assert agent.forced_action(current, "[audio]", body) is None


@pytest.mark.parametrize("body", [
    "¿La opción 1?", "No quiero la opción 2", "1 o 2", "Si elijo 2", '"2"',
    "La imagen dice 2", "Quiero 2 si hay descuento", "12", "2027", "2 cuotas", "a", "b",
])
def test_ambiguous_numbers_questions_and_quoted_options_do_not_select_a_plan(body):
    assert agent.option_mode(body) is None


def test_payment_message_keeps_source_values_and_fixed_numbers_when_options_arrive_reversed():
    options = [{"mode": "FINANCIADO", "amountCop": 880000, "installments": [
        {"concept": "ABONO INICIAL", "amountCop": 220000, "dueDate": "2026-12-15"},
        {"concept": "CUOTA 1", "amountCop": 220000, "dueDate": "2027-02-10"}]},
        {"mode": "CONTADO", "amountCop": 800000, "installments": [
            {"concept": "MATRICULA", "amountCop": 800000, "dueDate": "2026-12-15"}]}]
    before = deepcopy(options)
    text = agent.payment_options_message(options, numbered=True)
    assert "1 · Pago de contado" in text and "2 · Plan financiado" in text
    assert text.index("1 · Pago de contado") < text.index("2 · Plan financiado")
    assert "$800.000 COP" in text and "$880.000 COP" in text
    assert "Abono inicial: $220.000 COP" in text and "Cuota 1: $220.000 COP" in text
    assert "15 de diciembre de 2026" in text and "10 de febrero de 2027" in text
    assert "16 de diciembre" not in text and "«1»" in text and "«2»" in text
    assert text.count("\n\n") == 1
    assert text.count("$800.000 COP") == 1
    assert options == before


@pytest.mark.parametrize("advertised,state,epoch,intervening,expected", [
    (["CONTADO", "FINANCIADO"], "read", 4, [], True),
    (["CONTADO", "FINANCIADO"], "read", 4, [("2", "incoming", "external", "live")], True),
    (["CONTADO", "FINANCIADO"], "read", 4, [("1", "incoming", "external", "live")], False),
    (["CONTADO", "FINANCIADO"], "read", 4, [("2", "incoming", "external", None)], False),
    (["CONTADO", "FINANCIADO"], "read", 4, [("Lo revisamos", "outgoing", "human", None)], False),
    ([], "read", 4, [], False), (["CONTADO"], "read", 4, [], False),
    (["CONTADO", "FINANCIADO"], "queued", 4, [], False),
    (["CONTADO", "FINANCIADO"], "read", 3, [], False),
])
def test_number_choice_requires_the_accepted_numbered_prompt_in_the_same_epoch(
    monkeypatch, advertised, state, epoch, intervening, expected
):
    from app.institutional import siie_records
    scope = {"flow_id": str(uuid4()), "public": {"auto_issue_on_choice": True}}
    data = {k: str(uuid4()) for k in ("incoming", "conversation", "integration", "identity")}
    data["epoch"] = 4
    settings = SimpleNamespace(ticket={"context": [[1, str(uuid4())]]})
    service = agent.AgentFinance(settings, scope, str(uuid4()), str(uuid4()), data, lambda: None)
    monkeypatch.setattr(service, "tx", lambda *a: nullcontext(object()))
    monkeypatch.setattr(service, "actor", lambda c: {})
    monkeypatch.setattr(finance, "flow", lambda *a: {"private": {
        "agent_permission": {"preparation_job": str(uuid4())}}})
    monkeypatch.setattr(siie_records, "get", lambda *a: {"private": {
        "ready_key": "ready-r0", "outputs": {"ready-r0": {
            "queue": str(uuid4()), "epoch": epoch, "numbered_modes": advertised}}}})
    seen = []
    monkeypatch.setattr(agent.db, "one", lambda c, q, *p: seen.append(q) or {
        "State": state, "QuoteSequence": 1, "ChoiceSequence": 3, "ChoiceBody": "Financiado",
    })
    rows = [dict(zip(("Body", "Direction", "ActorKind", "LiveMessage"), row, strict=True)) for row in intervening]
    monkeypatch.setattr(agent.db, "rows", lambda c, q, *p: seen.append(q) or rows)
    assert service.automatic_voucher_choice() is expected
    if seen:
        assert "DATEADD(minute,30" in seen[0]
        for sql in seen:
            parse_sql(postgres_sql(sql, layout()["tables"]).replace("%s", "NULL"))


def test_unadvertised_number_does_not_assign_even_when_the_model_selects_financing(tool):
    p = tool
    p.service.scope["public"] = {"auto_issue_on_choice": True}
    p.service.automatic_voucher_choice = lambda **kwargs: False
    result = agent.invoke(p.service, "elegir_financiado", "2")
    assert "opciones" in result["text"]
    assert ("POST", "Plan.aspx") not in p.calls and ("POST", "Volante.aspx") not in p.calls


def confirmation_fixture():
    from app.modules.agents.domain import digest

    scope = {
        "flow_id": str(uuid4()),
        "revision": 7,
        "public": {"plan_asignado": "FINANCIADO"},
    }
    message = str(uuid4())
    metadata = {
        "reply": message,
        "generated_text": agent.assignment_question("FINANCIADO"),
        "siie_tool_action": "elegir_financiado",
        "contextComponents": {"tramite_preicfes_verificado": digest(scope)},
        "epoch": 4,
    }
    row = {
        "MessageId": message,
        "Body": metadata["generated_text"],
        "Direction": "outgoing",
        "ActorKind": "bot",
        "State": "read",
        "Recent": 1,
        "ExternalId": "wamid.fixture",
        "ReplyTo": None,
        "ResultMetadata": json.dumps(metadata),
    }
    return scope, row, metadata


@pytest.mark.parametrize(
    "body",
    [
        "Sí",
        "Si por favor",
        "Sí, por favor",
        "Claro",
        "Dale.",
        "Si claro",
        "Sí, claro por favor",
        "Sí por supuesto",
    ],
)
def test_yes_to_same_accepted_tool_question_preserves_workflow_authority(body):
    scope, row, _ = confirmation_fixture()
    assert agent.confirmation_matches(row, scope, {"epoch": 4}, body)


@pytest.mark.parametrize(
    "change",
    [
        "flow",
        "revision",
        "mode",
        "epoch",
        "human",
        "queued",
        "old",
        "incoming",
        "unrelated_question",
        "missing_context",
        "different_quote",
        "untrusted_action",
        "other_reply",
        "untrusted_text",
    ],
)
def test_yes_cannot_confirm_a_different_or_unaccepted_question(change):
    scope, row, metadata = confirmation_fixture()
    data = {"epoch": 4}
    if change == "flow":
        scope["flow_id"] = str(uuid4())
    elif change == "revision":
        scope["revision"] += 1
    elif change == "mode":
        scope["public"]["plan_asignado"] = "CONTADO"
    elif change == "epoch":
        data["epoch"] += 1
    elif change == "human":
        row["ActorKind"] = "human"
    elif change == "queued":
        row["State"] = "queued"
    elif change == "old":
        row["Recent"] = 0
    elif change == "incoming":
        row["Direction"] = "incoming"
    elif change == "unrelated_question":
        row["Body"] = "¿Quieres otra carrera?"
    elif change == "missing_context":
        metadata.pop("contextComponents")
    elif change == "different_quote":
        row["ReplyTo"] = "wamid.another"
    elif change == "untrusted_action":
        metadata["siie_tool_action"] = "ninguna"
    elif change == "other_reply":
        metadata["reply"] = str(uuid4())
    elif change == "untrusted_text":
        metadata["generated_text"] = "Otra pregunta"
    row["ResultMetadata"] = json.dumps(metadata)
    assert not agent.confirmation_matches(row, scope, data, "Sí por favor")


@pytest.mark.parametrize(
    "body", ["No", "Sí, pero no lo envíes", "¿Sí?", "La imagen dice sí", '"Sí"']
)
def test_ambiguous_or_quoted_yes_does_not_authorize_pdf(body):
    scope, row, _ = confirmation_fixture()
    assert not agent.confirmation_matches(row, scope, {"epoch": 4}, body)


def test_accepted_clarification_can_be_confirmed_without_repeating_pdf_word():
    scope, row, metadata = confirmation_fixture()
    metadata.update(
        generated_text=agent.PDF_QUESTION, siie_tool_action="enviar_volante"
    )
    row.update(
        Body=agent.PDF_QUESTION,
        ReplyTo="wamid.fixture",
        ResultMetadata=json.dumps(metadata),
    )
    assert agent.confirmation_matches(row, scope, {"epoch": 4}, "Sí")


def test_real_finance_emits_once_after_bound_yes_and_rejects_unrelated_yes(
    tool, monkeypatch
):
    p = tool
    agent.invoke(p.service, "elegir_contado", "Elijo contado")
    scope, row, metadata = confirmation_fixture()
    scope["public"]["plan_asignado"] = "CONTADO"
    from app.modules.agents.domain import digest

    metadata.update(
        generated_text=agent.assignment_question("CONTADO"),
        siie_tool_action="elegir_contado",
    )
    metadata["contextComponents"]["tramite_preicfes_verificado"] = digest(scope)
    row.update(Body=metadata["generated_text"], ResultMetadata=json.dumps(metadata))
    monkeypatch.setattr(
        p.service,
        "pdf_confirmation",
        lambda body: agent.confirmation_matches(row, scope, {"epoch": 4}, body),
        raising=False,
    )
    row["ActorKind"] = "human"
    assert (
        agent.invoke(p.service, "enviar_volante", "Sí por favor")["text"]
        == agent.PDF_QUESTION
    )
    assert ("POST", "Volante.aspx") not in p.calls
    row["ActorKind"] = "bot"
    assert agent.invoke(p.service, "enviar_volante", "Sí por favor")["pdf"] == p.pdf
    assert agent.invoke(p.service, "enviar_volante", "Sí por favor")["pdf"] == p.pdf
    assert p.calls.count(("POST", "Volante.aspx")) == 1


def test_confirmation_query_checks_last_message_in_same_identity_account_and_is_portable(
    monkeypatch,
):
    scope, row, _ = confirmation_fixture()
    settings = SimpleNamespace(ticket={"context": [[1, str(uuid4())]]})
    data = {
        "integration": str(uuid4()),
        "identity": str(uuid4()),
        "incoming": str(uuid4()),
        "conversation": str(uuid4()),
        "epoch": 4,
    }
    service = agent.AgentFinance(
        settings, scope, str(uuid4()), str(uuid4()), data, lambda: None
    )
    seen, checks = [], []
    monkeypatch.setattr(service, "tx", lambda *a, **kw: nullcontext(object()))
    monkeypatch.setattr(service, "actor", lambda c: checks.append("actor"))
    monkeypatch.setattr(
        agent.db, "one", lambda c, q, *params: seen.append((q, params)) or row
    )
    assert service.pdf_confirmation("Sí por favor")
    assert checks == ["actor"]
    query, params = seen[0]
    assert "ORDER BY m.Sequence DESC" in query and "op.Status='confirmed'" in query
    assert "r.IdentityId=?" in query and "j.IdentityId=r.IdentityId" in query
    assert "incoming.Direction='incoming'" in query
    assert data["incoming"] in params and data["conversation"] in params
    parse_sql(postgres_sql(query, layout()["tables"]).replace("%s", "NULL"))
    monkeypatch.setattr(
        service,
        "actor",
        lambda _: (_ for _ in ()).throw(HTTPException(409, "contact_opted_out")),
    )
    with pytest.raises(HTTPException, match="contact_opted_out"):
        service.pdf_confirmation("Sí")
    assert len(seen) == 1


@pytest.mark.parametrize(
    "raw,current",
    [
        ({"siie_action": "pagar"}, {}),
        ({"siie_action": "enviar_volante", "decision": "responder"}, None),
        (
            {"siie_action": "enviar_volante", "decision": "revisar"},
            {"flow_id": "fixture"},
        ),
    ],
)
def test_model_has_no_arbitrary_or_ungranted_action(raw, current):
    with pytest.raises(ValueError):
        agent.requested(raw, current)


def test_scoped_tools_are_absent_from_normal_or_public_generation_schema():
    value = {"system": "fixture", "query": "{}"}
    assert (
        "siie_action"
        not in grounded_replies.request_body(value)["generationConfig"][
            "responseSchema"
        ]["properties"]
    )
    value["siie_tool_context"] = {"flow_id": "fixture"}
    assert grounded_replies.request_body(value)["generationConfig"]["responseSchema"][
        "properties"
    ]["siie_action"]["enum"] == list(agent.ACTIONS)


def test_grant_lookup_is_bounded_and_portable(monkeypatch):
    seen = []
    monkeypatch.setattr(agent.db, "rows", lambda c, q, *p: seen.append((q, p)) or [])
    agent.granted_flows(
        None, SimpleNamespace(ticket={"context": [[1, str(uuid4())]]}), str(uuid4())
    )
    sql = postgres_sql(seen[0][0], layout()["tables"])
    assert "LIMIT 2" in sql and "automation_enabled" in sql
    parse_sql(sql.replace("%s", "NULL"))
    assert len(seen[0][1]) == 2


@pytest.mark.parametrize(
    "failure",
    [
        "gemini_whatsapp_control_or_history_changed",
        "contact_opted_out",
        "account_paused_or_unverified",
    ],
)
def test_worker_tool_uses_same_human_optout_account_fences_before_source_io(
    monkeypatch, failure
):
    settings = SimpleNamespace(ticket={"context": [[1, str(uuid4())]]})
    cursor = SimpleNamespace(execute=lambda *_: SimpleNamespace(fetchone=lambda: (1,)))
    service = agent.AgentFinance(
        settings,
        {"flow_id": str(uuid4())},
        str(uuid4()),
        str(uuid4()),
        {"integration": str(uuid4())},
        lambda: None,
    )
    monkeypatch.setattr(
        whatsapp_gemini,
        "source",
        lambda *_: (_ for _ in ()).throw(HTTPException(409, failure)),
    )
    monkeypatch.setattr(service, "tx", lambda *a, **kw: nullcontext(cursor))
    monkeypatch.setattr(
        finance.source,
        "request",
        lambda *_a, **_k: pytest.fail("External IO must not run"),
    )
    with pytest.raises(HTTPException, match=failure):
        service.request("pdf", {}, {})


def test_lease_loss_stops_tools_before_source_io(monkeypatch):
    cursor = SimpleNamespace(execute=lambda *_: SimpleNamespace(fetchone=lambda: None))
    service = agent.AgentFinance(
        SimpleNamespace(ticket={"context": [[1, str(uuid4())]]}),
        {},
        str(uuid4()),
        str(uuid4()),
        {},
        lambda: None,
    )
    monkeypatch.setattr(service, "tx", lambda *a, **kw: nullcontext(cursor))
    with pytest.raises(HTTPException, match="claim_changed"):
        service.request("pdf", {}, {})


def test_grant_requires_recent_operator_and_is_bound_to_one_existing_workflow(
    tool, monkeypatch
):
    seen = []
    monkeypatch.setattr(
        finance,
        "authorize",
        lambda *a, **k: seen.append((a[-1], k)) or {"UserId": str(uuid4())},
    )
    monkeypatch.setattr(agent, "granted_flows", lambda *_: [])
    work = tool.service.read(tool.id)
    enabled = tool.service.agent_permission(
        tool.id,
        finance.AgentPermission(revision=work["revision"], enabled=True, reviewed=True),
    )
    assert enabled["agent_enabled"] is True
    assert seen == [("settings.webhooks.write", {"recent": True})]
    private = tool.store["sf", tool.id]["private"]
    assert private["agent_permission"]["sender"] == tool.proof
    assert private["agent_permission"]["environment"] == tool.env
    monkeypatch.setattr(agent, "granted_flows", lambda *_: [str(uuid4())])
    with pytest.raises(HTTPException, match="registration_ambiguous"):
        tool.service.agent_permission(
            tool.id,
            finance.AgentPermission(
                revision=enabled["revision"], enabled=True, reviewed=True
            ),
        )


def test_snapshot_exposes_quote_facts_without_legal_identity_or_source_ids(
    tool, monkeypatch
):
    private = tool.store["sf", tool.id]["private"]
    private["registration"].update(programName="PRE ICFES", periodLabel="2027-A")
    private["agent_permission"] = {
        "enabled": True,
        "sender": deepcopy(tool.proof),
        "environment": tool.env,
    }
    monkeypatch.setattr(agent, "granted_flows", lambda *_: [tool.id])
    data = {
        "channel": "whatsapp",
        "identity": tool.proof["identity_id"],
        "conversation": tool.proof["conversationId"],
        "integration": tool.proof["channelAccountId"],
    }
    current = agent.snapshot(None, tool.service.settings, data)
    serialized = json.dumps(current["public"])
    assert "FIXTURE123" not in serialized and tool.proof["waId"] not in serialized
    assert tool.id not in serialized and "idEstudiante" not in serialized
    with pytest.raises(HTTPException, match="sender_changed"):
        agent.snapshot(None, tool.service.settings, {**data, "identity": str(uuid4())})
    private["agent_permission"]["enabled"] = False
    with pytest.raises(HTTPException, match="permission_required"):
        agent.snapshot(None, tool.service.settings, data)


def test_repeated_document_is_not_queued_again_or_overwritten(monkeypatch):
    cursor = object()
    service = SimpleNamespace(
        tx=lambda *a, **k: nullcontext(cursor),
        actor=lambda c: None,
        settings=SimpleNamespace(),
        data={"conversation": str(uuid4()), "incoming": str(uuid4())},
    )
    monkeypatch.setattr(agent.db, "one", lambda *_: {"MessageId": str(uuid4())})
    monkeypatch.setattr(agent.db, "institution", lambda *_: str(uuid4()))
    from app.institutional import channel_media

    monkeypatch.setattr(
        channel_media,
        "quota",
        lambda *_: pytest.fail("Existing document is not a new upload"),
    )
    result = agent.store_pdf(
        service,
        {
            "flow_id": str(uuid4()),
            "order": {"orderId": str(uuid4()), "pdf": {"version": "a" * 64}},
        },
    )
    assert result == {"already_queued": True}


def test_fresh_explicit_copy_request_gets_its_own_attachment_without_overwriting_prior_send(monkeypatch, tmp_path):
    import hashlib
    from app.institutional import channel_media
    from app.modules.inbox.infrastructure import media_files as files
    inserted=[]
    c=SimpleNamespace(execute=lambda sql,*args: inserted.append(args))
    service=SimpleNamespace(tx=lambda *a,**k:nullcontext(c),actor=lambda _:None,guard=lambda:None,settings=SimpleNamespace(),
        data={k:str(uuid4()) for k in ("conversation","integration","identity","incoming")})
    content=b"%PDF-1.7\nfixture copy\n%%EOF"
    digest=hashlib.sha256(content).hexdigest()
    result={"flow_id":str(uuid4()),"order":{"orderId":str(uuid4()),"pdf":{"version":digest,"sha256":digest}},"pdf":content}
    looked_up=[]
    def existing(_c,_sql,*args):
        looked_up.append(args[-1])
        return {"MessageId":str(uuid4())} if len(looked_up)==1 else None
    monkeypatch.setattr(agent.db,"one",existing)
    monkeypatch.setattr(agent.db,"institution",lambda *_:"institution")
    monkeypatch.setattr(channel_media,"quota",lambda *_, **__:None)
    monkeypatch.setattr(channel_media,"mark_ready",lambda *_:None)
    monkeypatch.setattr(files,"path",lambda identity,suffix:tmp_path/(identity+suffix))
    monkeypatch.setattr(files,"inspect_file",lambda *_:{"hash":bytes.fromhex(digest),"mime":"application/pdf"})
    assert agent.store_pdf(service,result)=={"already_queued":True}
    service.data["incoming"]=str(uuid4())
    copied=agent.store_pdf(service,result)
    assert looked_up[0]!=copied["media_id"]==looked_up[1]
    assert len(inserted)==1 and copied["order_id"]==result["order"]["orderId"]


@pytest.mark.parametrize("available_bytes", [4_659_127, 576_938])
def test_verified_preicfes_pdf_reserves_its_actual_size(monkeypatch, tmp_path, available_bytes):
    import hashlib
    from app.institutional import channel_media
    from app.modules.inbox.infrastructure import media_files as files

    content = b"%PDF-1.7\n".ljust(576_939, b" ")
    digest = hashlib.sha256(content).hexdigest()
    reservations = []

    def execute(sql, *args):
        if sql.startswith("SELECT"):
            return SimpleNamespace(fetchone=lambda: (files.TOTAL_BYTES - available_bytes, 4_053_551, "250"))
        reservations.append(args[6])

    cursor = SimpleNamespace(execute=execute)
    data = {key: str(uuid4()) for key in ("conversation", "integration", "identity", "incoming")}
    result = {"flow_id": str(uuid4()), "pdf": content,
              "order": {"orderId": "166337", "pdf": {"version": digest, "sha256": digest}}}
    monkeypatch.setattr(agent.db, "one", lambda *_: None)
    monkeypatch.setattr(agent.db, "institution", lambda *_: "institution")
    monkeypatch.setattr(channel_media, "institution", lambda *_: "institution")
    monkeypatch.setattr(channel_media, "mark_ready", lambda *_: None)
    monkeypatch.setattr(files, "path", lambda identity, suffix: tmp_path / (identity + suffix))
    monkeypatch.setattr(files, "inspect_file", lambda *_: {"hash": bytes.fromhex(digest), "mime": "application/pdf"})
    service = SimpleNamespace(settings=None, data=data, tx=lambda *_: nullcontext(cursor),
                              actor=lambda _: None, guard=lambda: None)

    if available_bytes < len(content):
        with pytest.raises(agent.VoucherRetryableError, match="media_storage_quota") as failure:
            agent.store_pdf(service, result)
        assert failure.value.reference["order_id"] == "166337"
        assert not reservations
    else:
        attachment = agent.store_pdf(service, result)
        assert attachment["order_id"] == "166337"
        assert reservations == [len(content)]


@pytest.mark.parametrize("body,model_action,voice,followups,recovery", [
    ("Mi volante", "enviar_volante", False, False, None),
    ("Por favor me pueden regalar el volante de la siguiente cuota ?", "ninguna", False, False, None),
    ("Envíame el PDF de mi volante de contado", "ninguna", False, False, None),
    ("[audio]", "ninguna", True, False, None),
    ("Envíame el PDF", "ninguna", False, True, None),
    ("[audio]", "ninguna", "test", False, None),
    ("Envíame el PDF", "ninguna", False, True, "retry"),
    ("Envíame el PDF", "ninguna", False, True, "storage"),
    ("Envíame el PDF", "ninguna", False, True, "already_queued"),
    ("Envíame el PDF", "ninguna", False, True, "human"),
    ("Envíame el PDF", "ninguna", False, True, "exhausted"),
])
def test_real_reply_worker_uses_tool_result_and_queues_pdf_as_bot_then_human_fences_dispatch(
    monkeypatch, body, model_action, voice, followups, recovery,
):
    from app.institutional import channel_outbox, siie_commercial_agent, voice_transcripts

    operation, integration, conversation, identity, media, flow_id = [
        str(uuid4()) for _ in range(6)
    ]
    data = {
        "conversation": conversation,
        "identity": identity,
        "incoming": operation,
        "epoch": 4,
        "channel": "whatsapp",
    }
    state = {"revision": 1, "human": False, "finished": False}
    statements, queued, recorded, actions, authorized, attached = [], [], [], [], [], []
    transcriptions = []
    downloads, retry_waits, generations = [], [], []
    reference = {"flow_id": flow_id, "order_id": str(uuid4()), "version": "b" * 64}
    test_audio = voice == "test"
    if test_audio:
        data["siie_chat_test"] = "fixture-test-route"

    class Cursor:
        rowcount = 1

        def execute(self, *args):
            statements.append(args)
            if "ResultCode='siie_pdf_retry_wait'" in args[0]:
                data.update(json.loads(args[1]))
                retry_waits.append(args[2])
                parse_sql(postgres_sql(args[0], layout()["tables"]).replace("%s", "NULL"))
            return self

        def fetchone(self):
            return (1, 1)

    cursor = Cursor()
    interpreted = "Envíame el PDF de mi volante de contado" if voice else body
    cursor.audio_history = lambda conversation, values: [
        {**values[0], "Body": interpreted, "body_origin": "automatic_audio_transcription"}] if voice else values
    settings = SimpleNamespace(ticket={"context": [[1, str(uuid4())]]})
    monkeypatch.setattr(
        whatsapp_gemini, "transaction", lambda *_a, **_k: nullcontext(cursor)
    )

    def one(_c, sql, *_):
        if "SELECT ExternalId" in sql:
            return {"ExternalId": "wamid.fixture"}
        return (
            None
            if state["finished"]
            else {
                "OperationId": operation,
                "IntegrationId": integration,
                "ResultMetadata": json.dumps(data),
            }
        )

    monkeypatch.setattr(whatsapp_gemini, "one", one)
    monkeypatch.setattr(
        whatsapp_gemini, "setting", lambda *_: {"document": {"wait_seconds": 0}}
    )

    def source(*_):
        if state["human"]:
            raise HTTPException(409, "gemini_whatsapp_control_or_history_changed")
        return (
            {"IntegrationId": integration},
            {"Body": body, "Sequence": 3, "Epoch": 4},
            {"daily_tokens": 1000000, "daily_usd_micros": 1000000},
        )

    monkeypatch.setattr(whatsapp_gemini, "source", source)
    monkeypatch.setattr(whatsapp_gemini.reply_turns, "require_settled", lambda *_: None)
    monkeypatch.setattr(
        whatsapp_gemini.reply_turns, "supersede_queued", lambda *_: False
    )
    monkeypatch.setattr(whatsapp_gemini, "provider_account", lambda *_: ({}, None))
    config = {
        "max_tokens": 4000,
        "sales_memory_enabled": False,
        "input_usd_per_million": 0,
        "output_usd_per_million": 0,
    }
    secret = {"VersionNo": 1, "Nonce": b"", "Ciphertext": b""}
    binding = {
        "agent": "fixture",
        "binding": "fixture",
        "model": "gemini-test",
        "credential": str(uuid4()),
    }
    if test_audio:
        binding["provider"] = "groq"
    monkeypatch.setattr(
        whatsapp_gemini, "model_config", lambda *_: (config, secret, binding)
    )
    monkeypatch.setattr(
        whatsapp_gemini,
        "reply_context",
        lambda *_: {
            "system": "Fixture",
            "query": "{}",
            "fingerprint": str(state["revision"]),
            "components": {
                "base": "constant",
                "tramite_preicfes_verificado": str(state["revision"]),
            },
            "siie_tool_context": {"flow_id": flow_id, "public": {}},
            "siie_request_body": interpreted,
            **({"input_audio": {"raw": b"fixture", "mime": "audio/ogg", "id": media, "hash": "fixture", "voice": True},
                "audio_transcribed": bool(transcriptions)} if test_audio else {}),
        },
    )
    monkeypatch.setattr(
        whatsapp_gemini.language_resilience,
        "snapshot",
        lambda *_a, **_k: {"routes": [], "keys": {}},
    )
    monkeypatch.setattr(whatsapp_gemini, "unseal", lambda *_: "fixture")
    monkeypatch.setattr(whatsapp_gemini, "key", lambda *_: b"fixture")
    monkeypatch.setattr(whatsapp_gemini, "reserve_budget", lambda *_: None)
    monkeypatch.setattr(
        whatsapp_gemini.voice_audio,
        "generate",
        lambda *_a, **_k: pytest.fail("PDF must not be converted to voice"),
    )
    monkeypatch.setattr(
        agent, "AgentFinance", lambda *args: SimpleNamespace(guard=args[-1])
    )

    def document_outcome():
        return {
            "pdf": b"fixture-pdf",
            "text": "Volante confirmado por SIIE. Prueba: no realizar pagos.",
            "followups": ["Banco e impresión láser.", "Tarjetas sólo en sede."] if followups else [],
        }

    def temporary_error():
        return agent.VoucherRetryableError(
            HTTPException(502, "siie_finance_unavailable"),
            flow_id, {"orderId": reference["order_id"], "pdf": {"version": reference["version"]}},
        )

    def invoke(service, action, text):
        service.guard()
        actions.append((action, text))
        state["revision"] += 1
        service.guard()
        if recovery and recovery != "storage":
            raise temporary_error()
        return document_outcome()

    def resume(service, retry):
        service.guard()
        assert all(retry[key] == value for key, value in reference.items())
        downloads.append(retry["count"])
        if recovery == "exhausted":
            raise temporary_error()
        return document_outcome()

    monkeypatch.setattr(agent, "invoke", invoke)
    monkeypatch.setattr(agent, "resume_voucher_download", resume)
    def store_pdf(*_):
        if recovery == "already_queued":
            return {"already_queued": True}
        if recovery == "storage" and not downloads:
            raise agent.VoucherRetryableError(
                HTTPException(413, "media_storage_quota"),
                flow_id, {"orderId": reference["order_id"], "pdf": {"version": reference["version"]}},
            )
        return {"media_id": media, "flow_id": flow_id}

    monkeypatch.setattr(agent, "store_pdf", store_pdf)
    monkeypatch.setattr(agent, "attach", lambda *args: attached.append(args[4]) or media)
    monkeypatch.setattr(
        channel_outbox,
        "enqueue",
        lambda *args, **kw: queued.append((args[5], kw)) or str(uuid4()),
    )

    def finish(*args):
        recorded.append(args[5])
        state["finished"] = True
        return True

    monkeypatch.setattr(whatsapp_gemini, "finish", finish)

    if test_audio:
        def commercial_request(_cursor, _settings, _data, original, grounded):
            assert transcriptions == [interpreted]
            assert original == "[audio]" and grounded["siie_request_body"] == interpreted
            return {"pdf": True}

        def commercial_run(_settings, current, intent, guard):
            guard()
            assert intent == {"pdf": True}
            actions.append(("enviar_volante", interpreted))
            current["siie_document"] = {"media_id": media, "flow_id": flow_id, "commercial": True}
            return "Volante confirmado por SIIE. Prueba: no realizar pagos."

        monkeypatch.setattr(voice_transcripts, "save", lambda _c, _s, _d, _a, text, *_args, **_kw: transcriptions.append(text))
        monkeypatch.setattr(siie_commercial_agent, "request", commercial_request)
        monkeypatch.setattr(siie_commercial_agent, "run", commercial_run)
        monkeypatch.setattr(siie_commercial_agent, "authorize_dispatch", lambda *_: authorized.append(True))

    class Gateway:
        def __init__(self, *_):
            pass

        async def transcribe(self, model, mime, content):
            assert test_audio and mime == "audio/ogg" and content == b"fixture"
            return interpreted

        async def gemini_generation(self, model, body, before_attempt):
            generations.append(model)
            before_attempt()
            return {
                "candidates": [
                    {
                        "finishReason": "STOP",
                        "content": {
                            "parts": [
                                {
                                    "text": json.dumps(
                                        {
                                            "decision": "responder",
                                            "text": "Texto del modelo que no acredita envío.",
                                            "siie_action": model_action,
                                        }
                                    )
                                }
                            ]
                        },
                    }
                ]
            }

    worker = whatsapp_gemini.Worker(
        settings, Gateway, typing_transport=lambda *_a, **_k: None
    )
    if test_audio:
        assert worker.once()
        assert transcriptions == [interpreted] and not queued and not actions
    assert worker.once()
    if recovery:
        assert not queued and not recorded and retry_waits == [15]
        if recovery == "human":
            state["human"] = True
        if recovery == "exhausted":
            assert worker.once() and worker.once()
            assert retry_waits == [15, 45, 120] and not queued
        assert worker.once()
        assert len(generations) == 1 and len(actions) == 1
        if recovery == "exhausted":
            assert downloads == [1, 2, 3]
            assert recorded[-1]["siie_tool_error_code"] == "siie_finance_unavailable"
            assert len(queued) == 1 and "mediaId" not in queued[0][0] and not attached
            return
        if recovery in {"human", "already_queued"}:
            assert not queued and not attached and not worker.once()
            assert downloads == ([] if recovery == "human" else [1])
            return
        assert downloads == [1]
    assert actions == [("enviar_siguiente_cuota" if agent.next_voucher_request(interpreted) else "enviar_volante", interpreted)]
    assert len(queued) == (3 if followups else 1) and queued[0][0]["mediaId"] == media
    assert len(attached) == 1
    assert all("mediaId" not in payload for payload, _ in queued[1:])
    if followups:
        assert [payload["body"] for payload, _ in queued[1:]] == ["Banco e impresión láser.", "Tarjetas sólo en sede."]
        parts = recorded[-1]["response_parts"]
        assert [p["kind"] for p in parts] == ["document", "text", "text"]
        assert [p["index"] for p in parts] == [0, 1, 2] and all(p["total"] == 3 for p in parts)
        assert "Tarjetas sólo en sede." in recorded[-1]["generated_text"]
    assert "confirmado por SIIE" in queued[0][0]["body"]
    assert recorded[-1]["siie_document"]["media_id"] == media
    assert recorded[-1]["contextBinding"] == ("1" if test_audio else "2")
    assert not worker.once()
    monkeypatch.setattr(
        whatsapp_gemini, "one", lambda *_: {"ResultMetadata": json.dumps(recorded[-1])}
    )
    monkeypatch.setattr(agent, "authorize_dispatch", lambda *_: authorized.append(True))
    monkeypatch.setattr(
        whatsapp_gemini.voice_audio,
        "authorize_dispatch",
        lambda *_: pytest.fail("PDF has its own authorization"),
    )
    job = {
        "MessageId": recorded[-1]["reply"],
        "IdentityId": identity,
        "IntegrationId": integration,
    }
    payload = queued[0][0]
    whatsapp_gemini.dispatch_authorized(cursor, settings, job, payload)
    assert authorized == [True]
    state["human"] = True
    with pytest.raises(HTTPException, match="control_or_history_changed"):
        whatsapp_gemini.dispatch_authorized(cursor, settings, job, payload)
    assert authorized == [True]


@pytest.mark.parametrize("test", [True, False])
def test_real_voucher_includes_reviewed_payment_followups_only_outside_test(tool, test):
    from app.institutional.financial_guidance import CASH_MESSAGE, CARD_MESSAGE
    p = tool
    agent.invoke(p.service, "elegir_contado", "Contado")
    if not test:
        # Only render a synthetic confirmed result; no external production IO.
        p.service.read = lambda _: {"assignment": p.assignment, "order": p.order,
                                    "environment": {"base_url": "https://siieplus.online/SIIEWEBPLUS/"}}
        p.service.pdf = lambda _identity, **_kwargs: SimpleNamespace(body=p.pdf)
    result = agent.deliver_voucher(p.service, p.id, p.service.read(p.id))
    assert result["followups"] == ([] if test else [CASH_MESSAGE, CARD_MESSAGE])
    assert ("no realices pagos" in result["text"]) is test
    if not test:
        assert "Davivienda" in CASH_MESSAGE and "impresora láser" in CASH_MESSAGE
        assert "únicamente tarjetas débito o crédito" in CARD_MESSAGE


def test_resume_voucher_reads_same_order_without_financial_writes(tool):
    p = tool
    agent.invoke(p.service, "elegir_contado", "Contado")
    p.fail["pdf_unavailable"] = True
    with pytest.raises(agent.VoucherRetryableError) as failure:
        agent.invoke(p.service, "enviar_volante", "Mi volante")
    assert failure.value.reference == {
        "flow_id": p.id, "order_id": p.order["orderId"], "version": p.order["pdf"]["version"],
    }
    assert p.service.read(p.id)["order"]["orderId"] == p.order["orderId"]
    first_download = p.calls[-1]
    p.calls.clear()
    p.fail.update(pdf_unavailable=False, writes=False)
    retry = failure.value.reference
    for key, invalid in (("flow_id", str(uuid4())), ("order_id", str(uuid4())), ("version", "f" * 64)):
        with pytest.raises(HTTPException, match="siie_finance_pdf_order_changed"):
            agent.resume_voucher_download(p.service, {**retry, key: invalid})
    assert not p.calls
    result = agent.resume_voucher_download(p.service, retry)
    assert result["pdf"] == p.pdf and result["order"]["idVolante"] == p.order["idVolante"]
    assert p.calls == [first_download]


def test_pdf_read_rejects_a_different_stored_order_before_download(tool):
    p = tool
    agent.invoke(p.service, "elegir_contado", "Contado")
    agent.invoke(p.service, "enviar_volante", "Mi volante")
    p.calls.clear()
    with pytest.raises(HTTPException, match="siie_finance_pdf_order_changed"):
        p.service.pdf(p.id, expected_order=(str(uuid4()), p.order["pdf"]["version"]))
    assert not p.calls


def test_voucher_request_with_no_confirmed_plan_queues_options_without_assigning(monkeypatch):
    monkeypatch.setattr(agent.finance.source, "document_identity_enabled", lambda _: True)
    jobs = []
    service = SimpleNamespace(data={"incoming": str(uuid4())}, resolve_pending_voucher=lambda *_: None,
                              queue_quote_refresh=lambda: jobs.append("quote") or True)
    response = agent.deliver_voucher(service, "verified-flow", {"environment": {}})
    assert jobs == ["quote"] and "opciones vigentes" in response["text"]


@pytest.mark.parametrize("kind,status,detail,attempts", [
    ("pending_order", 502, "siie_finance_unavailable", 2),
    ("pdf", 502, "siie_finance_unavailable", 2),
    ("pending_order", 409, "siie_finance_assignment_not_confirmed", 1),
    ("order", 502, "siie_finance_unavailable", 1),
])
def test_ai_retries_only_transient_reads_with_a_fresh_guard(monkeypatch, kind, status, detail, attempts):
    checks, calls = [], []
    monkeypatch.setattr("time.sleep", lambda _: None)
    service = agent.AgentFinance(None, {}, "operation", "lease", {}, lambda: checks.append("guard"))
    monkeypatch.setattr(service, "tx", lambda: nullcontext(None))
    monkeypatch.setattr(service, "actor", lambda _: checks.append("actor"))

    def provider(_service, name, request, environment):
        calls.append((name, request, environment))
        if len(calls) == 1:
            raise HTTPException(status, detail)
        return {"state": "confirmed"}

    monkeypatch.setattr(agent.finance.Finance, "request", provider)
    if attempts == 2:
        assert service.request(kind, {"idInscripcion": 10}, {"base_url": "test"}) == {"state": "confirmed"}
    else:
        with pytest.raises(HTTPException, match=detail):
            service.request(kind, {"idInscripcion": 10}, {"base_url": "test"})
    assert calls == [(kind, {"idInscripcion": 10}, {"base_url": "test"})] * attempts
    assert checks == ["guard", "actor"] * attempts


@pytest.mark.parametrize("kind,media_ok,valid", [("document", True, True), (None, True, True),
                                                  ("text", False, True), ("text", True, False),
                                                  ("document", False, False)])
def test_pdf_group_authorizes_text_followups_without_duplicating_the_attachment(monkeypatch, kind, media_ok, valid):
    document = {"media_id": str(uuid4()), "flow_id": str(uuid4()), "order_id": str(uuid4()),
                "version": "fixture-v", "hash": "fixture-sha"}
    data = {"siie_document": document}
    payload = {"mediaId": document["media_id"]} if media_ok else {}
    monkeypatch.setattr(agent, "snapshot", lambda *a: {"flow_id": document["flow_id"]})
    monkeypatch.setattr(finance, "flow", lambda *a: {"private": {"order": {
        "orderId": document["order_id"], "pdf": {"version": document["version"], "sha256": document["hash"]}}}})
    if valid:
        agent.authorize_dispatch(None, None, data, payload, {"kind": kind})
    else:
        with pytest.raises(HTTPException, match="document_mismatch"):
            agent.authorize_dispatch(None, None, data, payload, {"kind": kind})
