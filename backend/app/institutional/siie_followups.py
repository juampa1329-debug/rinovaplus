"""Reviewed SIIE Test follow-ups. Preserve the exact request across retries."""

import re
from datetime import date, datetime, timezone
from typing import Annotated, Literal
from uuid import UUID, NAMESPACE_URL, uuid5

import httpx2 as httpx
from fastapi import HTTPException, Query, Request
from pydantic import Field, StringConstraints

from app.institutional import siie_api, siie_environment, siie_records as records
from app.institutional.auth import authorize, rate
from app.institutional.channel_ingress import strict_json
from app.institutional.db import audit, uid
from app.institutional.financial_guidance import environment_name
from app.institutional.models import Strict
from app.institutional.policy import request_authority
from app.institutional.siie_registration_client import support_metadata
from app.institutional.siie_webhook import config
from app.institutional.store import transaction

PREFIX = "/api/institution/siie-registration/followups"
Positive = Annotated[int, Field(strict=True, gt=0, le=2147483647)]
QueryID = Annotated[int, Query(gt=0, le=2147483647)]
CommandUUID = Annotated[UUID, Field(strict=False)]
SafeText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
ERRORS = {
    "invalid_request", "applicant_not_in_period", "invalid_followup_state",
    "crm_followup_not_found", "followup_exists", "operation_changed", "revision_changed",
    "followup_binding_changed", "native_followup_changed", "body_too_large",
    "json_required", "unsupported_media_type", "unsupported_note_characters", "retry_operation",
}


class Followup(Strict):
    reviewed: Literal[True]
    operation_id: CommandUUID
    crm_id: CommandUUID
    applicant_id: Positive
    period_id: Positive
    state_id: Positive
    native_id: Positive | None = None
    revision: Annotated[int, Field(strict=True, ge=0, lt=2147483647)] = 0
    observation: SafeText
    next_contact: Annotated[str, Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")] | None = None


def iso_utc(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,7})?(?:Z|\+00:00)", value
    ):
        raise ValueError("invalid_utc")
    result = datetime.fromisoformat(value)
    if not 1753 <= result.year <= 9998:
        raise ValueError("invalid_utc")
    return result


def source_request(environment, payload, native_id, *, transport=None):
    token, _ = siie_api.credential()
    if not 32 <= len(token) <= 8192 or any(not 33 <= ord(c) <= 126 for c in token):
        return {"state": "rejected", "code": "siie_credential_invalid"}
    path = environment.endpoint("Api/CRM/v1/Seguimientos.aspx")
    method = "PUT" if native_id else "POST"
    query = {"idSeguimiento": native_id} if native_id else {}
    outcome = {}
    try:
        with httpx.Client(timeout=httpx.Timeout(30, connect=5), trust_env=False, follow_redirects=False,
                          transport=transport) as client:
            with client.stream(method, path, params=query, json=payload, headers={
                "X-API-Key": token, "Accept": "application/json",
            }) as response:
                status = response.status_code
                outcome = {"http_status": status, **support_metadata(response.headers)}
                correlation = response.headers.get("X-Correlation-ID", "")
                if re.fullmatch(r"[A-Za-z0-9_-]{1,100}", correlation):
                    outcome["correlation_id"] = correlation
                if status in {401, 403, 429}:
                    return {**outcome, "state": "retryable" if status == 429 else "rejected",
                            "code": "siie_rate_limited" if status == 429 else "siie_catalog_access_rejected"}
                raw = bytearray()
                for chunk in response.iter_bytes():
                    raw.extend(chunk)
                    if len(raw) > 65536:
                        raise ValueError("oversized_receipt")
                value = strict_json(raw)
        if not isinstance(value, dict):
            raise ValueError("invalid_receipt")
        if status == (200 if native_id else 201) and value.get("status") == "ok":
            data = value["data"]
            ids = ("idAspirante", "idPeriodo", "idSeguimiento", "revision")
            if any(type(data[k]) is not int or not 0 < data[k] <= 2147483647 for k in ids):
                raise ValueError("invalid_receipt_ids")
            if (any(data[k] != payload[k] for k in ids[:2])
                    or any(str(UUID(data[k])) != payload[k] for k in ("operationId", "idSeguimientoCrm"))
                    or (native_id and data["idSeguimiento"] != native_id)
                    or data["revision"] != payload["expectedRevision"] + 1):
                raise ValueError("receipt_scope_changed")
            iso_utc(data["recibidoUtc"])
            return {**outcome, "state": "confirmed", "data": {
                k: data[k] for k in (*ids, "operationId", "idSeguimientoCrm", "recibidoUtc")
            }}
        code = value.get("code")
        state = ("retryable" if status == 503 and code == "retry_operation" else
                 "rejected" if status in {400, 404, 409, 413, 415, 422} else "uncertain")
        return {**outcome, "state": state, "code": code if isinstance(code, str) and code in ERRORS else "siie_followup_unavailable"}
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError, RecursionError, HTTPException):
        return {**outcome, "state": "uncertain", "code": "siie_followup_receipt_unconfirmed"}


def _actor(c, settings):
    return authorize(c, settings, request_authority.get(), "crm.write")


def _slot(environment, actor, applicant_id, period_id):
    return str(uuid5(NAMESPACE_URL, f"rinova:siie-followup:{environment.fingerprint}:{actor}:{period_id}:{applicant_id}"))


def _enabled(c, settings, environment):
    return (environment_name(environment.document()) == "test"
            and siie_api.configured("admissions")
            and config(c, settings)["writes_enabled"])


def _view(private):
    return {**private["result"], "operation_id": private["draft"]["operation_id"],
            "available_at": private.get("available_at")}


def submit(settings, environment, applicant_id, period_id, *, command=None, retry=None):
    operation_id = str(command.operation_id) if command else uid(retry)
    with transaction(settings, True, permission="crm.write") as c:
        actor = _actor(c, settings)
        actor_id = str(actor["UserId"])
        slot_id = _slot(environment, actor_id, applicant_id, period_id)
        slot = records.get(c, settings, "sa", slot_id)
        previous = records.get(c, settings, "su", operation_id)
        now = datetime.now(timezone.utc)
        if previous:
            private = previous["private"]
            if private["slot"] != slot_id or (command and private["draft"] != command.model_dump(mode="json")):
                raise HTTPException(409, "operation_conflict")
            if not retry or private["result"]["state"] in {"confirmed", "rejected"}:
                return _view(private)
            if not slot or slot["private"]["operation_id"] != operation_id:
                raise HTTPException(409, "operation_conflict")
            if now.timestamp() < private["available_at"]:
                raise HTTPException(429, "siie_followup_wait", headers={
                    "Retry-After": str(max(1, int(private["available_at"] - now.timestamp() + 1)))
                })
        else:
            if not command:
                raise HTTPException(404, "siie_reference_not_found")
            if slot:
                latest = records.get(c, settings, "su", slot["private"]["operation_id"])
                if latest["private"]["result"]["state"] in {"pending", "retryable", "uncertain"}:
                    raise HTTPException(409, "siie_followup_reconcile_first")
            if (not command.operation_id.int or not command.crm_id.int
                    or bool(command.native_id) != bool(command.revision)):
                raise HTTPException(422, "siie_followup_invalid")
            if command.next_contact:
                try:
                    next_date = date.fromisoformat(command.next_contact)
                    if not 1753 <= next_date.year <= 9998:
                        raise ValueError
                except ValueError:
                    raise HTTPException(422, "siie_followup_invalid_date") from None
            author_name = actor["DisplayName"].strip()
            if not 1 <= len(author_name) <= 200:
                raise HTTPException(422, "siie_followup_author_invalid")
            payload = {
                "operationId": operation_id, "idSeguimientoCrm": str(command.crm_id),
                "idAspirante": applicant_id, "idPeriodo": period_id,
                "idEstadoSeguimiento": command.state_id, "expectedRevision": command.revision,
                "observacion": command.observation, "proximoContacto": command.next_contact,
                "ocurridoUtc": now.isoformat().replace("+00:00", "Z"),
                "autorCrmId": actor_id, "autorCrmNombre": author_name,
            }
            private = {"slot": slot_id, "draft": command.model_dump(mode="json"), "payload": payload}
        if not _enabled(c, settings, environment):
            raise HTTPException(409, "siie_followup_writes_disabled")
        if not rate(c, settings, "siie-followup-write", 30, 60):
            raise HTTPException(429, "siie_rate_limited", headers={"Retry-After": "60"})
        private = {**private, "available_at": now.timestamp() + 120, "result": {"state": "pending"}}
        claim = records.put(c, settings, "su", operation_id, {"state": "pending"}, private, previous)
        if not previous:
            records.put(c, settings, "sa", slot_id, {}, {"operation_id": operation_id}, slot)
        audit(c, settings, actor_id, "siie.followup.prepared", operation_id)
    siie_environment.require(environment.document())
    result = source_request(environment, private["payload"], private["draft"]["native_id"])
    with transaction(settings, True, anonymous=True) as c:
        current = records.get(c, settings, "su", operation_id)
        if current["revision"] != claim:
            return _view(current["private"])
        private = {**private, "result": result, "available_at": (
            datetime.now(timezone.utc).timestamp() + result.get("retry_after", 60)
            if result["state"] in {"retryable", "uncertain"} else None
        )}
        records.put(c, settings, "su", operation_id, {"state": result["state"]}, private, current)
        audit(c, settings, actor_id, "siie.followup." + result["state"], operation_id)
    return _view(private)


def install(app, settings):
    @app.get(PREFIX)
    def status(request: Request, applicant_id: QueryID, period_id: QueryID):
        environment = siie_environment.request_context(request)
        with transaction(settings, permission="crm.write") as c:
            actor = _actor(c, settings)
            slot = records.get(c, settings, "sa", _slot(environment, actor["UserId"], applicant_id, period_id))
            latest = records.get(c, settings, "su", slot["private"]["operation_id"]) if slot else None
            return {"enabled": _enabled(c, settings, environment), "latest": _view(latest["private"]) if latest else None}

    @app.post(PREFIX)
    def save(request: Request, command: Followup):
        environment = siie_environment.request_context(request)
        return submit(settings, environment, command.applicant_id, command.period_id, command=command)

    @app.post(PREFIX + "/{operation_id}/retry")
    def retry(request: Request, operation_id: str, applicant_id: QueryID, period_id: QueryID):
        environment = siie_environment.request_context(request)
        return submit(settings, environment, applicant_id, period_id, retry=operation_id)
