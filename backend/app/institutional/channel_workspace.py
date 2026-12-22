"""P4 transport extension of the accepted P3 human workspace."""

import json
import logging
import re
from datetime import timezone
from urllib.parse import urlsplit
from uuid import uuid4

from fastapi import HTTPException

from app.institutional import db
from app.institutional.auth import authorize
from app.institutional.channel_operations import account, configuration
from app.institutional.channel_outbox import enqueue
from app.institutional.channel_provider import provider_account
from app.institutional.channel_text import sql_text
from app.institutional.policy import request_authority
from app.institutional.settings import setting
from app.institutional.workspace import Workspace as Parent
from app.modules.channels import providers


def generic_social_name(value):
    return not value or bool(re.fullmatch(r"\d+|contacto(?: de)? (?:instagram|messenger|facebook)|dm sender|usuario de (?:instagram|facebook)", value.strip(), re.I))


def social_avatar_url(value):
    if not isinstance(value, str) or len(value) > 2048:
        return ""
    try:
        uri = urlsplit(value)
    except ValueError:
        return ""
    if (
        uri.scheme == "https"
        and uri.netloc == uri.hostname
        and uri.hostname
        and uri.hostname.endswith((".fbcdn.net", ".cdninstagram.com", ".fbsbx.com"))
    ):
        return value
    return ""


def followup_evidence(c, institution, conversations):
    placeholders = ",".join("?" for _ in conversations)
    items = db.rows(
        c,
        "SELECT v.ConversationId,evidence.IncomingAt,evidence.ReplyAt,SYSUTCDATETIME() AS AsOfUtc "
        "FROM crm.Conversation v OUTER APPLY("
        "SELECT TOP(1) m.CreatedAt AS IncomingAt,"
        "(SELECT TOP(1) q.CompletedAt FROM crm_channels2.SendJob q "
        "JOIN crm.Message reply ON reply.MessageId=q.MessageId "
        "WHERE q.InstitutionId=r.InstitutionId AND q.IntegrationId=r.IntegrationId "
        "AND q.IdentityId=r.IdentityId AND q.ExternalId IS NOT NULL "
        "AND q.State IN('sent','delivered','read') AND reply.Direction='outgoing' "
        "AND q.CompletedAt IS NOT NULL AND reply.ConversationId=m.ConversationId "
        "AND reply.Sequence>m.Sequence ORDER BY reply.Sequence DESC) AS ReplyAt "
        "FROM crm.Message m JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
        "JOIN crm_channels2.ExternalMessage x ON x.InstitutionId=r.InstitutionId "
        "AND x.IntegrationId=r.IntegrationId AND x.MessageId=r.MessageId "
        "WHERE r.InstitutionId=? AND m.ConversationId=v.ConversationId AND m.Direction='incoming' "
        "AND r.ActorKind='external' ORDER BY m.Sequence DESC) evidence "
        f"WHERE v.ConversationId IN ({placeholders}) AND evidence.IncomingAt IS NOT NULL",
        institution,
        *conversations,
    )
    return {str(item["ConversationId"]).lower(): item for item in items}


def followup_risk(evidence, risk):
    """Read-only fallback for a routed chat without a current assessment."""
    if not evidence:
        return risk
    at = evidence["AsOfUtc"].replace(tzinfo=timezone.utc)
    incoming = evidence["IncomingAt"].replace(tzinfo=timezone.utc)
    if not evidence["ReplyAt"]:
        return dict(
            risk, reasons=["Hay un mensaje entrante sin respuesta confirmada por el canal."],
            nextAction="Revisa el último mensaje y responde al contacto.",
        )
    reply = evidence["ReplyAt"].replace(tzinfo=timezone.utc)
    hours = max(0, (at - max(incoming, reply)).total_seconds() / 3600)
    score = 75 if hours >= 168 else 50 if hours >= 72 else 25 if hours >= 24 else 10
    level = "high" if score >= 70 else "medium" if score >= 40 else "low"
    return dict(
        risk,
        status="known", level=level, score=score, source="channel_activity",
        asOf=db.utc(at), fresh=True,
        reasons=[
            "El canal confirmó una respuesta después del último mensaje del contacto.",
            "El puntaje aumenta después de 24 horas, 72 horas y 7 días desde la última respuesta confirmada.",
        ],
        nextAction=(
            "Revisa el historial y prioriza el seguimiento."
            if level == "high" else "Revisa el siguiente paso acordado con el contacto."
        ),
    )


class Workspace(Parent):
    operational_channels = True

    def populate_preview_senders(self, c, items):
        from app.institutional.whatsapp_notices import display
        for item in items:
            if item.get("preview"):
                item["preview"] = display(item["preview"], direction=None)
        if not items:
            return
        values = db.rows(c,
            "SELECT v.ConversationId,m.Direction,r.ActorKind,u.DisplayName,JSON_VALUE(j.Payload,'$.origin') AS Origin FROM crm.Conversation v "
            "OUTER APPLY(SELECT TOP(1) MessageId,Direction FROM crm.Message "
            "WHERE ConversationId=v.ConversationId ORDER BY CreatedAt DESC,Sequence DESC) m "
            "LEFT JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId AND r.InstitutionId=? "
            "LEFT JOIN crm_channels2.SendJob j ON j.InstitutionId=r.InstitutionId AND j.QueueId=r.QueueId "
            "AND j.MessageId=m.MessageId AND j.IntegrationId=r.IntegrationId AND j.IdentityId=r.IdentityId "
            "LEFT JOIN crm_channels2.ProviderOperation op ON op.InstitutionId=j.InstitutionId AND op.OperationId=j.OperationId "
            "LEFT JOIN crm_access.AccessUser u ON u.InstitutionId=op.InstitutionId AND LOWER(CONVERT(nvarchar(36),u.UserId))=LOWER(op.ActorRef) "
            "WHERE v.ConversationId IN(" + ",".join("?" for _ in items) + ")",
            db.institution(self.profile), *[v["conversationId"] for v in items])
        by_id = {str(v["ConversationId"]).lower(): v for v in values}
        for item in items:
            value = by_id.get(str(item["conversationId"]).lower())
            if value and value["Direction"] == "outgoing":
                kind = value["ActorKind"]
                item["previewSender"] = ("ai" if value.get("Origin") in {"gemini_whatsapp", "gemini_comment"} else "automation") if kind == "bot" else "human" if kind == "human" else "channel"
                item["previewSenderName"] = value["DisplayName"] if kind == "human" else None

    def conversation_risk(self, c, contact, conversation):
        current = super().conversation_risk(c, contact, conversation)
        if current["status"] == "not_applicable":
            return current
        from app.institutional.sales_memory import read as sales_read, risk as sales_risk
        document, _ = sales_read(c, self.profile, conversation)
        sequence = c.execute("SELECT COALESCE(MAX(Sequence),0) FROM crm.Message WHERE ConversationId=? AND Direction='incoming'", conversation).fetchval()
        commercial = sales_risk(document, sequence)
        if commercial and (current.get("score") is None or commercial["score"] >= current["score"]):
            return {**current, **commercial}
        if current["status"] != "unknown":
            return current
        key = str(conversation).lower()
        evidence = followup_evidence(c, db.institution(self.profile), [key])
        return followup_risk(evidence.get(key), current)

    def populate_inbox_risk(self, c, items):
        super().populate_inbox_risk(c, items)
        from app.institutional.sales_memory import risks as sales_risks
        commercial = sales_risks(c, self.profile, [str(row["conversationId"]) for row in items if row.get("conversationId")])
        for row in items:
            found = commercial.get(str(row.get("conversationId", "")).lower())
            if found and row["risk"]["status"] != "not_applicable" and (row["risk"].get("score") is None or found["score"] >= row["risk"]["score"]):
                row["risk"] = {**row["risk"], **found}
        candidates = {
            str(row["conversationId"]).lower(): row
            for row in items if row["risk"]["status"] == "unknown" and row["channel"] != "local"
        }
        if candidates:
            evidence = followup_evidence(c, db.institution(self.profile), list(candidates))
            for key, row in candidates.items():
                row["risk"] = followup_risk(evidence.get(key), row["risk"])

    def social_profile(self, conversation):
        with self.transaction() as c:
            identity = db.one(
                c,
                "SELECT TOP(1) i.ExternalId,i.IntegrationId,i.ContactId FROM crm_channels2.ExternalIdentity i "
                "JOIN crm_channels2.Integration a ON a.InstitutionId=i.InstitutionId "
                "AND a.IntegrationId=i.IntegrationId WHERE i.InstitutionId=? "
                "AND i.ConversationId=? AND a.Channel IN('facebook','messenger','instagram') "
                "AND a.VerifiedStatus='verified' ORDER BY i.LastIncomingAt DESC,i.IdentityId",
                db.institution(self.profile),
                conversation,
            )
            if not identity or not re.fullmatch(r"[0-9]{1,40}", identity["ExternalId"]):
                return {"profile": None}
            item = account(c, self.profile, str(identity["IntegrationId"]))
            try:
                adapter, _ = provider_account(c, self.profile, item)
            except HTTPException:
                return {"profile": None}
        channel, sender = item["Channel"], identity["ExternalId"]
        fields = {
            "messenger": "first_name,last_name,profile_pic",
            "facebook": "name,picture",
            "instagram": "name,username,profile_pic",
        }[channel]
        try:
            result = providers.request(adapter, "GET", sender, params={"fields": fields})
        except providers.ProviderFailure:
            if channel != "messenger":
                return {"profile": None}
            try:
                threads = providers.request(
                    adapter, "GET", item["ExternalAccountId"] + "/conversations",
                    params={"fields": "participants", "user_id": sender, "limit": 1},
                )
            except providers.ProviderFailure:
                return {"profile": None}
            result = next((
                person for thread in threads.get("data", [])[:1]
                for person in (thread.get("participants") or {}).get("data", [])[:20]
                if str(person.get("id")) == sender
            ), {})
        name = result.get("name")
        if channel == "messenger":
            name = " ".join(
                result[field].strip()
                for field in ("first_name", "last_name")
                if isinstance(result.get(field), str) and result[field].strip()
            ) or name
        photo = result.get("profile_pic")
        if channel == "facebook":
            picture = result.get("picture")
            data = picture.get("data") if isinstance(picture, dict) else None
            photo = data.get("url") if isinstance(data, dict) and not data.get("is_silhouette") else None
        username = result.get("username") if channel == "instagram" else None
        profile = {
            "name": sql_text(name.strip(), 100) if isinstance(name, str) else "",
            "username": sql_text(username.strip(), 100) if isinstance(username, str) else "",
            "avatarUrl": social_avatar_url(photo),
        }
        if (profile["name"] or profile["username"]) and identity.get("ContactId"):
            # Persist verified display names only over generated placeholders.
            # Customer-declared or manually reviewed names retain precedence.
            with self.transaction(True) as c:
                row = db.one(c, "SELECT Name FROM crm.Contact WHERE ContactId=?", identity["ContactId"])
                if row and generic_social_name(row["Name"]):
                    from app.institutional.sales_contact import read as contact_fields
                    fields, _ = contact_fields(c, self.profile, identity["ContactId"])
                    if not fields.get("fields", {}).get("name"):
                        c.execute("UPDATE crm.Contact SET Name=?,UpdatedAt=SYSUTCDATETIME() WHERE ContactId=? AND Name=?", profile["name"] or "@" + profile["username"], identity["ContactId"], row["Name"])
                        c.execute("UPDATE crm_workspace.State SET Revision=Revision+1 WHERE StateId=1")
        return {"profile": profile if any(profile.values()) else None}

    def apply(self, c, action, resource, body, actor):
        previous = self.exists(c, resource) if action in {"conversation", "control"} else None
        if action in {"conversation", "control", "message"}:
            from app.institutional.phone_handoff import cancel
            cancel(c, self.profile, resource, phone_only=action == "message")
        if action == "message":
            from app.institutional.channel_media import attach

            identity = db.one(
                c,
                (
                    "SELECT TOP(1) * FROM crm_channels2.ExternalId"
                    "entity WHERE InstitutionId=? AND Conve"
                    "rsationId=? ORDER BY CASE WHEN LastIncomingAt IS NULL THEN 1 ELSE 0 END,"
                    "LastIncomingAt DESC,IdentityId"
                ),
                db.institution(self.profile),
                resource,
            )
            if identity:
                original = self.exists(c, resource)
                if (
                    original[1] == "closed"
                    or original[2] != "human"
                    or str(original[0]).lower() != str(identity["ContactId"]).lower()
                ):
                    raise HTTPException(409, "human_open_conversation_required")
                item = account(c, self.profile, str(identity["IntegrationId"]))
                current_actor = authorize(
                    c, self.profile, request_authority.get(), "inbox.write"
                )
                message = str(uuid4())
                c.execute(
                    (
                        "INSERT crm.Message(MessageId,Conversat"
                        "ionId,Body,Direction) VALUES(?,?,?,'ou"
                        "tgoing')"
                    ),
                    message,
                    resource,
                    body.body,
                )
                queue = enqueue(
                    c,
                    self.profile,
                    item,
                    current_actor,
                    str(body.operationId),
                    {
                        "body": body.body,
                        **({"mediaId": str(body.mediaId)} if body.mediaId else {}),
                    },
                    identity=str(identity["IdentityId"]).lower(),
                    message=message,
                )
                c.execute(
                    (
                        "INSERT crm_channels2.MessageRoute(Inst"
                        "itutionId,MessageId,IntegrationId,Iden"
                        "tityId,QueueId,ActorKind) VALUES(?,?,?"
                        ",?,?,'human')"
                    ),
                    db.institution(self.profile),
                    message,
                    item["IntegrationId"],
                    identity["IdentityId"],
                    queue,
                )
                if body.mediaId:
                    attach(
                        c,
                        self.profile,
                        str(body.mediaId),
                        resource,
                        message,
                        actor,
                        str(item["IntegrationId"]).lower(),
                    )
                c.execute(
                    (
                        "UPDATE crm.Conversation SET UpdatedAt="
                        "SYSUTCDATETIME() WHERE ConversationId="
                        "?"
                    ),
                    resource,
                )
                return {
                    "conversationId": resource,
                    "queueId": str(queue).lower(),
                    "deliveryState": "queued",
                }
            if body.mediaId:
                original = self.exists(c, resource)
                if (
                    original[1] == "closed"
                    or original[2] != "human"
                    or c.execute(
                        (
                            "SELECT 1 FROM crm_channels.ExternalIde"
                            "ntity WHERE ConversationId=?"
                        ),
                        resource,
                    ).fetchone()
                ):
                    raise HTTPException(409, "human_local_conversation_required")
                message = str(uuid4())
                c.execute(
                    (
                        "INSERT crm.Message(MessageId,Conversat"
                        "ionId,Body,Direction) VALUES(?,?,?,'ou"
                        "tgoing')"
                    ),
                    message,
                    resource,
                    body.body,
                )
                attach(c, self.profile, str(body.mediaId), resource, message, actor)
                c.execute(
                    (
                        "UPDATE crm.Conversation SET UpdatedAt="
                        "SYSUTCDATETIME() WHERE ConversationId="
                        "?"
                    ),
                    resource,
                )
                return {"conversationId": resource}
        result = super().apply(c, action, resource, body, actor)
        if (previous and previous[2] == "human" and body.mode == "ai"
                and (action == "control" or body.state != "closed")):
            from app.institutional.email_notifications import queue_resume_alert

            queue_resume_alert(c, self.profile, resource, f"inbox:resumed:{body.operationId}", "manual")
        if previous and (
            previous[2] != body.mode
            or (action == "conversation" and previous[1] != "closed" and body.state == "closed")
        ):
            from app.institutional.agents_policy import VERSION as P5

            if self.profile.ticket.get("version") in {
                P5,
                "cbn-institutional-knowledge-p6-v1",
                "cbn-institutional-broadcast-p7-v1",
                "cbn-institutional-campaign-p8-v1", 'cbn-institutional-ads-p9-v1', 'cbn-institutional-learning-p10-v1', 'cbn-institutional-operations-p11-v1'}:
                from app.institutional.agents import invalidate

                invalidate(c, resource)
                if previous[2] == "human" and body.mode == "ai":
                    c.execute(
                        "UPDATE crm_agents.Assignment SET Mode='automatic',Revision=Revision+1,"
                        "Reason=? WHERE ConversationId=? AND Mode='human'",
                        "Se devolvió la atención a la IA desde el Inbox.",
                        resource,
                    )
            c.execute(
                (
                    "UPDATE ctrl SET Epoch=Epoch+1,UpdatedA"
                    "t=SYSUTCDATETIME() FROM crm_channels2."
                    "ConversationControl ctrl WHERE Institu"
                    "tionId=? AND ConversationId=?"
                ),
                db.institution(self.profile),
                resource,
            )
            c.execute(
                (
                    "UPDATE crm_channels2.SendJob SET State='cancelled',"
                    "LastErrorCode='human_control_changed',CompletedAt=SYSUTCDATETIME() "
                    "WHERE InstitutionId=? AND State='queued' AND QueueId IN("
                    "SELECT r.QueueId FROM crm_channels2.MessageRoute r "
                    "JOIN crm.Message m ON m.MessageId=r.MessageId "
                    "WHERE r.InstitutionId=? AND m.ConversationId=? AND r.ActorKind='human')"
                ),
                db.institution(self.profile),
                db.institution(self.profile),
                resource,
            )
        return result

    def detail(self, conversation):
        result = super().detail(conversation)
        result["mediaAvailable"] = True
        result["knowledgeOperations"] = self.profile.ticket.get("version") in {
            "cbn-institutional-knowledge-p6-v1",
            "cbn-institutional-broadcast-p7-v1",
            "cbn-institutional-campaign-p8-v1", 'cbn-institutional-ads-p9-v1', 'cbn-institutional-learning-p10-v1', 'cbn-institutional-operations-p11-v1'}
        with self.transaction() as c:
            from app.institutional.settings import setting

            result["agentOperations"] = self.profile.ticket.get("version") in {
                "cbn-institutional-agents-p5-v1",
                "cbn-institutional-knowledge-p6-v1",
                "cbn-institutional-broadcast-p7-v1",
                "cbn-institutional-campaign-p8-v1", 'cbn-institutional-ads-p9-v1', 'cbn-institutional-learning-p10-v1', 'cbn-institutional-operations-p11-v1'} and setting(c, self.profile, "modules")["document"]["enabled"].get(
                "agents", False
            )
            links = db.rows(
                c,
                (
                    "SELECT i.IntegrationId,i.IdentityId,a."
                    "Channel,a.DisplayName,a.RequestedStatu"
                    "s,a.VerifiedStatus FROM crm_channels2."
                    "ExternalIdentity i JOIN crm_channels2."
                    "Integration a ON a.InstitutionId=i.Ins"
                    "titutionId AND a.IntegrationId=i.Integ"
                    "rationId WHERE i.InstitutionId=? AND i"
                    ".ConversationId=?"
                ),
                db.institution(self.profile),
                conversation,
            )
            result["channelAccounts"] = [
                {
                    "id": str(v["IntegrationId"]).lower(),
                    "identityId": str(v["IdentityId"]).lower(),
                    "channel": v["Channel"],
                    "name": v["DisplayName"],
                    "status": v["RequestedStatus"],
                    "verified": v["VerifiedStatus"],
                }
                for v in links
            ]
            result["inFlightOrUncertain"] += c.execute(
                (
                    "SELECT COUNT(*) FROM crm_channels2.Sen"
                    "dJob q JOIN crm.Message m ON m.Message"
                    "Id=q.MessageId WHERE q.InstitutionId=?"
                    " AND m.ConversationId=? AND q.State IN"
                    "('sending','uncertain')"
                ),
                db.institution(self.profile),
                conversation,
            ).fetchval()
        return result


    def messages(self, conversation, before=None):
        result = super().messages(conversation, before)
        with self.transaction() as c:
            if result["items"]:
                ids = [v["id"] for v in result["items"]]
                values = db.rows(
                    c,
                    (
                        "SELECT q.MessageId,q.QueueId,q.State,q.LastErrorCode,q.Attempts,q.ExternalId,"
                        "JSON_VALUE(q.Payload,'$.origin') AS Origin,i.DisplayName,"
                        "quoted.MessageId AS ReplyId,quoted.Body AS ReplyBody,quoted.Direction AS ReplyDirection,"
                        "(SELECT TOP(1) e.CreatedAt FROM crm_channels2.WebhookEvent e "
                        "WHERE q.State='read' AND e.InstitutionId=q.InstitutionId "
                        "AND e.IntegrationId=q.IntegrationId "
                        "AND e.ProviderEventId COLLATE Latin1_General_100_BIN2=q.ExternalId "
                        "AND e.Kind='status' AND e.Status='processed' "
                        "AND JSON_VALUE(e.Payload,'$.text')='read' "
                        "ORDER BY e.CreatedAt DESC,e.EventId) AS readReceiptAt FROM crm_"
                        "channels2.SendJob q JOIN crm_channels2"
                        ".Integration i ON i.InstitutionId=q.In"
                        "stitutionId AND i.IntegrationId=q.Inte"
                        "grationId JOIN crm.Message m ON m.Mess"
                        "ageId=q.MessageId LEFT JOIN crm.Message quoted ON "
                        "quoted.MessageId=TRY_CONVERT(uniqueidentifier,JSON_VALUE(q.Payload,'$.replyToInternalId')) "
                        "AND quoted.ConversationId=m.ConversationId WHERE q.InstitutionI"
                        "d=? AND m.ConversationId=? AND q.Messa"
                        "geId IN("
                    )
                    + ",".join("?" for _ in ids)
                    + ") AND q.State<>'retried'",
                    db.institution(self.profile),
                    conversation,
                    *ids,
                )
                by_id = {str(v["MessageId"]).lower(): v for v in values}
                from app.institutional.reply_delivery import confirmed_meta_echo
                imported = db.rows(c,
                    "SELECT x.MessageId,x.Payload,i.DisplayName,q.State,q.QueueId,q.LastErrorCode,"
                    "CASE WHEN " + confirmed_meta_echo("m") + " THEN 1 ELSE 0 END AS OwnEcho "
                    "FROM crm_channels2.ExternalMessage x JOIN crm.Message m ON m.MessageId=x.MessageId "
                    "JOIN crm_channels2.Integration i ON i.InstitutionId=x.InstitutionId AND i.IntegrationId=x.IntegrationId "
                    "LEFT JOIN crm_channels2.SendJob q ON q.InstitutionId=x.InstitutionId AND q.QueueId=TRY_CONVERT(uniqueidentifier,JSON_VALUE(x.Payload,'$.private_queue_id')) "
                    "WHERE x.InstitutionId=? AND JSON_VALUE(x.Payload,'$.meta_outgoing')='true' AND x.MessageId IN(" + ",".join("?" for _ in ids) + ")",
                    db.institution(self.profile), *ids)
                imported_by_id = {str(v["MessageId"]).lower(): v for v in imported}
                # An early echo may have been imported before our SendJob
                # acceptance committed. Its immutable row remains available,
                # but the visible thread uses the original accepted message.
                result["items"] = [v for v in result["items"]
                                   if not imported_by_id.get(v["id"], {}).get("OwnEcho")]
                for message in result["items"]:
                    stored = imported_by_id.get(message["id"])
                    if stored:
                        message.update(deliveryState=stored["State"] or "accepted", channelAccount=stored["DisplayName"], metaImported=not bool(stored["QueueId"]))
                paused = None
                if any(value["State"] == "queued" for value in values):
                    channel_config = configuration(c, self.profile)
                    outbound = channel_config["ModuleEnabled"] and channel_config["OutboundEnabled"]
                    budget = setting(c, self.profile, "budgets")["document"]["daily_messages"]
                    if not outbound:
                        paused = "outbound_paused" if budget else "outbound_setup_required"
                    elif not budget:
                        paused = "outbound_budget_disabled"
                for message in result["items"]:
                    value = by_id.get(message["id"])
                    if value:
                        message.update(
                            deliveryState=value["State"],
                            deliveryUnsentDraft=(not value.get("ExternalId") and (
                                value["State"] == "cancelled" and value.get("Attempts") == 0
                                and value.get("Origin") in {"gemini_whatsapp", "gemini_comment"}
                                or value["State"] == "failed" and value.get("Origin") == "gemini_whatsapp"
                                and value["LastErrorCode"] == "gemini_whatsapp_control_or_history_changed"
                            )),
                            deliveryAttempts=value.get("Attempts"),
                            queueId=str(value["QueueId"]).lower(),
                            deliveryError=(paused if value["State"] == "queued" and paused else value["LastErrorCode"]),
                            channelAccount=value["DisplayName"],
                            readReceiptAt=db.utc(value["readReceiptAt"]),
                        )
                        if value.get("ReplyId"):
                            message["replyTo"] = {
                                "id": str(value["ReplyId"]).lower(),
                                "body": value["ReplyBody"][:600],
                                "direction": value["ReplyDirection"],
                            }
                media = db.rows(
                    c,
                    (
                        "SELECT MediaId,MessageId,FileName,Kind"
                        ",State FROM crm_channels4.MediaAsset W"
                        "HERE InstitutionId=? AND ConversationI"
                        "d=? AND State<>'deleted' AND MessageId IN("
                    ) + ",".join("?" for _ in ids) + ")",
                    db.institution(self.profile),
                    conversation,
                    *ids,
                )
                media_by_id = {}
                for asset in media:
                    media_by_id.setdefault(str(asset["MessageId"]).lower(), []).append(asset)
                for message in result["items"]:
                    message["attachments"] = [
                        {
                            "id": str(v["MediaId"]).lower(),
                            "name": v["FileName"],
                            "kind": v["Kind"],
                            "state": v["State"],
                        }
                        for v in media_by_id.get(message["id"], [])
                    ]
                from app.institutional.conversation_scope import audio_history
                audio_messages = [{"MessageId": m["id"], "Direction": m["direction"], "Body": m["body"]}
                                  for m in result["items"] if m.get("direction") == "incoming"
                                  and any(a["kind"] == "audio" for a in m["attachments"])]
                interpreted = {m["MessageId"]: m["Body"] for m in audio_history(c, self.profile, conversation, audio_messages)
                               if m.get("body_origin") == "automatic_audio_transcription"}
                for message in result["items"]:
                    if message["id"] in interpreted:
                        message["voiceTranscript"] = interpreted[message["id"]]
        if result["items"]:
            from app.institutional.social_messages import presentation
            # Presentation is optional and uses its own read transaction. A
            # provider preview must not make the accepted message history fail.
            try:
                with self.transaction() as c:
                    sources = db.rows(c, "SELECT x.MessageId,e.Payload FROM crm_channels2.ExternalMessage x "
                        "JOIN crm_channels2.WebhookEvent e ON e.InstitutionId=x.InstitutionId "
                        "AND e.IntegrationId=x.IntegrationId AND e.ProviderEventId COLLATE Latin1_General_100_BIN2=x.ExternalId "
                        "WHERE x.InstitutionId=? AND x.MessageId IN(" + ",".join("?" for _ in ids) + ") AND e.Kind IN('message','message_echo')", db.institution(self.profile), *ids)
                    providers = {str(v["MessageId"]).lower(): json.loads(v["Payload"]).get("provider", {}) for v in sources}
                    social = {message_id: presentation(provider) for message_id, provider in providers.items()}
                    from app.institutional.sales_referrals import card
                    ads = {message_id: card(provider) for message_id, provider in providers.items()}
            except HTTPException as failure:
                if failure.status_code != 503:
                    raise
                logging.getLogger(__name__).warning("social_history_presentation_unavailable")
                result["socialPresentationUnavailable"] = True
                return result
            for message in result["items"]:
                provider = providers.get(message["id"], {})
                interactive = provider.get("interactive")
                if (message.get("direction") == "incoming" and message["body"] == "[interactive]"
                        and provider.get("type") == "interactive" and isinstance(interactive, dict)
                        and interactive.get("type") == "nfm_reply"):
                    message["body"] = "Respuesta de formulario de WhatsApp"
                if message.get("direction") == "incoming" and ads.get(message["id"]):
                    message["adReferral"] = ads[message["id"]]
                if social.get(message["id"]):
                    message["socialSource"] = social[message["id"]]
                    if message["body"] == "[multimedia]":
                        message["body"] = social[message["id"]]["label"]
            from app.institutional.channel_reactions import project
            reactions = {}
            if any(m["body"] == "[reaction]" for m in result["items"]):
                try:
                    with self.transaction() as c:
                        reactions = project(c, self.profile, conversation, result["items"])
                except HTTPException as failure:
                    if failure.status_code != 503:
                        raise
                    logging.getLogger(__name__).warning("reaction_presentation_unavailable")
            for message in result["items"]:
                if message["id"] in reactions:
                    message.update(reactions[message["id"]])
                from app.institutional.whatsapp_notices import display
                message["body"] = display(message["body"], message.get("direction"))
                if message.get("replyTo"):
                    from app.institutional.whatsapp_notices import display
                    message["replyTo"]["body"] = display(message["replyTo"]["body"])
            if any(m.get("direction") == "incoming" for m in result["items"]):
                from app.institutional.channel_edits import project as edit_projection
                try:
                    with self.transaction() as c:
                        edits = edit_projection(c, self.profile, conversation, result["items"])
                    for message in result["items"]:
                        if message["id"] in edits:
                            message.update({k: v for k, v in edits[message["id"]].items() if k != "editTargetExternal"})
                except HTTPException as failure:
                    if failure.status_code != 503:
                        raise
                    logging.getLogger(__name__).warning("edit_presentation_unavailable")
        return result
