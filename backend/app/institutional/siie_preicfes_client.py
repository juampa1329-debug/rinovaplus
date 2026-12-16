"""Current Pre-ICFES finance contract; no gateway, redirect or POST retry."""

import hashlib
import json
import logging
import os
import re
from datetime import datetime, timezone
from decimal import Decimal, DecimalException
from time import monotonic
from uuid import UUID

import httpx2 as httpx
from fastapi import HTTPException

from app.institutional import siie_environment, siie_api
from app.institutional.channel_ingress import strict_json
from app.institutional.siie_preicfes_log import finance_event, provider_error_code, trace

PATHS = {"registration": "Inscripcion", "binding": "Conversacion", "plans": "Plan",
         "assign": "Plan", "order": "Volante", "operation": "ConsultaOperacion",
         "pdf": "VolantePdf", "payment": "PagoEstado", "existing_order": "ConsultaOperacion",
         "assignment_state": "Plan", "pending_order": "ConsultaOperacion",
         "document_lookup": "ConsultaInscripcion"}
WRITES = {"binding", "assign", "order"}
IDS = ("idInscripcion", "idEstudiante", "idOferta", "idPeriodo")
CONTEXT = (*IDS, "bindingId", "conversationId", "channelAccountId")
PDF_PATH = "Api/CRM/v1/PreIcfes/VolantePdf.aspx"
HEX = re.compile(r"[0-9a-f]{64}\Z")
MAX_PDF = 1048576
DOCUMENT_BASIS = "exact_registered_document_type_and_number"
PHONE_BASIS = "trusted_crm_sender_attestation_and_siie_phone_match"
DOCUMENT_PATTERN = re.compile(r"[A-Za-z0-9]{1,16}\Z")
ORDER_REVIEW_ERRORS = {
    "plan_settled", "installment_settled", "partial_receipt_requires_review",
    "accounting_review_required", "order_cancelled", "assignment_not_confirmed",
    "assignment_changed",
}
PAYMENT_VERIFICATION_BASES = frozenset({
    "verified_non_void_receipt_details_with_unique_installment_and_voucher_link",
    "verified_non_void_receipt_with_exact_payment_option_and_date",
    "verified_non_void_receipts_with_exact_voucher_and_deposit_reference",
})
logger = logging.getLogger(__name__)


def document_identity_enabled(environment):
    urls = os.getenv("SIIE_PREICFES_DOCUMENT_IDENTITY_URLS", "").split(",")
    return environment.get("base_url") in {url.strip() for url in urls if url.strip()}


def application_token():
    configured = os.getenv("SIIE_PREICFES_APPLICATION_TOKEN")
    token = configured.strip() if configured is not None else siie_api.credential()[0]
    return token if re.fullmatch(r"siie_app_[A-Za-z0-9_-]{24,256}", token) else ""


def application_access(kind, values):
    if kind == "registration":
        return set(values) == {"idInscripcion"}
    return kind not in {"registration", "binding", "document_lookup"} and not any(
        key in values for key in CONTEXT[len(IDS):]
    )


def document_type_id(environment, document_type):
    from app.institutional import siie_catalogs
    from app.institutional.siie_identity import type_input

    siie_environment.require(environment)
    options = siie_catalogs.read()["items"]["tipoId"]
    siie_environment.require(environment)
    matches = {v["value"] for v in options if type_input(v["label"]) == document_type}
    if len(matches) != 1:
        raise HTTPException(409, "siie_document_type_unavailable")
    try:
        return positive(matches.pop())
    except ValueError:
        raise HTTPException(502, "siie_finance_invalid_response") from None


class FinanceContractError(ValueError):
    """Fixed schema path/code only; never preserve the received value."""
    def __init__(self, path, code):
        self.path, self.code = path, code
        super().__init__()


def whole_order_amount(amount):
    # SIIE may serialize whole pesos from a SQL Decimal. Keep identifiers and
    # the rest of the JSON response on the ordinary decoder.
    if (type(amount) not in {int, Decimal} or not 1 <= amount <= 2147483647
            or (type(amount) is Decimal and amount != amount.to_integral_value())):
        raise ValueError("invalid_whole_order_amount")
    return int(amount)


def existing_order_contract(data, payload):
    """Diagnose this read without logging IDs, source bodies or unknown keys."""
    def require(ok, path, code):
        if not ok:
            raise FinanceContractError(path, code)
    require(type(data) is dict, "data", "object_required")
    for key in ("idInscripcion", "idVolante", "assignmentId", "installmentId"):
        value = data.get(key)
        require(type(value) is int and 1 <= value <= 2147483647, "data." + key, "positive_integer_required")
    for key in ("idInscripcion", "orderId"):
        require(data.get(key) == payload[key], "data." + key, "context_mismatch")
    context_fields = ("conversationId", "channelAccountId")
    # Legacy SIIE validates the binding before returning this descriptor. Its
    # orderId lookup may omit both echoes; any provided pair must match exactly.
    if any(key in data for key in context_fields):
        for key in context_fields:
            require(data.get(key) == payload.get(key), "data." + key, "context_mismatch")
    for key, expected in (("state", "issued"), ("currency", "COP")):
        require(data.get(key) == expected, "data." + key, "literal_mismatch")
    pdf = data.get("pdf")
    require(type(pdf) is dict, "data.pdf", "object_required")
    for key, expected in (("mime", "application/pdf"), ("endpoint", PDF_PATH), ("maximumBytes", MAX_PDF)):
        require(type(pdf.get(key)) is type(expected) and pdf[key] == expected, "data.pdf." + key, "literal_mismatch")
    require(binding_descriptor(pdf, payload), "data.pdf.requiresBinding", "true_required")
    require(type(pdf.get("sizeBytes")) is int and 1 <= pdf["sizeBytes"] <= MAX_PDF, "data.pdf.sizeBytes", "size_out_of_range")
    require(type(pdf.get("sha256")) is str and HEX.fullmatch(pdf["sha256"]), "data.pdf.sha256", "hex64_required")
    require(pdf.get("version") == pdf["sha256"], "data.pdf.version", "hash_mismatch")


def plan_readiness(data):
    """Bounded diagnostics, never source text, identifiers, prices or payloads.

    Mentioned modes are not quotes validated for assignment. Global source
    readiness remains mandatory even if a financed option is mentioned.
    """
    options = data.get("options")
    bounded = type(options) is list and len(options) <= 100
    return {
        "can_assign": data.get("canAssign") if type(data.get("canAssign")) is bool else None,
        "requires_configuration": data.get("requiresConfiguration") if type(data.get("requiresConfiguration")) is bool else None,
        "reported_options": len(options) if bounded else None,
        "financed_options": sum(type(v) is dict and v.get("mode") == "FINANCIADO" for v in options) if bounded else None,
        "cash_options": sum(type(v) is dict and v.get("mode") == "CONTADO" for v in options) if bounded else None,
    }


class PlanConfigurationRequired(HTTPException):
    def __init__(self, data):
        super().__init__(409, "siie_finance_configuration_required")
        self.readiness = plan_readiness(data)


def positive(value):
    if type(value) is not int or not 1 <= value <= 2147483647:
        raise ValueError("invalid_positive_integer")
    return value


def uuid(value):
    return str(UUID(value))


def future(value):
    instant = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if instant.tzinfo is None or instant <= datetime.now(timezone.utc):
        raise HTTPException(409, "siie_finance_expired")
    return instant


def parameters(kind, values):
    if kind not in PATHS:
        raise HTTPException(404, "siie_finance_route_not_found")
    via_application = application_access(kind, values)
    required = set(IDS if kind == "registration" or via_application else CONTEXT)
    if kind == "registration" and via_application:
        required = {"idInscripcion"}
    if kind == "binding":
        required = set(IDS) | {"waId", "eventId", "conversationId", "channelAccountId", "requestId"}
        if "tipoId" in values or "documento" in values:
            required |= {"tipoId", "documento"}
    if kind == "document_lookup":
        required = {"tipoId", "documento", "idOferta", "idPeriodo"}
    if kind == "pending_order":
        required.add("assignmentId")
        if "installmentId" in values:
            required.add("installmentId")
    if kind == "assign":
        required |= {"planId", "mode", "quoteRevisionId", "requestId"}
    if kind == "order":
        required |= {"assignmentId", "requestId"}
        if not via_application or "installmentId" in values:
            required.add("installmentId")
    if kind in {"pdf", "payment", "existing_order"}:
        required.add("orderId")
    if kind == "pdf":
        required.add("pdfVersion")
    if kind == "operation":
        required |= {"requestId", "operation"}
        if values.get("operation") == "Conversacion":
            if application_access(kind, values):
                raise HTTPException(422, "siie_finance_invalid_parameter")
            required.discard("bindingId")
    if set(values) != required:
        raise HTTPException(422, "siie_finance_invalid_parameter")
    try:
        for name, value in values.items():
            if name in IDS or name in {"planId", "assignmentId", "installmentId", "tipoId"}:
                positive(value)
            elif name == "documento":
                if not isinstance(value, str) or not DOCUMENT_PATTERN.fullmatch(value):
                    raise ValueError()
            elif name in {"bindingId", "requestId", "eventId", "orderId"}:
                uuid(value)
            elif name in {"quoteRevisionId", "pdfVersion"}:
                if not isinstance(value, str) or not HEX.fullmatch(value):
                    raise ValueError()
            elif name == "mode":
                if value not in {"CONTADO", "FINANCIADO"}:
                    raise ValueError()
            elif name == "operation":
                if value not in {"Conversacion", "Plan", "Volante"}:
                    raise ValueError()
            elif name == "waId":
                if not isinstance(value, str) or not re.fullmatch(r"\+?[1-9][0-9]{7,14}", value):
                    raise ValueError()
            elif not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", value):
                raise ValueError()
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(422, "siie_finance_invalid_parameter") from None
    return dict(values)


def validate(kind, data, payload):
    if kind == "existing_order":
        existing_order_contract(data, payload)
    if not isinstance(data, dict):
        raise ValueError()
    if kind not in {"payment", "document_lookup"}:
        if positive(data.get("idInscripcion")) != payload["idInscripcion"]:
            raise ValueError()
    if kind == "document_lookup":
        if any(positive(data.get(k)) != payload[k] for k in ("idOferta", "idPeriodo")):
            raise ValueError()
        positive(data.get("idInscripcion")); positive(data.get("idEstudiante"))
    elif kind == "registration":
        if (any(k in payload and data.get(k) != payload[k] for k in IDS)
                or any(positive(data.get(k)) != data[k] for k in IDS)
                or data.get("status") != "registration_confirmed"):
            raise ValueError()
        if not all(isinstance(data.get(k), str) and data[k] for k in ("documento", "celular", "studentName")):
            raise ValueError()
    elif kind == "binding":
        uuid(data["bindingId"]); future(data["expiresAtUtc"])
        expected_basis = DOCUMENT_BASIS if "tipoId" in payload else PHONE_BASIS
        if (data.get("verificationBasis") != expected_basis or
                any(data.get(k) != payload[k] for k in ("conversationId", "channelAccountId"))):
            raise ValueError()
    elif kind == "assignment_state":
        values = data.get("assignments")
        if not isinstance(values, list) or len(values) > 100:
            raise ValueError()
        ids = [positive(value["assignmentId"]) for value in values]
        if len(ids) != len(set(ids)):
            raise ValueError()
    elif kind == "pending_order":
        if (positive(data.get("assignmentId")) != payload["assignmentId"]
                or "installmentId" in payload and data.get("installmentId") != payload["installmentId"]):
            raise ValueError()
        positive(data["installmentId"])
        state = data.get("state")
        if state in {"issued", "expired"}:
            positive(data["idVolante"]); positive(data["amountCop"]); uuid(data["orderId"])
            if data.get("currency") != "COP" or data.get("paymentConfirmed") is not False:
                raise ValueError()
            datetime.fromisoformat(data["expiresAtUtc"].replace("Z", "+00:00"))
            descriptor(data["pdf"], payload)
        elif state == "native_voucher_pending_adoption":
            positive(data["idVolante"])
            if data.get("orderId") is not None:
                raise ValueError()
        elif state != "not_issued" or any(data.get(k) is not None for k in ("idVolante", "orderId")):
            raise ValueError()
    elif kind == "plans":
        if data.get("requiresConfiguration") is not False or data.get("canAssign") is not True:
            raise PlanConfigurationRequired(data)
        if type(data.get("options")) is not list or not 1 <= len(data["options"]) <= 100:
            raise ValueError()
        for option in data["options"]:
            if any(option.get(k) != payload[k] for k in IDS) or option.get("currency") != "COP":
                raise ValueError()
            positive(option["planId"]); positive(option["amountCop"]); positive(option["level"])
            if option.get("mode") not in {"CONTADO", "FINANCIADO"} or not HEX.fullmatch(option["quoteRevisionId"]):
                raise ValueError()
            future(option["expiresAtUtc"])
            installments(option["installments"], native=False)
    elif kind == "assign":
        positive(data["assignmentId"])
        if (data.get("state") != "plan_assigned" or data.get("academicEnrollmentApplied") is not False
                or "paymentConfirmed" not in data
                or (data["paymentConfirmed"] is not False and data["paymentConfirmed"] is not None)):
            raise ValueError()
        if any(data.get(k) != payload.get(k) for k in ("conversationId", "channelAccountId")):
            raise ValueError()
        plan = data["plan"]
        if any(plan.get(k) != payload[k] for k in ("planId", "mode", "quoteRevisionId")):
            raise ValueError()
        installments(plan["installments"], native=True)
    elif kind in {"order", "existing_order"}:
        uuid(data["orderId"]); positive(data["amountCop"])
        positive(data["idVolante"]); positive(data["assignmentId"]); positive(data["installmentId"])
        is_expired_order = (kind == "order" and data.get("state") == "expired"
                            and data.get("paymentConfirmed") is False)
        if (data.get("state") != "issued" and not is_expired_order) or data.get("currency") != "COP":
            raise ValueError()
        if kind == "order" and any(data.get(k) != payload.get(k) for k in (
            "assignmentId", "installmentId", "conversationId", "channelAccountId"
        ) if k != "installmentId" or k in payload):
            raise ValueError()
        descriptor(data["pdf"], payload)
    elif kind == "payment":
        for field, valid, code in (
            ("state", type(data.get("state")) is str and data["state"] in {"pending", "partial", "paid", "requires_review"}, "literal_mismatch"),
            ("orderId", data.get("orderId") == payload["orderId"], "context_mismatch"),
            ("currency", data.get("currency") == "COP", "literal_mismatch"),
            ("paymentConfirmed", type(data.get("paymentConfirmed")) is bool
             and data["paymentConfirmed"] == (data.get("state") == "paid"), "literal_mismatch"),
            ("verificationBasis", type(data.get("verificationBasis")) is str
             and data["verificationBasis"] in PAYMENT_VERIFICATION_BASES, "literal_mismatch"),
        ):
            if not valid:
                raise FinanceContractError("data." + field, code)
    return data


def installments(values, *, native):
    if not isinstance(values, list) or not 1 <= len(values) <= 100:
        raise ValueError()
    seen = set()
    for item in values:
        positive(item["amountCop"])
        datetime.strptime(item["dueDate"], "%Y-%m-%d")
        if not isinstance(item.get("concept"), str) or not item["concept"]:
            raise ValueError()
        if native:
            identity = positive(item["installmentId"])
            if identity in seen:
                raise ValueError()
            seen.add(identity)


def binding_descriptor(data, payload):
    flag = data.get("requiresBinding")
    return type(flag) is bool and (flag or payload is not None and "bindingId" not in payload)


def descriptor(data, payload=None):
    if (not isinstance(data, dict) or data.get("mime") != "application/pdf" or
            data.get("endpoint") != PDF_PATH or not binding_descriptor(data, payload) or
            data.get("maximumBytes") != MAX_PDF or type(data.get("sizeBytes")) is not int or
            not 1 <= data["sizeBytes"] <= MAX_PDF or not HEX.fullmatch(data.get("sha256", "")) or
            data.get("version") != data["sha256"]):
        raise ValueError("invalid_pdf_descriptor")


def response_error_code(response, *, unversioned=False):
    # Some IIS errors may be HTML or truncated. Diagnostics must preserve
    # the HTTP outcome even when no contract error code can be recovered.
    raw = bytearray()
    try:
        for chunk in response.iter_bytes():
            if len(raw) + len(chunk) > 65536:
                return None
            raw.extend(chunk)
        value = strict_json(raw)
    except (ValueError, RecursionError, httpx.HTTPError):
        return None
    if (type(value) is dict and value.get("status") == "error"
            and (unversioned and "schemaVersion" not in value
                 or type(value.get("schemaVersion")) is int and value["schemaVersion"] == 1)):
        return provider_error_code(value.get("code"))
    return None


def request(kind, values, environment, *, pdf=None, transport=None):
    started = monotonic()
    status = None
    source_version = None
    request_id = values.get("requestId")

    def log(event, **details):
        finance_event(kind, event, request_id=request_id, http_status=status,
                      elapsed_ms=int((monotonic() - started) * 1000),
                      source_version=source_version, **details)

    try:
        payload = parameters(kind, values)
        env = siie_environment.require(environment)
        token = application_token() if application_access(kind, payload) else siie_api.credential()[0]
        if not 32 <= len(token) <= 8192 or any(not 33 <= ord(c) <= 126 for c in token):
            raise HTTPException(409, "siie_credential_invalid")
    except HTTPException as error:
        log("request_blocked", code=error.detail)
        raise
    method = "POST" if kind in WRITES or kind == "document_lookup" else "GET"
    directory = "Api/CRM/v1/" if kind == "document_lookup" else "Api/CRM/v1/PreIcfes/"
    stage = "transport"
    headers = {"X-API-Key": token, "Accept": "application/pdf" if pdf else "application/json"}
    if trace_id := trace.get():
        headers["X-SIIE-Trace-Id"] = trace_id
    log("request_start")
    try:
        with httpx.Client(timeout=httpx.Timeout(30, connect=5), trust_env=False,
                          follow_redirects=False, transport=transport) as client:
            with client.stream(method, env.endpoint(directory + PATHS[kind] + ".aspx"),
                               headers=headers,
                               **({"json": payload} if method == "POST" else {"params": payload})) as response:
                status = response.status_code
                source_version = response.headers.get("X-SIIE-PreIcfes-Version")
                log("response_received")
                if status != 200:
                    provider_code = response_error_code(response, unversioned=kind == "document_lookup")
                    if kind == "document_lookup" and (status, provider_code) in {
                            (404, "registration_not_found"), (409, "registration_ambiguous")}:
                        raise HTTPException(status, "siie_document_lookup_not_found" if status == 404
                                            else "siie_document_lookup_review")
                    if kind == "pending_order" and status == 409 and provider_code in ORDER_REVIEW_ERRORS:
                        raise HTTPException(409, "siie_finance_" + provider_code)
                    if kind == "operation" and status == 404 and provider_code == "operation_not_found":
                        log("operation_not_found", state="not_found", provider_code=provider_code)
                        return {"state": "not_found", "http_status": 404, "code": "siie_finance_operation_not_found"}
                    code = "siie_finance_rejected" if status in {400,401,403,404,405,409,413,415,422} else "siie_finance_unavailable"
                    state = "rejected" if code == "siie_finance_rejected" else "uncertain"
                    if kind == "order" and status == 409 and provider_code in ORDER_REVIEW_ERRORS:
                        code = "siie_finance_" + provider_code
                    log("response_rejected", state=state, code=code, provider_code=provider_code)
                    if kind in WRITES:
                        return {"state": state, "http_status": status, "code": code}
                    raise HTTPException(429 if status == 429 else 502, code,
                        headers={"Retry-After": response.headers["Retry-After"]} if re.fullmatch(r"[0-9]{1,8}",response.headers.get("Retry-After","")) else None)
                stage = "body"
                raw = bytearray()
                for chunk in response.iter_bytes():
                    raw.extend(chunk)
                    if len(raw) > (MAX_PDF if pdf else 524288):
                        raise ValueError()
                if pdf:
                    stage = "pdf"
                    descriptor(pdf, payload)
                    digest = hashlib.sha256(raw).hexdigest()
                    headers = response.headers
                    for field, expected, actual in (
                        ("pdf.content_type", "application/pdf", headers.get("Content-Type", "").split(";", 1)[0].strip().lower()),
                        ("pdf.content_disposition", "attachment", headers.get("Content-Disposition", "").split(";", 1)[0].strip().lower()),
                        ("pdf.content_length", str(len(raw)), headers.get("Content-Length")),
                        ("pdf.size_bytes", pdf["sizeBytes"], len(raw)),
                        ("pdf.signature", b"%PDF-", raw[:5]),
                        ("pdf.sha256", pdf["sha256"], digest),
                        ("pdf.header_sha256", digest, headers.get("X-Content-SHA256")),
                        ("pdf.version", pdf["version"], headers.get("X-PDF-Version")),
                    ):
                        if actual != expected:
                            raise FinanceContractError(field, "pdf_integrity_mismatch")
                    log("pdf_verified", state="confirmed")
                    return bytes(raw)
                stage = "envelope"
                value = strict_json(raw)
                schema = value.get("schemaVersion", 1 if kind == "document_lookup" else None)
                if (value.get("status") != "ok" or type(schema) is not int or
                        schema != 1 or type(value.get("data")) is not dict):
                    raise ValueError()
                data = value["data"]
                stage = "data"
                if kind == "operation":
                    if (data.get("state") != "confirmed" or data.get("requestId") != payload["requestId"] or
                            data.get("operation") != payload["operation"]):
                        raise ValueError()
                    data = data.get("result")
                    original_kind = {"Conversacion":"binding","Plan":"assign","Volante":"order"}[payload["operation"]]
                    # Full validation against the original intent is done by the durable caller.
                    if not isinstance(data, dict) or original_kind not in WRITES:
                        raise ValueError()
                if kind in {"order", "existing_order"} or kind == "pending_order" and data.get("state") in {"issued", "expired"} or (
                    kind == "operation" and payload["operation"] == "Volante"
                ):
                    # strict_json has already rejected duplicate/nonfinite JSON.
                    # Preserve exact wire precision only for the order amount.
                    try:
                        exact_data = json.loads(raw, parse_float=Decimal)["data"]
                        if kind == "operation":
                            exact_data = exact_data["result"]
                        data["amountCop"] = whole_order_amount(exact_data.get("amountCop"))
                    except (ValueError, DecimalException):
                        field = "data.result.amountCop" if kind == "operation" else "data.amountCop"
                        raise FinanceContractError(field, "positive_integer_required") from None
                if kind == "payment":
                    exact_data = json.loads(raw, parse_float=Decimal)["data"]
                    for field in ("confirmedAmountForOrderCop", "confirmedAmountForPlanConceptCop"):
                        if field in exact_data:
                            amount = exact_data[field]
                            if (type(amount) not in {int, Decimal} or not 0 <= amount <= 2147483647
                                    or type(amount) is Decimal and amount != amount.to_integral_value()):
                                raise FinanceContractError("data." + field, "invalid_amount")
                            data[field] = int(amount)
                if kind != "operation":
                    validate(kind, data, payload)
                log("response_confirmed", state="confirmed")
                return {"state": "confirmed", "data": data}
    except HTTPException as error:
        if status == 200:
            log("response_invalid", code=error.detail, validation_stage=stage)
        raise
    except FinanceContractError as error:
        if kind == "existing_order":
            logger.warning("siie_existing_order_invalid_field field=%s code=%s", error.path, error.code)
        log("response_invalid", field=error.path, code=error.code, validation_stage=stage)
        if kind in WRITES:
            return {"state": "uncertain", "code": "siie_finance_outcome_unknown"}
        raise HTTPException(502, "siie_finance_invalid_response") from None
    except httpx.HTTPError:
        log("transport_failed", state="uncertain" if kind in WRITES else None, validation_stage=stage,
            code="siie_finance_outcome_unknown" if kind in WRITES else "siie_finance_unavailable")
        if kind in WRITES:
            return {"state": "uncertain", "code": "siie_finance_outcome_unknown"}
        raise HTTPException(502, "siie_finance_unavailable") from None
    except (ValueError, KeyError, TypeError, AttributeError, UnicodeError, RecursionError):
        if kind == "existing_order":
            logger.warning("siie_existing_order_invalid_response stage=%s", stage)
        log("response_invalid",
            state="uncertain" if kind in WRITES else None, validation_stage=stage,
            code="siie_finance_outcome_unknown" if kind in WRITES else "siie_finance_invalid_response")
        if kind in WRITES:
            return {"state": "uncertain", "code": "siie_finance_outcome_unknown"}
        raise HTTPException(502, "siie_finance_invalid_response") from None
