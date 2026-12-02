"""Recoverable CRM deletion, with a new channel identity on number reuse.

Financial journals and delivery receipts keep their original IDs. This is a
recycle bin, not a purge, an SIIE deletion or a consent reset.
"""

import base64
import hmac
import json
import re
from datetime import datetime, timezone
from typing import Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from fastapi import HTTPException, Query
from pydantic import Field, field_validator

from app.institutional import db, siie_records as records
from app.institutional.auth import authorize
from app.institutional.crypto import canonical
from app.institutional.models import Strict
from app.institutional.policy import request_authority
from app.institutional.store import transaction
from app.sql_workspace import Identifier

MARKER = "_rinovaDeleted"
ACTIVE = "COALESCE(JSON_VALUE(p.CustomValues,'$._rinovaDeleted'),'false')<>'true'"


class DeleteContact(Strict):
    operationId: Identifier
    review: str = Field(min_length=20, max_length=2000)
    confirmed: Literal[True]

    @field_validator("confirmed", mode="before")
    @classmethod
    def explicit(cls, value):
        if value is not True:
            raise ValueError("contact_deletion_confirmation_required")
        return value


class RestoreContact(Strict):
    operationId: Identifier
    revision: int = Field(ge=1)
    confirmed: Literal[True]

    _explicit = field_validator("confirmed", mode="before")(DeleteContact.explicit.__func__)


def administrator(c, settings, *, recent=False):
    actor = authorize(c, settings, request_authority.get(), "crm.write", recent=recent)
    if actor["RoleKey"] not in {"owner", "admin"}:
        raise HTTPException(403, "contact_deletion_admin_required")
    return actor


def now(c):
    return c.execute("SELECT SYSUTCDATETIME()").fetchval().replace(tzinfo=timezone.utc)


def route_key(settings, integration, external):
    return str(uuid5(NAMESPACE_URL, canonical([
        "rinova-retired-route-v1", db.institution(settings), str(integration).lower(), external,
    ]).decode()))


def retired_identity(c, settings, integration, external, stamp):
    """A delayed event/import belongs to the retired thread, never the new one."""
    value = records.get(c, settings, "cr", route_key(settings, integration, external))
    if not value or not value["metadata"].get("active"):
        return None
    at = stamp.replace(tzinfo=timezone.utc) if stamp.tzinfo is None else stamp.astimezone(timezone.utc)
    retired = next((v for v in value["private"]["history"]
                    if at <= datetime.fromisoformat(v["deleted_at"])), None)
    if not retired:
        return None
    identity = retired["identity"]
    return db.one(c, "SELECT * FROM crm_channels2.ExternalIdentity WITH(UPDLOCK,HOLDLOCK) "
                  "WHERE InstitutionId=? AND IntegrationId=? AND IdentityId=?",
                  db.institution(settings), integration, identity)


def snapshot(c, settings, contact):
    from app.institutional.workspace import primary
    if primary(c, contact) != contact:
        raise HTTPException(409, "canonical_contact_required")
    if c.execute("SELECT 1 FROM crm_workspace.Merge WHERE Active=1 AND "
                 "(SourceContactId=? OR TargetContactId=?)", contact, contact).fetchone():
        raise HTTPException(409, "contact_deletion_merge_active")
    # Match the ingress lock order: identity first, contact second.
    identities = db.rows(c, "SELECT IdentityId,IntegrationId,ExternalId,ConversationId FROM "
                        "crm_channels2.ExternalIdentity WITH(UPDLOCK,HOLDLOCK) WHERE InstitutionId=? "
                        "AND ContactId=? ORDER BY IdentityId", db.institution(settings), contact)
    from app.sql_workspace import CONTACT_COLUMNS
    row = db.one(c, "SELECT " + CONTACT_COLUMNS + ",UpdatedAt FROM crm.Contact WITH(UPDLOCK,HOLDLOCK) "
                   "WHERE ContactId=?", contact)
    if not row or json.loads(row["CustomValues"]).get(MARKER) is True:
        raise HTTPException(404, "client_not_found")
    if c.execute("SELECT 1 FROM crm_channels2.ExternalIdentity WHERE ContactId=? AND InstitutionId<>?",
                 contact, db.institution(settings)).fetchone():
        raise HTTPException(404, "client_not_found")
    threads = db.rows(c, "SELECT v.ConversationId,v.State,v.ControlMode,ctrl.Epoch,"
                     "(SELECT COALESCE(MAX(m.Sequence),0) FROM crm.Message m WHERE m.ConversationId=v.ConversationId) AS Sequence "
                     "FROM crm.Conversation v LEFT JOIN crm_channels.ConversationControl ctrl "
                     "ON ctrl.ConversationId=v.ConversationId WHERE v.ContactId=? ORDER BY v.ConversationId", contact)
    for identity in identities:
        aliases = db.rows(c, "SELECT TOP(101) DISTINCT JSON_VALUE(x.Payload,'$.whatsappUserId') AS UserId,"
                          "JSON_VALUE(x.Payload,'$.whatsappPhone') AS Phone FROM crm_channels2.MessageRoute r "
                          "JOIN crm_channels2.ExternalMessage x ON x.InstitutionId=r.InstitutionId "
                          "AND x.IntegrationId=r.IntegrationId AND x.MessageId=r.MessageId "
                          "WHERE r.InstitutionId=? AND r.IdentityId=?", db.institution(settings), identity["IdentityId"])
        if len(aliases) > 100:
            raise HTTPException(409, "contact_deletion_identity_capacity")
        identity["aliases"] = sorted({identity["ExternalId"], *(v[k] for v in aliases for k in ("UserId", "Phone")
                                                     if isinstance(v.get(k), str) and v[k] and len(v[k]) <= 200)})
    # Legacy channel identities cannot be released through this operational API.
    if c.execute("SELECT 1 FROM crm_channels.ExternalIdentity WHERE ContactId=?", contact).fetchone():
        raise HTTPException(409, "contact_deletion_legacy_identity")
    from app.institutional.contact_preference import blocked
    opted_out = blocked(c, settings, contact)
    return json.loads(json.dumps({"contact": {**row, "ContactId": contact}, "threads": threads,
                                  "identities": identities, "no_contact": opted_out}, default=str))


def fingerprint(settings, value):
    # SQL GUIDs are normalized and time values never enter this snapshot.
    return db.bound_hash(settings, json.loads(json.dumps(value, default=str)), "contact-deletion-snapshot").hex()


def preview(c, settings, contact, actor):
    value = snapshot(c, settings, contact)
    payload = {"contact": contact, "actor": actor["UserId"], "at": now(c).isoformat(),
               "snapshot": fingerprint(settings, value)}
    encoded = base64.urlsafe_b64encode(canonical(payload)).decode()
    token = encoded + "." + db.bound_hash(settings, encoded, "contact-deletion-review").hex()
    return {"review": token, "name": value["contact"]["Name"],
            "conversations": len(value["threads"]), "channels": len(value["identities"]),
            "number_reusable": not value["no_contact"], "no_contact": value["no_contact"]}


def validate_review(c, settings, actor, contact, review, value):
    try:
        encoded, signature = review.split(".")
        if not hmac.compare_digest(signature, db.bound_hash(settings, encoded, "contact-deletion-review").hex()):
            raise ValueError()
        payload = json.loads(base64.urlsafe_b64decode(encoded))
        issued = datetime.fromisoformat(payload["at"])
        if (payload["contact"] != contact or payload["actor"] != actor["UserId"]
                or not 0 <= (now(c) - issued).total_seconds() <= 300):
            raise ValueError()
    except (ValueError, KeyError, TypeError):
        raise HTTPException(409, "contact_deletion_review_expired") from None
    if payload["snapshot"] != fingerprint(settings, value):
        raise HTTPException(409, "contact_deletion_changed")
    # A recently opened session is insufficient: confirm the administrator's
    # own password AFTER reviewing this particular contact.
    recent = actor["RecentAt"].replace(tzinfo=timezone.utc)
    if recent < issued:
        raise HTTPException(428, "password_confirmation_required")


def stop_work(c, settings, contact, identities):
    inst = db.institution(settings)
    flows = db.rows(c, "SELECT Section FROM crm_access.Setting WHERE InstitutionId=? AND Section LIKE 'sf:%' "
                    "AND JSON_VALUE(Document,'$.metadata.automation_conversation') IN "
                    "(SELECT LOWER(CONVERT(varchar(36),ConversationId)) FROM crm.Conversation WHERE ContactId=?)", inst, contact)
    for flow in flows:
        fid = str(UUID(flow["Section"][3:]))
        record = records.get(c, settings, "sf", fid)
        if record["private"].get("pending"):
            raise HTTPException(409, "contact_deletion_finance_pending")
    for identity in identities:
        iid = identity["IdentityId"]
        if c.execute("SELECT 1 FROM crm_channels2.SendJob WHERE InstitutionId=? AND IdentityId=? "
                     "AND State='sending'", inst, iid).fetchone():
            raise HTTPException(409, "contact_deletion_send_in_progress")
    for identity in identities:
        iid = identity["IdentityId"]
        c.execute("UPDATE crm_channels2.ProviderOperation SET Status='failed',ResultCode='contact_deleted' "
                  "WHERE InstitutionId=? AND Status='pending' AND OperationId IN "
                  "(SELECT OperationId FROM crm_channels2.SendJob WHERE InstitutionId=? AND IdentityId=? AND State='queued')",
                  inst, inst, iid)
        c.execute("UPDATE crm_channels2.SendJob SET State='cancelled',LastErrorCode='contact_deleted',"
                  "CompletedAt=SYSUTCDATETIME() WHERE InstitutionId=? AND IdentityId=? AND State='queued'", inst, iid)
        c.execute("UPDATE crm_broadcast7.Recipient SET State='cancelled',LastError='contact_deleted' "
                  "WHERE InstitutionId=? AND IdentityId=? AND State='prepared'", inst, iid)
        from app.institutional.campaign_runtime import stop
        for run in db.rows(c, "SELECT * FROM crm_campaign8.Enrollment WHERE InstitutionId=? AND IdentityId=? "
                           "AND State IN('waiting','queued','paused','uncertain')", inst, iid):
            stop(c, settings, run, "contact_deleted")
    for flow in flows:
        fid = str(UUID(flow["Section"][3:]))
        record = records.get(c, settings, "sf", fid)
        grant = record["private"].get("agent_permission")
        if grant:
            records.put(c, settings, "sf", fid, {**record["metadata"], "automation_enabled": False},
                        {**record["private"], "agent_permission": {**grant, "enabled": False}}, record)
    c.execute("UPDATE crm.Conversation SET State='closed',ControlMode='human',Unread=0,"
              "UpdatedAt=SYSUTCDATETIME() WHERE ContactId=?", contact)
    c.execute("UPDATE crm_channels.ConversationControl SET Epoch=Epoch+1 WHERE ConversationId IN "
              "(SELECT ConversationId FROM crm.Conversation WHERE ContactId=?)", contact)


def remove(c, settings, contact, body, actor):
    digest, prior = db.replay(c, settings, actor["UserId"], body.operationId,
                              "workspace.contact-delete", contact, body.model_dump())
    if prior is not None:
        return prior
    value = snapshot(c, settings, contact)
    validate_review(c, settings, actor, contact, body.review, value)
    stop_work(c, settings, contact, value["identities"])
    deleted_at = now(c).isoformat()
    old = records.get(c, settings, "ct", contact)
    reusable = not value["no_contact"]
    for identity in value["identities"] if reusable else []:
        original = identity["ExternalId"]
        iid, integration = identity["IdentityId"], identity["IntegrationId"]
        for alias in identity["aliases"]:
            key = route_key(settings, integration, alias)
            route = records.get(c, settings, "cr", key)
            history = route["private"]["history"] if route else []
            if len(history) >= 100:
                raise HTTPException(409, "contact_deletion_identity_capacity")
            records.put(c, settings, "cr", key, {"active": True}, {"history": [*history,
                        {"identity": str(iid), "contact": contact, "deleted_at": deleted_at}]}, route)
        c.execute("UPDATE crm_channels2.ExternalIdentity SET ExternalId=? WHERE InstitutionId=? "
                  "AND IdentityId=? AND ExternalId=?", "deleted:" + str(iid).lower(),
                  db.institution(settings), iid, original)
        if c.rowcount != 1:
            raise HTTPException(409, "contact_deletion_changed")
    custom = json.loads(value["contact"]["CustomValues"])
    custom[MARKER] = True
    c.execute("UPDATE crm.Contact SET Phone=?,CustomValues=?,UpdatedAt=SYSUTCDATETIME() WHERE ContactId=?",
              "" if reusable else value["contact"]["Phone"], json.dumps(custom), contact)
    records.put(c, settings, "ct", contact,
                {"deleted": True, "name": value["contact"]["Name"], "number_reusable": reusable},
                {"snapshot": value, "deleted_at": deleted_at}, old)
    c.execute("UPDATE crm_workspace.State SET Revision=Revision+1 WHERE StateId=1")
    result = {"deleted": True, "recoverable": True, "number_reusable": reusable, "contactId": contact}
    db.record_operation(c, settings, actor["UserId"], body.operationId, "workspace.contact-delete", contact, digest, result)
    db.audit(c, settings, actor["UserId"], "workspace.contact-delete", contact, count=len(value["threads"]))
    return result


def restore(c, settings, contact, body, actor):
    digest, prior = db.replay(c, settings, actor["UserId"], body.operationId,
                              "workspace.contact-restore", contact, body.model_dump())
    if prior is not None:
        return prior
    old = records.get(c, settings, "ct", contact)
    if not old or old["revision"] != body.revision or not old["metadata"].get("deleted"):
        raise HTTPException(409, "contact_deletion_changed")
    value = old["private"]["snapshot"]
    phone = value["contact"]["Phone"]
    digits = re.sub(r"[^0-9]", "", phone)
    variants = sorted({digits, "57" + digits if len(digits) == 10 and digits.startswith("3") else digits,
                       digits[2:] if len(digits) == 12 and digits.startswith("573") else digits})
    if phone and c.execute("SELECT 1 FROM crm.Contact WHERE ContactId<>? AND "
                           "REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(Phone COLLATE Latin1_General_100_BIN2,"
                           "'+',''),' ',''),'-',''),'(',''),')','') IN(" + ",".join("?" for _ in variants) + ") AND "
                           "COALESCE(JSON_VALUE(CustomValues,'$._rinovaDeleted'),'false')<>'true'", contact, *variants).fetchone():
        raise HTTPException(409, "contact_restore_number_in_use")
    for identity in value["identities"] if old["metadata"]["number_reusable"] else []:
        iid, integration, external = identity["IdentityId"], identity["IntegrationId"], identity["ExternalId"]
        if c.execute("SELECT 1 FROM crm_channels2.ExternalIdentity WHERE InstitutionId=? AND IntegrationId=? "
                     "AND ExternalId=? AND IdentityId<>?", db.institution(settings), integration, external, iid).fetchone():
            raise HTTPException(409, "contact_restore_number_in_use")
        c.execute("UPDATE crm_channels2.ExternalIdentity SET ExternalId=? WHERE InstitutionId=? AND IdentityId=? "
                  "AND ExternalId=?", external, db.institution(settings), iid, "deleted:" + str(iid).lower())
        if c.rowcount != 1:
            raise HTTPException(409, "contact_deletion_changed")
        for alias in identity["aliases"]:
            key = route_key(settings, integration, alias)
            route = records.get(c, settings, "cr", key)
            if route:
                history = [v for v in route["private"]["history"] if v["contact"] != contact]
                records.put(c, settings, "cr", key, {"active": bool(history)}, {"history": history}, route)
    c.execute("UPDATE crm.Contact SET Phone=?,CustomValues=?,UpdatedAt=SYSUTCDATETIME() WHERE ContactId=?",
              phone, value["contact"]["CustomValues"], contact)
    records.put(c, settings, "ct", contact, {**old["metadata"], "deleted": False}, old["private"], old)
    c.execute("UPDATE crm_workspace.State SET Revision=Revision+1 WHERE StateId=1")
    result = {"restored": True, "contactId": contact, "control_mode": "human"}
    db.record_operation(c, settings, actor["UserId"], body.operationId, "workspace.contact-restore", contact, digest, result)
    db.audit(c, settings, actor["UserId"], "workspace.contact-restore", contact)
    return result


def install(app, settings):
    prefix = "/api/institution/workspace"

    @app.get(prefix + "/deleted-contacts")
    def trash(offset: int = Query(0, ge=0, le=1000000)):
        with transaction(settings) as c:
            administrator(c, settings)
            result = records.recent(c, settings, "ct", offset=offset)
            # Include restored rows in pagination boundaries, not in the list.
            return {**result, "items": [v for v in result["items"] if v.get("deleted")]}

    @app.post(prefix + "/clients/{contact}/deletion-review")
    def review(contact: Identifier):
        with transaction(settings, True) as c:
            return preview(c, settings, str(contact), administrator(c, settings))

    @app.post(prefix + "/clients/{contact}/delete")
    def delete(contact: Identifier, body: DeleteContact):
        with transaction(settings, True) as c:
            return remove(c, settings, str(contact), body, administrator(c, settings, recent=True))

    @app.post(prefix + "/clients/{contact}/restore")
    def recover(contact: Identifier, body: RestoreContact):
        with transaction(settings, True) as c:
            return restore(c, settings, str(contact), body, administrator(c, settings, recent=True))
