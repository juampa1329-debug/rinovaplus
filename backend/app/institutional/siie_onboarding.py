"""Durable, policy-authorized PRE-ICFES preparation. Never chooses a payment plan.

The signed event is a source assertion, not proof that a matching phone owns the
registration. A fresh document response to our accepted challenge is required.
Jobs, identity proofs and grants are encrypted in the existing SIIE record store.
"""

import hmac
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from fastapi import HTTPException
from pydantic import Field

from app.institutional import db, siie_environment as environments, siie_records as records
from app.institutional import siie_preicfes as finance
from app.institutional.auth import authorize
from app.institutional.financial_guidance import environment_name
from app.institutional.models import Strict
from app.institutional.policy import request_authority
from app.institutional.settings import setting
from app.institutional.store import transaction
from app.institutional.siie_identity import (
    document_declarations,
    document_input,
    identity_input,
    registration_document,
    registration_identity,
    type_input,
)

VERSION = "siie-preicfes-onboarding-v1"
REVIEWED_QUOTE_DOCUMENT_HOURS = 72
CHALLENGE = (
    "Para continuar con tu inscripción de PRE-ICFES, dime el documento que registraste "
    "en el formulario y si es cédula de ciudadanía, tarjeta de identidad u otro tipo. "
    "Puedes escribirlo con tus palabras; si envías sólo el número, te preguntaré el tipo. Lo usaremos para verificar que este chat corresponde "
    "a la inscripción antes de consultar su plan y su volante."
)
ACCEPTED = {"accepted", "sent", "delivered", "read"}
WAITING = {"siie_automation_waiting_chat": "waiting_chat",
           "siie_finance_verified_sender_required": "waiting_chat",
           "siie_automation_channel_window_closed": "waiting_message"}
REVIEW_CODES = frozenset({
    "siie_automation_identity_required", "siie_automation_recipient_ambiguous",
    "siie_automation_delivery_review", "siie_automation_policy_disabled",
    "siie_automation_human_or_closed", "siie_automation_channel_window_closed",
    "siie_automation_plan_ambiguous", "siie_automation_history_changed",
    "siie_finance_sender_changed", "siie_finance_registration_mismatch",
    "siie_contact_link_changed", "siie_agent_registration_ambiguous",
    "siie_registration_writes_disabled", "siie_finance_expired",
    "siie_finance_pending_reconciliation", "siie_finance_operation_not_found",
    "siie_finance_configuration_required", "siie_environment_changed",
    "contact_opted_out", "account_paused_or_unverified", "siie_automation_paused",
    "siie_case_plan_mismatch", "siie_case_permission_required",
    "siie_document_lookup_not_found", "siie_document_lookup_review",
    "siie_credential_invalid",
})


def stable(*parts):
    return str(uuid5(NAMESPACE_URL, VERSION + ":" + ":".join(parts)))


def normalized(value):
    return "".join(v for v in unicodedata.normalize("NFKD", str(value).upper())
                   if not unicodedata.combining(v))


def preicfes(value):
    return bool(re.search(r"\bPRE[\s-]*ICFES\b", normalized(value)))


def policy_id(environment):
    if environment_name(environment) not in {"test", "produccion"}:
        raise HTTPException(409, "siie_automation_environment_unknown")
    return stable("policy", environment["fingerprint"])


def policy(c, settings, environment):
    return records.get(c, settings, "sp", policy_id(environment))


def require_policy(c, settings, environment, revision=None):
    environments.require(environment)
    value = policy(c, settings, environment)
    if (not value or value["private"].get("enabled") is not True
            or value["private"].get("environment") != environment
            or revision is not None and value["revision"] != revision):
        raise HTTPException(409, "siie_automation_policy_disabled")
    return value


def require_job_authority(c, settings, private):
    if approval := private.get("case_review"):
        environments.require(private["environment"])
        finance.source.future(approval["expires_at"])
        if not proof_valid(c, settings, private):
            raise HTTPException(409, "siie_automation_identity_required")
        return
    saved = require_policy(c, settings, private["environment"], private["policy_revision"])
    if private.get("initial_vouchers") and not saved["private"].get("initial_vouchers"):
        raise HTTPException(409, "siie_automation_policy_disabled")
    if review := private.get("legacy_review"):
        receipt = records.get(c, settings, "se", private["event_id"])
        if not receipt or not reviewed_legacy_source(receipt, saved, private["environment"], review):
            raise HTTPException(409, "siie_finance_registration_mismatch")


def scoped_job(private):
    return bool(private.get("case_review") or private.get("initial_vouchers"))


def registration_job(settings, environment, event_id, event, initial_vouchers):
    if initial_vouchers:
        # A producer can deliver a second UUID for the same native enrollment.
        # Keep the first financial journey even when the receipt itself is new.
        return stable("initial-voucher", db.institution(settings), environment["fingerprint"], str(event["idInscripcion"]))
    return stable("event", db.institution(settings), environment["fingerprint"], db.uid(event_id))


def reviewed_legacy_source(receipt, saved, environment, review):
    return bool(review and receipt["private"].get("received_environment") is None
                and environment_name(environment) == "produccion"
                and saved["private"].get("initial_vouchers")
                and review["policy_revision"] == saved["revision"]
                and receipt["private"].get("digest") == review["receipt_digest"])


def enqueue(c, settings, event_id, *, adopt=False, legacy_review=None):
    """Local transaction only. No HTTP, message, grant or financial operation."""
    if not environments.configured():
        return None
    environment = environments.current().document()
    if environment_name(environment) == "desconocido":
        return None
    saved = policy(c, settings, environment)
    if not saved or not saved["private"].get("enabled"):
        return None
    receipt = records.get(c, settings, "se", event_id)
    if not receipt:
        raise HTTPException(404, "siie_draft_not_found")
    event = receipt["private"]["event"]
    if event["event_type"] != "registration.created" or not preicfes(event.get("programa", "")):
        return None
    origin = receipt["private"].get("received_environment")
    initial_vouchers = bool(saved["private"].get("initial_vouchers"))
    reviewed = adopt and reviewed_legacy_source(receipt, saved, environment, legacy_review)
    if origin != environment and not (reviewed or adopt and origin is None and not initial_vouchers):
        raise HTTPException(409, "siie_automation_event_environment_mismatch")
    identity = registration_job(settings, environment, event_id, event, initial_vouchers)
    old = records.get(c, settings, "so", identity)
    if not old:
        records.put(c, settings, "so", identity,
                    {"state": "pending", "environment_fingerprint": environment["fingerprint"], "event_id": db.uid(event_id)},
                    {"event_id": db.uid(event_id), "environment": environment,
                     "policy_revision": saved["revision"], "initial_vouchers": initial_vouchers,
                     "outputs": {}, "attempts": 0,
                     **({"legacy_review": legacy_review} if reviewed else {})})
    elif adopt and old["private"]["event_id"] == db.uid(event_id) and old["metadata"]["state"] == "review_required":
        private = {**old["private"], "policy_revision": saved["revision"], "attempts": 0,
                   **({"legacy_review": legacy_review} if reviewed else {})}
        if (old["metadata"].get("code") in {
                "siie_automation_human_or_closed", "siie_automation_history_changed"}
                and private.get("challenge_key") and not private.get("proof")
                and not private.get("flow_id")):
            # Explicit reviewed resume after Humano: preserve the old intent,
            # but ask again under the current epoch. Never accept an old proof
            # or replay an already accepted/uncertain challenge.
            if private.get("replans", 0) >= 3:
                raise HTTPException(409, "siie_automation_delivery_review")
            private["replans"] = private.get("replans", 0) + 1
        records.put(c, settings, "so", identity,
                    {**{k: v for k, v in old["metadata"].items() if k not in {"lease", "code"}}, "state": "pending"},
                    private, old)
    return identity


def hint(c, settings, result, data):
    if data.get("channel", "whatsapp") != "whatsapp" or not environments.configured():
        return result
    environment = environments.current().document()
    if environment_name(environment) == "desconocido":
        return result
    saved = policy(c, settings, environment)
    if not saved or not saved["private"].get("enabled"):
        return result
    found = db.rows(c, "SELECT TOP(2) Section FROM crm_access.Setting WHERE InstitutionId=? AND Section LIKE 'so:%' "
                    "AND JSON_VALUE(Document,'$.metadata.conversation')=? "
                    "AND JSON_VALUE(Document,'$.metadata.state') NOT IN('completed','review_required')",
                    db.institution(settings), data["conversation"])
    if len(found) != 1:
        return result
    value = records.get(c, settings, "so", str(UUID(found[0]["Section"][3:])))
    if value["private"].get("ready_key"):
        return result  # The normal SIIE tools own the conversation after preparation.
    try:
        require_policy(c, settings, value["private"]["environment"], value["private"]["policy_revision"])
    except HTTPException:
        return result
    result["siie_preparation_pending"] = True
    text = ("\nPREPARACIÓN PRE-ICFES EN CURSO: el backend está verificando la inscripción. "
            "No vuelvas a enviar el formulario ni afirmes que la inscripción está verificada. "
            "Si espera identidad, explica que debe responder a la pregunta de verificación enviada por el sistema; "
            "no extraigas ni repitas su documento. El backend continuará con las opciones de pago.")
    result["system"] += text
    from app.modules.agents.domain import digest
    result["components"]["preparacion_preicfes"] = digest(text)
    result["components"]["system"] = digest(result["system"])
    result["fingerprint"] = digest([result["fingerprint"], text])
    return result


def chat(c, settings, sender):
    """Rechecked before remote requests and immediately before every send."""
    from app.institutional.channel_operations import account, configuration
    from app.institutional.contact_preference import blocked
    from app.institutional.contact_intent import opted_out
    from app.institutional.workspace import primary
    from app.institutional.whatsapp_gemini import available

    if finance.sender(c, settings, sender["conversationId"]) != sender:
        raise HTTPException(409, "siie_finance_sender_changed")
    row = db.one(c, "SELECT v.ControlMode,v.State,ctrl.Epoch FROM crm.Conversation v "
                 "JOIN crm_channels.ConversationControl ctrl ON ctrl.ConversationId=v.ConversationId "
                 "WHERE v.ConversationId=?", sender["conversationId"])
    if not row or row["ControlMode"] != "ai" or row["State"] == "closed":
        raise HTTPException(409, "siie_automation_human_or_closed")
    modules = setting(c, settings, "modules")["document"]["enabled"]
    cfg = configuration(c, settings)
    if (not cfg["OutboundEnabled"] or not cfg["ModuleEnabled"]
            or not all(modules.get(v) for v in ("inbox", "agents", "channels"))
            or not setting(c, settings, "ai")["document"]["enabled"]
            or not setting(c, settings, "budgets")["document"]["daily_messages"]):
        raise HTTPException(409, "siie_automation_paused")
    item = account(c, settings, sender["channelAccountId"])
    if (item["Channel"] != "whatsapp" or not available(settings, item["IntegrationId"])
            or item["RequestedStatus"] != "connected" or item["VerifiedStatus"] != "verified"
            or item["ApplicationState"] == "retired"):
        raise HTTPException(409, "account_paused_or_unverified")
    incoming = db.one(c, "SELECT TOP(1) m.MessageId,m.Body,m.Sequence FROM crm.Message m "
                      "JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
                      "AND r.InstitutionId=? AND r.IntegrationId=? AND r.IdentityId=? "
                      "JOIN crm_channels2.ExternalMessage x ON x.InstitutionId=r.InstitutionId "
                      "AND x.IntegrationId=r.IntegrationId AND x.MessageId=m.MessageId "
                      "WHERE m.ConversationId=? AND m.Direction='incoming' AND r.ActorKind='external' "
                      "AND m.CreatedAt>=DATEADD(hour,-24,SYSUTCDATETIME()) "
                      "AND COALESCE(JSON_VALUE(x.Payload,'$.source'),'') NOT IN('wa_history_in','wa_history_out') "
                      "ORDER BY m.Sequence DESC", db.institution(settings), sender["channelAccountId"],
                      sender["identity_id"], sender["conversationId"])
    if not incoming:
        raise HTTPException(409, "siie_automation_channel_window_closed")
    if opted_out(incoming["Body"]) or blocked(c, settings, primary(c, sender["contact_id"])):
        raise HTTPException(409, "contact_opted_out")
    return item, row, incoming


def receiver(c, settings, event_id):
    from app.institutional.siie_webhook import person_ref, phone
    receipt = records.get(c, settings, "se", event_id)
    event = receipt["private"]["event"]
    link = records.get(c, settings, "sl", person_ref(settings, event))
    possible = ([link["private"]["contact_id"]] if link and link["private"].get("contact_id")
                else link["private"].get("candidates", []) if link else [])
    if len(possible) != 1:
        raise HTTPException(409, "siie_automation_recipient_ambiguous")
    routes = db.rows(c, "SELECT TOP(2) i.ConversationId FROM crm_channels2.ExternalIdentity i "
                     "JOIN crm_channels2.Integration a ON a.InstitutionId=i.InstitutionId AND a.IntegrationId=i.IntegrationId "
                     "JOIN crm.Conversation v ON v.ConversationId=i.ConversationId AND v.ContactId=i.ContactId "
                     "WHERE i.InstitutionId=? AND i.ContactId=? AND a.Channel='whatsapp' AND v.State<>'closed'",
                     db.institution(settings), possible[0])
    if not routes:
        raise HTTPException(409, "siie_automation_waiting_chat")
    if len(routes) != 1:
        raise HTTPException(409, "siie_automation_recipient_ambiguous")
    sender = finance.sender(c, settings, str(routes[0]["ConversationId"]))
    if phone(sender["waId"]) != phone(event["persona"]["celular"]):
        raise HTTPException(409, "siie_finance_sender_changed")
    chat(c, settings, sender)
    return event, sender


def prior_number(c, settings, sender, earlier, later, event=None):
    row = db.one(c, "SELECT m.Body FROM crm.Message m JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
                 "JOIN crm.Message input ON input.MessageId=? "
                 "WHERE r.InstitutionId=? AND r.IntegrationId=? AND r.IdentityId=? AND m.MessageId=? "
                 "AND m.ConversationId=? AND m.Direction='incoming' AND r.ActorKind='external' "
                 "AND m.Sequence<input.Sequence AND input.CreatedAt<=DATEADD(hour,24,m.CreatedAt)",
                 later, db.institution(settings), sender["channelAccountId"], sender["identity_id"],
                 earlier, sender["conversationId"])
    if not row:
        return None
    return registration_document(row["Body"], event) if event else document_input(row["Body"])


def recovery_receiver(c, settings, private):
    """A different WhatsApp can request verification, never acquire a grant by phone alone."""
    event = records.get(c, settings, "se", private["event_id"])["private"]["event"]
    sender = private["sender"]
    chat(c, settings, sender)
    recovery = private["recovery"]
    if recovery["basis"] == "document":
        row = db.one(c, "SELECT m.Body FROM crm.Message m JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
                     "WHERE r.InstitutionId=? AND r.IntegrationId=? AND r.IdentityId=? AND m.MessageId=? "
                     "AND m.ConversationId=? AND m.Direction='incoming' AND r.ActorKind='external'",
                     db.institution(settings), sender["channelAccountId"], sender["identity_id"],
                     recovery["source_message"], sender["conversationId"])
        if not row or registration_document(row["Body"], event) != event["documento"].upper():
            raise HTTPException(409, "siie_automation_identity_required")
    else:
        from app.institutional.siie_webhook import phone
        if phone(sender["waId"]) != phone(event["persona"]["celular"]):
            raise HTTPException(409, "siie_finance_sender_changed")
    return event, sender


def receipt_in_scope(c, settings, receipt, environment):
    origin = receipt["private"].get("received_environment")
    if origin is not None:
        return origin == environment
    event = receipt["private"]["event"]
    if (environment_name(environment) != "produccion" or event.get("event_type") != "registration.created"
            or not preicfes(event.get("programa", "")) or not event.get("idInscripcion")):
        return False
    saved = policy(c, settings, environment)
    if not saved or not saved["private"].get("initial_vouchers"):
        return False
    job = records.get(c, settings, "so", registration_job(settings, environment, event["event_id"], event, True))
    return bool(job and job["private"].get("event_id") == event["event_id"]
                and reviewed_legacy_source(receipt, saved, environment, job["private"].get("legacy_review")))


def receipt_for_route(c, settings, item, linked, environment):
    """One current registration by authenticated phone; no identity proof or grant.

    A form may precede the first WhatsApp chat. Its CRM record is separate until
    the document challenge succeeds. Retired contacts and ambiguous matches are
    excluded; searchable metadata contains only the existing keyed phone hash.
    """
    from app.institutional.siie_classification import phone_hash
    from app.institutional.siie_webhook import phone
    route = db.one(c, "SELECT ExternalId FROM crm_channels2.ExternalIdentity WHERE InstitutionId=? "
                   "AND IntegrationId=? AND IdentityId=? AND ConversationId=?",
                   db.institution(settings), item["IntegrationId"], linked["IdentityId"], linked["ConversationId"])
    raw = str(route["ExternalId"]) if route else ""
    if raw:
        raw = finance.verified_wa_id(c, settings, linked["IdentityId"], item["IntegrationId"],
                                     linked["ConversationId"], raw)
    if not re.fullmatch(r"\+?[0-9]{7,15}", raw):
        return None
    number = phone(raw)
    found = db.rows(c, "SELECT TOP(2) st.Section FROM crm_access.Setting st JOIN crm.Contact p "
                    "ON st.Section=CONCAT('sg:',REPLACE(LOWER(CONVERT(varchar(36),p.ContactId)),'-','')) "
                    "WHERE st.InstitutionId=? AND st.Section LIKE 'sg:%' AND p.Phone<>'' "
                    "AND JSON_VALUE(st.Document,'$.metadata.classification')='registered' "
                    "AND JSON_VALUE(st.Document,'$.metadata.phone_hash')=?",
                    db.institution(settings), phone_hash(settings, number))
    if len(found) != 1:
        return None
    source = records.get(c, settings, "sg", str(UUID(found[0]["Section"][3:])))
    event_id = source["private"].get("event_id") if source else None
    receipt = records.get(c, settings, "se", event_id) if event_id else None
    event = receipt["private"].get("event", {}) if receipt else {}
    person = event.get("persona") or {}
    if (not receipt or not receipt_in_scope(c, settings, receipt, environment)
            or event.get("event_type") != "registration.created" or not preicfes(event.get("programa", ""))
            or not isinstance(person, dict) or phone(person.get("celular", "")) != number):
        return None
    return receipt


def begin_recovery(c, settings, item, linked, message, environment, saved):
    """Only local lookup and a new challenge. No merge, financial POST or inherited grant."""
    from app.institutional.siie_webhook import person_ref
    from app.institutional.siie_agent import granted_flows, next_voucher_request, pdf_request
    declaration = db.one(c, "SELECT m.Body FROM crm.Message m JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
                         "WHERE r.InstitutionId=? AND r.IntegrationId=? AND r.IdentityId=? AND m.MessageId=? "
                         "AND m.ConversationId=? AND m.Direction='incoming' AND r.ActorKind='external'",
                         db.institution(settings), item["IntegrationId"], linked["IdentityId"], message, linked["ConversationId"])
    body = declaration["Body"] if declaration else ""
    declared = document_input(body)
    requested = pdf_request(body) or next_voucher_request(body) or bool(
        re.search(r"\b(?:MI|EL|UN|OTRO|SIGUIENTE)\s+VOLANTE\b", normalized(body)))
    document_mode = finance.source.document_identity_enabled(environment)
    # A voucher request opens a document conversation. A phone match may help
    # a proactive webhook find a route; it cannot identify a voucher requester.
    if document_mode and requested:
        return False
    declared_type = type_input(body) if document_mode else None
    phone_source = None
    if not declared and not requested and not declared_type:
        phone_source = receipt_for_route(c, settings, item, linked, environment)
        if not phone_source:
            return False
    try:
        sender = finance.sender(c, settings, str(linked["ConversationId"]))
        _, _, incoming = chat(c, settings, sender)
    except HTTPException as error:
        if error.status_code in {404, 409}:
            return False
        raise
    if (str(incoming["MessageId"]).lower() != db.uid(message)
            or sender["channelAccountId"] != str(item["IntegrationId"]).lower()
            or sender["identity_id"] != str(linked["IdentityId"]).lower()
            or granted_flows(c, settings, sender["conversationId"])):
        return False
    if incoming["Body"] != body:
        return False
    if (document_mode and (declared or declared_type) and saved["private"].get("initial_vouchers")
            and finance.source.application_token()
            and start_document_job(c, settings, sender, environment, saved, required_message=db.uid(message))):
        return True
    document_message, type_message, typed = db.uid(message), None, None
    if document_mode and (declared or declared_type):
        typed = identity_input(body)
        if not typed:
            for candidate, candidate_message, candidate_type in document_declarations(recent_declarations(c, settings, sender)):
                if document_message in {candidate_message, candidate_type}:
                    typed = {**candidate, "number": candidate["number"].upper()}
                    declared, document_message, type_message = typed["number"], candidate_message, candidate_type
                    break
        if declared_type and not declared:
            return False
    # A document declaration takes precedence over the chat's phone. A lookup
    # only prepares the challenge and never grants access to the registration.
    current = records.get(c, settings, "sg", sender["contact_id"])
    event_id = current["private"].get("event_id") if current else None
    receipt = records.get(c, settings, "se", event_id) if event_id else phone_source
    if declared:
        source_link = records.get(c, settings, "sl", person_ref(settings, {"documento": declared}))
        snapshot = source_link["private"].get("snapshot", {}) if source_link else {}
        if event_id := snapshot.get("event_id"):
            receipt = records.get(c, settings, "se", event_id)
        basis = "document"
    else:
        from app.institutional.siie_webhook import phone
        basis = "phone"
        if not receipt:
            receipt = receipt_for_route(c, settings, item, linked, environment)
        candidate = receipt["private"].get("event", {}) if receipt else {}
        person = candidate.get("persona") or {}
        if (not isinstance(person, dict) or not isinstance(person.get("celular"), str)
                or phone(person["celular"]) != phone(sender["waId"])):
            return False
    if not receipt:
        return False  # The ordinary agent asks for document/type without claiming a lookup succeeded.
    event = receipt["private"]["event"]
    event_id = event["event_id"]
    if (event.get("event_type") != "registration.created" or not preicfes(event.get("programa", ""))
            or not receipt_in_scope(c, settings, receipt, environment)
            or not isinstance(event.get("documento"), str) or not event["documento"]
            or declared and event["documento"].upper() != declared):
        return False
    identity = stable("recovery", db.institution(settings), environment["fingerprint"], event_id, sender["conversationId"])
    proof = {}
    if declared and document_mode:
        typed = typed or registration_identity(body, event)
        if typed:
            proof = {"proof": document_proof(settings, typed, db.uid(event_id), sender, document_message, type_message)}
    if records.get(c, settings, "so", identity):
        return False  # No automatic renewal of a completed/revoked or ambiguous case.
    initial_vouchers = bool(saved["private"].get("initial_vouchers"))
    standard = registration_job(settings, environment, event_id, event, initial_vouchers)
    previous = records.get(c, settings, "so", standard)
    if previous:
        old = previous["private"]
        if initial_vouchers and old["event_id"] != db.uid(event_id):
            return False
        waiting = (previous["metadata"]["state"] in set(WAITING.values()) or
                   previous["metadata"]["state"] == "review_required" and previous["metadata"].get("code") in {
                       "siie_automation_recipient_ambiguous", "siie_automation_channel_window_closed"})
        if (waiting and not old.get("outputs") and not old.get("proof") and not old.get("flow_id")
                and old.get("environment") == environment and old.get("policy_revision") == saved["revision"]
                and (not old.get("sender") or old["sender"] == sender)):
            updated = {**old, "sender": sender, "attempts": 0,
                       "recovery": {"basis": basis, "source_message": document_message}}
            if declared:
                updated["pending_number"] = {"number": declared, "message": document_message}
            updated.update(proof)
            records.put(c, settings, "so", standard,
                        {**{k: v for k, v in previous["metadata"].items() if k not in {"lease", "code"}},
                         "state": "pending", "conversation": sender["conversationId"]}, updated, previous)
            return True
        if initial_vouchers:
            return False  # One reviewed financial journey per native registration.
    if not declared and not requested:
        return False  # A greeting cannot adopt old, revoked, ambiguous or already attempted work.
    if previous and previous["metadata"].get("state") != "review_required":
        old_sender = previous["private"].get("sender", {})
        if (basis != "document" or previous["metadata"].get("state") != "completed"
                or not old_sender.get("conversationId") or old_sender["conversationId"] == sender["conversationId"]):
            return False
    private = {"event_id": db.uid(event_id), "environment": environment, "policy_revision": saved["revision"],
               "initial_vouchers": initial_vouchers,
               "sender": sender, "outputs": {}, "attempts": 0,
               "recovery": {"basis": basis, "source_message": document_message}}
    if declared:
        private["pending_number"] = {"number": declared, "message": document_message}
    private.update(proof)
    records.put(c, settings, "so", standard if initial_vouchers else identity,
                {"state": "pending", "environment_fingerprint": environment["fingerprint"],
                 "event_id": db.uid(event_id), "conversation": sender["conversationId"]}, private)
    return True


def proof_valid(c, settings, private):
    proof = private.get("proof")
    if not proof:
        return False
    if private.get("application_access"):
        review = private.get("reviewed_quote")
        if review:
            try:
                finance.source.future(review["expires_at"])
            except HTTPException:
                return False
            control = db.one(c, "SELECT Epoch FROM crm_channels.ConversationControl WHERE ConversationId=?",
                             private["sender"]["conversationId"])
            if not control or control["Epoch"] != review["epoch"]:
                return False
            return same_application_document(c, settings, private, hours=REVIEWED_QUOTE_DOCUMENT_HOURS)
        return same_application_document(c, settings, private)
    event = records.get(c, settings, "se", private["event_id"])["private"]["event"]
    sender = private["sender"]
    row = db.one(c, "SELECT m.Body,m.Sequence FROM crm.Message m JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
                 "WHERE r.InstitutionId=? AND r.IntegrationId=? AND r.IdentityId=? AND m.MessageId=? "
                 "AND m.ConversationId=? AND m.Direction='incoming' AND r.ActorKind='external'",
                 db.institution(settings), sender["channelAccountId"], sender["identity_id"],
                 proof["message"], sender["conversationId"])
    parsed = (registration_identity(row["Body"], event) if proof.get("signed_declaration")
              else identity_input(row["Body"])) if row else None
    if row and not parsed and proof.get("type_message"):
        for document, message, type_message in document_declarations(recent_declarations(c, settings, sender), event):
            if message == proof["message"] and type_message == proof["type_message"]:
                parsed = {**document, "number": document["number"].upper()}
                break
    if row and not parsed and proof.get("number_message"):
        declared_type = type_input(row["Body"])
        declared_number = prior_number(c, settings, sender, proof["number_message"], proof["message"], event)
        if declared_type and declared_number:
            parsed = {"type": declared_type, "number": declared_number}
    return bool(parsed and parsed["type"] == proof.get("document_type")
                and hmac.compare_digest(parsed["number"], str(event["documento"]).upper())
                and hmac.compare_digest(proof["digest"], db.bound_hash(settings,
                    {"document": parsed, "event": private["event_id"], "sender": sender}, VERSION).hex()))


def document_proof(settings, declaration, event_id, sender, message, type_message=None):
    return {"message": db.uid(message), "document_type": declaration["type"],
            **({"type_message": db.uid(type_message)} if type_message else {}),
            "signed_declaration": True, "digest": db.bound_hash(settings,
                {"document": declaration, "event": event_id, "sender": sender}, VERSION).hex()}


def same_application_document(c, settings, private, *, hours=24):
    sender = private["sender"]
    notes = recent_declarations(c, settings, sender) if hours == 24 else recent_declarations(
        c, settings, sender, hours=hours,
    )
    candidate = next(document_declarations(notes), None)
    return bool(candidate and candidate[0] == private["declaration"]
                and private["proof"] == document_proof(settings, candidate[0], None, sender, *candidate[1:]))


def recent_declarations(c, settings, sender, *, hours=24):
    return db.rows(
        c,
        "SELECT TOP(30) m.MessageId,m.Body FROM crm.Message m "
        "JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
        "JOIN crm_channels2.ExternalMessage x ON x.InstitutionId=r.InstitutionId "
        "AND x.IntegrationId=r.IntegrationId AND x.MessageId=m.MessageId "
        "WHERE r.InstitutionId=? AND r.IntegrationId=? AND r.IdentityId=? "
        "AND m.ConversationId=? AND m.Direction='incoming' AND r.ActorKind='external' "
        "AND m.CreatedAt>=? "
        "AND COALESCE(JSON_VALUE(x.Payload,'$.source'),'') NOT IN('wa_history_in','wa_history_out') "
        "ORDER BY m.Sequence DESC",
        db.institution(settings), sender["channelAccountId"], sender["identity_id"], sender["conversationId"],
        (datetime.now(timezone.utc) - timedelta(hours=hours)).replace(tzinfo=None),
    )


def document_voucher_context(history, environment):
    if any(preicfes(row["Body"]) and "VOLANTE" in normalized(row["Body"])
           for row in history[:16]):
        return True
    form = environment["base_url"].upper().rstrip("/") + "/PREICFES/INSCRIPCION.HTML"
    asked_for_document = False
    for row in history:
        body = normalized(row["Body"])
        if row["Direction"] != "outgoing" or row.get("SendState") not in ACCEPTED:
            continue
        if form in body:
            return asked_for_document
        if "VOLANTE" in body and re.search(r"\bTIPO Y (?:EL )?NUMERO DE DOCUMENTO\b", body):
            asked_for_document = True
    return False


def start_document_job(c, settings, sender, environment, saved, *, required_message=None, offers=None,
                       reviewed_by=None):
    from app.institutional.siie_agent import granted_flows, next_voucher_request, pdf_request

    if granted_flows(c, settings, sender["conversationId"]):
        return False
    notes = recent_declarations(c, settings, sender)
    candidate = next(document_declarations(notes), None)
    if not candidate:
        return False
    declaration, number_message, type_message = candidate
    if required_message and required_message not in (number_message, type_message):
        return False
    if offers is None:
        history = db.rows(c, "SELECT TOP(24) m.Direction,m.Body,j.State AS SendState "
                          "FROM crm.Message m LEFT JOIN crm_channels2.MessageRoute r "
                          "ON r.MessageId=m.MessageId AND r.InstitutionId=? AND r.IntegrationId=? AND r.IdentityId=? "
                          "LEFT JOIN crm_channels2.SendJob j ON j.QueueId=r.QueueId "
                          "AND j.InstitutionId=r.InstitutionId AND j.IntegrationId=r.IntegrationId "
                          "AND j.IdentityId=r.IdentityId "
                          "WHERE m.ConversationId=? AND m.CreatedAt>=DATEADD(hour,-24,SYSUTCDATETIME()) "
                          "ORDER BY m.Sequence DESC",
                          db.institution(settings), sender["channelAccountId"], sender["identity_id"],
                          sender["conversationId"])
        if not document_voucher_context(history, environment):
            return False
    request = next((row for row in notes[:16] if (
        pdf_request(row["Body"]) or next_voucher_request(row["Body"])
        or re.fullmatch(
            r"YA ME (?:REGISTRE|INSCRIBI)[,!. ]+[¿]?COMO (?:HAGO PARA |PUEDO |DEBO )?PAGAR[?.!\s]*",
            normalized(row["Body"]).strip(),
        )
    )), None)
    identity = stable("document-voucher", db.institution(settings), environment["fingerprint"],
                      sender["conversationId"], number_message, type_message or "")
    existing = records.get(c, settings, "so", identity)
    if existing:
        if reviewed_by and offers:
            return reopen_document_job(c, settings, identity, existing, sender, environment, saved, offers)
        return False
    records.put(c, settings, "so", identity, {
        "state": "pending", "environment_fingerprint": environment["fingerprint"],
        "conversation": sender["conversationId"],
    }, {
        "environment": environment, "application_access": True, "event_id": None,
        "policy_revision": saved["revision"], "initial_vouchers": True,
        "declaration": declaration, "sender": sender, "outputs": {}, "attempts": 0,
        "proof": document_proof(settings, declaration, None, sender, number_message, type_message),
        **({"voucher_request": db.uid(str(request["MessageId"]))} if request else {}),
        **({"lookup_offers": offers} if offers else {}),
    })
    return True


def financed_terms(body):
    match = re.search(
        r"\bFINANCIADO:\s*TOTAL DE ([\d.]+) PESOS, INICIANDO CON UN ABONO DE ([\d.]+)"
        r" PESOS Y (\d|UNA|DOS|TRES|CUATRO) CUOTAS DE ([\d.]+) PESOS"
        r" \(LA SIGUIENTE CUOTA QUEDA PARA EL (\d{1,2}) DE ([A-Z]+) DE (20\d{2})\)",
        normalized(body).replace("*", ""),
    )
    if not match:
        return None
    total, initial, count, installment, day, month, year = match.groups()
    months = "ENERO FEBRERO MARZO ABRIL MAYO JUNIO JULIO AGOSTO SEPTIEMBRE OCTUBRE NOVIEMBRE DICIEMBRE".split()
    count = {"UNA": 1, "DOS": 2, "TRES": 3, "CUATRO": 4}.get(count, count)
    try:
        due = datetime(int(year), months.index(month) + 1, int(day)).date().isoformat()
        amounts = [int(initial.replace(".", ""))] + [int(installment.replace(".", ""))] * int(count)
        if min(amounts) > 0 and sum(amounts) == int(total.replace(".", "")):
            return {"amounts": amounts, "next_due": due}
    except ValueError:
        pass
    return None


def reopen_document_job(c, settings, identity, value, sender, environment, policy_value, offers):
    from app.institutional.siie_agent import explicit_mode, pdf_request

    metadata, previous = value["metadata"], value["private"]
    notice = previous.get("outputs", {}).get("review")
    if (metadata.get("state") != "review_required" or metadata.get("code") != "siie_preparation_internal_error"
            or previous.get("flow_id") or not previous.get("application_access") or not previous.get("initial_vouchers")
            or previous.get("sender") != sender or previous.get("environment") != environment
            or previous.get("policy_revision") != policy_value["revision"]
            or not notice or not proof_valid(c, settings, previous)):
        return False
    _, control, incoming = chat(c, settings, sender)
    if incoming["Sequence"] != notice["anchor"] or control["Epoch"] != notice["epoch"]:
        return False
    rows = db.rows(
        c, "SELECT TOP(30) m.MessageId,m.Body,m.Sequence,m.Direction,r.ActorKind,j.State "
           "FROM crm.Message m JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
           "AND r.InstitutionId=? AND r.IntegrationId=? AND r.IdentityId=? "
           "LEFT JOIN crm_channels2.SendJob j ON j.QueueId=r.QueueId AND j.InstitutionId=r.InstitutionId "
           "AND j.IntegrationId=r.IntegrationId AND j.IdentityId=r.IdentityId "
           "WHERE m.ConversationId=? AND m.CreatedAt>=DATEADD(hour,-24,SYSUTCDATETIME()) "
           "ORDER BY m.Sequence DESC",
        db.institution(settings), sender["channelAccountId"], sender["identity_id"], sender["conversationId"],
    )
    if (not rows or db.uid(str(rows[0]["MessageId"])) != notice["message"]
            or rows[0]["State"] not in ACCEPTED):
        return False
    authentic = {db.uid(str(row["MessageId"])) for row in recent_declarations(c, settings, sender)}
    choices = [row for row in rows[1:] if db.uid(str(row["MessageId"])) in authentic
               and explicit_mode(row["Body"], "FINANCIADO")]
    if len(choices) != 1:
        return False
    choice = choices[0]
    declaration = previous["declaration"]
    for row in rows[1:]:
        if row["Sequence"] <= choice["Sequence"]:
            break
        body = row["Body"]
        if row["Direction"] == "outgoing" and row["ActorKind"] != "human":
            continue
        if db.uid(str(row["MessageId"])) not in authentic:
            return False
        if (identity_input(body) == declaration or type_input(body) == declaration["type"]
                or document_input(body) == declaration["number"] and not identity_input(body)
                or pdf_request(body) or re.fullmatch(
                    r"(?:OK|LISTO|GRACIAS)[.! ]*|(?:POR EL MOMENTO )?QUEDO ATENT[AO] AL VOLANTE"
                    r"(?: PARA (?:MAS TARDAR )?MANANA HACER EL PA(?:G|H)O)?[.! ]*",
                    normalized(body).strip(),
                )):
            continue
        return False
    terms = next((terms for row in rows if row["Sequence"] < choice["Sequence"]
                  and row["Direction"] == "outgoing" and row["ActorKind"] == "bot" and row["State"] in ACCEPTED
                  and (terms := financed_terms(row["Body"]))), None)
    if not terms:
        return False
    records.put(c, settings, "so", identity, {
        **{k: v for k, v in metadata.items() if k not in {"lease", "code"}}, "state": "pending",
    }, {
        **previous, "attempts": 0, "lookup_offers": offers,
        "reviewed_choice": {
            **terms, "message": db.uid(str(choice["MessageId"])),
            "anchor": db.uid(str(incoming["MessageId"])), "notice": notice["message"], "epoch": control["Epoch"],
        },
    }, value)
    return True


def reviewed_financed_plan(work, reviewed):
    options = [option for option in work.get("plans", {}).get("options", []) if option["mode"] == "FINANCIADO"]
    if len(options) == 1:
        option = options[0]
        schedule = sorted(option["installments"], key=lambda installment: installment["dueDate"])
        if ([installment["amountCop"] for installment in schedule] == reviewed["amounts"]
                and len(schedule) > 1 and schedule[1]["dueDate"] == reviewed["next_due"]
                and finance.scoped_installment(option, None) == schedule[0]):
            return option
    raise HTTPException(409, "siie_case_plan_mismatch")


def recover_pending_proof(c, settings, private):
    recovery = private.get("recovery") or {}
    pending = private.get("pending_number")
    if (private.get("resuming_state") != "identity_requested" or private.get("proof")
            or not pending or recovery.get("basis") != "document" or recovery.get("reviewed") is not True
            or not finance.source.document_identity_enabled(private["environment"])):
        return None
    event, sender = recovery_receiver(c, settings, private)
    for row in recent_declarations(c, settings, sender):
        if registration_document(row["Body"], event):
            if db.uid(str(row["MessageId"])) != pending["message"]:
                return None  # A newer document must be reviewed on its own.
            typed = registration_identity(row["Body"], event)
            if typed and hmac.compare_digest(typed["number"], str(event["documento"]).upper()):
                return document_proof(settings, typed, private["event_id"], sender, pending["message"])
            return None
    return None


def capture(c, settings, item, linked, message):
    """Consume only a document replying to this job's accepted challenge."""
    if item["Channel"] != "whatsapp" or not environments.configured():
        return False
    environment = environments.current().document()
    if environment_name(environment) == "desconocido":
        return False
    saved = policy(c, settings, environment)
    if not saved or not saved["private"].get("enabled"):
        return False
    found = db.rows(c, "SELECT TOP(2) Section FROM crm_access.Setting WHERE InstitutionId=? AND Section LIKE 'so:%' "
                    "AND JSON_VALUE(Document,'$.metadata.conversation')=? "
                    "AND JSON_VALUE(Document,'$.metadata.state') IN('identity_requested','pending','running')",
                    db.institution(settings), str(linked["ConversationId"]).lower())
    if len(found) != 1:
        if found:
            return False
        return begin_recovery(c, settings, item, linked, message, environment, saved)
    identity = str(UUID(found[0]["Section"][3:]))
    value = records.get(c, settings, "so", identity)
    private = value["private"]
    if (private.get("proof") or private.get("flow_id") or value["metadata"]["state"] == "running"
            and private.get("resuming_state") != "identity_requested" and not private.get("pending_number")):
        return False
    try:
        require_policy(c, settings, private["environment"], private["policy_revision"])
    except HTTPException:
        return False
    try:
        _, control, incoming = chat(c, settings, private["sender"])
    except HTTPException as error:
        if error.status_code == 409:
            return False  # A paused preparation must not reject a real ingress.
        raise
    if str(incoming["MessageId"]).lower() != db.uid(message):
        return False
    document = identity_input(incoming["Body"])
    prompt = private["outputs"].get(private.get("challenge_key", "challenge"))
    if not prompt:
        return False
    accepted = db.one(c, "SELECT j.State FROM crm_channels2.SendJob j JOIN crm.Message m ON m.MessageId=j.MessageId "
                     "JOIN crm.Message input ON input.MessageId=? WHERE j.InstitutionId=? AND j.QueueId=? "
                     "AND j.IntegrationId=? AND j.IdentityId=? AND m.Sequence<input.Sequence "
                     "AND input.CreatedAt<=DATEADD(hour,24,m.CreatedAt)", message, db.institution(settings),
                     prompt["queue"] if prompt else None, item["IntegrationId"], linked["IdentityId"])
    if not accepted or accepted["State"] not in ACCEPTED or control["Epoch"] != prompt["epoch"]:
        return False
    if (private.get("initial_vouchers") and not private.get("case_review")
            and value["metadata"]["state"] == "identity_requested"
            and finance.source.document_identity_enabled(environment) and finance.source.application_token()
            and start_document_job(c, settings, private["sender"], environment, saved, required_message=db.uid(message))):
        records.put(c, settings, "so", identity, {**value["metadata"], "state": "completed"}, private, value)
        return True
    pending = private.get("pending_number")
    if not document and pending:
        declared_type = type_input(incoming["Body"])
        if declared_type:
            event = records.get(c, settings, "se", private["event_id"])["private"]["event"]
            earlier_number = prior_number(c, settings, private["sender"], pending["message"], message, event)
            if earlier_number == pending["number"]:
                document = {"type": declared_type, "number": pending["number"]}
    if not document:
        number = document_input(incoming["Body"])
        if not number or private.get("identity_clarifications", 0) >= 5:
            return False
        updated = {**private, "pending_number": {"number": number, "message": db.uid(message)},
                   "identity_clarifications": private.get("identity_clarifications", 0) + 1, "attempts": 0}
        records.put(c, settings, "so", identity,
                    {**{k: v for k, v in value["metadata"].items() if k != "lease"}, "state": "pending"}, updated, value)
        return True
    event = records.get(c, settings, "se", private["event_id"])["private"]["event"]
    matched = hmac.compare_digest(document["number"], str(event["documento"]).upper())
    attempts = private.get("identity_attempts", 0) + 1
    updated = {**private, "identity_attempts": attempts, "attempts": 0}
    updated.pop("pending_number", None)
    if matched:
        updated["proof"] = {"message": db.uid(message), "document_type": document["type"], "digest": db.bound_hash(settings,
                            {"document": document, "event": private["event_id"], "sender": private["sender"]}, VERSION).hex()}
        if pending and not identity_input(incoming["Body"]):
            updated["proof"]["number_message"] = pending["message"]
    records.put(c, settings, "so", identity,
                {**{k: v for k, v in value["metadata"].items() if k != "lease"},
                 "state": "pending" if matched else "identity_mismatch"}, updated, value)
    return True


def check_grant(c, settings, private):
    grant = private.get("agent_permission", {})
    if "preparation_policy" in grant and not private.get("scoped_job"):
        require_policy(c, settings, private["environment"], grant["preparation_policy"])
    if "preparation_job" in grant:
        job = records.get(c, settings, "so", grant["preparation_job"])
        if (not job or job["private"].get("sender") != private["sender"]
                or job["private"].get("flow_id") != grant.get("flow_id")
                or not proof_valid(c, settings, job["private"])):
            raise HTTPException(409, "siie_automation_identity_required")
        if private.get("scoped_job"):
            if private["scoped_job"] != grant["preparation_job"] or not scoped_job(job["private"]):
                raise HTTPException(409, "siie_case_permission_required")
            require_job_authority(c, settings, job["private"])


def save_identification(c, settings, contact, private, event):
    value = records.get(c, settings, "sg", contact)
    if not value:
        raise HTTPException(409, "siie_automation_identity_required")
    identification = {
        "type": private["proof"]["document_type"], "number": event["documento"].upper(),
        "type_status": "declared", "number_status": "matched_siie",
    }
    old = value["private"].get("identification")
    changes = {"identification": identification}
    if old and any(old.get(k) != identification[k] for k in ("type", "number")):
        review = private.get("case_review", {})
        if old != review.get("previous_identification"):
            raise HTTPException(409, "siie_contact_link_changed")
        changes["identification_review"] = {
            "previous": old, "previous_event": review["previous_event"],
            "event_id": private["event_id"], "source_message": private["proof"]["message"],
            "authorized_by": review["authorized_by"],
        }
        db.audit(c, settings, review["authorized_by"], "siie.identification.reviewed", contact, reason="test_to_production")
    records.put(c, settings, "sg", contact, value["metadata"],
                {**value["private"], **changes}, value)


def authorize_dispatch(c, settings, job, payload):
    identity = db.uid(payload.get("siiePreparation", ""))
    value = records.get(c, settings, "so", identity)
    if not value:
        raise HTTPException(409, "siie_automation_intent_required")
    private = value["private"]
    require_job_authority(c, settings, private)
    _, control, _ = chat(c, settings, private["sender"])
    selected = next((v for v in private["outputs"].values() if v["message"] == str(job["MessageId"]).lower()), None)
    if (not selected or str(job["QueueId"]).lower() != selected["queue"]
            or str(job["IdentityId"]).lower() != private["sender"]["identity_id"]
            or str(job["IntegrationId"]).lower() != private["sender"]["channelAccountId"]
            or payload.get("body") != selected["body"] or control["Epoch"] != selected["epoch"]
            or payload.get("automationId") != selected["message"]):
        raise HTTPException(409, "siie_automation_intent_mismatch")
    changed = c.execute("SELECT 1 FROM crm.Message WHERE ConversationId=? AND Sequence>? AND MessageId<>?",
                        private["sender"]["conversationId"], selected["anchor"], job["MessageId"]).fetchone()
    if changed:
        raise HTTPException(409, "siie_automation_history_changed")
    if selected.get("requires_proof") and not proof_valid(c, settings, private):
        raise HTTPException(409, "siie_automation_identity_required")


class PreparationFinance(finance.Finance):
    def __init__(self, worker):
        super().__init__(worker.settings)
        self.worker = worker

    def tx(self, write=False, *, anonymous=False):
        return transaction(self.settings, write, anonymous=True)

    def actor(self, c):
        value = self.worker.active(c)
        private = value["private"]
        if not proof_valid(c, self.settings, private):
            raise HTTPException(409, "siie_automation_identity_required")
        _, control, incoming = chat(c, self.settings, private["sender"])
        if reviewed := private.get("reviewed_choice"):
            latest = db.one(c, "SELECT TOP(1) MessageId FROM crm.Message WHERE ConversationId=? ORDER BY Sequence DESC",
                            private["sender"]["conversationId"])
            if (control["Epoch"] != reviewed["epoch"] or db.uid(str(incoming["MessageId"])) != reviewed["anchor"]
                    or not latest or db.uid(str(latest["MessageId"])) != reviewed["notice"]):
                raise HTTPException(409, "siie_automation_history_changed")
        return {"UserId": None}

    def request(self, kind, values, environment, **kwargs):
        with self.tx() as c:
            self.actor(c)
        return super().request(kind, values, environment, **kwargs)

    def scoped_job(self, c):
        private = self.worker.active(c)["private"]
        return (self.worker.identity, private) if scoped_job(private) else None

    def document_evidence(self, environment, receipt, sender):
        if not finance.source.document_identity_enabled(environment):
            return None
        with self.tx() as c:
            self.actor(c)
            private = self.worker.active(c)["private"]
            if private["sender"] != sender or private["event_id"] != receipt["private"]["event"]["event_id"]:
                raise HTTPException(409, "siie_finance_sender_changed")
            evidence = private.get("document_identity")
            if not evidence or evidence.get("documento") != receipt["private"]["event"]["documento"]:
                raise HTTPException(409, "siie_automation_identity_required")
            return evidence

    def contact_linked(self, c, receipt, sender):
        private = self.worker.active(c)["private"]
        if super().contact_linked(c, receipt, sender):
            return True
        if private.get("recovery"):
            from app.institutional.siie_webhook import person_ref
            source_link = records.get(c, self.settings, "sl", person_ref(self.settings, receipt["private"]["event"]))
            return bool(source_link and sender["contact_id"] in source_link["private"].get("verified_contacts", [])
                        and private["event_id"] == receipt["private"]["event"]["event_id"]
                        and sender == private["sender"] and proof_valid(c, self.settings, private))
        return False


class Worker:
    def __init__(self, settings):
        self.settings = settings
        self.identity = self.lease = None

    def tx(self, write=False):
        return transaction(self.settings, write, anonymous=True)

    def active(self, c):
        value = records.get(c, self.settings, "so", self.identity)
        if not value or value["metadata"].get("lease") != self.lease or value["metadata"]["state"] != "running":
            raise HTTPException(409, "siie_automation_claim_changed")
        require_job_authority(c, self.settings, value["private"])
        return value

    def save(self, c, state, changes=None):
        value = self.active(c)
        metadata = {k: v for k, v in value["metadata"].items() if k != "lease"}
        private = {**value["private"], **(changes or {})}
        if private.get("sender"):
            metadata["conversation"] = private["sender"]["conversationId"]
        records.put(c, self.settings, "so", self.identity, {**metadata, "state": state}, private, value)

    def update(self, changes):
        with self.tx(True) as c:
            value = self.active(c)
            records.put(c, self.settings, "so", self.identity, value["metadata"], {**value["private"], **changes}, value)

    def notify(self, phase, body, state, *, proof=False, numbered_modes=None, reviewed_plan=None):
        """Persist one outbox intent atomically with its workflow checkpoint."""
        from app.institutional.channel_outbox import enqueue as queue
        from app.institutional.whatsapp_gemini import ORIGIN
        with self.tx(True) as c:
            value = self.active(c)
            private = value["private"]
            item, control, incoming = chat(c, self.settings, private["sender"])
            outputs = dict(private["outputs"])
            if phase in outputs:
                self.save(c, state)
                return
            if private.get("reviewed_quote") and state == "ready" and (
                db.uid(str(incoming["MessageId"])) != private["quote_refresh"]["message"]
            ):
                raise HTTPException(409, "siie_automation_history_changed")
            busy = c.execute("SELECT 1 FROM crm_channels2.ProviderOperation WHERE InstitutionId=? "
                             "AND Action='whatsapp_gemini_intro' AND Status IN('pending','running') "
                             "AND JSON_VALUE(ResultMetadata,'$.conversation')=?",
                             db.institution(self.settings), private["sender"]["conversationId"]).fetchone()
            queued = c.execute("SELECT 1 FROM crm_channels2.SendJob j JOIN crm.Message m ON m.MessageId=j.MessageId "
                               "WHERE j.InstitutionId=? AND j.IntegrationId=? AND j.IdentityId=? "
                               "AND m.ConversationId=? AND j.State IN('queued','sending')", db.institution(self.settings),
                               private["sender"]["channelAccountId"], private["sender"]["identity_id"],
                               private["sender"]["conversationId"]).fetchone()
            if busy or queued:
                raise HTTPException(409, "siie_automation_waiting_reply")
            anchor = c.execute("SELECT MAX(Sequence) FROM crm.Message WHERE ConversationId=?",
                               private["sender"]["conversationId"]).fetchval()
            message = stable(self.identity, phase)
            c.execute("INSERT crm.Message(MessageId,ConversationId,Body,Direction) VALUES(?,?,?,'outgoing')",
                      message, private["sender"]["conversationId"], body)
            queued = queue(c, self.settings, item, None, message,
                           {"origin": ORIGIN, "automationId": message, "siiePreparation": self.identity, "body": body},
                           identity=private["sender"]["identity_id"], message=message)
            c.execute("INSERT crm_channels2.MessageRoute(InstitutionId,MessageId,IntegrationId,IdentityId,QueueId,ActorKind,ControlEpoch) "
                      "VALUES(?,?,?,?,?,'bot',?)", db.institution(self.settings), message, item["IntegrationId"],
                      private["sender"]["identity_id"], queued, control["Epoch"])
            c.execute("UPDATE crm.Conversation SET UpdatedAt=SYSUTCDATETIME() WHERE ConversationId=?", private["sender"]["conversationId"])
            c.execute("UPDATE crm_workspace.State SET Revision=Revision+1 WHERE StateId=1")
            outputs[phase] = {"message": message, "queue": str(queued).lower(), "body": body,
                              "epoch": control["Epoch"], "anchor": anchor, "requires_proof": proof}
            if numbered_modes:
                outputs[phase]["numbered_modes"] = numbered_modes
            if reviewed_plan:
                outputs[phase]["reviewed_plan"] = reviewed_plan
            self.save(c, state, {"outputs": outputs,
                                **({"challenge_key": phase} if state == "identity_requested" else {}),
                                **({"ready_key": phase} if state == "ready" else {})})

    def review(self, code):
        with self.tx(True) as c:
            value = records.get(c, self.settings, "so", self.identity)
            if not value or value["metadata"].get("lease") != self.lease:
                return
            sender = value["private"].get("sender")
            notify_sender = sender and (not value["private"].get("initial_vouchers") or value["private"].get("proof"))
            if sender:
                task = stable(self.identity, "review")
                c.execute("INSERT crm_workspace.Task(TaskId,InstitutionId,ConversationId,UserId,Title,Status,Priority,DueAt) "
                          "SELECT ?,?,?,NULL,?,'pending','high',SYSUTCDATETIME() "
                          "WHERE NOT EXISTS(SELECT 1 FROM crm_workspace.Task WHERE InstitutionId=? AND TaskId=?)",
                          task, db.institution(self.settings), sender["conversationId"],
                          "Revisar preparación automática de PRE-ICFES", db.institution(self.settings), task)
            records.put(c, self.settings, "so", self.identity, {**value["metadata"], "code": code}, value["private"], value)
            db.audit(c, self.settings, None, "siie.automation.review", self.identity)
        try:
            if notify_sender:
                message = {
                    "siie_document_lookup_not_found": "No encontré una inscripción de PRE-ICFES con ese documento. Revisa el tipo y número que usaste en el formulario y vuelve a enviarlos por este chat.",
                    "siie_document_lookup_review": "SIIE encontró más de una posible inscripción para ese documento. Podemos revisar a qué grupo corresponde tu solicitud antes de enviar el volante.",
                }.get(code, "Tu trámite de PRE-ICFES está en revisión. Admisiones debe confirmar el estado antes de continuar con el volante.")
                self.notify("review", message, "review_required")
                return
        except HTTPException:
            pass  # Human, opt-out, revoked policy, unavailable account or busy queue: no send.
        with self.tx(True) as c:
            value = records.get(c, self.settings, "so", self.identity)
            if value and value["metadata"].get("lease") == self.lease:
                metadata = {k: v for k, v in value["metadata"].items() if k != "lease"}
                records.put(c, self.settings, "so", self.identity, {**metadata, "state": "review_required"}, value["private"], value)

    def link(self):
        from app.institutional.siie_webhook import person_ref
        from app.institutional.siie_classification import mark
        with self.tx(True) as c:
            private = self.active(c)["private"]
            if not proof_valid(c, self.settings, private):
                raise HTTPException(409, "siie_automation_identity_required")
            chat(c, self.settings, private["sender"])
            receipt = records.get(c, self.settings, "se", private["event_id"])
            link_id = person_ref(self.settings, receipt["private"]["event"])
            value = records.get(c, self.settings, "sl", link_id)
            contact = private["sender"]["contact_id"]
            same_contact = bool(value and (value["private"].get("contact_id") == contact or
                                value["private"].get("contact_id") is None and contact in value["private"].get("candidates", [])))
            if private.get("recovery") and value and not same_contact:
                # Preserve the original CRM owner; this is another verified
                # contact association, never a merge or a transfer of identity.
                verified = list(value["private"].get("verified_contacts", []))
                if contact not in verified:
                    if len(verified) >= 4:
                        raise HTTPException(409, "siie_automation_recipient_ambiguous")
                    verified.append(contact)
                records.put(c, self.settings, "sl", link_id, value["metadata"],
                            {**value["private"], "verified_contacts": verified}, value)
            elif not value or (value["private"].get("contact_id") not in {None, contact}) or (
                    not value["private"].get("contact_id") and contact not in value["private"].get("candidates", [])):
                raise HTTPException(409, "siie_contact_link_changed")
            else:
                records.put(c, self.settings, "sl", link_id, {"state": "linked"},
                            {**value["private"], "contact_id": contact}, value)
                records.put(c, self.settings, "se", private["event_id"], {**receipt["metadata"], "projection": "linked"},
                            {**receipt["private"], "projection": "linked", "contact_id": contact}, receipt)
            mark(c, self.settings, contact, True, private["event_id"])
            save_identification(c, self.settings, contact, private, receipt["private"]["event"])
            c.execute("UPDATE crm.Contact SET Type='Inscrito' WHERE ContactId=?", contact)
            c.execute("UPDATE crm_workspace.State SET Revision=Revision+1 WHERE StateId=1")
            db.audit(c, self.settings, None, "siie.automation.identity_verified", self.identity)

    def advance(self):
        # An earlier version asked for the type even when the reviewed source
        # message already stated it. Resume that job under the new contract.
        with self.tx() as c:
            private = self.active(c)["private"]
            recovered = recover_pending_proof(c, self.settings, private)
            phase_key = {"identity_requested": "challenge_key", "ready": "ready_key"}.get(private.get("resuming_state"))
            phase = private.get(phase_key) if phase_key and not recovered else None
            delivery = db.one(c, "SELECT State,Attempts FROM crm_channels2.SendJob WHERE InstitutionId=? AND QueueId=?",
                              db.institution(self.settings), private["outputs"][phase]["queue"]) if phase else None
        if recovered:
            self.update({"proof": recovered, "resuming_state": "pending"})
        if phase:
            with self.tx() as c:
                _, control, _ = chat(c, self.settings, private["sender"])
            if control["Epoch"] != private["outputs"][phase]["epoch"]:
                raise HTTPException(409, "siie_automation_history_changed")
            if not delivery:
                raise HTTPException(409, "siie_automation_delivery_review")
            if delivery["State"] in ACCEPTED | {"queued", "sending"}:
                state = ("completed" if delivery["State"] in ACCEPTED and private["resuming_state"] == "ready"
                         else private["resuming_state"])
                with self.tx(True) as c:
                    self.save(c, state)
                return
            if delivery["State"] != "cancelled" or delivery["Attempts"] != 0 or private.get("replans", 0) >= 3:
                raise HTTPException(409, "siie_automation_delivery_review")
            # Only a never-attempted cancelled output may be replanned. Old
            # messages/receipts stay untouched; the new intent has its own ID.
            self.update({"replans": private.get("replans", 0) + 1})
        with self.tx() as c:
            private = self.active(c)["private"]
            direct = private.get("application_access")
            refresh = private.get("quote_refresh")
            if refresh:
                _, control, _ = chat(c, self.settings, private["sender"])
                if control["Epoch"] != refresh["epoch"]:
                    raise HTTPException(409, "siie_automation_history_changed")
                if c.execute("SELECT 1 FROM crm_channels2.ProviderOperation WHERE InstitutionId=? "
                             "AND Action='whatsapp_gemini_intro' AND Status IN('pending','running') "
                             "AND JSON_VALUE(ResultMetadata,'$.conversation')=?",
                             db.institution(self.settings), private["sender"]["conversationId"]).fetchone():
                    raise HTTPException(409, "siie_automation_waiting_reply")
        if refresh:
            service = PreparationFinance(self)
            work = service.read(private["flow_id"])
            if work.get("pending"):
                raise HTTPException(409, "siie_automation_delivery_review")
            self.offer_plans(service, work, private, None)
            return
        if direct:
            self.advance_document(private)
            return
        with self.tx() as c:
            private = self.active(c)["private"]
            event, sender = (recovery_receiver(c, self.settings, private) if private.get("recovery")
                             else receiver(c, self.settings, private["event_id"]))
            if private.get("sender") and private["sender"] != sender:
                raise HTTPException(409, "siie_finance_sender_changed")
        if not private.get("sender"):
            self.update({"sender": sender})
        # Verify the source before disclosing even the existence of a matching
        # person's registration. The HTTP client validates all four native IDs.
        if not private.get("registration") or private.get("proof"):
            from app.institutional.siie_webhook import phone
            with self.tx() as c:
                self.active(c)
                chat(c, self.settings, sender)
            registered = finance.source.request("registration", {k: event[k] for k in finance.source.IDS}, private["environment"])["data"]
            recovery_basis = (private.get("recovery") or {}).get("basis")
            if (private.get("initial_vouchers") and not preicfes(registered.get("programName", ""))
                    or any(registered.get(k) != event[k] for k in finance.source.IDS)
                    or registered["documento"].upper() != event["documento"].upper()
                    or recovery_basis != "document" and phone(registered["celular"]) != phone(sender["waId"])):
                raise HTTPException(409, "siie_finance_registration_mismatch")
            self.update({"registration": registered})
        with self.tx() as c:
            private = self.active(c)["private"]
        test = environment_name(private["environment"]) == "test"
        if not private.get("proof"):
            if private.get("identity_attempts", 0) >= 3:
                raise HTTPException(409, "siie_automation_identity_required")
            pending_number = private.get("pending_number")
            phase = ("type-" + pending_number["message"] if pending_number else
                     "challenge" if not private.get("identity_attempts") else "challenge-" + str(private["identity_attempts"]))
            phase += "-r" + str(private.get("replans", 0))
            if phase in private["outputs"]:
                with self.tx() as c:
                    delivery = db.one(c, "SELECT State,Attempts FROM crm_channels2.SendJob WHERE InstitutionId=? AND QueueId=?",
                                      db.institution(self.settings), private["outputs"][phase]["queue"])
                if not delivery or delivery["State"] not in ACCEPTED | {"queued", "sending"}:
                    raise HTTPException(409, "siie_automation_delivery_review")
            prefix = "No pudimos confirmar ese dato. Revisa el documento que usaste en el formulario. " if private.get("identity_attempts") else ""
            question = ("Gracias. Para el número que nos enviaste, ¿es cédula de ciudadanía, tarjeta de identidad u otro documento? "
                        "Puedes responder sólo el tipo; no necesitas repetir el número." if pending_number else prefix + CHALLENGE)
            self.notify(phase, ("Estamos continuando una prueba de SIIE Test; no debes realizar pagos. " if test else "") + question,
                        "identity_requested")
            return
        service = PreparationFinance(self)
        if finance.source.document_identity_enabled(private["environment"]):
            evidence = service.corroborate_document(private["environment"], event, private["proof"]["document_type"])
            self.update({"document_identity": evidence})
        self.link()
        work = service.prepare(finance.Prepare(event_id=private["event_id"], conversation_id=sender["conversationId"],
                                              environment=private["environment"], reviewed=True))
        self.update({"flow_id": work["id"]})
        if work.get("pending"):
            result = service.reconcile(work["id"])
            if result["state"] != "confirmed":
                raise HTTPException(409, "siie_finance_pending_reconciliation")
            work = service.read(work["id"])
        if not work.get("binding"):
            result = service.command(work["id"], "binding", finance.Command(
                operation_id=stable(self.identity, "binding-document" if finance.source.document_identity_enabled(
                    private["environment"]) else "binding"), revision=work["revision"], reviewed=True))
            if result["state"] != "confirmed":
                raise HTTPException(409, "siie_finance_pending_reconciliation")
            work = service.read(work["id"])
        if work.get("binding_expired"):
            raise HTTPException(409, "siie_finance_expired")
        self.offer_plans(service, work, private, event["documento"])

    def advance_document(self, private):
        from app.institutional.siie_document_voucher import lookup, save_alternate_phone
        from app.institutional.siie_agent import granted_flows
        from app.institutional.siie_classification import mark

        service = PreparationFinance(self)
        environment, sender = private["environment"], private["sender"]
        identity = stable(self.identity, "document-finance")
        if not private.get("flow_id"):
            ids, registered = lookup(service, environment, private["declaration"], offers=private.get("lookup_offers"))
            with self.tx(True) as c:
                service.actor(c)
                current = self.active(c)
                if granted_flows(c, self.settings, sender["conversationId"]):
                    raise HTTPException(409, "siie_agent_registration_ambiguous")
                records.put(c, self.settings, "sf", identity, {
                    "state": "registration_confirmed", "environment_fingerprint": environment["fingerprint"],
                    "base_url": environment["base_url"],
                }, {
                    "environment": environment, "ids": ids, "application_access": True, "event_id": None,
                    "sender": sender, "registration": registered, "scoped_job": self.identity,
                })
                records.put(c, self.settings, "so", self.identity, current["metadata"],
                            {**current["private"], "flow_id": identity}, current)
                contact = sender["contact_id"]
                mark(c, self.settings, contact, True, None)
                save_identification(c, self.settings, contact, private, registered)
                save_alternate_phone(c, contact, sender["waId"], registered["celular"])
                c.execute("UPDATE crm.Contact SET Type='Inscrito' WHERE ContactId=?", contact)
                c.execute("UPDATE crm_workspace.State SET Revision=Revision+1 WHERE StateId=1")
                db.audit(c, self.settings, None, "siie.automation.document_verified", self.identity)
        work = service.read(identity)
        self.offer_plans(service, work, private, private["declaration"]["number"])

    def offer_plans(self, service, work, private, document_number):
        sender = private["sender"]
        reviewed = private.get("reviewed_choice")
        if reviewed and work.get("pending"):
            outcome = service.reconcile(work["id"])
            if outcome["state"] != "confirmed":
                raise HTTPException(409, "siie_finance_pending_reconciliation")
            work = service.read(work["id"])
        native_assignment = (service.confirmed_assignment(work["id"]) if
                             finance.source.document_identity_enabled(private["environment"]) else None)
        review_quote = private.get("reviewed_quote")
        if review_quote and (work.get("assignment") or native_assignment is not None):
            raise HTTPException(409, "siie_automation_delivery_review")
        if not work.get("assignment") and native_assignment is None:
            work = service.query(work["id"], "plans")
        if review_quote:
            reviewed_options = [option for option in work["plans"]["options"] if option["mode"] == review_quote["mode"]]
            if len(reviewed_options) != 1:
                raise HTTPException(409, "siie_automation_plan_ambiguous")
            finance.scoped_installment(reviewed_options[0], review_quote)
        if reviewed:
            if native_assignment is not None and not work.get("assignment"):
                raise HTTPException(409, "siie_automation_delivery_review")
            option = reviewed_financed_plan(work, reviewed)
            if native_assignment is None:
                outcome = service.command(work["id"], "assign", finance.Command(
                    operation_id=stable(self.identity, "reviewed-assignment", reviewed["message"]),
                    revision=work["revision"], reviewed=True, mode="FINANCIADO", plan_id=option["planId"],
                    quote_revision_id=option["quoteRevisionId"], choice_message_id=reviewed["message"],
                ))
                if outcome["state"] != "confirmed":
                    raise HTTPException(409, "siie_finance_pending_reconciliation" if outcome["state"] == "uncertain"
                                        else outcome["code"])
                work = service.read(work["id"])
                native_assignment = service.confirmed_assignment(work["id"])
            if not native_assignment or work["assignment"]["plan"]["mode"] != "FINANCIADO":
                raise HTTPException(409, "siie_case_plan_mismatch")
        if approval := private.get("case_review"):
            options = [v for v in work.get("plans", {}).get("options", []) if v["mode"] == "FINANCIADO"]
            if work.get("assignment") or len(options) != 1:
                raise HTTPException(409, "siie_case_plan_mismatch")
            finance.scoped_installment(options[0], approval)
        from app.institutional.siie_agent import granted_flows
        with self.tx(True) as c:
            current = self.active(c)
            others = granted_flows(c, self.settings, sender["conversationId"])
            if any(v != work["id"] for v in others):
                raise HTTPException(409, "siie_agent_registration_ambiguous")
            value = finance.flow(c, self.settings, work["id"])
            grant = {"enabled": True, "sender": sender, "environment": private["environment"],
                     "preparation_policy": current["private"].get("policy_revision"),
                     "preparation_job": self.identity, "flow_id": work["id"], "auto_issue_on_choice": True}
            if reviewed:
                grant["reviewed_abono_request"] = reviewed["anchor"]
            records.put(c, self.settings, "sf", work["id"],
                        {**value["metadata"], "automation_enabled": True, "automation_conversation": sender["conversationId"]},
                        {**value["private"], "agent_permission": grant,
                         **({"provider_assignment_id": native_assignment} if native_assignment is not None else {})}, value)
            db.audit(c, self.settings, None, "siie.automation.ready", self.identity)
            if private.get("application_access") and (private.get("voucher_request") or reviewed) and native_assignment:
                from app.institutional.whatsapp_gemini import schedule

                item, _, incoming = chat(c, self.settings, sender)
                message = db.uid(str(incoming["MessageId"]))
                proof = current["private"]["proof"]
                if message in {proof["message"], proof.get("type_message"), private.get("voucher_request")}:
                    if reviewed:
                        service.actor(c)
                    schedule(c, self.settings, item,
                             {"IdentityId": sender["identity_id"], "ConversationId": sender["conversationId"]},
                             message, operation_id=stable(self.identity, "send-voucher"), input_kind="siie_verified_document",
                             **({"finance_notice": reviewed["notice"]} if reviewed else {}))
                    self.save(c, "completed")
                    return
        body = "✅ Tu inscripción de PRE-ICFES está verificada."
        if document_number and private.get("proof", {}).get("document_type"):
            body += "\n🪪 Documento terminado en " + document_number[-4:] + "."
        numbered_modes = None
        reviewed_plan = None
        if work.get("assignment") or native_assignment is not None:
            body += "\n\n📄 Tu plan ya está asignado. Puedes pedirme tu volante cuando lo necesites."
        else:
            options = reviewed_options if review_quote else work["plans"]["options"]
            if len({v["mode"] for v in options}) != len(options):
                raise HTTPException(409, "siie_automation_plan_ambiguous")
            from app.institutional.siie_agent import payment_options_message
            body += "\n" + payment_options_message(options, numbered=True)
            if review_quote:
                body += "\nCon tu confirmación te envío el PDF del volante del abono."
                reviewed_plan = options[0]
            numbered_modes = [v["mode"] for v in options]
        if environment_name(private["environment"]) == "test":
            body = "🧪 SIIE Test: no debes realizar pagos.\n" + body
        refresh = private.get("quote_refresh")
        phase = "ready-" + refresh["message"] if refresh else "ready"
        self.notify(
            phase + "-r" + str(private.get("replans", 0)), body, "ready", proof=True,
            numbered_modes=numbered_modes, **({"reviewed_plan": reviewed_plan} if reviewed_plan else {}),
        )

    def once(self):
        if not environments.configured():
            return False
        with self.tx(True) as c:
            row = db.one(c, "SELECT TOP(1) Section FROM crm_access.Setting WITH(UPDLOCK,HOLDLOCK) "
                         "WHERE InstitutionId=? AND Section LIKE 'so:%' AND ("
                         "JSON_VALUE(Document,'$.metadata.state') IN('pending','identity_mismatch') OR "
                         "JSON_VALUE(Document,'$.metadata.state') IN('identity_requested','ready') AND UpdatedAt<=DATEADD(second,-15,SYSUTCDATETIME()) OR "
                         "JSON_VALUE(Document,'$.metadata.state')='retry' AND UpdatedAt<=DATEADD(second,-30,SYSUTCDATETIME()) OR "
                         "JSON_VALUE(Document,'$.metadata.state')='running' AND UpdatedAt<=DATEADD(second,-180,SYSUTCDATETIME())) "
                         "ORDER BY UpdatedAt,Section", db.institution(self.settings))
            if not row:
                return False
            self.identity, self.lease = str(UUID(row["Section"][3:])), str(uuid4())
            value = records.get(c, self.settings, "so", self.identity)
            records.put(c, self.settings, "so", self.identity, {**value["metadata"], "state": "running", "lease": self.lease},
                        {**value["private"], "attempts": value["private"].get("attempts", 0) + 1,
                         "resuming_state": value["metadata"]["state"]}, value)
        try:
            self.advance()
        except HTTPException as error:
            waiting = error.detail == "siie_automation_waiting_reply"
            retry = error.status_code in {429, 502, 503, 504} or error.detail == "siie_finance_pending_reconciliation" or waiting
            with self.tx() as c:
                value = records.get(c, self.settings, "so", self.identity)
            if (isinstance(error.detail, str) and error.detail in WAITING and value
                    and not any(value["private"].get(k) for k in ("outputs", "proof", "flow_id"))):
                with self.tx(True) as c:
                    current = self.active(c)
                    records.put(c, self.settings, "so", self.identity,
                                {**{k: v for k, v in current["metadata"].items() if k not in {"lease", "code"}},
                                 "state": WAITING[error.detail]}, {**current["private"], "attempts": 0}, current)
            elif retry and value and (waiting or value["private"].get("attempts", 0) < 5):
                with self.tx(True) as c:
                    self.save(c, "retry")
            else:
                # Fixed category only. Remote bodies and exception values never
                # enter metadata, tasks, diagnostics or the graph.
                self.review(error.detail if isinstance(error.detail, str) and error.detail in REVIEW_CODES else "siie_preparation_review_required")
        except Exception:
            self.review("siie_preparation_internal_error")
        return True


class Configuration(Strict):
    revision: int = Field(ge=0)
    environment: dict
    enabled: bool
    reviewed: bool
    initial_vouchers: bool = False


class Adopt(Strict):
    event_id: str
    environment: dict
    reviewed: bool


def historic_receipt(c, settings, environment, event_id):
    saved = require_policy(c, settings, environment)
    value = records.get(c, settings, "se", event_id)
    if (not value or value["private"].get("received_environment") is not None
            or not saved["private"].get("initial_vouchers")):
        return None, None
    event = value["private"]["event"]
    if (event["event_type"] != "registration.created" or not preicfes(event.get("programa", ""))
            or not value["private"].get("digest") or not all(event.get(k) for k in finance.source.IDS)):
        raise HTTPException(409, "siie_automation_registration_required")
    return event, {"policy_revision": saved["revision"], "receipt_digest": value["private"]["digest"]}


def corroborate_historic_receipt(event, environment):
    from app.institutional.siie_webhook import phone

    ids = {key: event[key] for key in finance.source.IDS}
    result = finance.source.request("registration", ids, environment)["data"]
    registered_phone = phone(event["persona"]["celular"])
    if (not preicfes(result.get("programName", "")) or any(result.get(k) != v for k, v in ids.items())
            or result["documento"].upper() != event["documento"].upper()
            or not re.fullmatch(r"\+[1-9][0-9]{7,14}", registered_phone)
            or phone(result["celular"]) != registered_phone):
        raise HTTPException(409, "siie_finance_registration_mismatch")


class CaseReview(Adopt):
    conversation_id: str
    registration_id: int = Field(ge=1, le=2147483647)
    amount_cop: int = Field(ge=1, le=2147483647)


class ResumeVerification(Adopt):
    conversation_id: str


class ResumePlanChoice(Strict):
    conversation_id: str
    environment: dict


def resume_plan_choice(c, settings, body, actor):
    from app.institutional.siie_agent import PLAN_QUOTE_RETRY, explicit_mode, granted_flows, option_mode
    from app.institutional.whatsapp_gemini import schedule

    environment = environments.require(body.environment).document()
    conversation = db.uid(body.conversation_id)
    sender = finance.sender(c, settings, conversation)
    account, _, incoming = chat(c, settings, sender)
    grants = granted_flows(c, settings, conversation)
    if len(grants) != 1:
        raise HTTPException(409, "siie_automation_delivery_review")
    private = finance.live(c, settings, finance.flow(c, settings, grants[0]))
    if (private["environment"] != environment or not private.get("application_access")
            or any(private.get(key) for key in ("assignment", "order", "pending"))):
        raise HTTPException(409, "siie_automation_delivery_review")
    check_grant(c, settings, private)
    choice = incoming["Body"]
    if not option_mode(choice) and not any(explicit_mode(choice, mode) for mode in ("CONTADO", "FINANCIADO")):
        raise HTTPException(409, "siie_finance_explicit_choice_required")
    tail = db.rows(c, "SELECT TOP(2) m.MessageId,m.Body,m.Direction,r.ActorKind,j.State FROM crm.Message m "
                   "LEFT JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId AND r.InstitutionId=? "
                   "AND r.IntegrationId=? AND r.IdentityId=? "
                   "LEFT JOIN crm_channels2.SendJob j ON j.QueueId=r.QueueId AND j.InstitutionId=r.InstitutionId "
                   "AND j.IntegrationId=r.IntegrationId AND j.IdentityId=r.IdentityId "
                   "WHERE m.ConversationId=? ORDER BY m.Sequence DESC",
                   db.institution(settings), sender["channelAccountId"], sender["identity_id"], conversation)
    if (len(tail) != 2 or tail[0]["Body"] != PLAN_QUOTE_RETRY or tail[0]["Direction"] != "outgoing"
            or tail[0]["ActorKind"] != "bot" or tail[0]["State"] not in ACCEPTED
            or db.uid(str(tail[1]["MessageId"])) != db.uid(str(incoming["MessageId"]))):
        raise HTTPException(409, "siie_automation_delivery_review")
    message = db.uid(str(incoming["MessageId"]))
    schedule(c, settings, account, {"IdentityId": sender["identity_id"], "ConversationId": conversation},
             message, operation_id=stable("resume-choice", grants[0], message), input_kind="siie_resume_choice",
             finance_notice=db.uid(str(tail[0]["MessageId"])))
    db.audit(c, settings, actor, "siie.automation.plan_choice_resumed", conversation)
    return {"queued": True}


def resume_verification(c, settings, body, actor):
    """Resume one waiting job with a new challenge along its authenticated route."""
    from app.institutional.siie_agent import granted_flows

    if not body.reviewed:
        raise HTTPException(422, "siie_review_required")
    environment = body.environment
    saved = require_policy(c, settings, environment)
    event_id = db.uid(body.event_id)
    receipt = records.get(c, settings, "se", event_id)
    if not receipt or not receipt_in_scope(c, settings, receipt, environment):
        raise HTTPException(409, "siie_automation_registration_required")
    event = receipt["private"]["event"]
    number = str(event.get("documento") or "").upper()
    if (event["event_type"] != "registration.created" or not preicfes(event.get("programa", ""))
            or not number or not all(event.get(k) for k in finance.source.IDS)):
        raise HTTPException(409, "siie_automation_registration_required")
    sender = finance.sender(c, settings, db.uid(body.conversation_id))
    chat(c, settings, sender)
    identity = registration_job(settings, environment, event_id, event,
                                bool(saved["private"].get("initial_vouchers")))
    value = records.get(c, settings, "so", identity)
    if not value:
        raise HTTPException(409, "siie_automation_registration_required")
    old, metadata = value["private"], value["metadata"]
    if (old["event_id"] != event_id or old["environment"] != environment
            or old["policy_revision"] != saved["revision"]
            or (old.get("sender") and old["sender"] != sender)):
        raise HTTPException(409, "siie_automation_history_changed")
    document_mode = finance.source.document_identity_enabled(environment)
    verified_resume = document_mode and metadata["state"] == "identity_requested" and not old.get("proof")
    if old.get("recovery", {}).get("reviewed") and not verified_resume:
        return {"id": identity, "state": metadata["state"]}
    waiting = metadata["state"] in WAITING.values() or (
        metadata["state"] == "review_required" and metadata.get("code") in {
            "siie_automation_recipient_ambiguous", "siie_automation_channel_window_closed",
        }
    )
    if (not (waiting or verified_resume) or old.get("outputs") and not verified_resume
            or any(old.get(key) for key in ("proof", "flow_id", "case_review"))
            or granted_flows(c, settings, sender["conversationId"])):
        raise HTTPException(409, "siie_automation_delivery_review")
    declarations = recent_declarations(c, settings, sender)
    typed_messages = {message: ({**declared, "number": declared["number"].upper()}, type_message)
                      for declared, message, type_message in document_declarations(declarations, event)} if document_mode else {}
    # The most recent unambiguous declaration wins. An older document cannot
    # override a newer declaration for another person.
    for row in declarations:
        if declared := registration_document(row["Body"], event):
            if not hmac.compare_digest(declared, number):
                break
            message = db.uid(str(row["MessageId"]))
            typed, type_message = typed_messages.get(message, (None, None))
            if verified_resume and not typed:
                return {"id": identity, "state": metadata["state"]}
            records.put(
                c, settings, "so", identity,
                {**{k: v for k, v in metadata.items() if k not in {"lease", "code"}},
                 "state": "pending", "conversation": sender["conversationId"]},
                {**old, "sender": sender, "attempts": 0,
                 "recovery": {"basis": "document", "source_message": message, "reviewed": True},
                 "pending_number": {"number": number, "message": message},
                 **({"proof": document_proof(settings, typed, event_id, sender, message, type_message)} if typed else {})},
                value,
            )
            db.audit(c, settings, str(actor), "siie.automation.resume_verification", identity)
            return {"id": identity, "state": "pending"}
    raise HTTPException(409, "siie_automation_identity_required")


def queue_reviewed_case(c, settings, body, actor):
    from app.institutional.siie_webhook import phone

    if not body.reviewed or environment_name(body.environment) != "produccion":
        raise HTTPException(409, "siie_case_permission_required")
    environments.require(body.environment)
    event_id = db.uid(body.event_id)
    receipt = records.get(c, settings, "se", event_id)
    if not receipt:
        raise HTTPException(404, "siie_draft_not_found")
    event = receipt["private"]["event"]
    origin = receipt["private"].get("received_environment")
    if (event["event_type"] != "registration.created" or not preicfes(event.get("programa", ""))
            or event.get("idInscripcion") != body.registration_id
            or origin not in (None, body.environment)):
        raise HTTPException(409, "siie_finance_registration_mismatch")
    sender = finance.sender(c, settings, db.uid(body.conversation_id))
    registered_phone = phone((event.get("persona") or {}).get("celular", ""))
    if not re.fullmatch(r"\+[1-9][0-9]{7,14}", registered_phone) or phone(sender["waId"]) != registered_phone:
        raise HTTPException(409, "siie_finance_sender_changed")
    chat(c, settings, sender)
    identity = stable("reviewed-case", body.environment["fingerprint"], event_id)
    previous = records.get(c, settings, "so", identity)
    if previous:
        saved = previous["private"]
        if saved["sender"] != sender or saved["case_review"]["amount_cop"] != body.amount_cop:
            raise HTTPException(409, "siie_case_permission_required")
        return {"id": identity, "state": previous["metadata"]["state"]}
    declarations = db.rows(c, "SELECT TOP(30) m.MessageId,m.Body FROM crm.Message m "
                          "JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
                          "JOIN crm_channels2.ExternalMessage x ON x.InstitutionId=r.InstitutionId "
                          "AND x.IntegrationId=r.IntegrationId AND x.MessageId=m.MessageId "
                          "WHERE r.InstitutionId=? AND r.IdentityId=? AND r.IntegrationId=? "
                          "AND m.ConversationId=? AND m.Direction='incoming' AND r.ActorKind='external' "
                          "AND m.CreatedAt>=DATEADD(hour,-24,SYSUTCDATETIME()) "
                          "AND COALESCE(JSON_VALUE(x.Payload,'$.source'),'') NOT IN('wa_history_in','wa_history_out') "
                          "ORDER BY m.Sequence DESC", db.institution(settings), sender["identity_id"],
                          sender["channelAccountId"], sender["conversationId"])
    matched = next(((row, identity_input(row["Body"])) for row in declarations if identity_input(row["Body"])), None)
    if not matched or matched[1]["number"] != event["documento"].upper():
        raise HTTPException(409, "siie_automation_identity_required")
    row, declared = matched
    case = {"authorized_by": str(actor), "registration_id": body.registration_id, "amount_cop": body.amount_cop,
            "expires_at": (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()}
    contact = records.get(c, settings, "sg", sender["contact_id"])
    old = contact["private"].get("identification") if contact else None
    if old and any(old.get(k) != declared[k] for k in ("type", "number")):
        prior_id = contact["private"].get("event_id")
        prior = records.get(c, settings, "se", prior_id) if prior_id else None
        if (not prior or environment_name(prior["private"].get("received_environment") or {}) != "test"
                or prior["private"]["event"].get("documento", "").upper() != old["number"]):
            raise HTTPException(409, "siie_contact_link_changed")
        case.update(previous_identification=old, previous_event=prior_id)
    message = db.uid(str(row["MessageId"]))
    proof = {"message": message, "document_type": declared["type"],
             "digest": db.bound_hash(settings, {"document": declared, "event": event_id, "sender": sender}, VERSION).hex()}
    records.put(c, settings, "so", identity,
                {"state": "pending", "environment_fingerprint": body.environment["fingerprint"],
                 "event_id": event_id, "conversation": sender["conversationId"]},
                {"event_id": event_id, "environment": body.environment, "sender": sender,
                 "proof": proof, "recovery": {"basis": "phone", "source_message": message},
                 "case_review": case, "outputs": {}, "attempts": 0})
    db.audit(c, settings, str(actor), "siie.automation.case_review", identity, reason="initial_financed_voucher")
    return {"id": identity, "state": "pending"}


class IdentificationEdit(Strict):
    revision: int = Field(ge=0)
    type: str = Field(max_length=20)
    number: str = Field(max_length=24)


def identification_contact(c, contact_id):
    from app.institutional.workspace import primary, read_contact
    contact = primary(c, db.uid(contact_id))
    read_contact(c, contact)  # Deleted/missing contacts never expose or save identity data.
    return contact


def identification_value(c, settings, contact):
    value = records.get(c, settings, "sg", contact)
    return {"identification": value["private"].get("identification") if value else None,
            "revision": value["revision"] if value else 0}


def edit_identification(c, settings, contact, body):
    from app.institutional.siie_identity import number, TYPES
    value = records.get(c, settings, "sg", contact)
    if body.revision != (value["revision"] if value else 0):
        raise HTTPException(409, "revision_conflict")
    kind, raw = body.type.strip(), body.number.strip()
    parsed = number(raw)
    if kind or raw:
        if kind not in set(TYPES.values()) or not parsed:
            raise HTTPException(422, "crm_identification_invalid")
        updated = {"type": kind, "number": parsed, "type_status": "declared", "number_status": "declared"}
    else:
        updated = None
    private = dict(value["private"]) if value else {}
    old = private.get("identification")
    if old and old.get("number_status") == "matched_siie":
        if not updated or any(old[k] != updated[k] for k in ("type", "number")):
            raise HTTPException(409, "crm_identification_verified_conflict")
        return identification_value(c, settings, contact)
    if updated:
        private["identification"] = updated
    else:
        private.pop("identification", None)
    records.put(c, settings, "sg", contact, value["metadata"] if value else {"source": "crm"}, private, value)
    return identification_value(c, settings, contact)


def install(app, settings):
    prefix = finance.PREFIX + "/automation"

    @app.get(prefix + "/identification/{contact_id}")
    def identification(contact_id: str):
        with transaction(settings, permission="crm.read") as c:
            authorize(c, settings, request_authority.get(), "crm.read")
            return identification_value(c, settings, identification_contact(c, contact_id))

    @app.put(prefix + "/identification/{contact_id}")
    def save_identification_fields(contact_id: str, body: IdentificationEdit):
        with transaction(settings, True, permission="crm.write") as c:
            actor = authorize(c, settings, request_authority.get(), "crm.write")
            contact = identification_contact(c, contact_id)
            result = edit_identification(c, settings, contact, body)
            db.audit(c, settings, actor["UserId"], "crm.identification.updated", contact)
            return result

    @app.get(prefix + "/policy")
    def read_policy():
        environment = environments.current().document()
        with transaction(settings, permission="crm.read") as c:
            authorize(c, settings, request_authority.get(), "crm.read")
            value = policy(c, settings, environment)
            return {"environment": environment, "revision": value["revision"] if value else 0,
                    "enabled": bool(value and value["private"].get("enabled")),
                    "document_identity_enabled": finance.source.document_identity_enabled(environment),
                    "application_vouchers_enabled": bool(finance.source.application_token()
                        and value and value["private"].get("enabled") and value["private"].get("initial_vouchers")
                        and finance.source.document_identity_enabled(environment)),
                    "initial_vouchers": bool(value and value["private"].get("initial_vouchers")), "version": VERSION}

    @app.post(prefix + "/policy")
    def save_policy(body: Configuration):
        if not body.reviewed:
            raise HTTPException(422, "siie_review_required")
        environments.require(body.environment)
        if body.initial_vouchers and (not body.enabled or environment_name(body.environment) != "produccion"):
            raise HTTPException(409, "siie_automation_environment_unknown")
        identity = policy_id(body.environment)
        with transaction(settings, True, permission="settings.webhooks.write") as c:
            actor = authorize(c, settings, request_authority.get(), "settings.webhooks.write", recent=True)
            value = policy(c, settings, body.environment)
            if body.revision != (value["revision"] if value else 0):
                raise HTTPException(409, "revision_conflict")
            records.put(c, settings, "sp", identity, {"enabled": body.enabled},
                        {"environment": body.environment, "enabled": body.enabled, "initial_vouchers": body.initial_vouchers,
                         "authorized_by": str(actor["UserId"])}, value)
            db.audit(c, settings, actor["UserId"], "siie.automation.policy", identity,
                     reason="production_initial_vouchers" if body.initial_vouchers else "enabled" if body.enabled else "disabled")
        return read_policy()

    @app.post(prefix + "/events")
    def adopt_event(body: Adopt):
        if not body.reviewed:
            raise HTTPException(422, "siie_review_required")
        environments.require(body.environment)
        event_id = db.uid(body.event_id)
        with transaction(settings, permission="settings.webhooks.write") as c:
            authorize(c, settings, request_authority.get(), "settings.webhooks.write", recent=True)
            event, legacy_review = historic_receipt(c, settings, body.environment, event_id)
        if event:
            corroborate_historic_receipt(event, body.environment)
        with transaction(settings, True, permission="settings.webhooks.write") as c:
            actor = authorize(c, settings, request_authority.get(), "settings.webhooks.write", recent=True)
            require_policy(c, settings, body.environment)
            identity = enqueue(c, settings, event_id, adopt=True, legacy_review=legacy_review)
            if not identity:
                raise HTTPException(409, "siie_automation_registration_required")
            db.audit(c, settings, actor["UserId"], "siie.automation.adopt", identity,
                     **({"reason": "production_receipt_corroborated"} if legacy_review else {}))
            return {"id": identity, "state": records.get(c, settings, "so", identity)["metadata"]["state"]}

    @app.get(prefix + "/events")
    def events():
        with transaction(settings, permission="crm.read") as c:
            authorize(c, settings, request_authority.get(), "crm.read")
            result = records.recent(c, settings, "so")
            public = {"id", "state", "event_id", "code", "conversation", "updated_at", "revision"}
            return {**result, "items": [{k: v for k, v in row.items() if k in public} for row in result["items"]]}

    @app.post(prefix + "/case-review")
    def review_case(body: CaseReview):
        with transaction(settings, True, permission="settings.webhooks.write") as c:
            actor = authorize(c, settings, request_authority.get(), "settings.webhooks.write", recent=True)
            return queue_reviewed_case(c, settings, body, actor["UserId"])

    @app.post(prefix + "/resume-verification")
    def resume(body: ResumeVerification):
        with transaction(settings, True, permission="settings.webhooks.write") as c:
            actor = authorize(c, settings, request_authority.get(), "settings.webhooks.write", recent=True)
            return resume_verification(c, settings, body, actor["UserId"])

    @app.post(prefix + "/document-lookup")
    def document_lookup(body: finance.DocumentLookup):
        return finance.Finance(settings).lookup_from_chat(body)

    @app.post(prefix + "/resume-document")
    def resume_document(body: finance.DocumentLookup):
        environment = environments.require(body.environment).document()
        if not finance.source.application_token() or not finance.source.document_identity_enabled(environment):
            raise HTTPException(409, "siie_finance_configuration_required")
        with transaction(settings, True, permission="crm.write") as c:
            actor = authorize(c, settings, request_authority.get(), "crm.write")
            saved = require_policy(c, settings, environment)
            if not saved["private"].get("initial_vouchers"):
                raise HTTPException(409, "siie_automation_policy_disabled")
            sender = finance.sender(c, settings, db.uid(body.conversation_id))
            chat(c, settings, sender)
            if not start_document_job(c, settings, sender, environment, saved,
                                      offers=[[body.id_oferta, body.id_periodo]], reviewed_by=actor["UserId"]):
                raise HTTPException(409, "siie_automation_delivery_review")
            db.audit(c, settings, actor["UserId"], "siie.automation.document_resumed", sender["conversationId"])
        return {"queued": True}

    @app.post(prefix + "/resume-plan-choice")
    def resume_choice(body: ResumePlanChoice):
        with transaction(settings, True, permission="crm.write") as c:
            actor = authorize(c, settings, request_authority.get(), "crm.write")
            return resume_plan_choice(c, settings, body, actor["UserId"])
