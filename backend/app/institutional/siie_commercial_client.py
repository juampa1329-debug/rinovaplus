"""SIIE payment vouchers for existing registrations outside PRE-ICFES."""

import logging
import os
import re
from datetime import date
from urllib.parse import unquote, urlencode, urljoin, urlsplit

import httpx2 as httpx
from fastapi import HTTPException

from app.institutional import siie_environment, siie_identity, siie_registration_client
from app.institutional.channel_ingress import strict_json
from app.institutional.siie_preicfes_log import provider_error_code

logger = logging.getLogger("uvicorn.error.siie_commercial")

ROUTES = {
    "catalogs": ("GET", "CatalogosInscripcion.aspx", {200}),
    "registration": ("POST", "ConsultaInscripcion.aspx", {200}),
    "plans": ("GET", "Commercial/FinancialPlans.aspx", {200}),
    "assigned_plan": ("GET", "Commercial/ConsultarPlan.aspx", {200}),
    "assignment": ("POST", "Commercial/AsignarPlan.aspx", {201}),
    "voucher": ("POST", "Commercial/GenerarVolante.aspx", {200, 201}),
}
IDS = ("idInscripcion", "idEstudiante", "idOferta", "idPeriodo")
PDF_LIMIT = 10 * 1024 * 1024
REVIEW_CODES = {"registration_ambiguous", "revision_presencial"}


def invalid():
    raise HTTPException(502, "siie_commercial_invalid_response")


def positive(value):
    if type(value) is not int or not 1 <= value <= 2147483647:
        invalid()
    return value


def native_id(value):
    # FinancialPlans.aspx returns IDs as decimal strings. The outgoing POSTs
    # still send JSON numbers, including the selected plan and assignment IDs.
    if isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,9}", value):
        value = int(value)
    return positive(value)


def bounded(response, limit):
    body = bytearray()
    for chunk in response.iter_bytes():
        body.extend(chunk)
        if len(body) > limit:
            invalid()
    return bytes(body)


def rows(value):
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        invalid()
    return value


def collection(data, key):
    nested = data.get("catalogos")
    return rows(data.get(key, nested.get(key) if isinstance(nested, dict) else None))


def pdf_location(environment, supplied):
    if (
        not isinstance(supplied, str)
        or not 1 <= len(supplied) <= 2048
        or re.search(r"[\s\x00-\x1f\x7f\\]", supplied)
    ):
        invalid()
    base = urlsplit(environment.base_url)
    # SIIE can return an absolute, root-relative or installation-relative URL.
    try:
        raw = urlsplit(supplied)
        origin = environment.base_url
        if not raw.scheme and not raw.path.startswith(("/", "Api/", "api/")):
            origin = environment.endpoint("Api/CRM/v1/Commercial") + "/"
            if raw.path.casefold().startswith("commercial/"):
                origin = environment.endpoint("Api/CRM/v1") + "/"
        url = urljoin(origin, supplied)
        parsed = urlsplit(url)
    except ValueError:
        invalid()
    if (
        parsed.scheme != base.scheme
        or parsed.netloc.lower() != base.netloc.lower()
        or raw.fragment
        or raw.netloc
        and not raw.scheme
        or any(part in {".", ".."} for part in unquote(raw.path).split("/"))
        or not parsed.path.casefold().startswith(base.path.casefold() + "api/crm/v1/")
        or re.search(r"[%\\]", parsed.path)
    ):
        invalid()
    return url


class CommercialClient:
    def __init__(self, environment, *, transport=None):
        self.environment = environment
        self.transport = transport

    @property
    def plan_lookup_enabled(self):
        origin = self.environment.base_url.casefold()
        return origin == siie_environment.TEST_ORIGIN.casefold() or (
            origin == "https://siieplus.online/siiewebplus/"
            and os.getenv("SIIE_COMMERCIAL_PLAN_LOOKUP_PRODUCTION") == "true"
        )

    def _stream(self, method, url, headers, limit, **kwargs):
        siie_environment.require(self.environment.document())
        try:
            with httpx.Client(
                timeout=httpx.Timeout(15, connect=5),
                trust_env=False,
                follow_redirects=False,
                transport=self.transport,
            ) as client:
                with client.stream(method, url, headers=headers, **kwargs) as response:
                    if response.status_code in {401, 403}:
                        raise HTTPException(502, "siie_commercial_access_rejected")
                    if 300 <= response.status_code < 400:
                        invalid()
                    return (
                        response.status_code,
                        response.headers.get("Content-Type", ""),
                        bounded(response, limit),
                    )
        except httpx.HTTPError:
            raise HTTPException(502, "siie_commercial_unavailable") from None

    def _request(self, route, values=None):
        method, path, accepted = ROUTES[route]
        _, headers = siie_registration_client.endpoint("catalogs")
        kwargs = {"params": values} if method == "GET" else {"json": values}
        status, _, raw = self._stream(
            method,
            self.environment.endpoint("Api/CRM/v1/" + path),
            headers,
            2 * 1024 * 1024,
            **kwargs,
        )
        if route == "registration" and status == 404:
            raise HTTPException(404, "siie_commercial_registration_not_found")
        if route == "assigned_plan" and status >= 500:
            logger.warning("siie_commercial_plan_lookup_unavailable endpoint=%s status=%d", path, status)
            raise HTTPException(503, "siie_commercial_plan_lookup_unavailable")
        try:
            value = strict_json(raw)
        except (ValueError, RecursionError):
            if method == "POST" and status not in accepted:
                logger.warning("siie_commercial_response_rejected endpoint=%s status=%d", path, status)
            invalid()
        if not isinstance(value, dict):
            invalid()
        data = value.get("data", value)
        if not isinstance(data, dict):
            invalid()
        code = value.get("code") or data.get("code") or value.get("codigo") or data.get("codigo")
        if isinstance(code, str) and code in REVIEW_CODES:
            raise HTTPException(409, "siie_commercial_" + code)
        if status not in accepted and not (
            route == "assignment" and status == 409 and code == "plan_existente"
        ):
            if method == "POST":
                safe_code = code if code in ("concepto_incompatible", "plan_pagado") else provider_error_code(code)
                logger.warning(
                    "siie_commercial_response_rejected endpoint=%s status=%d provider_code=%s",
                    path, status, safe_code or "unknown",
                )
            if route == "voucher" and status == 409:
                if code == "plan_pagado" and self.environment.base_url == siie_environment.TEST_ORIGIN:
                    raise HTTPException(409, "siie_commercial_no_pending_installments")
                raise HTTPException(409, "siie_commercial_voucher_review")
            raise HTTPException(502, "siie_commercial_operation_unconfirmed")
        return status, data

    def catalogs(self):
        return self._request("catalogs")[1]

    def registration(self, catalogs, document, offer, period):
        offer, period = positive(offer), positive(period)
        if not any(
            item.get("valor") == offer for item in collection(catalogs, "ofertas")
        ):
            raise HTTPException(409, "siie_commercial_offer_unverified")
        types = {
            positive(item["valor"])
            for item in collection(catalogs, "tiposDocumento")
            if siie_identity.type_input(item.get("nombre")) == document.get("type")
        }
        number = document.get("number")
        if (
            len(types) != 1
            or not isinstance(number, str)
            or not re.fullmatch(r"[A-Za-z0-9]{4,16}", number)
        ):
            raise HTTPException(422, "siie_commercial_document_required")
        _, data = self._request(
            "registration",
            {
                "tipoId": types.pop(),
                "documento": number,
                "idOferta": offer,
                "idPeriodo": period,
            },
        )
        ids = {key: positive(data.get(key)) for key in IDS}
        if (ids["idOferta"], ids["idPeriodo"]) != (offer, period):
            invalid()
        return ids

    def plans(self, registration):
        data = self._request(
            "plans", {"idProgramaOfrecido": positive(registration["idOferta"])}
        )[1]
        if any(
            key in data and native_id(data[key]) != expected
            for key, expected in {
                "idProgramaOfrecido": registration["idOferta"],
                "idPeriodo": registration["idPeriodo"],
            }.items()
        ):
            invalid()
        options = [plan(item) for item in rows(data.get("planes"))]
        schedules = {
            (item["idPlan"], tuple((row["concepto"], row["fechaPago"], row["valor"]) for row in item["detalles"]))
            for item in options
        }
        if len(options) != len(schedules):
            invalid()
        if self.environment.base_url == siie_environment.TEST_ORIGIN:
            if cash := customs_cash_test_option(registration, options):
                options.append(cash)
        return options

    def assigned_plan(self, registration):
        student, offer, period = (positive(registration[key]) for key in ("idEstudiante", "idOferta", "idPeriodo"))
        _, data = self._request("assigned_plan", {"idEstudiante": student, "idProgramaOfrecido": offer})
        has_plan, can_assign = data.get("tienePlan"), data.get("puedeAsignar")
        if type(has_plan) is not bool or type(can_assign) is not bool or (has_plan and can_assign):
            invalid()
        if any(native_id(data.get(key)) != expected for key, expected in {
            "idEstudiante": student, "idProgramaOfrecidoSolicitado": offer, "idPeriodo": period,
        }.items()):
            raise HTTPException(409, "siie_commercial_assignment_review")
        plans = rows(data.get("planes") if data.get("planes") is not None else [])
        if not has_plan:
            if plans:
                invalid()
            return {"can_assign": can_assign}
        program = native_id(data.get("idProgramaSolicitado"))
        matching = [value for value in plans if value.get("coincidePrograma") is True]
        if len(matching) != 1:
            raise HTTPException(409, "siie_commercial_assignment_review")
        item = matching[0]
        if any(native_id(item.get(key)) != expected for key, expected in {
            "idEstudiante": student, "idPrograma": program, "idPeriodo": period,
        }.items()) or any(key in item and native_id(item[key]) != expected for key, expected in {
            "idProgramaOfrecido": offer, "idInscripcion": registration["idInscripcion"],
        }.items()):
            raise HTTPException(409, "siie_commercial_assignment_review")
        assignment_id = native_id(item.get("idPlanEstudiante"))
        plan_id = native_id(item.get("idPlan"))
        test = self.environment.base_url == siie_environment.TEST_ORIGIN
        missing_details = test and "detalles" in item and item["detalles"] in (None, [])
        details = [] if missing_details else rows(item.get("detalles"))
        terms = [] if missing_details else schedule(details)
        detail_ids = [native_id(detail.get("idDetallePlanEst")) for detail in details]
        if len(set(detail_ids)) != len(detail_ids):
            invalid()
        # ConsultarPlan shows issued vouchers, but it does not confirm payments.
        # Use later vouchers only to reconcile a receipt, not as proof of payment.
        by_date = sorted(range(len(terms)), key=lambda index: terms[index]["fechaPago"])
        vouchers = {}
        for index in by_date if test else by_date[:1]:
            linked = details[index].get("volantes")
            volantes = rows(linked if linked is not None else [])
            if len(volantes) > 1 and index == by_date[0]:
                raise HTTPException(409, "siie_commercial_voucher_review")
            if len(volantes) != 1:
                continue
            voucher_id = native_id(volantes[0].get("idVolante"))
            query = urlencode({"idEstudiante": student, "idPlanEstudiante": assignment_id,
                               "idDetallePlanEst": detail_ids[index], "idVolante": voucher_id})
            vouchers[detail_ids[index]] = {"idVolante": voucher_id, "idDetallePlanEst": detail_ids[index],
                       "pdfUrl": self.environment.endpoint("Api/CRM/v1/Commercial/VolantePdf.aspx") + "?" + query}
        return {"can_assign": False, "assignment": {"idPlanEstudiante": assignment_id},
                "plan": {"idPlan": plan_id, "nombre": f"Plan {plan_id}", "detalles": terms},
                "voucher": vouchers.get(detail_ids[by_date[0]]) if by_date else None,
                "detail_ids": tuple(detail_ids[index] for index in by_date),
                **({"vouchers": vouchers} if test else {})}

    def assign(self, registration, option):
        student = positive(registration["idEstudiante"])
        offer = positive(registration["idOferta"])
        status, data = self._request(
            "assignment",
            {
                "idEstudiante": student,
                "idProgramaOfrecido": offer,
                "plan": {"idPlan": option["idPlan"], "detalles": option["detalles"]},
            },
        )
        matches = []
        catalog = None
        for item in rows(data.get("planes")):
            scope = dict(item)
            for key in ("idEstudiante", "idProgramaOfrecido", "idPeriodo", "idInscripcion"):
                if key not in scope and key in data:
                    scope[key] = data[key]
            expected = {
                "idEstudiante": student,
                "idProgramaOfrecido": offer,
                "idPeriodo": registration["idPeriodo"],
                "idInscripcion": registration["idInscripcion"],
            }
            if any(
                key in scope and native_id(scope[key]) != identity
                for key, identity in expected.items()
            ):
                continue
            if status == 409:
                if not {"idPeriodo", "idPlan"} <= scope.keys():
                    continue
                if "idProgramaOfrecido" not in scope:
                    if "idPrograma" not in scope:
                        continue
                    catalog = catalog if catalog is not None else self.catalogs()
                    offers = program_offers(catalog, native_id(scope["idPrograma"]), registration["idPeriodo"])
                    if offers != {offer}:
                        continue
            plan_id = native_id(scope["idPlan"]) if "idPlan" in scope else option["idPlan"]
            installments = item.get("detalles", item.get("cronograma"))
            details = [] if status == 409 and installments == [] else schedule(installments)
            same_plan = plan_id == option["idPlan"] and details == option["detalles"]
            if status == 201 and not same_plan:
                continue
            assignment = {"idPlanEstudiante": native_id(item.get("idPlanEstudiante"))}
            if not same_plan:
                # SIIE already assigned this verified enrollment. Catalogue terms
                # belong to new plans; the existing assignment owns its schedule.
                assignment["existing_plan"] = {"idPlan": plan_id, "detalles": details}
            matches.append(assignment)
        if len(matches) != 1:
            raise HTTPException(409, "siie_commercial_assignment_review")
        return matches[0]

    def voucher(self, registration, assignment, *, expected_amount=None, detail_ids=()):
        student = positive(registration["idEstudiante"])
        assignment_id = positive(assignment["idPlanEstudiante"])
        status, data = self._request(
            "voucher", {"idEstudiante": student, "idPlanEstudiante": assignment_id}
        )
        matches = {
            **registration,
            "idPlanEstudiante": assignment_id,
            "idProgramaOfrecido": registration["idOferta"],
        }
        if (
            status == 200
            and data.get("reutilizado") is not True
            or any(
                key in data and native_id(data[key]) != value
                for key, value in matches.items()
            )
            or expected_amount is not None and (
                data.get("valor") != expected_amount or data.get("moneda", "COP") != "COP"
            )
        ):
            invalid()
        detail_id = native_id(data.get("idDetallePlanEst"))
        if detail_ids and detail_id not in detail_ids:
            invalid()
        return {
            "idVolante": native_id(data.get("idVolante")),
            "idDetallePlanEst": detail_id,
            "pdfUrl": pdf_location(self.environment, data.get("pdfUrl")),
        }

    def pdf(self, voucher):
        _, headers = siie_registration_client.endpoint("catalogs")
        status, media_type, data = self._stream(
            "GET",
            pdf_location(self.environment, voucher["pdfUrl"]),
            {**headers, "Accept": "application/pdf"},
            PDF_LIMIT,
        )
        if (
            status != 200
            or media_type.split(";", 1)[0].strip().lower() != "application/pdf"
            or not data.startswith(b"%PDF-")
        ):
            invalid()
        return data


def program_offers(catalog, program, period):
    return {
        native_id(item["valor"]) for item in collection(catalog, "ofertas")
        if item.get("idPrograma") is not None and native_id(item["idPrograma"]) == program
        and native_id(item.get("idPeriodo") or catalog.get("idPeriodo")) == period
    }


def schedule(value):
    result = []
    for item in rows(value):
        concept, day, amount = (
            item.get(key) for key in ("concepto", "fechaPago", "valor")
        )
        if type(amount) is float and amount.is_integer():
            amount = int(amount)
        if isinstance(day, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}T00:00:00", day):
            day = day[:10]
        if (
            not isinstance(concept, str)
            or not concept.strip()
            or len(concept) > 200
            or not isinstance(day, str)
            or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day)
            or type(amount) is not int
            or not 0 <= amount <= 2147483647
        ):
            invalid()
        try:
            date.fromisoformat(day)
        except ValueError:
            invalid()
        result.append({"concepto": concept, "fechaPago": day, "valor": amount})
    if not result or len(result) > 48:
        invalid()
    return result


def plan(item):
    label = item.get("nombrePlan", item.get("nombre"))
    if not isinstance(label, str) or not label.strip() or len(label) > 200:
        invalid()
    result = {
        "idPlan": native_id(item.get("idPlan")),
        "nombre": label,
        "detalles": schedule(item.get("cronograma", item.get("detalles"))),
    }
    ordinary = item.get("valorOrdinario")
    if type(ordinary) is float and ordinary.is_integer():
        ordinary = int(ordinary)
    if type(ordinary) is int and 1 <= ordinary <= 2147483647:
        result["valorOrdinario"] = ordinary
    return result


def customs_cash_test_option(registration, options):
    # CBN confirmed this due date and concept. Validate the assignment before
    # enabling a derived single-payment schedule in production.
    if (registration["idOferta"], registration["idPeriodo"]) != (1191, 129) or len(options) != 1:
        return None
    option = options[0]
    details = option["detalles"]
    if option["idPlan"] != 749 or not option.get("valorOrdinario") or len(details) < 2:
        return None
    deposits = [row for row in details if row["concepto"].strip().casefold() == "abono inicial"]
    if len(deposits) != 1 or deposits[0]["fechaPago"] != "2026-12-17":
        return None
    return {
        **option,
        "nombre": "Contado",
        "detalles": [{
            "concepto": "MATRICULA",
            "fechaPago": deposits[0]["fechaPago"],
            "valor": option["valorOrdinario"],
        }],
    }
