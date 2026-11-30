"""Explicit, single-chat fixture for a live continuity pilot; never provider IO."""
import json
import re
from uuid import uuid4

from fastapi import HTTPException, Request
from pydantic import Field, SecretStr

from app.institutional import db
from app.institutional.auth import authorize
from app.institutional.models import Strict
from app.institutional.store import transaction
from app.modules.agents.domain import JsonUUID

ORIGIN = "continuity_pilot"
CODE = "continuity_pilot_simulated_uncertain"
COMPLETE = "continuity_pilot_simulated_complete"
TEXT = "🧪 PRUEBA CONTROLADA DE CONTINUIDAD. Este registro simula un envío sin confirmar; no se envió a WhatsApp."


class Action(Strict):
    operation_id: JsonUUID
    confirmed: bool
    action: str = Field(pattern="^(create|finish)$")
    phone: SecretStr = Field(min_length=10, max_length=24)
    fixture_id: JsonUUID | None = None


def phone(value):
    normalized = re.sub(r"[\s()+-]", "", value)
    if re.fullmatch(r"3[0-9]{9}", normalized):
        normalized = "57" + normalized
    return normalized if re.fullmatch(r"[1-9][0-9]{9,14}", normalized) else ""


def target(c, s, conversation):
    values = db.rows(c,
        "SELECT TOP(2) i.IdentityId,i.IntegrationId,i.ContactId,i.ExternalId,p.Name,p.Phone,"
        "v.ControlMode,v.State,ctrl.Epoch FROM crm_channels2.ExternalIdentity i "
        "JOIN crm.Conversation v ON v.ConversationId=i.ConversationId AND v.ContactId=i.ContactId "
        "JOIN crm.Contact p ON p.ContactId=v.ContactId "
        "JOIN crm_channels.ConversationControl ctrl ON ctrl.ConversationId=v.ConversationId "
        "JOIN crm_channels2.Integration a ON a.InstitutionId=i.InstitutionId AND a.IntegrationId=i.IntegrationId "
        "WHERE i.InstitutionId=? AND v.ConversationId=? AND a.Channel='whatsapp' "
        "AND a.RequestedStatus='connected' AND a.VerifiedStatus='verified' AND v.State<>'closed'",
        db.institution(s), conversation)
    if len(values) != 1:
        raise HTTPException(409, "continuity_pilot_single_whatsapp_required")
    return values[0]


def fixture(c, s, conversation):
    return db.one(c,
        "SELECT TOP(1) j.QueueId,j.State,j.Attempts,j.ExternalId,j.ReservationId,j.LeaseId,j.LeaseUntil,"
        "j.LastErrorCode,j.MessageId,j.OperationId,j.Payload,r.IdentityId,r.IntegrationId "
        "FROM crm_channels2.SendJob j JOIN crm_channels2.MessageRoute r "
        "ON r.InstitutionId=j.InstitutionId AND r.QueueId=j.QueueId "
        "AND r.IntegrationId=j.IntegrationId AND r.IdentityId=j.IdentityId "
        "JOIN crm.Message m ON m.MessageId=r.MessageId "
        "WHERE j.InstitutionId=? AND m.ConversationId=? AND r.ActorKind='bot' "
        "AND JSON_VALUE(j.Payload,'$.origin')=? ORDER BY j.CreatedAt DESC,j.QueueId",
        db.institution(s), conversation, ORIGIN)


def review(c, s, conversation, row, supplied):
    wanted = phone(supplied)
    if not wanted or wanted != phone(row["Phone"] or "") or wanted != phone(row["ExternalId"] or ""):
        raise HTTPException(409, "continuity_pilot_phone_mismatch")
    if row["ControlMode"] != "human":
        raise HTTPException(409, "continuity_pilot_human_required")
    from app.institutional.contact_preference import blocked
    from app.institutional.workspace import primary
    if blocked(c, s, primary(c, str(row["ContactId"]))):
        raise HTTPException(409, "contact_opted_out")
    if db.one(c,
        "SELECT TOP(1) j.QueueId FROM crm_channels2.SendJob j JOIN crm_channels2.MessageRoute r "
        "ON r.InstitutionId=j.InstitutionId AND r.QueueId=j.QueueId "
        "JOIN crm.Message m ON m.MessageId=r.MessageId WHERE j.InstitutionId=? "
        "AND j.IntegrationId=? AND r.IdentityId=? AND m.ConversationId=? AND j.State IN('queued','sending')",
        db.institution(s), row["IntegrationId"], row["IdentityId"], conversation):
        raise HTTPException(409, "continuity_pilot_active_send")


def create(c, s, conversation, row, actor, operation):
    old = fixture(c, s, conversation)
    if old and old["LastErrorCode"] != COMPLETE:
        raise HTTPException(409, "continuity_pilot_already_prepared")
    inst, message = db.institution(s), str(uuid4())
    from app.institutional.channel_operations import account
    from app.institutional.channel_outbox import enqueue
    item = account(c, s, str(row["IntegrationId"]))
    c.execute("INSERT crm.Message(MessageId,ConversationId,Body,Direction) VALUES(?,?,?,'outgoing')",
              message, conversation, TEXT)
    queue = enqueue(c, s, item, actor, operation,
                    {"origin": ORIGIN, "body": TEXT, "continuityPilotSimulation": True},
                    identity=str(row["IdentityId"]), message=message)
    c.execute("INSERT crm_channels2.MessageRoute(InstitutionId,MessageId,IntegrationId,IdentityId,QueueId,ActorKind,ControlEpoch) "
              "VALUES(?,?,?,?,?,'bot',?)", inst, message, row["IntegrationId"], row["IdentityId"], queue, row["Epoch"])
    # The writer commits only the terminal fixture. No queued/sending version is
    # ever visible to the outbox worker; there is no transport, lease or quota.
    # Attempts=1 is explicitly synthetic so the unchanged production guard sees
    # the same terminal shape. Diagnostics labels it; it is not a Meta attempt.
    c.execute("UPDATE crm_channels2.SendJob SET State='uncertain',Attempts=1,LastErrorCode=?,CompletedAt=SYSUTCDATETIME() "
              "WHERE InstitutionId=? AND QueueId=? AND State='queued' AND Attempts=0 AND ExternalId IS NULL AND ReservationId IS NULL",
              CODE, inst, queue)
    if c.rowcount != 1:
        raise HTTPException(409, "continuity_pilot_changed")
    c.execute("UPDATE crm_channels2.ProviderOperation SET Status='uncertain',ResultCode=?,ResultMetadata=?,CompletedAt=SYSUTCDATETIME() "
              "WHERE InstitutionId=? AND OperationId=? AND Status='pending'", CODE,
              json.dumps({"conversation": conversation, "continuity_pilot_simulated": True,
                          "provider_calls": 0, "synthetic_attempts": 1}), inst, operation)
    if c.rowcount != 1:
        raise HTTPException(409, "continuity_pilot_changed")
    c.execute("UPDATE crm.Conversation SET UpdatedAt=SYSUTCDATETIME() WHERE ConversationId=?", conversation)
    return {"saved": True, "fixture_id": str(queue), "simulated": True, "provider_calls": 0}


def finish(c, s, conversation, identity):
    value = fixture(c, s, conversation)
    if not value or str(value["QueueId"]).lower() != identity:
        raise HTTPException(409, "continuity_pilot_changed")
    payload = json.loads(value["Payload"])
    if (value["State"] != "uncertain" or value["LastErrorCode"] != CODE or value["Attempts"] != 1
        or value["ExternalId"] or value["ReservationId"] or value["LeaseId"] or value["LeaseUntil"]
        or payload.get("continuityPilotSimulation") is not True or payload.get("body") != TEXT):
        raise HTTPException(409, "continuity_pilot_real_send_protected")
    c.execute("UPDATE crm_channels2.SendJob SET State='cancelled',LastErrorCode=?,CompletedAt=SYSUTCDATETIME() "
              "WHERE InstitutionId=? AND QueueId=? AND State='uncertain' AND LastErrorCode=? AND Attempts=1 "
              "AND ExternalId IS NULL AND ReservationId IS NULL AND LeaseId IS NULL AND LeaseUntil IS NULL",
              COMPLETE, db.institution(s), identity, CODE)
    if c.rowcount != 1:
        raise HTTPException(409, "continuity_pilot_changed")
    c.execute("UPDATE crm_channels2.ProviderOperation SET Status='abandoned',ResultCode=? WHERE InstitutionId=? "
              "AND OperationId=? AND Status='uncertain' AND ResultCode=?",
              COMPLETE, db.institution(s), value["OperationId"], CODE)
    return {"saved": True, "fixture_id": identity, "simulated": True, "provider_calls": 0, "finished": True}


def install(app, s):
    @app.get("/api/institution/continuity-pilot/{conversation}")
    def preview(request: Request, conversation: str):
        conversation = db.uid(conversation)
        with transaction(s, anonymous=True) as c:
            authorize(c, s, request.state.authority, "users.manage")
            authorize(c, s, request.state.authority, "inbox.read")
            row = target(c, s, conversation)
            prior = fixture(c, s, conversation)
            return {"name": row["Name"], "control_mode": row["ControlMode"],
                    "fixture": {"id": str(prior["QueueId"]), "state": prior["State"], "code": prior["LastErrorCode"]} if prior else None}

    @app.post("/api/institution/continuity-pilot/{conversation}")
    def execute(request: Request, conversation: str, body: Action):
        if not body.confirmed or (body.action == 'finish') != bool(body.fixture_id):
            raise HTTPException(422, "continuity_pilot_review_required")
        conversation = db.uid(conversation)
        with transaction(s, True, anonymous=True) as c:
            actor = authorize(c, s, request.state.authority, "settings.channels.write", recent=True)
            authorize(c, s, request.state.authority, "users.manage")
            authorize(c, s, request.state.authority, "inbox.write")
            checksum, prior = db.replay(c, s, actor["UserId"], str(body.operation_id), "continuity.pilot", conversation,
                                        {"action": body.action, "fixture": str(body.fixture_id),
                                         "phone_binding": db.bound_hash(s, body.phone.get_secret_value(), "continuity-pilot-phone").hex()})
            if prior:
                return prior
            row = target(c, s, conversation)
            review(c, s, conversation, row, body.phone.get_secret_value())
            result = create(c, s, conversation, row, actor, str(body.operation_id)) if body.action == 'create' else finish(c, s, conversation, str(body.fixture_id))
            db.record_operation(c, s, actor["UserId"], str(body.operation_id), "continuity.pilot", conversation, checksum, result)
            db.audit(c, s, actor["UserId"], "continuity.pilot", conversation, reason=body.action + "_simulated_no_provider")
            c.execute("UPDATE crm_workspace.State SET Revision=Revision+1 WHERE StateId=1")
            return result
