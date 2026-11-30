"""Current Pre-ICFES finance contract; no gateway, redirect or POST retry."""

import hashlib
import json
import logging
import re
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

import httpx2 as httpx
from fastapi import HTTPException

from app.institutional import siie_environment, siie_api
from app.institutional.channel_ingress import strict_json

PATHS = {"registration": "Inscripcion", "binding": "Conversacion", "plans": "Plan",
         "assign": "Plan", "order": "Volante", "operation": "ConsultaOperacion",
         "pdf": "VolantePdf", "payment": "PagoEstado", "existing_order": "ConsultaOperacion"}
WRITES = {"binding", "assign", "order"}
IDS = ("idInscripcion", "idEstudiante", "idOferta", "idPeriodo")
CONTEXT = (*IDS, "bindingId", "conversationId", "channelAccountId")
PDF_PATH = "Api/CRM/v1/PreIcfes/VolantePdf.aspx"
HEX = re.compile(r"[0-9a-f]{64}\Z")
MAX_PDF = 1048576
logger = logging.getLogger(__name__)


class ExistingOrderContractError(ValueError):
    """Fixed schema path/code only; never preserve the received value."""
    def __init__(self, path, code):
        self.path, self.code = path, code
        super().__init__()


def existing_order_contract(data, payload):
    """Diagnose this read without logging IDs, source bodies or unknown keys."""
    def require(ok, path, code):
        if not ok:
            raise ExistingOrderContractError(path, code)
    require(type(data) is dict, "data", "object_required")
    for key in ("idInscripcion", "idVolante", "assignmentId", "installmentId"):
        value = data.get(key)
        require(type(value) is int and 1 <= value <= 2147483647, "data." + key, "positive_integer_required")
    amount = data.get("amountCop")
    # JSON has numbers, not a distinct wire integer type. ASP.NET Decimal may
    # serialize whole pesos as 220000.00. Parse exactly; never round a fraction,
    # coerce a string/bool or relax identifier and expected-installment checks.
    require(type(amount) in {int, Decimal} and 1 <= amount <= 2147483647
            and (type(amount) is int or amount == amount.to_integral_value()),
            "data.amountCop", "positive_integer_required")
    data["amountCop"] = int(amount)
    for key in ("idInscripcion", "orderId", "conversationId", "channelAccountId"):
        require(data.get(key) == payload[key], "data." + key, "context_mismatch")
    for key, expected in (("state", "issued"), ("currency", "COP")):
        require(data.get(key) == expected, "data." + key, "literal_mismatch")
    pdf = data.get("pdf")
    require(type(pdf) is dict, "data.pdf", "object_required")
    for key, expected in (("mime", "application/pdf"), ("endpoint", PDF_PATH), ("maximumBytes", MAX_PDF)):
        require(type(pdf.get(key)) is type(expected) and pdf[key] == expected, "data.pdf." + key, "literal_mismatch")
    require(pdf.get("requiresBinding") is True, "data.pdf.requiresBinding", "true_required")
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
    required = set(IDS if kind == "registration" else CONTEXT)
    if kind == "binding":
        required = set(IDS) | {"waId", "eventId", "conversationId", "channelAccountId", "requestId"}
    if kind == "assign":
        required |= {"planId", "mode", "quoteRevisionId", "requestId"}
    if kind == "order":
        required |= {"assignmentId", "installmentId", "requestId"}
    if kind in {"pdf", "payment", "existing_order"}:
        required.add("orderId")
    if kind == "pdf":
        required.add("pdfVersion")
    if kind == "operation":
        required |= {"requestId", "operation"}
        if values.get("operation") == "Conversacion":
            required.discard("bindingId")
    if set(values) != required:
        raise HTTPException(422, "siie_finance_invalid_parameter")
    try:
        for name, value in values.items():
            if name in IDS or name in {"planId", "assignmentId", "installmentId"}:
                positive(value)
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
    if kind != "payment":
        if positive(data.get("idInscripcion")) != payload["idInscripcion"]:
            raise ValueError()
    if kind == "registration":
        if any(data.get(k) != payload[k] for k in IDS) or data.get("status") != "registration_confirmed":
            raise ValueError()
        if not all(isinstance(data.get(k), str) and data[k] for k in ("documento", "celular", "studentName")):
            raise ValueError()
    elif kind == "binding":
        uuid(data["bindingId"]); future(data["expiresAtUtc"])
        if (data.get("verificationBasis") != "trusted_crm_sender_attestation_and_siie_phone_match" or
                any(data.get(k) != payload[k] for k in ("conversationId", "channelAccountId"))):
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
        if data.get("state") != "plan_assigned" or data.get("academicEnrollmentApplied") is not False or data.get("paymentConfirmed") is not False:
            raise ValueError()
        plan = data["plan"]
        if any(plan.get(k) != payload[k] for k in ("planId", "mode", "quoteRevisionId")):
            raise ValueError()
        installments(plan["installments"], native=True)
    elif kind in {"order", "existing_order"}:
        uuid(data["orderId"]); positive(data["amountCop"])
        if (data.get("state") != "issued" or data.get("currency") != "COP" or
                (kind == "order" and any(data.get(k) != payload[k] for k in ("assignmentId", "installmentId")))):
            raise ValueError()
        if kind == "existing_order":
            positive(data["idVolante"]); positive(data["assignmentId"]); positive(data["installmentId"])
            if any(data.get(k) != payload[k] for k in ("orderId", "conversationId", "channelAccountId")):
                raise ValueError()
        descriptor(data["pdf"])
    elif kind == "payment":
        if (data.get("state") not in {"pending", "partial", "paid", "requires_review"} or
                data.get("orderId") != payload["orderId"] or data.get("currency") != "COP" or
                type(data.get("paymentConfirmed")) is not bool or
                data["paymentConfirmed"] != (data["state"] == "paid") or
                data.get("verificationBasis") != "verified_non_void_receipts_with_exact_voucher_and_deposit_reference"):
            raise ValueError()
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


def descriptor(data):
    if (not isinstance(data, dict) or data.get("mime") != "application/pdf" or
            data.get("endpoint") != PDF_PATH or data.get("requiresBinding") is not True or
            data.get("maximumBytes") != MAX_PDF or type(data.get("sizeBytes")) is not int or
            not 1 <= data["sizeBytes"] <= MAX_PDF or not HEX.fullmatch(data.get("sha256", "")) or
            data.get("version") != data["sha256"]):
        raise ValueError("invalid_pdf_descriptor")


def request(kind, values, environment, *, pdf=None, transport=None):
    payload = parameters(kind, values)
    env = siie_environment.require(environment)
    token, _ = siie_api.credential()
    if not 32 <= len(token) <= 8192 or any(not 33 <= ord(c) <= 126 for c in token):
        raise HTTPException(409, "siie_credential_invalid")
    method = "POST" if kind in WRITES else "GET"
    stage = "transport"
    try:
        with httpx.Client(timeout=httpx.Timeout(30, connect=5), trust_env=False,
                          follow_redirects=False, transport=transport) as client:
            with client.stream(method, env.endpoint("Api/CRM/v1/PreIcfes/" + PATHS[kind] + ".aspx"),
                               headers={"X-API-Key": token, "Accept": "application/pdf" if pdf else "application/json"},
                               **({"json": payload} if method == "POST" else {"params": payload})) as response:
                if response.status_code != 200:
                    if kind == "operation" and response.status_code == 404:
                        missing_raw = bytearray()
                        for chunk in response.iter_bytes():
                            missing_raw.extend(chunk)
                            if len(missing_raw) > 65536:
                                raise ValueError()
                        missing = strict_json(missing_raw)
                        if missing.get("status") == "error" and missing.get("code") == "operation_not_found" and type(missing.get("schemaVersion")) is int and missing["schemaVersion"] == 1:
                            return {"state": "not_found", "http_status": 404, "code": "siie_finance_operation_not_found"}
                    code = "siie_finance_rejected" if response.status_code in {400,401,403,404,405,409,413,415,422} else "siie_finance_unavailable"
                    if method == "POST":
                        return {"state": "rejected" if code.endswith("rejected") else "uncertain", "http_status": response.status_code, "code": code}
                    raise HTTPException(429 if response.status_code == 429 else 502, code,
                        headers={"Retry-After": response.headers["Retry-After"]} if re.fullmatch(r"[0-9]{1,8}",response.headers.get("Retry-After","")) else None)
                stage = "body"
                raw = bytearray()
                for chunk in response.iter_bytes():
                    raw.extend(chunk)
                    if len(raw) > (MAX_PDF if pdf else 524288):
                        raise ValueError()
                if pdf:
                    descriptor(pdf)
                    digest = hashlib.sha256(raw).hexdigest()
                    if (response.headers.get("Content-Type", "").split(";")[0].lower() != "application/pdf" or
                            not response.headers.get("Content-Disposition", "").lower().startswith("attachment") or
                            response.headers.get("Content-Length") != str(len(raw)) or len(raw) != pdf["sizeBytes"] or
                            not raw.startswith(b"%PDF-") or digest != pdf["sha256"] or
                            response.headers.get("X-Content-SHA256") != digest or response.headers.get("X-PDF-Version") != pdf["version"]):
                        raise ValueError()
                    return bytes(raw)
                stage = "envelope"
                value = strict_json(raw)
                if kind == "existing_order":
                    # strict_json first enforces duplicate/nonfinite rejection;
                    # this second bounded parse preserves decimal wire precision.
                    value = json.loads(raw, parse_float=Decimal)
                if (value.get("status") != "ok" or type(value.get("schemaVersion")) is not int or
                        value["schemaVersion"] != 1 or type(value.get("data")) is not dict):
                    raise ValueError()
                data = value["data"]
                stage = "data"
                if kind == "operation":
                    if (data.get("state") != "confirmed" or data.get("requestId") != payload["requestId"] or
                            data.get("operation") != payload["operation"]):
                        raise ValueError()
                    data = data["result"]
                    original_kind = {"Conversacion":"binding","Plan":"assign","Volante":"order"}[payload["operation"]]
                    # Full validation against the original intent is done by the durable caller.
                    if not isinstance(data, dict) or original_kind not in WRITES:
                        raise ValueError()
                else:
                    validate(kind, data, payload)
                return {"state": "confirmed", "data": data}
    except HTTPException:
        raise
    except ExistingOrderContractError as error:
        logger.warning("siie_existing_order_invalid_field field=%s code=%s", error.path, error.code)
        raise HTTPException(502, "siie_finance_invalid_response") from None
    except (ValueError, KeyError, TypeError, AttributeError, UnicodeError, RecursionError, httpx.HTTPError):
        if kind == "existing_order":
            logger.warning("siie_existing_order_invalid_response stage=%s", stage)
        if method == "POST":
            return {"state": "uncertain", "code": "siie_finance_outcome_unknown"}
        raise HTTPException(502, "siie_finance_invalid_response") from None
