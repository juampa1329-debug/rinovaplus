"""Real journal and HTTP contract, synthetic payment responses, no payment writes."""
import hashlib
import json
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4, uuid5

import httpx2 as httpx
import pytest
from fastapi import HTTPException

from app.institutional import siie_agent as agent, siie_preicfes as finance, siie_preicfes_client as client
from test_siie_environment_finance import env, pilot  # noqa: F401


@pytest.fixture
def financed(pilot, monkeypatch):  # noqa: F811
    p = pilot
    installments = [{"concept": "ABONO INICIAL" if i == 0 else f"{i}/3 CUOTA", "amountCop": 220000,
                     "dueDate": "2026-12-15" if i == 0 else f"2027-0{i+1}-10"} for i in range(4)]
    p.quote.update(mode="FINANCIADO", amountCop=880000, installments=installments)
    p.assignment["plan"].update(mode="FINANCIADO", installments=[{"installmentId": 401+i, **v} for i, v in enumerate(installments)])
    p.order["amountCop"] = 220000
    p.service.scope = {"flow_id": p.id}
    p.service.data = {"incoming": p.choice}
    p.command("binding")
    p.service.query(p.id, "plans")
    agent.invoke(p.service, "elegir_financiado", "Elijo financiado")
    agent.invoke(p.service, "enviar_volante", "Mi volante")
    p.orders, p.requests, p.payments = {p.order["orderId"]: deepcopy(p.order)}, {}, {}
    p.pdfs = {p.order["orderId"]: p.pdf}
    p.state = {"payment": "paid", "timeout": False, "missing": False}
    original_request = client.request

    def remote(request):
        name = request.url.path.rsplit("/", 1)[-1]
        p.calls.append((request.method, name))
        body = json.loads(request.content) if request.method == "POST" else dict(request.url.params)
        if name == "PagoEstado.aspx":
            current = p.orders[body["orderId"]]
            state = p.payments.get(body["orderId"], p.state["payment"])
            data = {"orderId": body["orderId"], "idVolante": current["idVolante"], "state": state,
                    "currency": "COP", "paymentConfirmed": state == "paid",
                    "verificationBasis": p.state.get("basis", "verified_non_void_receipts_with_exact_voucher_and_deposit_reference")}
        elif name == "Volante.aspx":
            assert body["assignmentId"] == p.assignment["assignmentId"]
            target = next(v for v in p.assignment["plan"]["installments"] if v["installmentId"] == body["installmentId"])
            order_id = str(uuid5(UUID(p.id), str(body["installmentId"])))
            pdf = b"%PDF-1.7\nsynthetic installment " + str(body["installmentId"]).encode() + b"\n%%EOF"
            sha = hashlib.sha256(pdf).hexdigest()
            data = {**p.order, "orderId": order_id, "idVolante": body["installmentId"]+500,
                    "installmentId": target["installmentId"], "amountCop": target["amountCop"],
                    "conversationId": body["conversationId"], "channelAccountId": body["channelAccountId"],
                    "pdf": {**p.order["pdf"], "sizeBytes": len(pdf), "sha256": sha, "version": sha}}
            p.orders[order_id], p.pdfs[order_id] = data, pdf
            p.requests[body["requestId"]] = data
            if p.state.get("rejected_after_effect"):
                return httpx.Response(409, json={"status": "error", "schemaVersion": 1, "code": "assignment_changed"})
            if p.state["timeout"]:
                p.state["timeout"] = False
                raise httpx.ReadTimeout("synthetic timeout after effect", request=request)
        elif name == "ConsultaOperacion.aspx":
            if "orderId" in body:
                data = {**p.orders[body["orderId"]], "conversationId": p.proof["conversationId"],
                        "channelAccountId": p.proof["channelAccountId"]}
                return httpx.Response(200, json={"status": "ok", "schemaVersion": 1, "data": data})
            if p.state["missing"]:
                return httpx.Response(404, json={"status": "error", "schemaVersion": 1, "code": "operation_not_found"})
            data = {"requestId": body["requestId"], "operation": "Volante", "state": "confirmed", "result": p.requests[body["requestId"]]}
        elif name == "VolantePdf.aspx":
            pdf = p.pdfs[body["orderId"]]
            sha = hashlib.sha256(pdf).hexdigest()
            return httpx.Response(200, content=pdf, headers={"Content-Type": "application/pdf", "Content-Length": str(len(pdf)),
                "Content-Disposition": "attachment; filename=test.pdf", "X-Content-SHA256": sha, "X-PDF-Version": sha})
        else:
            pytest.fail(name)
        return httpx.Response(200, json={"status": "ok", "schemaVersion": 1, "data": data})

    def request(kind, values, environment, **kwargs):
        if kind in {"payment", "order", "pdf", "operation", "existing_order"}:
            return p.real_request(kind, values, environment, transport=httpx.MockTransport(remote), **kwargs)
        return original_request(kind, values, environment, **kwargs)
    monkeypatch.setattr(client, "request", request)
    p.service.data["incoming"] = str(uuid4())
    return p


REQUEST = "Por favor me pueden regalar el volante de la siguiente cuota ?"


def test_paid_current_installment_advances_once_and_keeps_assignment_and_original(financed):
    p = financed
    first = agent.invoke(p.service, "enviar_siguiente_cuota", REQUEST)
    second = agent.invoke(p.service, "enviar_siguiente_cuota", REQUEST)
    assert first["pdf"] == second["pdf"] == p.pdfs[first["order"]["orderId"]]
    assert first["order"]["installmentId"] == 402 and first["order"]["amountCop"] == 220000
    assert "1/3 CUOTA" in first["text"] and "2027-02-10" in first["text"] and "abono inicial" not in first["text"]
    assert p.calls.count(("GET", "PagoEstado.aspx")) == 1
    assert p.calls.count(("POST", "Volante.aspx")) == 2  # initial + next, no repeat
    assert p.calls.count(("POST", "Plan.aspx")) == 1
    private = p.store["sf", p.id]["private"]
    assert private["order_history"][p.order["orderId"]]["payment"]["state"] == "paid"
    assert "payment" not in private  # Never carry the old payment onto the next quota.
    assert len([v for (kind, _), v in p.store.items() if kind == "sx" and v["private"]["kind"] == "order"]) == 2
    assert not any(method == "POST" and "Pago" in name for method, name in p.calls)


@pytest.mark.parametrize("basis", [
    "verified_non_void_receipt_details_with_unique_installment_and_voucher_link",
    "verified_non_void_receipt_with_exact_payment_option_and_date",
    "verified_non_void_receipts_with_exact_voucher_and_deposit_reference",
])
def test_each_documented_siie_payment_basis_can_advance_the_verified_order(financed, basis):
    p = financed
    p.state["basis"] = basis
    assert agent.invoke(p.service, "enviar_siguiente_cuota", REQUEST)["order"]["installmentId"] == 402
    assert p.calls.count(("GET", "PagoEstado.aspx")) == 1 and p.calls.count(("POST", "Volante.aspx")) == 2


@pytest.mark.parametrize("state", ["partial", "requires_review"])
def test_unconfirmed_payment_does_not_emit_even_when_customer_claims_paid(financed, state):
    p = financed
    p.state["payment"] = state
    result = agent.invoke(p.service, "enviar_siguiente_cuota", "Ya pagué, envíame el volante de la siguiente cuota")
    assert "pdf" not in result and "todavía no confirma" in result["text"]
    assert p.calls.count(("POST", "Volante.aspx")) == 1


def test_pending_payment_resends_exact_current_voucher_without_any_financial_post(financed):
    p = financed
    p.state["payment"] = "pending"
    before = list(p.calls)
    result = agent.invoke(p.service, "enviar_siguiente_cuota", "Ya pagué, envíame el volante de la siguiente cuota")
    assert result["order"]["orderId"] == p.order["orderId"]
    assert result["pdf"] == p.pdf and "mismo volante" in result["text"] and "no realices pagos" in result["text"]
    assert p.calls[len(before):] == [("GET", "PagoEstado.aspx"), ("GET", "VolantePdf.aspx")]


def external_installment(p, monkeypatch):
    previous = deepcopy(p.store["sf", p.id])
    order = agent.invoke(p.service, "enviar_siguiente_cuota", REQUEST)["order"]
    p.store["sf", p.id] = previous
    p.fail["writes"] = False
    monkeypatch.setattr(finance, "authorize", lambda *_a, **_k: {"UserId": str(uuid4())})
    return order


def test_reviewed_external_order_is_adopted_with_get_only_and_original_journal_untouched(financed, monkeypatch):
    p = financed
    order = external_installment(p, monkeypatch)
    journals = deepcopy({k: v for k, v in p.store.items() if k[0] == "sx"})
    before = len(p.calls)
    work = p.service.adopt_existing_order(p.id, order["orderId"], finance.ExistingOrderReview(
        revision=p.service.read(p.id)["revision"], reviewed=True, installment_id=402, voucher_id=order["idVolante"]))
    assert work["order"]["orderId"] == order["orderId"]
    assert p.calls[before:] == [("GET", "ConsultaOperacion.aspx"), ("GET", "PagoEstado.aspx")]
    assert journals == {k: v for k, v in p.store.items() if k[0] == "sx"}
    p.payments[order["orderId"]] = "pending"
    p.service.data["incoming"] = str(uuid4())
    reply = agent.invoke(p.service, "enviar_siguiente_cuota", REQUEST)
    assert reply["order"]["orderId"] == order["orderId"] and reply["pdf"] == p.pdfs[order["orderId"]]
    assert p.calls.count(("POST", "Volante.aspx")) == 2


@pytest.mark.parametrize("case", ["pending_effect", "unpaid", "skipped", "revision", "permission", "changed_sender"])
def test_external_order_review_preserves_flow_when_guards_fail(financed, monkeypatch, case):
    p = financed
    order = external_installment(p, monkeypatch)
    if case == "pending_effect":
        p.store["sf", p.id]["private"]["pending"] = str(uuid4())
    elif case == "unpaid":
        p.state["payment"] = "pending"
    elif case == "skipped":
        order["installmentId"] = 403
        p.orders[order["orderId"]] = order
    elif case == "permission":
        def denied(*_a, **_k): raise HTTPException(403, "permission_denied")
        monkeypatch.setattr(finance, "authorize", denied)
    elif case == "changed_sender":
        monkeypatch.setattr(finance, "sender", lambda *_: {**p.proof, "waId": "different"})
    before = deepcopy(p.store)
    count = p.calls.count(("POST", "Volante.aspx"))
    with pytest.raises(HTTPException):
        p.service.adopt_existing_order(p.id, order["orderId"], finance.ExistingOrderReview(
            revision=p.service.read(p.id)["revision"]-(1 if case == "revision" else 0), reviewed=True,
            installment_id=403 if case == "skipped" else 402, voucher_id=order["idVolante"]))
    assert p.store == before and p.calls.count(("POST", "Volante.aspx")) == count


def test_uncertain_next_order_recovers_original_without_a_second_post(financed):
    p = financed
    p.state["timeout"] = True
    with pytest.raises(HTTPException, match="pending_reconciliation"):
        agent.invoke(p.service, "enviar_siguiente_cuota", REQUEST)
    result = agent.invoke(p.service, "enviar_siguiente_cuota", REQUEST)
    assert result["order"]["installmentId"] == 402
    assert p.calls.count(("POST", "Volante.aspx")) == 2 and p.calls.count(("GET", "ConsultaOperacion.aspx")) == 1


def test_unknown_original_result_is_not_reposted(financed):
    p = financed
    p.state.update(timeout=True, missing=True)
    with pytest.raises(HTTPException):
        agent.invoke(p.service, "enviar_siguiente_cuota", REQUEST)
    with pytest.raises(HTTPException, match="operation_not_found"):
        agent.invoke(p.service, "enviar_siguiente_cuota", REQUEST)
    assert p.calls.count(("POST", "Volante.aspx")) == 2


def test_last_installment_does_not_create_an_extra_charge(financed):
    p = financed
    for expected in (402, 403, 404):
        p.service.data["incoming"] = str(uuid4())
        assert agent.invoke(p.service, "enviar_siguiente_cuota", REQUEST)["order"]["installmentId"] == expected
    p.service.data["incoming"] = str(uuid4())
    result = agent.invoke(p.service, "enviar_siguiente_cuota", REQUEST)
    assert "No hay otra cuota" in result["text"] and "pdf" not in result
    assert p.calls.count(("POST", "Volante.aspx")) == 4


@pytest.mark.parametrize("body", [REQUEST, "Envíame el volante de la próxima cuota", "Ya pagué, quiero el volante de la siguiente cuota",
    "Buenos dias\nPor favor podrían enviarme el volante de la siguiente cuota", "Hola, buenos días.\nEnvíame el volante de la siguiente cuota",
    "El volante de la siguiente cuota", "Mi volante de la próxima cuota por favor",
    "Ya acabamos de pagar esa cuota puedes enviarme el de la siguiente?", "Ya pagué, puedes enviarme el de la siguiente cuota"])
def test_clear_request_overrides_an_omitted_model_action(body):
    assert agent.forced_action({"public": {}}, body, body) == "enviar_siguiente_cuota"


@pytest.mark.parametrize("body", ["No quiero el volante de la siguiente cuota", "Si pago, ¿me envías la siguiente cuota?",
    "¿Cuánto vale la siguiente cuota?", "Ya pagué", "Quiero cambiar las cuotas", "Hola. No quiero el volante de la siguiente cuota",
    "Buenos días, si pago, envíame el volante de la siguiente cuota", 'Buenos días. Me dijeron "envíame el volante de la siguiente cuota"',
    "Ya pagué pero no me envíes el de la siguiente", "Si pago esa cuota puedes enviarme el de la siguiente?"])
def test_other_messages_do_not_authorize_next_order(financed, body):
    p = financed
    assert not agent.next_voucher_request(body)
    before = len(p.calls)
    assert "pdf" not in agent.invoke(p.service, "enviar_siguiente_cuota", body)
    assert len(p.calls) == before


@pytest.mark.parametrize("reason", ["writes", "stale_payment", "skipped_installment"])
def test_command_rechecks_switch_fresh_payment_and_next_native_id(financed, reason):
    p = financed
    work = p.service.query(p.id, "payment")
    if reason == "writes":
        p.fail["writes"] = False
    if reason == "stale_payment":
        p.store["sf", p.id]["private"]["payment_checked_at"] = (datetime.now(timezone.utc)-timedelta(minutes=6)).isoformat()
    with pytest.raises(HTTPException):
        p.service.command(p.id, "order", finance.Command(operation_id=str(uuid4()), revision=work["revision"], reviewed=True,
            installment_id=403 if reason == "skipped_installment" else 402, choice_message_id=p.service.data["incoming"]))
    assert p.calls.count(("POST", "Volante.aspx")) == 1


@pytest.mark.parametrize("field,value", [("state", "unknown"), ("paymentConfirmed", 1),
    ("orderId", "wrong-private-id"), ("currency", "USD"), ("verificationBasis", "customer_says_paid")])
def test_invalid_payment_contract_logs_only_field_and_prevents_next_order(financed, monkeypatch, caplog, field, value):
    p = financed
    def remote(_request):
        data = {"orderId": p.order["orderId"], "state": "paid", "currency": "COP", "paymentConfirmed": True,
                "verificationBasis": "verified_non_void_receipts_with_exact_voucher_and_deposit_reference", field: value}
        return httpx.Response(200, json={"status": "ok", "schemaVersion": 1, "data": data})
    monkeypatch.setattr(client, "request", lambda kind, values, environment, **kw:
        p.real_request(kind, values, environment, transport=httpx.MockTransport(remote), **kw))
    with pytest.raises(HTTPException, match="siie_finance_invalid_response"):
        agent.invoke(p.service, "enviar_siguiente_cuota", REQUEST)
    assert '"field":"data.' + field + '"' in caplog.text
    assert p.order["orderId"] not in caplog.text
    if field == "orderId":
        assert str(value) not in caplog.text
    assert p.calls.count(("POST", "Volante.aspx")) == 1


def test_repeated_next_request_cannot_skip_an_unpaid_new_installment(financed):
    p = financed
    next_order = agent.invoke(p.service, "enviar_siguiente_cuota", REQUEST)["order"]
    p.payments[next_order["orderId"]] = "pending"
    p.service.data["incoming"] = str(uuid4())
    result = agent.invoke(p.service, "enviar_siguiente_cuota", REQUEST)
    assert result["order"]["orderId"] == next_order["orderId"] and "mismo volante" in result["text"]
    assert p.calls.count(("POST", "Volante.aspx")) == 2


@pytest.mark.parametrize("found", [True, False])
def test_rejected_successor_can_be_queried_with_initial_voucher_preserved(financed, found):
    p = financed
    p.state.update(rejected_after_effect=True, missing=not found)
    with pytest.raises(HTTPException):
        agent.invoke(p.service, "enviar_siguiente_cuota", REQUEST)
    operation = next(key for (kind, key), value in p.store.items() if kind == "sx" and value["private"]["result"]["state"] == "rejected")
    assert next(v for v in p.service.operations(p.id)["items"] if v["operation_id"] == operation)["reviewable"] is True
    before = deepcopy(p.store)
    p.fail["writes"] = False
    result = p.service.review_order(p.id, operation)
    assert result["lookup"]["state"] == ("confirmed" if found else "not_found")
    if found:
        private = p.store["sf", p.id]["private"]
        assert private["order"]["installmentId"] == 402
        assert private["order_history"][p.order["orderId"]]["payment"]["state"] == "paid"
        assert "payment" not in private
        assert p.service.pdf(p.id).body == p.pdfs[private["order"]["orderId"]]
    else:
        assert p.store == before
    assert p.calls.count(("POST", "Volante.aspx")) == 2


def test_rejected_successor_is_not_adopted_if_current_voucher_is_unpaid(financed):
    p = financed
    p.state["rejected_after_effect"] = True
    with pytest.raises(HTTPException):
        agent.invoke(p.service, "enviar_siguiente_cuota", REQUEST)
    operation = next(key for (kind, key), value in p.store.items() if kind == "sx" and value["private"]["result"]["state"] == "rejected")
    p.store["sf", p.id]["private"]["payment"]["paymentConfirmed"] = False
    count = len(p.calls)
    with pytest.raises(HTTPException, match="reconciliation_required"):
        p.service.review_order(p.id, operation)
    assert len(p.calls) == count


def test_payment_from_another_voucher_or_partial_report_never_confirms_this_order():
    order = {"orderId": str(uuid4()), "idVolante": 501, "amountCop": 220000}
    paid = {"orderId": order["orderId"], "idVolante": 501, "state": "paid", "paymentConfirmed": True, "currency": "COP",
            "confirmedAmountForOrderCop": 220000, "verificationBasis": "verified_non_void_receipts_with_exact_voucher_and_deposit_reference"}
    assert finance.settled_order(paid, order)
    assert not finance.settled_order({**paid, "idVolante": 502}, order)
    assert not finance.settled_order({**paid, "confirmedAmountForOrderCop": 1}, order)


@pytest.mark.parametrize("wire,valid", [("220000", True), ("220000.0000", True), ("0.0", True),
    ("220000.000000000000001", False), ("220000.5", False), ('"220000"', False), ("true", False), ("-1", False)])
def test_payment_amounts_keep_exact_whole_pesos_without_rounding(financed, wire, valid):
    p = financed
    request = {**finance.payload(p.store["sf", p.id]["private"]), "orderId": p.order["orderId"]}
    def remote(_):
        data = {"orderId": p.order["orderId"], "state": "pending", "currency": "COP", "paymentConfirmed": False,
                "verificationBasis": "verified_non_void_receipts_with_exact_voucher_and_deposit_reference"}
        raw = json.dumps({"status": "ok", "schemaVersion": 1, "data": data})[:-2] + ',"confirmedAmountForOrderCop":' + wire + '}}'
        return httpx.Response(200, content=raw.encode())
    if valid:
        result = p.real_request("payment", request, p.env, transport=httpx.MockTransport(remote))
        assert type(result["data"]["confirmedAmountForOrderCop"]) is int
    else:
        with pytest.raises(HTTPException, match="siie_finance_invalid_response"):
            p.real_request("payment", request, p.env, transport=httpx.MockTransport(remote))
