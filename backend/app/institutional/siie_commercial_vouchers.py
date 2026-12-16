"""Durable commercial voucher execution, scoped to a verified enrollment."""

from uuid import NAMESPACE_URL, uuid5

from fastapi import HTTPException

from app.institutional import siie_records
from app.institutional.siie_commercial_client import IDS, positive
from app.institutional.store import transaction


def enrollment_key(environment, registration):
    ids = "/".join(
        str(positive(registration[key]))
        for key in ("idInscripcion", "idOferta", "idPeriodo")
    )
    return str(
        uuid5(
            NAMESPACE_URL, f"rinovaplus/siie/commercial/{environment.fingerprint}/{ids}"
        )
    )


def enrollment_slice(registration):
    return {key: positive(registration[key]) for key in IDS}


def same_plan_terms(left, right):
    return all(left[key] == right[key] for key in ("idPlan", "detalles"))


class VoucherFlow:
    def __init__(self, settings, client, actor, guard):
        self.settings = settings
        self.client = client
        self.actor = actor
        self.guard = guard

    def tx(self, write=False):
        return transaction(self.settings, write, anonymous=True)

    def _state(self, cursor, identity, registration):
        record = siie_records.get(cursor, self.settings, "cv", identity)
        if record and record["private"]["registration"] != enrollment_slice(
            registration
        ):
            raise HTTPException(409, "siie_commercial_registration_changed")
        return record

    def _start(self, identity, registration, plan, kind, *, assignment=None):
        with self.tx(True) as cursor:
            self.actor(cursor)
            record = self._state(cursor, identity, registration)
            data = (
                record["private"]
                if record
                else {"registration": enrollment_slice(registration)}
            )
            if data.get("plan") and not same_plan_terms(data["plan"], plan):
                raise HTTPException(409, "siie_commercial_plan_review")
            if assignment is not None and data.get("assignment") != assignment:
                raise HTTPException(409, "siie_commercial_assignment_review")
            if data.get(kind):
                return data[kind]
            if data.get("pending"):
                raise HTTPException(
                    409, "siie_commercial_operation_needs_reconciliation"
                )
            siie_records.put(
                cursor,
                self.settings,
                "cv",
                identity,
                {"pending": kind},
                {**data, "plan": plan, "pending": kind},
                record,
            )
        return None

    def _complete(self, identity, registration, kind, result):
        # Persist the SIIE receipt even if a newer message or human takeover
        # made this delivery obsolete while the request was in flight.
        with self.tx(True) as cursor:
            record = self._state(cursor, identity, registration)
            if not record or record["private"].get("pending") != kind:
                raise HTTPException(409, "siie_commercial_operation_changed")
            data = {**record["private"], kind: result}
            del data["pending"]
            siie_records.put(
                cursor, self.settings, "cv", identity, {"pending": None}, data, record
            )

    def _operation(
        self, identity, registration, plan, kind, request, *, assignment=None
    ):
        self.guard()
        stored = self._start(identity, registration, plan, kind, assignment=assignment)
        if stored is not None:
            return stored
        result = request()
        self._complete(identity, registration, kind, result)
        return result

    def lookup(self, registration):
        identity = enrollment_key(self.client.environment, registration)
        self.guard()
        try:
            current = self.client.assigned_plan(registration)
        except HTTPException as error:
            if error.detail not in {"siie_commercial_plan_lookup_unavailable", "siie_commercial_unavailable"}:
                raise
            from time import sleep

            sleep(1)
            self.guard()
            current = self.client.assigned_plan(registration)
        with self.tx(True) as cursor:
            self.actor(cursor)
            record = self._state(cursor, identity, registration)
            stored = record["private"] if record else {"registration": enrollment_slice(registration)}
            pending = stored.get("pending")
            assignment = current.get("assignment")
            if not assignment:
                if stored.get("assignment") or stored.get("voucher"):
                    raise HTTPException(409, "siie_commercial_assignment_review")
                return {**current, "pending": pending}

            if stored.get("assignment") and stored["assignment"]["idPlanEstudiante"] != assignment["idPlanEstudiante"]:
                raise HTTPException(409, "siie_commercial_assignment_review")
            plan = current["plan"]
            current_terms = (stored.get("assignment") or {}).get("existing_plan", stored.get("plan"))
            if pending == "assignment" and current_terms and not same_plan_terms(current_terms, plan):
                raise HTTPException(409, "siie_commercial_assignment_review")
            if current_terms and same_plan_terms(current_terms, plan):
                plan = current_terms
            voucher = current.get("voucher")
            if old_voucher := stored.get("voucher"):
                if not voucher or any(old_voucher[key] != voucher[key] for key in ("idVolante", "idDetallePlanEst")):
                    raise HTTPException(409, "siie_commercial_voucher_review")
            if pending == "voucher" and not voucher:
                return {**current, "plan": plan, "pending": pending}

            updated = {**stored, "assignment": assignment, "plan": plan}
            updated.pop("pending", None)
            if voucher:
                updated["voucher"] = voucher
            if updated != stored:
                siie_records.put(cursor, self.settings, "cv", identity, {"pending": None}, updated, record)
            return {**current, "plan": plan, "pending": None}

    def _issue_checked(self, registration, confirmed_plan, *, require_assignment, cash_amount):
        identity = enrollment_key(self.client.environment, registration)
        current = self.lookup(registration)
        if current["pending"]:
            raise HTTPException(409, "siie_commercial_operation_needs_reconciliation")
        if not current.get("assignment"):
            if require_assignment or not current["can_assign"]:
                raise HTTPException(409, "siie_commercial_assignment_review")
            if not any(same_plan_terms(plan, confirmed_plan) for plan in self.client.plans(registration)):
                raise HTTPException(409, "siie_commercial_quote_changed")
            self._operation(identity, registration, confirmed_plan, "assignment",
                            lambda: self.client.assign(registration, confirmed_plan))
            current = self.lookup(registration)
        assignment, plan = current["assignment"], current["plan"]
        if cash_amount is not None and (
            not same_plan_terms(plan, confirmed_plan) or len(plan["detalles"]) != 1
            or plan["detalles"][0]["valor"] != cash_amount
        ):
            raise HTTPException(409, "siie_commercial_assignment_review")
        if current["pending"]:
            raise HTTPException(409, "siie_commercial_operation_needs_reconciliation")
        voucher = current["voucher"]
        if not voucher:
            voucher = self._operation(
                identity, registration, plan, "voucher",
                lambda: self.client.voucher(registration, assignment, expected_amount=cash_amount,
                                            detail_ids=current["detail_ids"]),
                assignment=assignment,
            )
        return voucher, plan

    def issue(self, registration, confirmed_plan, *, require_assignment=False, cash_amount=None):
        if self.client.plan_lookup_enabled:
            return self._issue_checked(registration, confirmed_plan, require_assignment=require_assignment,
                                       cash_amount=cash_amount)
        identity = enrollment_key(self.client.environment, registration)
        # Only reuse a stored PDF for the same enrollment and selected plan.
        self.guard()
        with self.tx() as cursor:
            self.actor(cursor)
            record = self._state(cursor, identity, registration)
            stored = record["private"] if record else {}
        if stored.get("plan") and not same_plan_terms(stored["plan"], confirmed_plan):
            raise HTTPException(409, "siie_commercial_plan_review")
        if stored.get("pending"):
            raise HTTPException(409, "siie_commercial_operation_needs_reconciliation")
        assignment = stored.get("assignment")
        if require_assignment and not assignment:
            raise HTTPException(409, "siie_commercial_assignment_review")
        voucher = stored.get("voucher")
        if not voucher and not assignment:
            if not any(same_plan_terms(current, confirmed_plan) for current in self.client.plans(registration)):
                raise HTTPException(409, "siie_commercial_quote_changed")
            assignment = self._operation(
                identity, registration, confirmed_plan, "assignment",
                lambda: self.client.assign(registration, confirmed_plan),
            )
        assigned_plan = (assignment or {}).get("existing_plan", confirmed_plan)
        if cash_amount is not None and (
            not same_plan_terms(assigned_plan, confirmed_plan) or len(assigned_plan["detalles"]) != 1
            or assigned_plan["detalles"][0]["valor"] != cash_amount
        ):
            raise HTTPException(409, "siie_commercial_assignment_review")
        if not voucher:
            voucher = self._operation(
                identity,
                registration,
                confirmed_plan,
                "voucher",
                lambda: self.client.voucher(registration, assignment, **(
                    {"expected_amount": cash_amount} if cash_amount is not None else {}
                )),
                assignment=assignment,
            )
        return voucher, assigned_plan

    def pdf(self, voucher):
        self.guard()
        return self.client.pdf(voucher)
