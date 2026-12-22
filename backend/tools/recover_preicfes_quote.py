"""Revalidate one already verified PRE-ICFES chat and queue its financed quote."""

import argparse
import json
import os
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from app.institutional import db, postgres_rehearsal, siie_agent
from app.institutional import siie_environment as environments
from app.institutional import siie_onboarding as intake
from app.institutional import siie_preicfes as finance
from app.institutional import siie_records as records
from app.institutional.financial_guidance import environment_name
from app.institutional.store import transaction


def review_target(c, settings, conversation, registration, expected_amount):
    grants = siie_agent.granted_flows(c, settings, conversation)
    if len(grants) != 1:
        raise HTTPException(409, "siie_automation_delivery_review")
    flow_id = grants[0]
    value = finance.flow(c, settings, flow_id)
    private = finance.live(c, settings, value)
    siie_agent.check_grant(private)
    grant = private["agent_permission"]
    job_id = grant.get("preparation_job")
    job = records.get(c, settings, "so", job_id) if job_id else None
    if (
        not job
        or environment_name(private["environment"]) != "produccion"
        or private["sender"]["conversationId"] != conversation
        or private["ids"]["idInscripcion"] != registration
        or not private.get("application_access")
        or private.get("scoped_job") != job_id
        or grant.get("flow_id") != flow_id
        or not grant.get("auto_issue_on_choice")
    ):
        raise HTTPException(409, "siie_case_permission_required")
    prepared = job["private"]
    if (
        prepared.get("flow_id") != flow_id
        or prepared.get("sender") != private["sender"]
        or prepared.get("environment") != private["environment"]
        or not prepared.get("initial_vouchers")
        or not prepared.get("proof")
    ):
        raise HTTPException(409, "siie_case_permission_required")
    if prior := prepared.get("reviewed_quote"):
        if prior["amount_cop"] != expected_amount:
            raise HTTPException(409, "siie_case_plan_mismatch")
        return None
    if job["metadata"]["state"] != "completed" or any(
        private.get(key)
        for key in ("assignment", "pending", "order", "provider_assignment_id")
    ):
        raise HTTPException(409, "siie_automation_delivery_review")
    intake.require_job_authority(c, settings, prepared)
    _, control, incoming = intake.chat(c, settings, private["sender"])
    if siie_agent.option_mode(
        incoming["Body"]
    ) != "FINANCIADO" and not siie_agent.explicit_mode(incoming["Body"], "FINANCIADO"):
        raise HTTPException(409, "siie_finance_explicit_choice_required")
    selected = prepared.get("outputs", {}).get(prepared.get("ready_key"), {})
    if "FINANCIADO" not in selected.get("numbered_modes", []):
        raise HTTPException(409, "siie_automation_delivery_review")
    delivered = db.one(
        c,
        "SELECT j.State,m.Sequence FROM crm_channels2.SendJob j "
        "JOIN crm.Message m ON m.MessageId=j.MessageId WHERE j.InstitutionId=? "
        "AND j.QueueId=? AND j.MessageId=? AND j.IdentityId=? AND j.IntegrationId=? "
        "AND m.ConversationId=?",
        db.institution(settings),
        selected["queue"],
        selected["message"],
        private["sender"]["identity_id"],
        private["sender"]["channelAccountId"],
        conversation,
    )
    if (
        not delivered
        or delivered["State"] not in intake.ACCEPTED
        or delivered["Sequence"] >= incoming["Sequence"]
    ):
        raise HTTPException(409, "siie_automation_delivery_review")
    contact = records.get(c, settings, "sg", private["sender"]["contact_id"])
    identity = contact["private"].get("identification", {}) if contact else {}
    document = prepared["declaration"]
    if (
        identity.get("number_status") != "matched_siie"
        or identity.get("type") != document["type"]
        or identity.get("number") != document["number"]
        or not intake.same_application_document(
            c,
            settings,
            prepared,
            hours=intake.REVIEWED_QUOTE_DOCUMENT_HOURS,
        )
    ):
        raise HTTPException(409, "siie_automation_identity_required")
    return value, job_id, job, control["Epoch"], db.uid(str(incoming["MessageId"]))


def refresh(settings, conversation, registration, expected_amount, *, apply=False):
    with transaction(settings, anonymous=True) as c:
        target = review_target(c, settings, conversation, registration, expected_amount)
    if target is None:
        return {"state": "already_requested"}
    value, job_id, job, epoch, message = target
    private, prepared = value["private"], job["private"]
    environment = private["environment"]
    ids, document = private["ids"], prepared["declaration"]
    lookup = finance.source.request(
        "document_lookup",
        {
            "tipoId": finance.source.document_type_id(environment, document["type"]),
            "documento": document["number"],
            "idOferta": ids["idOferta"],
            "idPeriodo": ids["idPeriodo"],
        },
        environment,
    )["data"]
    if not intake.preicfes(lookup.get("programa", "")) or any(
        lookup.get(key) != ids[key] for key in finance.source.IDS
    ):
        raise HTTPException(409, "siie_finance_registration_mismatch")
    if finance.source.request("assignment_state", ids, environment)["data"][
        "assignments"
    ]:
        raise HTTPException(409, "siie_automation_delivery_review")
    terms = finance.source.request("plans", ids, environment)["data"]["options"]
    financed = [option for option in terms if option["mode"] == "FINANCIADO"]
    if len(financed) != 1:
        raise HTTPException(409, "siie_automation_plan_ambiguous")
    review = {
        "mode": "FINANCIADO",
        "amount_cop": expected_amount,
        "epoch": epoch,
        "expires_at": (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat(),
    }
    installment = finance.scoped_installment(financed[0], review)
    result = {
        "state": "ready_to_request",
        "initial_cop": installment["amountCop"],
        "due_date": installment["dueDate"],
    }
    if not apply:
        return result
    with transaction(settings, True, anonymous=True) as c:
        current = review_target(
            c, settings, conversation, registration, expected_amount
        )
        if current is None:
            return {"state": "already_requested"}
        current_value, current_id, current_job, current_epoch, current_message = current
        if (
            current_value["revision"] != value["revision"]
            or current_id != job_id
            or current_job["revision"] != job["revision"]
            or current_epoch != epoch
            or current_message != message
        ):
            raise HTTPException(409, "siie_automation_history_changed")
        metadata = {
            k: v for k, v in job["metadata"].items() if k not in {"code", "lease"}
        }
        records.put(
            c,
            settings,
            "so",
            job_id,
            {**metadata, "state": "pending"},
            {
                **prepared,
                "reviewed_quote": review,
                "quote_refresh": {"message": message, "epoch": epoch},
                "attempts": 0,
            },
            job,
        )
        db.audit(
            c,
            settings,
            None,
            "siie.automation.reviewed_quote",
            job_id,
            reason="document_reverified",
        )
    return {**result, "state": "queued"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--conversation", required=True)
    parser.add_argument("--registration", required=True, type=int)
    parser.add_argument("--expected-abono", required=True, type=int)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        settings = postgres_rehearsal.load(os.environ)
        if (
            not settings.postgres_deployment
            or environment_name(environments.primary().document()) != "produccion"
        ):
            raise HTTPException(409, "siie_case_permission_required")
        result = refresh(
            settings,
            db.uid(args.conversation),
            finance.source.positive(args.registration),
            finance.source.positive(args.expected_abono),
            apply=args.apply,
        )
    except HTTPException as error:
        print(json.dumps({"state": "blocked", "code": error.detail}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
