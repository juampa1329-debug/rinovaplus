"""Bounded operational telemetry for the PRE-ICFES finance flow."""

import json
import logging
import os
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from time import monotonic_ns
from uuid import UUID, uuid4

from fastapi import HTTPException

logger = logging.getLogger("uvicorn.error.siie_preicfes")
trace = ContextVar("siie_preicfes_trace", default=None)

KINDS = frozenset({
    "registration", "binding", "plans", "assign", "order", "operation", "pdf",
    "payment", "existing_order", "pending_order", "assignment_state", "document_lookup",
    "reconcile", "review_order", "prepare", "webhook", "agent",
})
STAGES = frozenset({
    "service_started", "service_failed", "service_completed", "intent_saved",
    "outcome_saved", "operation_reused", "lookup_result", "recovery_invalid",
    "request_start", "request_blocked", "response_received", "response_rejected",
    "response_invalid", "response_confirmed", "transport_failed",
    "operation_not_found", "pdf_verified",
    "signature_verified", "signature_rejected", "token_verified", "token_rejected",
    "receipt_saved", "receipt_duplicate",
})
FAILURES = frozenset({
    "service_failed", "recovery_invalid", "request_blocked", "response_rejected",
    "response_invalid", "transport_failed", "operation_not_found", "signature_rejected", "token_rejected",
})
CODES = frozenset({
    "ai_processing_deadline", "siie_agent_existing_plan_review", "siie_agent_registration_ambiguous",
    "operation_conflict", "revision_conflict", "siie_base_url_invalid",
    "siie_credential_invalid", "siie_credential_unavailable", "siie_environment_changed",
    "siie_environment_refresh_required", "siie_registration_rate_limited",
    "siie_registration_writes_disabled", "siie_finance_assignment_required",
    "siie_finance_binding_required", "siie_finance_configuration_required",
    "siie_finance_contact_link_required", "siie_finance_existing_order_changed",
    "siie_finance_existing_order_mismatch", "siie_finance_expired",
    "siie_finance_explicit_choice_required", "siie_finance_flow_not_found",
    "siie_finance_invalid_parameter", "siie_finance_invalid_response",
    "siie_finance_operation_not_found", "siie_finance_order_required",
    "siie_finance_outcome_unknown", "siie_finance_pending_reconciliation",
    "siie_finance_reconciliation_required", "siie_finance_registration_event_required",
    "siie_finance_registration_mismatch", "siie_finance_rejected",
    "siie_finance_route_not_found", "siie_finance_sender_changed",
    "siie_finance_unavailable", "siie_finance_verified_sender_required",
    "siie_finance_payment_confirmation_required",
    "siie_finance_assignment_changed", "siie_finance_installment_settled",
    "siie_finance_assignment_not_confirmed",
    "siie_finance_plan_settled", "siie_finance_partial_receipt_requires_review",
    "siie_finance_accounting_review_required", "siie_finance_order_cancelled",
    "siie_finance_pdf_order_changed",
    "siie_document_type_unavailable", "siie_document_lookup_not_found", "siie_document_lookup_review",
    "context_mismatch", "hash_mismatch", "hex64_required", "literal_mismatch",
    "object_required", "positive_integer_required", "size_out_of_range",
    "true_required", "invalid_amount", "invalid_pdf_descriptor", "invalid_envelope",
    "invalid_payload", "invalid_result", "invalid_status", "transport_error",
    "response_too_large", "invalid_content_type", "invalid_disposition",
    "invalid_content_length", "invalid_signature", "digest_mismatch",
    "version_mismatch", "amount_mismatch", "pdf_integrity_mismatch",
    "siie_webhook_not_configured", "siie_webhook_signature_rejected", "siie_webhook_json_required",
    "siie_webhook_too_large", "siie_webhook_invalid_event", "siie_webhook_disabled",
    "siie_webhook_person_conflict", "siie_webhook_stage_review_required", "siie_webhook_event_conflict",
    "storage_busy", "general_storage_unavailable", "media_storage_quota", "media_size_limit",
    "secret_not_configured", "timestamp_format",
    "signature_format", "clock_skew", "clock_skew_and_signature_mismatch", "signature_mismatch",
    "siie_webhook_token_rejected", "token_not_configured",
})
PROVIDER_CODES = frozenset({
    "accounting_review_required", "amount_schema_limit", "application_conversation_not_allowed",
    "application_registration_not_authorized", "assignment_changed", "assignment_exists",
    "assignment_not_confirmed", "configuration_changed", "endpoint_not_found",
    "existing_voucher_requires_review", "idempotency_conflict", "identity_capacity",
    "installment_not_found", "installment_out_of_order", "installment_settled",
    "integration_not_configured", "integration_unavailable", "internal_error",
    "invalid_request", "method_not_allowed", "operation_conflict", "operation_context_mismatch",
    "operation_not_found", "order_cancelled", "order_not_found",
    "partial_receipt_requires_review", "payload_too_large", "pdf_version_mismatch",
    "previous_installment_unpaid", "quote_changed", "recipient_ambiguous",
    "recipient_binding_required", "recipient_binding_revoked", "recipient_review_required",
    "reference_schema_limit", "registration_event_mismatch", "registration_not_found",
    "replacement_requires_review", "requires_configuration", "unsupported_media_type",
    "plan_settled", "identity_document_mismatch", "registration_ambiguous",
})
FIELDS = frozenset({
    "status", "schemaVersion", "data", "data.amountCop", "data.assignmentId",
    "data.bindingId", "data.canAssign", "data.channelAccountId", "data.conversationId",
    "data.currency", "data.expiresAtUtc", "data.idEstudiante", "data.idInscripcion",
    "data.idOferta", "data.idPeriodo", "data.idVolante", "data.installmentId",
    "data.operation", "data.options", "data.options[].amountCop", "data.options[].installments[].amountCop",
    "data.orderId", "data.pdf", "data.pdf.endpoint", "data.pdf.maximumBytes",
    "data.pdf.mime", "data.pdf.requiresBinding", "data.pdf.sha256", "data.pdf.sizeBytes",
    "data.pdf.version", "data.plan", "data.plan.installments[].amountCop", "data.requestId",
    "data.requiresConfiguration", "data.result", "data.result.amountCop", "data.state", "data.verificationBasis",
    "data.paymentConfirmed", "data.confirmedAmountForOrderCop",
    "data.confirmedAmountForPlanConceptCop",
    "pdf.content_type", "pdf.content_disposition", "pdf.content_length", "pdf.size_bytes",
    "pdf.signature", "pdf.sha256", "pdf.header_sha256", "pdf.version",
})
STATES = frozenset({"confirmed", "not_found", "rejected", "uncertain"})
VALIDATION_STAGES = frozenset({"transport", "body", "envelope", "data", "pdf"})
SOURCE_VERSIONS = frozenset({"20261127-catalogo-dinamico-v2", "present_unrecognized"})


class FinanceFileHandler(RotatingFileHandler):
    def handleError(self, record):
        # The standard handler includes the exception and filesystem path.
        logging.getLogger("uvicorn.error").warning("siie_preicfes_log_file_unavailable")


def configured_file_handler(value):
    if not value:
        return None
    path = Path(value)
    if path.is_absolute() and path.suffix.lower() == ".log":
        try:
            return FinanceFileHandler(path, maxBytes=1024 * 1024, backupCount=3, encoding="utf-8", delay=True)
        except (OSError, ValueError):
            logging.getLogger("uvicorn.error").warning("siie_preicfes_log_file_unavailable")
            return None
    logging.getLogger("uvicorn.error").warning("siie_preicfes_log_file_invalid")
    return None


file_handler = configured_file_handler(os.environ.get("SIIE_PREICFES_LOG_FILE", "").strip())
if file_handler is not None:
    logger.addHandler(file_handler)


def provider_error_code(value):
    return value if type(value) is str and value in PROVIDER_CODES else None


def _uuid(value):
    if type(value) is not str:
        return None
    try:
        return str(UUID(value))
    except ValueError:
        return None


def finance_event(kind, stage, *, request_id=None, http_status=None, code=None,
                  provider_code=None, field=None, elapsed_ms=None, trace_id=None, state=None,
                  validation_stage=None, source_version=None, event_id=None, skew_seconds=None):
    if kind not in KINDS or stage not in STAGES:
        return
    event = {
        "event": "siie_preicfes_webhook" if kind == "webhook" else "siie_preicfes_finance",
        "utc": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "kind": kind,
        "stage": stage,
    }
    values = {
        "request_id": _uuid(request_id),
        "trace_id": _uuid(trace_id) or trace.get(),
        "http_status": http_status if type(http_status) is int and 100 <= http_status <= 599 else None,
        "elapsed_ms": elapsed_ms if type(elapsed_ms) is int and elapsed_ms >= 0 else None,
        "code": code if type(code) is str and code in CODES else None,
        "provider_code": provider_error_code(provider_code),
        "field": field if type(field) is str and field in FIELDS else None,
        "state": state if type(state) is str and state in STATES else None,
        "validation_stage": (validation_stage if type(validation_stage) is str
                             and validation_stage in VALIDATION_STAGES else None),
        "source_version": (source_version if type(source_version) is str
                           and source_version in SOURCE_VERSIONS else None),
        "event_id": (_uuid(event_id) if kind == "webhook"
                     and stage in {"receipt_saved", "receipt_duplicate"} else None),
        "skew_seconds": (skew_seconds if kind == "webhook" and stage == "signature_rejected"
                         and type(skew_seconds) is int and abs(skew_seconds) <= 604800 else None),
    }
    event.update({key: value for key, value in values.items() if value is not None})
    level = logging.WARNING if stage in FAILURES else logging.INFO
    logger.log(level, json.dumps(event, ensure_ascii=True, separators=(",", ":")))


@contextmanager
def finance_scope(kind, *, request_id=None):
    token = trace.set(str(uuid4()))
    start = monotonic_ns()
    finance_event(kind, "service_started", request_id=request_id)
    try:
        yield
    except HTTPException as error:
        finance_event(kind, "service_failed", request_id=request_id, http_status=error.status_code,
                      code=error.detail, elapsed_ms=(monotonic_ns() - start) // 1000000)
        raise
    except Exception:
        finance_event(kind, "service_failed", request_id=request_id, http_status=500,
                      elapsed_ms=(monotonic_ns() - start) // 1000000)
        raise
    else:
        finance_event(kind, "service_completed", request_id=request_id,
                      elapsed_ms=(monotonic_ns() - start) // 1000000)
    finally:
        trace.reset(token)
