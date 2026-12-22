"""Operator-reviewed Pre-ICFES journey with encrypted environment-bound intents."""

import re
from typing import Literal
from datetime import datetime, timezone, timedelta
from uuid import NAMESPACE_URL, UUID, uuid5

from fastapi import HTTPException, Response, Query
from pydantic import Field

from app.institutional import db, siie_records as records, siie_environment as environments
from app.institutional import siie_preicfes_client as source
from app.institutional.auth import authorize, rate
from app.institutional.models import Strict
from app.institutional.policy import request_authority
from app.institutional.siie_preicfes_log import finance_event, finance_scope
from app.institutional.siie_webhook import config
from app.institutional.store import transaction

PREFIX = "/api/institution/siie-registration/preicfes"


class Prepare(Strict):
    event_id: str
    conversation_id: str
    environment: dict
    reviewed: Literal[True]


class Command(Strict):
    operation_id: str
    revision: int = Field(ge=1)
    reviewed: Literal[True]
    plan_id: int | None = Field(default=None, ge=1, le=2147483647)
    mode: Literal["CONTADO", "FINANCIADO"] | None = None
    quote_revision_id: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    choice_message_id: str | None = None
    installment_id: int | None = Field(default=None, ge=1, le=2147483647)
    pending_installment: bool = False


class AgentPermission(Strict):
    revision: int = Field(ge=1)
    enabled: bool
    reviewed: Literal[True]


class ExistingOrderReview(Strict):
    revision: int = Field(ge=1)
    reviewed: Literal[True]
    installment_id: int = Field(ge=1, le=2147483647)
    voucher_id: int = Field(ge=1, le=2147483647)


class DocumentLookup(Strict):
    conversation_id: str
    id_oferta: int = Field(ge=1, le=2147483647)
    id_periodo: int = Field(ge=1, le=2147483647)
    environment: dict


def actor(c, settings):
    return authorize(c, settings, request_authority.get(), "crm.write")


def verified_wa_id(c, settings, identity, account, conversation, external_id):
    from app.modules.channels.providers import whatsapp_user_id

    if not whatsapp_user_id(external_id):
        return external_id
    # Use only a phone supplied with this exact Meta identity on a live inbound
    # event. CRM phone fields, imported history and webhook form data are not
    # proof of which WhatsApp account sent the declaration.
    evidence = db.rows(c, "SELECT TOP(2) DISTINCT JSON_VALUE(x.Payload,'$.whatsappPhone') AS Phone "
                        "FROM crm_channels2.MessageRoute r JOIN crm.Message m ON m.MessageId=r.MessageId "
                        "JOIN crm_channels2.ExternalMessage x ON x.InstitutionId=r.InstitutionId "
                        "AND x.IntegrationId=r.IntegrationId AND x.MessageId=r.MessageId "
                        "WHERE r.InstitutionId=? AND r.IntegrationId=? AND r.IdentityId=? "
                        "AND m.ConversationId=? AND m.Direction='incoming' AND r.ActorKind='external' "
                        "AND JSON_VALUE(x.Payload,'$.whatsappUserId')=? "
                        "AND JSON_VALUE(x.Payload,'$.whatsappPhone') IS NOT NULL "
                        "AND COALESCE(JSON_VALUE(x.Payload,'$.source'),'') NOT IN('wa_history_in','wa_history_out')",
                        db.institution(settings), account, identity, conversation, external_id)
    if len(evidence) == 1:
        number = evidence[0]["Phone"]
        if isinstance(number, str) and re.fullmatch(r"[1-9][0-9]{7,14}", number):
            return number
    return external_id


def sender(c, settings, conversation):
    rows = db.rows(c, "SELECT TOP(2) i.IdentityId,i.IntegrationId,i.ExternalId,i.ContactId "
        "FROM crm_channels2.ExternalIdentity i JOIN crm_channels2.Integration a "
        "ON a.InstitutionId=i.InstitutionId AND a.IntegrationId=i.IntegrationId "
        "JOIN crm.Conversation v ON v.ConversationId=i.ConversationId AND v.ContactId=i.ContactId "
        "WHERE i.InstitutionId=? AND i.ConversationId=? AND a.Channel='whatsapp' AND v.State<>'closed' "
        "AND EXISTS(SELECT 1 FROM crm.Message m JOIN crm_channels2.MessageRoute r "
        "ON r.InstitutionId=i.InstitutionId AND r.MessageId=m.MessageId AND r.IdentityId=i.IdentityId "
        "AND r.IntegrationId=i.IntegrationId WHERE m.ConversationId=i.ConversationId "
        "AND m.Direction='incoming' AND r.ActorKind='external')",
        db.institution(settings), db.uid(conversation))
    if len(rows) != 1:
        raise HTTPException(409, "siie_finance_verified_sender_required")
    row = rows[0]
    from app.institutional.workspace import primary
    identity, account = db.uid(str(row["IdentityId"])), db.uid(str(row["IntegrationId"]))
    conversation = db.uid(conversation)
    return {"identity_id": identity, "contact_id": primary(c,str(row["ContactId"])),
            "waId": verified_wa_id(c, settings, identity, account, conversation, str(row["ExternalId"])),
            "channelAccountId": account, "conversationId": conversation}


def flow(c, settings, identity):
    value = records.get(c, settings, "sf", db.uid(identity))
    if not value:
        raise HTTPException(404, "siie_finance_flow_not_found")
    return value


def live(c, settings, value):
    private = value["private"]
    environments.require(private["environment"])
    if sender(c,settings,private["sender"]["conversationId"]) != private["sender"]:
        raise HTTPException(409, "siie_finance_sender_changed")
    return private


def payload(private, *, binding=True):
    if private.get("application_access"):
        return dict(private["ids"])
    result = {**private["ids"], **{k:private["sender"][k] for k in ("conversationId","channelAccountId")}}
    if binding:
        bound = private.get("binding")
        if not bound:
            raise HTTPException(409, "siie_finance_binding_required")
        source.future(bound["expiresAtUtc"])
        result["bindingId"] = bound["bindingId"]
    return result


def order_amount_matches(assignment, request, data):
    if assignment.get("assignmentId") != request["assignmentId"]:
        return False
    return any(item["installmentId"] == request.get("installmentId", data.get("installmentId"))
               and item["amountCop"] == data.get("amountCop")
               for item in assignment.get("plan", {}).get("installments", []))


def order_matches_selection(assignment, request, data, selection=None):
    if not selection:
        return order_amount_matches(assignment, request, data)
    return (all(data[key] == selection[key] for key in ("installmentId", "assignmentId"))
            and (not selection.get("idVolante") or data["idVolante"] == selection["idVolante"])
            and (not assignment or order_amount_matches(assignment, request, data)))


def initial_installment(plan):
    installments = plan.get("installments", [])
    if plan.get("mode") == "CONTADO":
        return installments[0] if len(installments) == 1 else None
    initial = [v for v in installments if "ABONO" in v["concept"].upper()]
    if not initial and installments:
        earliest = min(v["dueDate"] for v in installments)
        initial = [v for v in installments if v["concept"].upper() in {"MATRICULA", "MATRÍCULA"}
                   and v["dueDate"] == earliest]
    return initial[0] if len(initial) == 1 else None


def scoped_installment(plan, approved):
    initial = initial_installment(plan)
    if (not initial or approved and (plan.get("mode") != approved.get("mode", "FINANCIADO")
            or initial["amountCop"] != approved["amount_cop"])):
        raise HTTPException(409, "siie_case_plan_mismatch")
    return initial


def next_installment(assignment, order):
    values = assignment.get("plan", {}).get("installments", [])
    if len({v["installmentId"] for v in values}) != len(values):
        raise HTTPException(409, "siie_finance_assignment_required")
    ordered = [v for _, v in sorted(enumerate(values), key=lambda x: (x[1]["dueDate"], x[0]))]
    current = next((i for i, v in enumerate(ordered) if v["installmentId"] == order.get("installmentId")), None)
    if current is None:
        raise HTTPException(409, "siie_finance_assignment_required")
    return ordered[current + 1] if current + 1 < len(ordered) else None


def settled_order(payment, order):
    return bool(payment.get("state") == "paid" and payment.get("paymentConfirmed") is True
                and payment.get("orderId") == order.get("orderId")
                and payment.get("currency") == "COP"
                and ("idVolante" not in payment or type(payment["idVolante"]) is int and payment["idVolante"] == order.get("idVolante"))
                and ("confirmedAmountForOrderCop" not in payment or type(payment["confirmedAmountForOrderCop"]) is int
                     and payment["confirmedAmountForOrderCop"] >= order.get("amountCop", 0))
                and type(payment.get("verificationBasis")) is str and payment["verificationBasis"] in source.PAYMENT_VERIFICATION_BASES)


def reviewable_successor(private, original):
    """A prior paid voucher must not prevent GET reconciliation of its successor."""
    if not private.get("order"):
        return True
    if not settled_order(private.get("payment", {}), private["order"]):
        return False
    try:
        following = next_installment(private.get("assignment", {}), private["order"])
    except HTTPException:
        return False
    return bool(following and following["installmentId"] == original.get("installmentId")
                and private.get("assignment", {}).get("assignmentId") == original.get("assignmentId"))


def accept_order(private, order, source_message=None):
    old = private.get("order")
    if old and old["orderId"] == order["orderId"] and old["installmentId"] != order["installmentId"]:
        raise HTTPException(502, "siie_finance_invalid_response")
    result = {**private, "order": order, "order_source_message_id": source_message}
    if old and old["orderId"] != order["orderId"]:
        result["order_history"] = {**private.get("order_history", {}), old["orderId"]: {
            "order": old, "payment": private.get("payment"), "payment_checked_at": private.get("payment_checked_at")}}
    result.pop("payment", None)
    result.pop("payment_checked_at", None)
    return result


def validate_recovery(kind, result, original, assignment, selection=None):
    try:
        source.validate(kind, result["data"], original)
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        finance_event(kind, "recovery_invalid", request_id=original["requestId"], http_status=200,
                      code=getattr(error, "code", "invalid_result"), field=getattr(error, "path", None))
        raise HTTPException(502, "siie_finance_invalid_response") from None
    if kind == "order" and not order_matches_selection(assignment, original, result["data"], selection):
        finance_event(kind, "recovery_invalid", request_id=original["requestId"], http_status=200,
                      code="amount_mismatch", field="data.amountCop")
        raise HTTPException(502, "siie_finance_invalid_response")


class Finance:
    def __init__(self, settings):
        self.settings = settings

    def actor(self, c):
        return actor(c, self.settings)

    def request(self, kind, request, environment, **kwargs):
        return source.request(kind, request, environment, **kwargs)

    def contact_linked(self, c, receipt, proof):
        from app.institutional.workspace import primary
        linked = receipt["private"].get("contact_id")
        return bool(linked and primary(c, str(linked)) == proof["contact_id"])

    def scoped_job(self, c):
        return None

    def agent_permission(self, identity, body):
        """One reviewed registration/chat grant, never a provider-wide permission."""
        with self.tx(True) as c:
            who = authorize(c, self.settings, request_authority.get(), "settings.webhooks.write", recent=True)
            value = flow(c, self.settings, identity)
            private = live(c, self.settings, value)
            if value["revision"] != body.revision:
                raise HTTPException(409, "revision_conflict")
            if body.enabled:
                if private.get("scoped_job"):
                    raise HTTPException(409, "siie_case_permission_required")
                from app.institutional.siie_agent import granted_flows
                others = granted_flows(c, self.settings, private["sender"]["conversationId"])
                if any(v != identity for v in others):
                    raise HTTPException(409, "siie_agent_registration_ambiguous")
                if not private.get("binding"):
                    raise HTTPException(409, "siie_finance_binding_required")
            grant = {"enabled": body.enabled, "environment": private["environment"],
                     "sender": private["sender"], "authorized_by": str(who["UserId"])}
            records.put(c, self.settings, "sf", identity,
                {**value["metadata"], "automation_enabled": body.enabled,
                 "automation_conversation": private["sender"]["conversationId"]},
                {**private, "agent_permission": grant}, value)
            db.audit(c, self.settings, who["UserId"], "siie.finance.agent_permission", identity)
        return self.read(identity)

    def tx(self, write=False, *, anonymous=False):
        return transaction(self.settings, write, permission=None if anonymous else "crm.write", anonymous=anonymous)

    def read(self, identity):
        with self.tx() as c:
            self.actor(c)
            value = flow(c,self.settings,identity)
            private = value["private"]
            binding_expired = False
            if private.get("binding"):
                try:
                    source.future(private["binding"]["expiresAtUtc"])
                except HTTPException as expired:
                    if expired.detail != "siie_finance_expired":
                        raise
                    binding_expired = True
            return {"id":identity,"revision":value["revision"],**value["metadata"],
                    **{k:v for k,v in private.items() if k in {"environment","registration","binding","plans","plan_readiness","assignment","order","order_source_message_id","payment","pending"}},
                    "agent_enabled": private.get("agent_permission", {}).get("enabled") is True,
                    "environment_current": private["environment"] == environments.current().document(),
                    "binding_expired":binding_expired,
                    "writes_enabled":config(c,self.settings)["writes_enabled"], "gateway_enabled":False}

    def recent(self, offset=0):
        with self.tx() as c:
            self.actor(c)
            return records.recent(c,self.settings,"sf",offset=offset)

    def operations(self, identity, offset=0):
        """Read saved outcomes without a source request or POST replay."""
        with self.tx() as c:
            self.actor(c)
            current = flow(c,self.settings,identity)["private"]
            page = records.recent(c,self.settings,"sx",offset=offset)
            items = []
            for reference in page["items"]:
                operation = records.get(c,self.settings,"sx",reference["id"])
                if not operation or operation["private"].get("flow_id") != identity:
                    continue
                private = operation["private"]
                result = private.get("result", {})
                state = result.get("state")
                kind = private.get("kind")
                if kind not in {"binding", "assign", "order"} or state not in {"confirmed", "rejected", "uncertain"}:
                    continue
                status = result.get("http_status")
                code = result.get("code")
                items.append({"operation_id":reference["id"], "kind":kind, "state":state,
                    "reviewable": kind == "order" and state == "rejected" and not current.get("pending")
                    and private.get("environment") == current["environment"] and reviewable_successor(current, private.get("payload", {})),
                    "http_status":200 if state == "confirmed" else status if type(status) is int and 100 <= status <= 599 else None,
                    "code":code if code in {"siie_finance_rejected", "siie_finance_unavailable", "siie_finance_outcome_unknown", "siie_finance_pending_reconciliation"} else None})
            return {"items":items,"has_more":page["has_more"],"offset":offset}

    def review_order(self, identity, operation):
        """Query a rejected original order; never repeat its POST or change plans."""
        with self.tx() as c:
            self.actor(c); value=flow(c,self.settings,identity); private=live(c,self.settings,value)
            op=records.get(c,self.settings,"sx",operation)
            if (not op or op["private"].get("flow_id") != identity or op["private"].get("kind") != "order"
                    or op["private"].get("environment") != private["environment"]
                    or op["private"].get("result",{}).get("state") != "rejected"
                    or private.get("pending") or not reviewable_successor(private, op["private"].get("payload", {}))):
                raise HTTPException(409,"siie_finance_reconciliation_required")
            original=op["private"]["payload"]
            assigned=private.get("assignment",{})
            if (assigned.get("assignmentId") != original.get("assignmentId")
                    or not any(v["installmentId"] == original.get("installmentId") for v in assigned.get("plan",{}).get("installments",[]))):
                raise HTTPException(409,"siie_finance_assignment_required")
            request={**payload(private),"requestId":operation,"operation":"Volante"}
        result=self.request("operation",request,private["environment"])
        if result.get("state") == "not_found":
            with self.tx() as c:
                self.actor(c); current=flow(c,self.settings,identity); live(c,self.settings,current)
                current_op=records.get(c,self.settings,"sx",operation)
                if current["revision"] != value["revision"] or not current_op or current_op["revision"] != op["revision"]:
                    raise HTTPException(409,"revision_conflict")
            finance_event("review_order", "lookup_result", request_id=operation, http_status=404, state="not_found")
            return {"work":self.read(identity),"lookup":{"state":"not_found","operation_id":operation}}
        validate_recovery("order", result, original, assigned)
        with self.tx(True) as c:
            who=self.actor(c); current=flow(c,self.settings,identity); live(c,self.settings,current)
            current_op=records.get(c,self.settings,"sx",operation)
            if current["revision"] != value["revision"] or not current_op or current_op["revision"] != op["revision"]:
                raise HTTPException(409,"revision_conflict")
            records.put(c,self.settings,"sx",operation,{**op["metadata"],"state":"confirmed"},
                {**op["private"],"original_result":op["private"]["result"],"result":result,"recovered_by_query":True},current_op)
            records.put(c,self.settings,"sf",identity,{**current["metadata"],"state":"confirmed"},
                accept_order(current["private"], result["data"], op["private"].get("source_message_id")),current)
            db.audit(c,self.settings,who["UserId"],"siie.finance.recovered_order",operation)
        finance_event("review_order", "outcome_saved", request_id=operation, http_status=200, state="confirmed")
        return {"work":self.read(identity),"lookup":{"state":"confirmed","operation_id":operation}}

    def document_evidence(self, environment, receipt, sender):
        return None

    def corroborate_document(self, environment, event, document_type):
        evidence = {"tipoId": source.document_type_id(environment, document_type), "documento": event["documento"]}
        found = self.request("document_lookup", {
            **evidence, "idOferta": event["idOferta"], "idPeriodo": event["idPeriodo"],
        }, environment)["data"]
        if any(found[k] != event[k] for k in source.IDS):
            raise HTTPException(409, "siie_finance_registration_mismatch")
        return evidence

    def lookup_from_chat(self, body):
        from app.institutional.siie_identity import document_declarations
        from app.institutional.siie_onboarding import preicfes, receipt_in_scope
        from app.institutional.siie_webhook import person_ref

        environment = environments.require(body.environment).document()
        if not source.document_identity_enabled(environment):
            raise HTTPException(409, "siie_finance_route_not_found")
        conversation = db.uid(body.conversation_id)
        with self.tx() as c:
            self.actor(c)
            route = sender(c, self.settings, conversation)
            notes = db.rows(c, "SELECT TOP(30) m.MessageId,m.Body FROM crm.Message m "
                            "JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
                            "JOIN crm_channels2.ExternalMessage x ON x.InstitutionId=r.InstitutionId "
                            "AND x.IntegrationId=r.IntegrationId AND x.MessageId=m.MessageId "
                            "WHERE r.InstitutionId=? AND r.IntegrationId=? AND r.IdentityId=? "
                            "AND m.ConversationId=? AND m.Direction='incoming' AND r.ActorKind='external' "
                            "AND m.CreatedAt>=DATEADD(hour,-24,SYSUTCDATETIME()) "
                            "AND COALESCE(JSON_VALUE(x.Payload,'$.source'),'') NOT IN('wa_history_in','wa_history_out') "
                            "ORDER BY m.Sequence DESC", db.institution(self.settings), route["channelAccountId"],
                            route["identity_id"], conversation)
        documents = {}
        for declared, _, _ in document_declarations(notes):
            documents.setdefault((declared["type"], declared["number"]), None)
        if not 1 <= len(documents) <= 2:
            raise HTTPException(409, "siie_automation_identity_required")
        # Misconfigured or repeated operator actions must not fan out requests.
        with self.tx(True) as c:
            self.actor(c)
            if not rate(c, self.settings, "siie-finance-document-lookup", 12, 60):
                raise HTTPException(429, "siie_registration_rate_limited", headers={"Retry-After":"60"})
        items = []
        for doc_type, number in documents:
            try:
                payload = {"tipoId": source.document_type_id(environment, doc_type), "documento": number,
                           "idOferta": body.id_oferta, "idPeriodo": body.id_periodo}
                row = self.request("document_lookup", payload, environment)["data"]
            except HTTPException as error:
                if error.detail not in {"siie_document_lookup_not_found", "siie_document_lookup_review"}:
                    raise
                items.append({"type": doc_type, "state": "not_found" if error.status_code == 404 else "review"})
                continue
            if not preicfes(row.get("programa", "")):
                raise HTTPException(409, "siie_finance_registration_mismatch")
            ids = {key: row[key] for key in source.IDS}
            with self.tx() as c:
                self.actor(c)
                if sender(c, self.settings, conversation) != route:
                    raise HTTPException(409, "siie_finance_sender_changed")
                saved = records.get(c, self.settings, "sl", person_ref(self.settings, {"documento": number}))
                found = ((saved or {}).get("private", {}).get("snapshot") or {}).get("event_id")
                receipt = records.get(c, self.settings, "se", found) if found else None
                event = receipt["private"]["event"] if receipt else {}
                if (not receipt or not receipt_in_scope(c, self.settings, receipt, environment)
                        or event.get("event_type") != "registration.created"
                        or any(event.get(key) != ids[key] for key in source.IDS)):
                    found = None
            items.append({"type": doc_type, "state": "found", **ids, "event_id": found})
        review = sum(item["state"] == "found" for item in items) > 1 or any(item["state"] == "review" for item in items)
        return {"items": items, "requires_review": review}

    def prepare(self, body):
        body = body.model_copy(update={"event_id":db.uid(body.event_id),"conversation_id":db.uid(body.conversation_id)})
        environment = environments.require(body.environment).document()
        with self.tx() as c:
            self.actor(c)
            receipt = records.get(c,self.settings,"se",db.uid(body.event_id))
            if not receipt or receipt["private"]["event"]["event_type"] != "registration.created":
                raise HTTPException(409,"siie_finance_registration_event_required")
            event = receipt["private"]["event"]
            proof = sender(c,self.settings,db.uid(body.conversation_id))
            if not self.contact_linked(c, receipt, proof):
                raise HTTPException(409,"siie_finance_contact_link_required")
            ids = {k:event[k] for k in source.IDS}
        registered = self.request("registration",ids,environment)["data"]
        # A same-number or same-name candidate is never sufficient; SIIE's
        # subsequent binding also checks the original event and trusted sender.
        if registered["documento"] != event["documento"]:
            raise HTTPException(409,"siie_finance_registration_mismatch")
        document = self.document_evidence(environment, receipt, proof)
        identity = str(uuid5(NAMESPACE_URL,"siie-finance:"+environment["fingerprint"]+":"+body.event_id+":"+body.conversation_id))
        with self.tx(True) as c:
            who = self.actor(c)
            environments.require(environment)
            if sender(c,self.settings,body.conversation_id) != proof:
                raise HTTPException(409,"siie_finance_sender_changed")
            scoped = self.scoped_job(c)
            if scoped and scoped[1].get("initial_vouchers"):
                from app.institutional.siie_onboarding import preicfes

                if not preicfes(registered.get("programName", "")):
                    raise HTTPException(409, "siie_finance_registration_mismatch")
            old = records.get(c,self.settings,"sf",identity)
            if old and old["private"].get("scoped_job") != (scoped and scoped[0]):
                raise HTTPException(409, "siie_case_permission_required")
            if not old:
                records.put(c,self.settings,"sf",identity,{"state":"registration_confirmed","environment_fingerprint":environment["fingerprint"],"base_url":environment["base_url"]},
                    {"environment":environment,"ids":ids,"event_id":body.event_id,"sender":proof,"registration":registered,
                     **({"document_identity": document} if document else {}),
                     **({"scoped_job": scoped[0]} if scoped else {})})
                db.audit(c,self.settings,who["UserId"],"siie.finance.prepared",identity)
            elif document and old["private"].get("document_identity") != document:
                if old["private"].get("pending") or old["private"].get("document_identity"):
                    raise HTTPException(409, "siie_finance_reconciliation_required")
                records.put(c, self.settings, "sf", identity, old["metadata"],
                            {**old["private"], "document_identity": document}, old)
        return self.read(identity)

    def query(self, identity, kind):
        with self.tx() as c:
            self.actor(c); value=flow(c,self.settings,identity); private=live(c,self.settings,value)
            request=payload(private)
            if kind == "payment":
                if not private.get("order"):
                    raise HTTPException(409,"siie_finance_order_required")
                request["orderId"]=private["order"]["orderId"]
        blocked = None
        try:
            result=self.request(kind,request,private["environment"])["data"]
        except source.PlanConfigurationRequired as error:
            if kind != "plans":
                raise
            blocked = error
        with self.tx(True) as c:
            self.actor(c); current=flow(c,self.settings,identity); live(c,self.settings,current)
            if current["revision"] != value["revision"]:
                raise HTTPException(409,"revision_conflict")
            updated = {**current["private"]}
            if blocked:
                # A rejected readiness response revokes the cached quotation.
                updated.pop("plans", None)
                updated["plan_readiness"] = {"state":"configuration_required", **blocked.readiness}
            else:
                updated[kind] = result
                if kind == "payment":
                    updated["payment_checked_at"] = datetime.now(timezone.utc).isoformat()
                if kind == "plans":
                    updated["plan_readiness"] = {"state":"ready", **source.plan_readiness(result)}
            records.put(c,self.settings,"sf",identity,current["metadata"],updated,current)
        if blocked:
            raise HTTPException(409,"siie_finance_configuration_required")
        return self.read(identity)

    def confirmed_assignment(self, identity):
        with self.tx() as c:
            self.actor(c)
            value = flow(c, self.settings, identity)
            private = live(c, self.settings, value)
            request = payload(private)
        plans = self.request("assignment_state", request, private["environment"])["data"]["assignments"]
        if len(plans) > 1:
            raise HTTPException(409, "siie_finance_assignment_required")
        native = plans[0]["assignmentId"] if plans else None
        if private.get("assignment") and private["assignment"]["assignmentId"] != native:
            raise HTTPException(409, "siie_finance_assignment_changed")
        with self.tx() as c:
            self.actor(c)
            if flow(c, self.settings, identity)["revision"] != value["revision"]:
                raise HTTPException(409, "revision_conflict")
        return native

    def resolve_pending_voucher(self, identity, request_message):
        message = db.uid(request_message)
        operation = str(uuid5(UUID(identity), "siie:pending-installment:" + message))
        with self.tx() as c:
            self.actor(c)
            value = flow(c, self.settings, identity)
            private = live(c, self.settings, value)
            if not source.document_identity_enabled(private["environment"]):
                raise HTTPException(409, "siie_finance_route_not_found")
            if private.get("pending"):
                raise HTTPException(409, "siie_finance_reconciliation_required")
            prior = records.get(c, self.settings, "sx", operation)
            current_order = private.get("order", {}).get("orderId")
            already_resolved = bool(current_order and private.get("order_source_message_id") == message)
            if prior:
                previous = prior["private"]["result"]
                if previous["state"] != "confirmed":
                    raise HTTPException(409, previous["code"])
                if previous["data"]["orderId"] != current_order:
                    raise HTTPException(409, "siie_finance_existing_order_changed")
                already_resolved = True
        if already_resolved:
            return self.read(identity)
        assignment_id = self.confirmed_assignment(identity)
        if assignment_id is None:
            return None
        request = {**payload(private), "assignmentId": assignment_id}
        selected = self.request("pending_order", request, private["environment"])["data"]
        if private.get("agent_permission", {}).get("reviewed_abono_request") == message:
            initial = initial_installment(private.get("assignment", {}).get("plan", {}))
            if not initial or selected["installmentId"] != initial["installmentId"]:
                raise HTTPException(409, "siie_case_plan_mismatch")
        existing = selected["state"] in {"issued", "expired"}
        selection = {key: selected[key] for key in ("assignmentId", "installmentId", "state")}
        selection["source_message_id"] = message
        if selected.get("idVolante"):
            selection["idVolante"] = selected["idVolante"]
        if existing and not order_matches_selection(private.get("assignment", {}),
                {**request, "installmentId": selected["installmentId"]}, selected, selection):
            raise HTTPException(409, "siie_finance_existing_order_mismatch")
        with self.tx(True) as c:
            who = self.actor(c)
            current = flow(c, self.settings, identity)
            live(c, self.settings, current)
            if current["revision"] != value["revision"]:
                raise HTTPException(409, "revision_conflict")
            updated = (accept_order(private, selected, message) if existing
                       else dict(private))
            updated["pending_selection"] = selection
            revision = current["revision"]
            if updated != private:
                records.put(c, self.settings, "sf", identity, current["metadata"], updated, current)
                db.audit(c, self.settings, who["UserId"], "siie.finance.pending_installment", identity)
                revision += 1
        if not existing:
            # Fix the quota selected by the read. An uncertain effect is later
            # reconciled against the stored request rather than issued again.
            result = self.command(identity, "order", Command(
                operation_id=operation, revision=revision, reviewed=True,
                installment_id=selected["installmentId"], pending_installment=True,
            ))
            if result["state"] != "confirmed":
                raise HTTPException(409, "siie_finance_pending_reconciliation"
                                    if result["state"] == "uncertain" else result["code"])
        return self.read(identity)

    def command(self, identity, kind, body):
        operation=db.uid(body.operation_id)
        command = body.model_dump(exclude={"pending_installment"} if not body.pending_installment else set())
        if body.pending_installment:
            # A retried business intent for the same quota is revision-agnostic.
            command.pop("revision")
        digest=db.bound_hash(self.settings,{"flow":identity,"kind":kind,"command":command},"siie_finance_command").hex()
        with self.tx(True) as c:
            who=self.actor(c); value=flow(c,self.settings,identity); private=live(c,self.settings,value)
            prior=records.get(c,self.settings,"sx",operation)
            if prior:
                if prior["private"]["digest"] != digest:
                    raise HTTPException(409,"operation_conflict")
                return {"operation_id":operation,**prior["private"]["result"],"repeated":True}
            renewing = False
            if private.get("pending") and kind == "binding" and private.get("binding"):
                prior_op = records.get(c,self.settings,"sx",private["pending"])
                if prior_op and prior_op["private"]["kind"] != "binding":
                    try:
                        source.future(private["binding"]["expiresAtUtc"])
                    except HTTPException as expired:
                        if expired.detail == "siie_finance_expired":
                            renewing = True
            if value["revision"] != body.revision or (private.get("pending") and not renewing):
                raise HTTPException(409,"siie_finance_reconciliation_required")
            selection = private.get("pending_selection") if body.pending_installment else None
            if body.pending_installment and (kind != "order" or not source.document_identity_enabled(private["environment"])
                    or not selection or selection["installmentId"] != body.installment_id
                    or operation != str(uuid5(UUID(identity), "siie:pending-installment:" + selection["source_message_id"]))
                    or selection["state"] not in {"not_issued", "native_voucher_pending_adoption"}):
                raise HTTPException(409, "siie_finance_assignment_required")
            scoped = private.get("scoped_job")
            approval = None
            reviewed_quote = None
            authorized_quote = None
            if private.get("application_access") and kind == "binding":
                raise HTTPException(409, "siie_finance_route_not_found")
            if scoped:
                job = self.scoped_job(c)
                if (not job or scoped != job[0]
                        or any(job[1].get(field) != private[field] for field in ("event_id", "environment", "sender"))
                        or job[1].get("flow_id") != identity):
                    raise HTTPException(409, "siie_case_permission_required")
                approval = job[1].get("case_review")
                reviewed_quote = job[1].get("reviewed_quote")
                if (not (approval or job[1].get("initial_vouchers"))
                        or approval and approval["registration_id"] != private["ids"]["idInscripcion"]
                        or kind == "assign" and private.get("assignment")
                        or kind == "order" and not selection and (private.get("order") or body.choice_message_id)
                        or approval and selection):
                    raise HTTPException(409, "siie_case_permission_required")
            elif not config(c,self.settings)["writes_enabled"]:
                raise HTTPException(409,"siie_registration_writes_disabled")
            request=payload(private,binding=kind!="binding")
            request["requestId"]=operation
            if kind=="binding":
                request.update(eventId=private["event_id"],waId=private["sender"]["waId"])
                if source.document_identity_enabled(private["environment"]):
                    if not private.get("document_identity"):
                        raise HTTPException(409, "siie_automation_identity_required")
                    request.update(private["document_identity"])
            elif kind=="assign":
                options=private.get("plans",{}).get("options",[])
                chosen=next((v for v in options if (v["planId"],v["mode"],v["quoteRevisionId"]) ==
                            (body.plan_id,body.mode,body.quote_revision_id)),None)
                if not chosen or not body.choice_message_id:
                    raise HTTPException(409,"siie_finance_explicit_choice_required")
                if reviewed_quote:
                    quoted = job[1]["outputs"].get(job[1].get("ready_key"), {}).get("reviewed_plan")
                    if quoted != chosen:
                        raise HTTPException(409, "siie_case_plan_mismatch")
                if scoped:
                    initial = scoped_installment(chosen, approval or reviewed_quote)
                    authorized_quote = {"mode": chosen["mode"], "amount_cop": initial["amountCop"]}
                source.future(chosen["expiresAtUtc"])
                message=db.one(c,"SELECT m.Body FROM crm.Message m JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
                    "WHERE r.InstitutionId=? AND r.IdentityId=? AND m.ConversationId=? AND m.MessageId=? "
                    "AND m.Direction='incoming' AND r.ActorKind='external'",db.institution(self.settings),
                    private["sender"]["identity_id"],private["sender"]["conversationId"],db.uid(body.choice_message_id))
                if not message or not message["Body"]:
                    raise HTTPException(409,"siie_finance_explicit_choice_required")
                request.update(planId=body.plan_id,mode=body.mode,quoteRevisionId=body.quote_revision_id)
            elif kind=="order":
                assigned=private.get("assignment",{})
                if scoped and not selection:
                    quote = private.get("scoped_initial_quote") or approval
                    if not quote or scoped_installment(assigned.get("plan", {}), quote)["installmentId"] != body.installment_id:
                        raise HTTPException(409, "siie_case_plan_mismatch")
                if (not selection or assigned) and not any(
                        v["installmentId"]==body.installment_id for v in assigned.get("plan",{}).get("installments",[])):
                    raise HTTPException(409,"siie_finance_assignment_required")
                if body.choice_message_id:
                    # Agent advancement is a separate, authenticated request. The
                    # model cannot choose an arbitrary installment or claim payment.
                    order = private.get("order", {})
                    checked = datetime.fromisoformat(private.get("payment_checked_at") or "1970-01-01T00:00:00+00:00")
                    following = next_installment(assigned, order)
                    if (not settled_order(private.get("payment", {}), order)
                            or not datetime.now(timezone.utc) - timedelta(minutes=5) <= checked <= datetime.now(timezone.utc)
                            or not following or following["installmentId"] != body.installment_id):
                        raise HTTPException(409, "siie_finance_payment_confirmation_required")
                    incoming = db.one(c, "SELECT m.Body FROM crm.Message m JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
                        "WHERE r.InstitutionId=? AND r.IdentityId=? AND m.ConversationId=? AND m.MessageId=? "
                        "AND m.Direction='incoming' AND r.ActorKind='external'", db.institution(self.settings),
                        private["sender"]["identity_id"], private["sender"]["conversationId"], db.uid(body.choice_message_id))
                    if not incoming:
                        raise HTTPException(409, "siie_finance_explicit_choice_required")
                request["assignmentId"] = (selection or assigned)["assignmentId"]
                if not (selection and private.get("application_access")):
                    request["installmentId"] = body.installment_id
            else:
                raise HTTPException(404,"siie_finance_route_not_found")
            source.parameters(kind,request)
            if not rate(c,self.settings,"siie-finance-write",30,60):
                raise HTTPException(429,"siie_registration_rate_limited",headers={"Retry-After":"60"})
            result={"state":"uncertain","code":"siie_finance_pending_reconciliation"}
            records.put(c,self.settings,"sx",operation,{"state":"pending_review","kind":kind},
                {"digest":digest,"flow_id":identity,"environment":private["environment"],"kind":kind,"payload":request,"result":result,
                 **({"pending_selection": selection} if selection else {}),
                 **({"source_message_id": selection["source_message_id"]} if selection else {}),
                 **({"source_message_id": db.uid(body.choice_message_id)} if kind == "order" and body.choice_message_id else {})})
            updated = dict(private)
            if reviewed_quote and kind == "assign":
                updated["agent_permission"] = {
                    **private["agent_permission"],
                    "reviewed_abono_request": db.uid(body.choice_message_id),
                }
            records.put(c,self.settings,"sf",identity,{**value["metadata"],"state":"pending_review"},
                {**updated,**({"reconcile_pending":private["pending"]} if renewing else {}),
                 **({"scoped_initial_quote": authorized_quote} if authorized_quote else {}), "pending":operation},value)
            db.audit(c,self.settings,who["UserId"],"siie.finance.intent",operation,kind=kind)
        finance_event(kind, "intent_saved", request_id=operation, state=result["state"], code=result["code"])
        result=self.request(kind,request,private["environment"])
        if kind == "order" and result["state"] == "confirmed" and not order_matches_selection(assigned, request, result["data"], selection):
            finance_event(kind, "response_invalid", request_id=operation, http_status=200,
                          code="amount_mismatch", field="data.amountCop")
            result = {"state": "uncertain", "http_status": 200, "code": "siie_finance_outcome_unknown"}
        self.settle(identity,operation,result)
        with self.tx() as c:
            self.actor(c)
        return {"operation_id":operation,**result}

    def settle(self, identity, operation, result):
        with self.tx(True,anonymous=True) as c:
            value=flow(c,self.settings,identity); op=records.get(c,self.settings,"sx",operation)
            if not op or value["private"].get("pending") != operation:
                raise HTTPException(409,"siie_finance_reconciliation_required")
            private={**value["private"]}; kind=op["private"]["kind"]
            if result["state"]!="uncertain":
                private.pop("pending",None)
                if kind == "binding" and private.get("reconcile_pending"):
                    private["pending"] = private.pop("reconcile_pending")
            if result["state"]=="confirmed":
                if kind == "order":
                    old = private.get("order")
                    if old and old["orderId"] == result["data"]["orderId"] and old["installmentId"] != result["data"]["installmentId"]:
                        finance_event(kind, "recovery_invalid", request_id=operation, http_status=200,
                                      code="context_mismatch", field="data.orderId")
                        raise HTTPException(502, "siie_finance_invalid_response")
                    private = accept_order(private, result["data"], op["private"].get("source_message_id"))
                private[{"binding":"binding","assign":"assignment","order":"order"}[kind]]=result["data"]
            records.put(c,self.settings,"sx",operation,{**op["metadata"],"state":result["state"]},{**op["private"],"result":result},op)
            records.put(c,self.settings,"sf",identity,{**value["metadata"],"state":result["state"]},private,value)
            db.audit(c,self.settings,None,"siie.finance.result",operation,kind=kind)
        finance_event(kind, "outcome_saved", request_id=operation, state=result["state"],
                      http_status=200 if result["state"] == "confirmed" else result.get("http_status"),
                      code=result.get("code"))

    def reconcile(self, identity):
        with self.tx() as c:
            self.actor(c); value=flow(c,self.settings,identity); private=live(c,self.settings,value)
            operation=private.get("pending")
            op=records.get(c,self.settings,"sx",operation) if operation else None
            if not op:
                raise HTTPException(409,"siie_finance_reconciliation_required")
            kind=op["private"]["kind"]
            request={**payload(private,binding=kind!="binding"),"requestId":operation,
                     "operation":{"binding":"Conversacion","assign":"Plan","order":"Volante"}[kind]}
        result=self.request("operation",request,private["environment"])
        if result.get("state") == "not_found":
            finance_event("reconcile", "lookup_result", request_id=operation, http_status=404, state="not_found",
                          code="siie_finance_operation_not_found")
            raise HTTPException(409,"siie_finance_operation_not_found")
        validate_recovery(kind, result, op["private"]["payload"], private.get("assignment", {}),
                          op["private"].get("pending_selection"))
        self.settle(identity,operation,result)
        return self.read(identity)

    def pdf(self, identity, *, expected_order=None):
        with self.tx() as c:
            self.actor(c); value=flow(c,self.settings,identity); private=live(c,self.settings,value)
            order=private.get("order")
            if not order:
                raise HTTPException(409,"siie_finance_order_required")
            if expected_order is not None and (order["orderId"], order["pdf"]["version"]) != expected_order:
                raise HTTPException(409, "siie_finance_pdf_order_changed")
            request={**payload(private),"orderId":order["orderId"],"pdfVersion":order["pdf"]["version"]}
        data=self.request("pdf",request,private["environment"],pdf=order["pdf"])
        with self.tx() as c:
            self.actor(c); current=flow(c,self.settings,identity); live(c,self.settings,current)
            if current["revision"]!=value["revision"]:
                raise HTTPException(409,"revision_conflict")
        return Response(data,media_type="application/pdf",headers={"Cache-Control":"no-store",
            "Content-Disposition":'attachment; filename="volante-preicfes.pdf"',"X-Content-Type-Options":"nosniff"})

    def existing_order(self, identity, order_id, revision, installment_id, voucher_id, *, pdf_version=None):
        """Read an externally issued order with this flow's current binding.

        Never settle the unrelated uncertain POST, replace its requestId, store
        a new assignment or emit an order. A PDF read revalidates the descriptor.
        """
        order_id = db.uid(order_id)
        source.positive(revision); source.positive(installment_id); source.positive(voucher_id)
        with self.tx() as c:
            self.actor(c); value=flow(c,self.settings,identity); private=live(c,self.settings,value)
            if value["revision"] != revision:
                raise HTTPException(409,"revision_conflict")
            assigned=private.get("assignment",{})
            installment=next((v for v in assigned.get("plan",{}).get("installments",[])
                              if v["installmentId"] == installment_id),None)
            if not installment:
                raise HTTPException(409,"siie_finance_assignment_required")
            request={**payload(private),"orderId":order_id}
        order=self.request("existing_order",request,private["environment"])["data"]
        if (order["idVolante"] != voucher_id or order["assignmentId"] != assigned["assignmentId"]
                or order["installmentId"] != installment_id or order["amountCop"] != installment["amountCop"]):
            raise HTTPException(409,"siie_finance_existing_order_mismatch")
        result=order
        if pdf_version is not None:
            if not isinstance(pdf_version,str) or not source.HEX.fullmatch(pdf_version) or pdf_version != order["pdf"]["version"]:
                raise HTTPException(409,"siie_finance_existing_order_changed")
            result=self.request("pdf",{**request,"pdfVersion":pdf_version},private["environment"],pdf=order["pdf"])
        with self.tx() as c:
            self.actor(c); current=flow(c,self.settings,identity); current_private=live(c,self.settings,current)
            if current["revision"] != revision or payload(current_private) != payload(private):
                raise HTTPException(409,"revision_conflict")
        if pdf_version is None:
            return {"order":order,"revision":revision,"pending_unchanged":bool(private.get("pending"))}
        return Response(result,media_type="application/pdf",headers={"Cache-Control":"no-store",
            "Content-Disposition":'attachment; filename="volante-preicfes-test.pdf"',"X-Content-Type-Options":"nosniff"})

    def adopt_existing_order(self, identity, order_id, body):
        """Reviewed recovery by orderId; the failed request journal stays untouched."""
        with self.tx() as c:
            authorize(c, self.settings, request_authority.get(), "settings.webhooks.write", recent=True)
            value=flow(c,self.settings,identity); private=live(c,self.settings,value)
            if value["revision"] != body.revision:
                raise HTTPException(409,"revision_conflict")
            if private.get("pending") or not private.get("order"):
                raise HTTPException(409,"siie_finance_reconciliation_required")
            current=private["order"]
            request={**payload(private),"orderId":current["orderId"]}
        found=self.existing_order(identity,order_id,body.revision,body.installment_id,body.voucher_id)["order"]
        if found["orderId"] == current["orderId"]:
            return self.read(identity)
        following=next_installment(private.get("assignment",{}),current)
        if not following or following["installmentId"] != found["installmentId"]:
            raise HTTPException(409,"siie_finance_existing_order_mismatch")
        payment=self.request("payment",request,private["environment"])["data"]
        if not settled_order(payment,current):
            raise HTTPException(409,"siie_finance_payment_confirmation_required")
        with self.tx(True) as c:
            who=authorize(c,self.settings,request_authority.get(),"settings.webhooks.write",recent=True)
            latest=flow(c,self.settings,identity); latest_private=live(c,self.settings,latest)
            if latest["revision"] != body.revision or payload(latest_private) != payload(private):
                raise HTTPException(409,"revision_conflict")
            confirmed={**latest_private,"payment":payment,"payment_checked_at":datetime.now(timezone.utc).isoformat()}
            confirmed=accept_order(confirmed,found)
            confirmed["external_order_review"]={"orderId":found["orderId"],"authorized_by":str(who["UserId"]),
                "at":datetime.now(timezone.utc).isoformat(),"basis":"reviewed_exact_order_and_paid_immediate_predecessor"}
            records.put(c,self.settings,"sf",identity,{**latest["metadata"],"state":"confirmed"},confirmed,latest)
            db.audit(c,self.settings,who["UserId"],"siie.finance.existing_order_reviewed",identity)
        return self.read(identity)


def install(app, settings):
    # Fixed automation routes must precede the historic /{identity}/{kind} route.
    from app.institutional.siie_onboarding import install as install_onboarding
    install_onboarding(app, settings)
    service=Finance(settings)
    @app.get(PREFIX)
    def recent(offset:int=0):
        if not 0 <= offset <= 1000000:
            raise HTTPException(422,"siie_invalid_parameter")
        return service.recent(offset)
    @app.post(PREFIX+"/prepare")
    def prepare(body:Prepare):
        with finance_scope("prepare"):
            return service.prepare(body)
    @app.get(PREFIX+"/{identity}")
    def read(identity:str):return service.read(db.uid(identity))
    @app.get(PREFIX+"/{identity}/plans")
    def plans(identity:str):
        with finance_scope("plans"):
            return service.query(db.uid(identity),"plans")
    @app.get(PREFIX+"/{identity}/payment")
    def payment(identity:str):
        with finance_scope("payment"):
            return service.query(db.uid(identity),"payment")
    @app.get(PREFIX+"/{identity}/operations")
    def operations(identity:str,offset:int=0):
        if not 0 <= offset <= 1000000:
            raise HTTPException(422,"siie_invalid_parameter")
        return service.operations(db.uid(identity),offset)
    @app.post(PREFIX+"/{identity}/reconcile")
    def reconcile(identity:str):
        with finance_scope("reconcile"):
            return service.reconcile(db.uid(identity))
    @app.post(PREFIX+"/{identity}/operations/{operation}/review")
    def review_order(identity:str,operation:str):
        with finance_scope("review_order", request_id=operation):
            return service.review_order(db.uid(identity),db.uid(operation))
    @app.post(PREFIX+"/{identity}/automation")
    def agent_permission(identity: str, body: AgentPermission):
        return service.agent_permission(db.uid(identity), body)
    @app.post(PREFIX+"/{identity}/{kind}")
    def command(identity:str,kind:Literal["binding","assign","order"],body:Command):
        with finance_scope(kind, request_id=body.operation_id):
            result = service.command(db.uid(identity),kind,body)
            if result.get("repeated"):
                finance_event(kind, "operation_reused", request_id=body.operation_id, state=result.get("state"))
            return result
    @app.get(PREFIX+"/{identity}/pdf")
    def pdf(identity:str):
        with finance_scope("pdf"):
            return service.pdf(db.uid(identity))
    @app.get(PREFIX+"/{identity}/existing-orders/{order_id}")
    def existing_order(identity:str,order_id:str,revision:int=Query(ge=1),installment_id:int=Query(ge=1,le=2147483647),
                       voucher_id:int=Query(ge=1,le=2147483647),pdf_version:str|None=Query(default=None,pattern=r"^[0-9a-f]{64}$")):
        with finance_scope("existing_order"):
            return service.existing_order(db.uid(identity),db.uid(order_id),revision,installment_id,voucher_id,pdf_version=pdf_version)
    @app.post(PREFIX+"/{identity}/existing-orders/{order_id}/review")
    def adopt_existing_order(identity:str,order_id:str,body:ExistingOrderReview):
        with finance_scope("review_order"):
            return service.adopt_existing_order(db.uid(identity),db.uid(order_id),body)
