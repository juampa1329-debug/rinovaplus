"""Environment-scoped intake for the native SIIE admissions form."""

import hmac
import logging
import os
import re
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID, uuid5

from fastapi import HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from starlette.concurrency import run_in_threadpool

from app.institutional import siie_environment
from app.institutional import siie_records as records
from app.institutional.channel_ingress import strict_json
from app.institutional.crypto import canonical
from app.institutional.db import audit, bound_hash, institution
from app.institutional.siie_webhook import Positive
from app.institutional.store import transaction

PATH = "/hooks/siie/aspirantes/v1"
API = "/api/institution/siie-registration/applicant-webhook"
TOKEN_ENV = "SIIE_APPLICANTS_WEBHOOK_TOKEN"
TEST_BASE = "https://siieplus.online/SIIEWebPlusTest/"
PRODUCTION_BASE = "https://siieplus.online/SIIEWEBPLUS/"
BASES = {"test": TEST_BASE, "production": PRODUCTION_BASE}
MAX_BODY = 16_384
TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{29,512}")
BEARER_PATTERN = re.compile(r"(?i:Bearer) (" + TOKEN_PATTERN.pattern + r")")
LOG = logging.getLogger(__name__)

Name = Annotated[str, Field(min_length=1, max_length=100, pattern=r"\S")]
OptionalText = Annotated[str, Field(max_length=100)] | None
NativeFlag = int | bool | Annotated[str, Field(max_length=20)] | None


def validate_date(value):
    if not re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,7})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])",
        value,
    ):
        raise ValueError("time_zone_required")
    datetime.fromisoformat(value)
    return value


class Applicant(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    Id_Aspirante: Positive
    Id_DocAspirante: Annotated[str, Field(min_length=1, max_length=16, pattern=r"\S")]
    TipoId: Annotated[int, Field(gt=0, le=255)]
    NombreAspirante: Name
    PrimerApellido: OptionalText
    SegundoApellido: OptionalText
    Telefono: OptionalText
    Celular: OptionalText
    Mail: OptionalText
    Id_PrgOfrecido: Positive
    Cnfrmdo: NativeFlag
    Id_Periodo: Positive
    Interna: NativeFlag


class Event(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    schema_version: Literal["siie-aspirantes-v1"]
    event_type: Literal["applicant.created"]
    environment: Literal["test", "production"]
    event_id: Annotated[str, Field(min_length=36, max_length=36)]
    occurred_at: Annotated[str, Field(max_length=40)]
    data: Applicant

    _date = field_validator("occurred_at")(validate_date)

    @field_validator("event_id")
    @classmethod
    def event_uuid(cls, value):
        identifier = UUID(value)
        if not identifier.int or str(identifier) != value.lower():
            raise ValueError("invalid_event_uuid")
        return str(identifier)


def active_environment():
    try:
        base = siie_environment.current().base_url.casefold()
        return next(
            (name for name, url in BASES.items() if url.casefold() == base), None
        )
    except HTTPException:
        return None


def configured_token():
    token = os.getenv(TOKEN_ENV, "")
    return token if TOKEN_PATTERN.fullmatch(token) else ""


def applicant_ref(settings, applicant_id, environment="test"):
    return str(
        uuid5(
            UUID(institution(settings)),
            f"siie-applicant:{BASES[environment]}:{applicant_id}",
        )
    )


def receipt_ref(settings, event):
    return str(
        uuid5(
            UUID(institution(settings)),
            f"siie-applicant-event:{BASES[event.environment]}:{event.event_id}",
        )
    )


def existing_receipt(c, settings, event):
    receipt = records.get(c, settings, "ar", receipt_ref(settings, event))
    if receipt or event.environment != "test":
        return receipt
    # Old Test receipts used the raw event UUID. Only recognize those whose
    # applicant link proves the legacy Test namespace, never another origin.
    legacy = records.get(c, settings, "ar", event.event_id)
    if legacy:
        link_id = legacy["private"].get("link")
        link = records.get(c, settings, "al", link_id) if link_id else None
        applicant = link["metadata"].get("applicant_id") if link else None
        if applicant and link_id == applicant_ref(settings, applicant, "test"):
            return legacy
    return None


def parse(raw):
    try:
        event = Event.model_validate(strict_json(raw.decode("utf-8")))
        canonical(
            event.model_dump()
        )  # Reject escaped unpaired surrogates as invalid JSON.
        return event
    except ValidationError as error:
        for issue in error.errors(
            include_input=False, include_context=False, include_url=False
        )[:8]:
            loc = issue["loc"]
            field = loc[0] if loc and loc[0] in Event.model_fields else "$"
            if field == "data" and len(loc) > 1:
                field += "." + (loc[1] if loc[1] in Applicant.model_fields else "$")
            LOG.warning(
                "siie_applicant_webhook_invalid field=%s code=%s", field, issue["type"]
            )
    except (ValueError, UnicodeError, RecursionError):
        LOG.warning("siie_applicant_webhook_invalid field=$ code=invalid_json")
    raise HTTPException(422, "siie_applicant_webhook_invalid_event") from None


def without_empty_values(data):
    return {field: None if value == "" else value for field, value in data.items()}


def store(settings, event):
    data = without_empty_values(event.data.model_dump())
    link_ref = applicant_ref(settings, event.data.Id_Aspirante, event.environment)
    # Preserve the original event values in the receipt fingerprint, including
    # for retries of events accepted before empty values were stored as null.
    digest = bound_hash(
        settings, event.model_dump(), "siie_applicant_webhook_event"
    ).hex()
    with transaction(settings, True, anonymous=True) as c:
        receipt = existing_receipt(c, settings, event)
        if receipt:
            if not hmac.compare_digest(receipt["private"]["digest"], digest):
                raise HTTPException(409, "siie_applicant_webhook_event_conflict")
        else:
            link = records.get(c, settings, "al", link_ref)
            if link and canonical(
                without_empty_values(link["private"]["data"])
            ) != canonical(data):
                raise HTTPException(409, "siie_applicant_webhook_reference_conflict")
            if not link:
                records.put(
                    c,
                    settings,
                    "al",
                    link_ref,
                    {
                        "environment": event.environment,
                        "applicant_id": event.data.Id_Aspirante,
                        "period_id": event.data.Id_Periodo,
                        "offer_id": event.data.Id_PrgOfrecido,
                        "event_id": event.event_id,
                    },
                    {"data": data, "occurred_at": event.occurred_at},
                )
            records.put(
                c,
                settings,
                "ar",
                receipt_ref(settings, event),
                {"environment": event.environment},
                {"digest": digest, "link": link_ref},
            )
            audit(
                c,
                settings,
                None,
                "siie.applicant_webhook.received",
                event.event_id,
                kind=event.event_type,
            )
    return {
        "received": True,
        "duplicate": receipt is not None,
        "event_id": event.event_id,
        "idAspirante": event.data.Id_Aspirante,
    }


def install(app, settings):
    from app.institutional import siie_applicant_crm

    siie_applicant_crm.install(app, settings)

    @app.post(PATH, include_in_schema=False)
    async def receive(request: Request):
        environment = active_environment()
        if not environment:
            raise HTTPException(404, "siie_applicant_webhook_environment_unavailable")
        token = configured_token()
        if not token:
            raise HTTPException(
                503,
                "siie_applicant_webhook_not_configured",
                headers={"Retry-After": "300"},
            )
        headers = request.headers.getlist("authorization")
        match = BEARER_PATTERN.fullmatch(headers[0]) if len(headers) == 1 else None
        if request.url.query or not match or not hmac.compare_digest(match[1], token):
            raise HTTPException(403, "siie_applicant_webhook_token_rejected")
        if (
            request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
            != "application/json"
        ):
            raise HTTPException(415, "siie_applicant_webhook_json_required")
        raw = bytearray()
        async for chunk in request.stream():
            if len(raw) + len(chunk) > MAX_BODY:
                raise HTTPException(413, "siie_applicant_webhook_too_large")
            raw.extend(chunk)
        event = parse(raw)
        if event.environment != environment:
            raise HTTPException(409, "siie_applicant_webhook_environment_mismatch")
        return await run_in_threadpool(store, settings, event)

    @app.get(API)
    def list_applicants(
        offset: Annotated[int, Query(ge=0, le=1000000)] = 0,
        applicant_id: Annotated[int, Query(gt=0, le=2147483647)] | None = None,
        review_only: bool = False,
    ):
        environment = active_environment()
        active = environment is not None
        page = {"items": [], "has_more": False}
        if active:
            with transaction(settings, permission="crm.read") as c:
                if applicant_id is None:
                    page = records.recent(
                        c,
                        settings,
                        "al",
                        offset=offset,
                        environment=environment,
                        review_only=review_only,
                    )
                else:
                    link = records.get(
                        c,
                        settings,
                        "al",
                        applicant_ref(settings, applicant_id, environment),
                    )
                    if link:
                        page["items"] = [link["metadata"]]
        return {
            **page,
            "active": active,
            "environment": environment,
            "test_active": environment == "test",
            "token_configured": bool(active and configured_token()),
        }

    @app.get(API + "/{applicant_id}")
    def detail(applicant_id: int):
        environment = active_environment()
        if not environment or not 1 <= applicant_id <= 2147483647:
            raise HTTPException(404, "siie_applicant_webhook_record_not_found")
        with transaction(settings, permission="crm.write") as c:
            link = records.get(
                c, settings, "al", applicant_ref(settings, applicant_id, environment)
            )
            if not link:
                raise HTTPException(404, "siie_applicant_webhook_record_not_found")
            return {
                **link["metadata"],
                **link["private"],
                "revision": link["revision"],
                "candidates": [
                    {"contact_id": str(v["ContactId"]), "name": v["Name"]}
                    for v in siie_applicant_crm.candidates(
                        c, settings, link["private"]["data"]
                    )
                ]
                if link["metadata"].get("code")
                == "siie_applicant_existing_contact_review"
                else [],
                "data": without_empty_values(link["private"]["data"]),
            }
