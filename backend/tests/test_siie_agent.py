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
    text = "Elijo financiado" if mode == "FINANCIADO" else "Elijo contado"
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
        data={"conversation": str(uuid4())},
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


def test_real_reply_worker_uses_tool_result_and_queues_pdf_as_bot_then_human_fences_dispatch(
    monkeypatch,
):
    from app.institutional import channel_outbox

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
    statements, queued, recorded, actions, authorized = [], [], [], [], []

    class Cursor:
        rowcount = 1

        def execute(self, *args):
            statements.append(args)
            return self

        def fetchone(self):
            return (1, 1)

    cursor = Cursor()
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
            {"Body": "Mi volante", "Sequence": 3, "Epoch": 4},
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

    def invoke(service, action, text):
        service.guard()
        actions.append((action, text))
        state["revision"] += 1
        service.guard()
        return {
            "pdf": b"fixture-pdf",
            "text": "Volante confirmado por SIIE. Prueba: no realizar pagos.",
        }

    monkeypatch.setattr(agent, "invoke", invoke)
    monkeypatch.setattr(
        agent, "store_pdf", lambda *_: {"media_id": media, "flow_id": flow_id}
    )
    monkeypatch.setattr(agent, "attach", lambda *_: media)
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

    class Gateway:
        def __init__(self, *_):
            pass

        async def gemini_generation(self, model, body, before_attempt):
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
                                            "siie_action": "enviar_volante",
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
    assert worker.once()
    assert actions == [("enviar_volante", "Mi volante")]
    assert len(queued) == 1 and queued[0][0]["mediaId"] == media
    assert "confirmado por SIIE" in queued[0][0]["body"]
    assert recorded[-1]["siie_document"]["media_id"] == media
    assert recorded[-1]["contextBinding"] == "2"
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
