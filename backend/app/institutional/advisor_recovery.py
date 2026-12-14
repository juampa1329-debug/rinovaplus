"""Reviewed recovery of a campaign button incorrectly handed off, never an IO replay."""

import json
from uuid import UUID, uuid5

from fastapi import HTTPException, Request

from app.institutional import broadcast_conversation, db
from app.institutional.auth import authorize
from app.institutional.reply_recovery import Recover
from app.institutional.store import transaction


def eligible(row, service=False):
    prior = json.loads(row["ResultMetadata"])
    return (
        (service or broadcast_conversation.advisor_entry(row["Body"]))
        and prior.get("incoming") == db.uid(str(row["MessageId"]))
        and prior.get("identity") == db.uid(str(row["IdentityId"]))
        and prior.get("conversation") == db.uid(str(row["ConversationId"]))
        and type(prior.get("epoch")) is int
        and (row["Epoch"] >= prior["epoch"] if service else row["Epoch"] == prior["epoch"] + 1)
        and not prior.get("reply") and not prior.get("response_parts")
        and not prior.get("generated_text")
        and not prior.get("siie_tool_action") and not prior.get("siie_document")
    )


def candidates(c, s, conversation=None, *, service=False, message_ids=()):
    result = []
    rows = db.rows(c,
        "SELECT TOP(100) m.MessageId,m.ConversationId,m.Body,m.Sequence,m.CreatedAt,"
        "r.IntegrationId,r.IdentityId,ctrl.Epoch,p.Name,a.Channel,a.DisplayName,op.ResultMetadata "
        "FROM crm.Message m JOIN crm.Conversation v ON v.ConversationId=m.ConversationId "
        "JOIN crm.Contact p ON p.ContactId=v.ContactId "
        "JOIN crm_channels.ConversationControl ctrl ON ctrl.ConversationId=v.ConversationId "
        "JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId AND r.InstitutionId=? AND r.ActorKind='external' "
        "JOIN crm_channels2.ExternalIdentity i ON i.InstitutionId=r.InstitutionId AND i.IntegrationId=r.IntegrationId "
        "AND i.IdentityId=r.IdentityId AND i.ConversationId=v.ConversationId AND i.ContactId=v.ContactId "
        "JOIN crm_channels2.Integration a ON a.InstitutionId=r.InstitutionId AND a.IntegrationId=r.IntegrationId "
        "JOIN crm_channels2.ProviderOperation op ON op.InstitutionId=r.InstitutionId AND op.OperationId=m.MessageId "
        "AND op.IntegrationId=r.IntegrationId AND op.Action='whatsapp_gemini_intro' "
        "AND op.ActorRef='system:gemini-whatsapp' AND op.Status='confirmed' AND op.ResultCode='gemini_handoff' "
        "WHERE m.Direction='incoming' AND v.ControlMode=" + ("'ai'" if service else "'human'") + " AND v.State<>'closed' AND a.Channel='whatsapp' "
        "AND a.RequestedStatus='connected' AND a.VerifiedStatus='verified' "
        "AND m.CreatedAt>=DATEADD(hour,-24,SYSUTCDATETIME()) "
        + ("" if service else "AND m.Body='Hablar con Juan Pablo' ")
        +
        "AND NOT EXISTS(SELECT 1 FROM crm.Message newer WHERE newer.ConversationId=m.ConversationId AND newer.Sequence>m.Sequence "
        "AND (newer.Direction<>'outgoing' OR LOWER(CONVERT(varchar(36),newer.MessageId))<>"
        "COALESCE(JSON_VALUE(op.ResultMetadata,'$.handoff_notice'),''))) "
        "AND NOT EXISTS(SELECT 1 FROM crm_channels2.ProviderOperation newer WHERE newer.InstitutionId=r.InstitutionId "
        "AND newer.OperationId<>op.OperationId AND JSON_VALUE(newer.ResultMetadata,'$.incoming')=LOWER(CONVERT(varchar(36),m.MessageId))) "
        + ("AND m.ConversationId=? " if conversation else "")
        + ("AND m.MessageId IN(" + ",".join("?" for _ in message_ids) + ") " if message_ids else "")
        + "ORDER BY m.CreatedAt DESC,m.Sequence DESC", db.institution(s), *((db.uid(conversation),) if conversation else ()),
        *[db.uid(str(value)) for value in message_ids])
    for row in rows:
        if not eligible(row, service):
            continue
        if service:
            from app.institutional import siie_agent, siie_commercial_agent
            from app.institutional.financial_guidance import unavailable_fallback
            data = {"conversation": db.uid(str(row["ConversationId"])), "identity": db.uid(str(row["IdentityId"])),
                    "integration": db.uid(str(row["IntegrationId"])), "channel": row["Channel"],
                    "incoming": db.uid(str(row["MessageId"])), "epoch": row["Epoch"]}
            notice = json.loads(row["ResultMetadata"]).get("handoff_notice")
            if notice and (selection := siie_commercial_agent.recover_choice(c, s, data, row["Body"])):
                row["CommercialNotice"] = notice
                row["CampaignId"] = "commercial-choice:" + selection["recovered_selection"] + ":" + notice
                result.append(row)
                continue
            if siie_agent.granted_flows(c, s, data["conversation"]):
                # An explicitly restored grant can continue an empty handoff,
                # but only for a clear next-installment request on its own
                # verified, non-pending flow. It still runs through the normal
                # worker/payment/idempotency gates; never replays financial IO.
                if not siie_agent.next_voucher_request(row["Body"]):
                    continue
                try:
                    scope = siie_agent.snapshot(c, s, data)
                except HTTPException:
                    continue
                if (scope and scope["public"]["plan_asignado"] and scope["public"]["volante_emitido"]
                        and not scope["public"]["resultado_pendiente"]):
                    row["CampaignId"] = f"active-siie-next:{scope['flow_id']}:{scope['revision']}"
                    result.append(row)
                continue
            scope = siie_agent.service_scope(c, s, data)
            if not scope or not unavailable_fallback({"siie_service_context": scope}, row["Body"]):
                continue
            row["CampaignId"] = "paused-siie-service"
            result.append(row)
            continue
        campaign = broadcast_conversation.origin(c, s, row["ConversationId"], [{**row, "Direction": "incoming"}])
        if not campaign:
            continue
        row["CampaignId"] = campaign["campaign_id"]
        row["PriorCampaignContext"] = "inicio_comercial_campana" in json.loads(row["ResultMetadata"]).get("contextComponents", {})
        result.append(row)
    return result


def proof(s, row):
    return db.bound_hash(s, {k: str(row[k]) for k in (
        "MessageId", "ConversationId", "Sequence", "IntegrationId", "IdentityId", "Epoch", "CampaignId"
    )}, "advisor-recovery").hex()


def install(app, s):
    @app.get("/api/institution/service-recovery")
    @app.get("/api/institution/advisor-recovery")
    def preview(request: Request, conversation_id: str | None = None):
        service = request.url.path.endswith("/service-recovery")
        with transaction(s, anonymous=True) as c:
            authorize(c, s, request.state.authority, "users.manage")
            return {"items": [{"id": db.uid(str(v["MessageId"])), "conversation_id": db.uid(str(v["ConversationId"])),
                "name": v["Name"], "channel": v["Channel"], "account": v["DisplayName"], "at": db.utc(v["CreatedAt"]),
                "proof": proof(s, v), "prior_campaign_context": v.get("PriorCampaignContext", False)}
                for v in candidates(c, s, conversation_id, service=service)]}

    @app.post("/api/institution/service-recovery")
    @app.post("/api/institution/advisor-recovery")
    def recover(request: Request, body: Recover):
        service = request.url.path.endswith("/service-recovery")
        action = "reply.recover_service" if service else "reply.recover_advisor"
        if not body.confirmed or len({str(v.id) for v in body.inputs}) != len(body.inputs):
            raise HTTPException(422, "reply_recovery_review_required")
        with transaction(s, True, anonymous=True) as c:
            actor = authorize(c, s, request.state.authority, "settings.channels.write", recent=True)
            authorize(c, s, request.state.authority, "inbox.write")
            digest, prior = db.replay(c, s, actor["UserId"], str(body.operation_id), action, "", body.model_dump(mode="json"))
            if prior:
                return prior
            current = {db.uid(str(v["MessageId"])): v for v in candidates(c, s, service=service,
                message_ids=tuple(v.id for v in body.inputs))}
            from app.institutional.whatsapp_gemini import schedule, source
            from app.modules.inbox.application.state import change_control
            for selected in body.inputs:
                row = current.get(str(selected.id))
                if not row or proof(s, row) != selected.proof:
                    raise HTTPException(409, "reply_recovery_source_changed")
                # Only the exact automatic handoff epoch qualifies. Any later human
                # control change, message or operation makes the signed review stale.
                if not service:
                    change_control(c, row["ConversationId"], "human", "ai")
                    c.execute("UPDATE crm.Conversation SET ControlMode='ai',UpdatedAt=SYSUTCDATETIME() WHERE ConversationId=? AND ControlMode='human'", row["ConversationId"])
                data = {"conversation": db.uid(str(row["ConversationId"])), "identity": db.uid(str(row["IdentityId"])),
                        "incoming": str(selected.id), "epoch": row["Epoch"] + (0 if service else 1), "channel": row["Channel"]}
                options = {}
                if row.get("CommercialNotice"):
                    options = {"input_kind": "siie_commercial_resume", "finance_notice": row["CommercialNotice"]}
                    data.update(input_kind=options["input_kind"], finance_resume_notice=options["finance_notice"])
                item, _, _ = source(c, s, row["IntegrationId"], data)
                operation = str(uuid5(UUID(str(body.operation_id)), str(selected.id)))
                schedule(c, s, item, row, str(selected.id), operation_id=operation, **options)
                if not c.execute("SELECT 1 FROM crm_channels2.ProviderOperation WHERE InstitutionId=? AND OperationId=? AND Status='pending'", db.institution(s), operation).fetchone():
                    raise HTTPException(409, "reply_recovery_not_scheduled")
                db.audit(c, s, actor["UserId"], action, operation)
            result = {"queued": len(body.inputs), "provider_calls": 0, "messages_resent": False, "restored_ai": not service}
            db.record_operation(c, s, actor["UserId"], str(body.operation_id), action, "", digest, result)
            c.execute("UPDATE crm_workspace.State SET Revision=Revision+1 WHERE StateId=1")
            return result
