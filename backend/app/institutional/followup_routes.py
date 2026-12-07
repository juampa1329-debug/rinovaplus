"""Prepare an explicitly reviewed sender route on the same CRM conversation."""

import hmac
import json
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import Field, model_validator

from app.institutional import db
from app.institutional.auth import authorize
from app.institutional.models import Strict
from app.institutional.policy import request_authority
from app.institutional.store import transaction

PURPOSE = "crm.followup_sender_route"


def proof(s, value):
    return db.bound_hash(s, value, PURPOSE).hex()


def review(c, s, target, identity):
    from app.institutional.broadcasts import consent
    from app.institutional.campaigns import person
    from app.institutional.channel_operations import account
    from app.institutional.commercial_followup import read
    from app.institutional.contact_preference import blocked
    from app.institutional.followup_census import classify, latest, moment
    from app.institutional.prospect_import import phone
    from app.institutional.siie_classification import blocked as registered
    from datetime import datetime, timezone

    p = person(c, s, identity)
    src, dst = account(c, s, str(p["IntegrationId"])), account(c, s, target)
    if src["Channel"] != "whatsapp" or dst["Channel"] != "whatsapp" or str(p["IntegrationId"]) == target:
        return None
    if dst["RequestedStatus"] != "connected" or dst["VerifiedStatus"] != "verified":
        return None
    external = str(p["ExternalId"])
    if not external.isascii() or not external.isdigit() or not phone("+" + external):
        return None
    contact = db.uid(str(p["CanonicalContactId"]))
    if blocked(c, s, contact) or registered(c, s, contact, p.get("Phone", "")):
        return None
    prior = consent(c, s, identity)
    if prior and prior["State"] == "revoked":
        return None
    if p["ConversationState"] == "closed" or json.loads(p.get("CustomValues") or "{}").get("_rinovaDeleted") is True:
        return None
    profile = db.one(c, "SELECT Type FROM crm.Contact WHERE ContactId=?", contact)
    incoming, outgoing, pending = latest(c, s, identity, p["ConversationId"])
    progress, _ = read(c, s, contact)
    value = dict(stage=p["Stage"], human=p["ControlMode"] == "human", contact_type=(profile or {}).get("Type"),
                 incoming_at=incoming["CreatedAt"] if incoming else None,
                 incoming_sequence=incoming["Sequence"] if incoming else 0,
                 outgoing_at=outgoing["CreatedAt"] if outgoing else None,
                 outgoing_sequence=outgoing["Sequence"] if outgoing else 0,
                 pending_delivery=bool(pending), progress=progress)
    group, _ = classify(value, datetime.now(timezone.utc))
    permitted = group == "awaiting_reply" or (group == "progress_followup" and progress.get("state") in {
        "interest_confirmed", "form_sent", "form_reported_complete"
    })
    if not permitted or not incoming or not outgoing:
        return None
    target_route = db.one(c, "SELECT IdentityId,ContactId FROM crm_channels2.ExternalIdentity "
                          "WHERE InstitutionId=? AND IntegrationId=? AND ExternalId=?",
                          db.institution(s), target, external)
    if target_route:
        return None
    frozen = dict(source_identity_id=identity, target=target, contact_id=contact,
                  original_contact_id=db.uid(str(p["OriginalContactId"])),
                  conversation_id=db.uid(str(p["ConversationId"])),
                  source_account=db.uid(str(p["IntegrationId"])), control_epoch=p["ControlEpoch"],
                  stage=p["Stage"], incoming_id=db.uid(str(incoming["MessageId"])),
                  outgoing_id=db.uid(str(outgoing["MessageId"])), external_id=external,
                  outgoing_at=moment(outgoing["CreatedAt"]).isoformat(), progress=progress)
    return frozen


class Chosen(Strict):
    identity_id: str
    signature: str = Field(pattern=r"^[a-f0-9]{64}$")

    @model_validator(mode="after")
    def valid(self):
        self.identity_id = str(UUID(self.identity_id))
        return self


class Prepare(Strict):
    operation_id: str
    target: str
    items: list[Chosen] = Field(min_length=1, max_length=4)
    confirmed: bool

    @model_validator(mode="after")
    def valid(self):
        self.operation_id, self.target = str(UUID(self.operation_id)), str(UUID(self.target))
        if not self.confirmed or len({i.identity_id for i in self.items}) != len(self.items):
            raise ValueError("reviewed_distinct_routes_required")
        return self


class Review(Strict):
    target: str
    identities: list[str] = Field(min_length=1, max_length=4)

    @model_validator(mode="after")
    def valid(self):
        self.target = str(UUID(self.target))
        self.identities = [str(UUID(i)) for i in self.identities]
        if len(set(self.identities)) != len(self.identities):
            raise ValueError("distinct_routes_required")
        return self


def prepare(s, body):
    with transaction(s, True, permission="crm.write") as c:
        actor = authorize(c, s, request_authority.get(), "crm.write", recent=True)
        authorize(c, s, request_authority.get(), "inbox.write")
        authorize(c, s, request_authority.get(), "campaigns.manage")
        digest, prior = db.replay(c, s, actor["UserId"], body.operation_id, PURPOSE, body.target, body.model_dump())
        if prior is not None:
            return prior
        values = []
        for chosen in body.items:
            value = review(c, s, body.target, chosen.identity_id)
            if not value or not hmac.compare_digest(proof(s, value), chosen.signature):
                raise HTTPException(409, "followup_route_review_changed")
            values.append(value)
        destinations = {}
        for value in values:
            previous = destinations.setdefault(value["external_id"], value["contact_id"])
            if previous != value["contact_id"]:
                raise HTTPException(409, "followup_route_identity_conflict")
        created = []
        linked = {}
        for value in values:
            # Same contact and same conversation: no duplicated CRM profile,
            # synthetic incoming message, control change or copied transcript.
            identity = linked.get(value["external_id"])
            if not identity:
                identity = str(uuid4())
                c.execute("INSERT crm_channels2.ExternalIdentity(InstitutionId,IdentityId,IntegrationId,ExternalId,ContactId,ConversationId,CreatedAt) "
                          "VALUES(?,?,?,?,?,?,SYSUTCDATETIME())", db.institution(s), identity, body.target,
                          value["external_id"], value["original_contact_id"], value["conversation_id"])
                linked[value["external_id"]] = identity
            created.append({"source_identity_id":value["source_identity_id"],"target_identity_id":identity})
        result = {"created":created,"routes_created":len(linked),"consents_created":0,"messages_created":0,"contacts_created":0}
        db.audit(c, s, actor["UserId"], PURPOSE, body.target, count=len(created), reason="reviewed_existing_contact_sender_route")
        db.record_operation(c, s, actor["UserId"], body.operation_id, PURPOSE, body.target, digest, result)
        return result


def install(app, s):
    @app.post("/api/institution/workspace/followup-routes/review")
    def preview(body: Review):
        with transaction(s, False, permission="crm.read") as c:
            authorize(c, s, request_authority.get(), "crm.read")
            authorize(c, s, request_authority.get(), "campaigns.manage")
            items = []
            for identity in body.identities:
                value = review(c, s, body.target, identity)
                if value:
                    items.append({"identity_id":identity,"signature":proof(s,value)})
            return {"items":items,"held":len(body.identities)-len(items),"read_only":True}

    @app.post("/api/institution/workspace/followup-routes/prepare")
    def create(body: Prepare):
        return prepare(s, body)
