"""Reviewed source-account routing to a pre-existing WhatsApp follow-up route."""

from fastapi import HTTPException

from app.institutional import db


def accounts(doc):
    return list(dict.fromkeys([str(doc["integration_id"]), *map(str, doc.get("source_integration_ids", []))]))


def account_scope(doc):
    if not doc.get("source_integration_ids"):
        return "q.IntegrationId=? ", doc["integration_id"]
    import json
    return "q.IntegrationId IN(SELECT CONVERT(uniqueidentifier,value) FROM OPENJSON(?)) ", json.dumps(accounts(doc))


def account_match_sql(alias="f"):
    # Fixed bounded positions avoid introducing a JSON-query dialect dependency.
    values = [f"JSON_VALUE({alias}.Document,'$.integration_id')", *[
        f"JSON_VALUE({alias}.Document,'$.source_integration_ids[{n}]')" for n in range(5)
    ]]
    return "LOWER(CONVERT(varchar(36),q.IntegrationId)) IN(" + ",".join(values) + ")"


def resolve(c, s, doc, identity, *, source_identity=None):
    from app.institutional.broadcasts import consent
    from app.institutional.campaigns import person
    from app.institutional.prospect_import import phone

    source = person(c, s, source_identity or identity)
    origin = db.uid(str(source["IntegrationId"]))
    destination = db.uid(str(doc["integration_id"]))
    if origin == destination:
        if source_identity and db.uid(str(source["IdentityId"])) != db.uid(identity):
            raise HTTPException(409, "campaign_source_route_changed")
        return source
    if (origin not in accounts(doc) or not doc.get("followup_only")
            or doc.get("contact_basis") != "marketing"
            or doc.get("followup_origin", "conversation") != "conversation"):
        raise HTTPException(409, "campaign_source_account_not_reviewed")
    external = str(source["ExternalId"])
    if not external.isascii() or not external.isdigit() or not phone("+" + external):
        raise HTTPException(409, "campaign_cross_account_phone_required")
    target = db.one(c,
        "SELECT i.IdentityId FROM crm_channels2.ExternalIdentity i "
        "LEFT JOIN crm_workspace.Merge g ON g.SourceContactId=i.ContactId AND g.Active=1 "
        "WHERE i.InstitutionId=? AND i.IntegrationId=? AND i.ExternalId=? "
        "AND COALESCE(g.TargetContactId,i.ContactId)=?", db.institution(s), destination,
        external, source["CanonicalContactId"])
    if not target:
        raise HTTPException(409, "campaign_followup_target_route_required")
    target_id = db.uid(str(target["IdentityId"]))
    if source_identity and target_id != db.uid(identity):
        raise HTTPException(409, "campaign_source_route_changed")
    result = person(c, s, target_id)
    # A route is communication authority, never permission to merge people,
    # copy conversation history, or redeem an opt-out on the original account.
    prior = consent(c, s, db.uid(str(source["IdentityId"])))
    if prior and prior["State"] == "revoked":
        raise HTTPException(409, "campaign_source_consent_revoked")
    if source["ControlMode"] == "human" or result["ControlMode"] == "human":
        raise HTTPException(409, "human_control")
    if source["ConversationState"] == "closed" or result["ConversationState"] == "closed":
        raise HTTPException(409, "conversation_closed")
    if (db.uid(str(result["CanonicalContactId"])) != db.uid(str(source["CanonicalContactId"]))
            or str(result["ExternalId"]) != external):
        raise HTTPException(409, "campaign_source_route_changed")
    result.update(
        TargetIncomingCount=result["IncomingCount"], TargetLastIncomingAt=result.get("LastIncomingAt"),
        IncomingCount=source["IncomingCount"], LastIncomingAt=source.get("LastIncomingAt"),
        LastIncomingId=source.get("LastIncomingId"), IncomingText=source.get("IncomingText", ""),
        SourceIdentityId=db.uid(str(source["IdentityId"])), SourceIntegrationId=origin,
        SourceConversationId=db.uid(str(source["ConversationId"])), SourceControlEpoch=source["ControlEpoch"],
    )
    return result


def context(p):
    if not p.get("SourceIdentityId"):
        return {}
    return {"source_identity_id": p["SourceIdentityId"], "source_integration_id": p["SourceIntegrationId"],
            "source_control_epoch": p["SourceControlEpoch"], "target_incoming_count": p["TargetIncomingCount"]}


def guard(c, s, p, frozen):
    if not frozen.get("source_identity_id"):
        return
    if (frozen["source_integration_id"] != p.get("SourceIntegrationId")
            or frozen["source_control_epoch"] != p.get("SourceControlEpoch")):
        raise HTTPException(409, "campaign_source_control_changed")
    if frozen["target_incoming_count"] != p.get("TargetIncomingCount"):
        raise HTTPException(409, "campaign_response_received")
    queue = frozen.get("source_outgoing_queue_id")
    if not queue:
        raise HTTPException(409, "campaign_source_evidence_required")
    anchor = db.one(c,
        "SELECT QueueId FROM crm_channels2.SendJob WHERE InstitutionId=? AND QueueId=? "
        "AND IdentityId=? AND IntegrationId=? AND ExternalId IS NOT NULL AND State IN('sent','delivered','read')",
        db.institution(s), queue, p["SourceIdentityId"], p["SourceIntegrationId"])
    if not anchor:
        raise HTTPException(409, "campaign_source_evidence_changed")
    # Own journey messages go through the target identity, so any later
    # acknowledged output on the original route invalidates the old reminder.
    newer = db.one(c,
        "SELECT TOP(1) m.MessageId FROM crm_channels2.SendJob anchor "
        "JOIN crm.Message original ON original.MessageId=anchor.MessageId "
        "JOIN crm_channels2.MessageRoute r ON r.InstitutionId=anchor.InstitutionId AND r.IdentityId=anchor.IdentityId "
        "JOIN crm.Message m ON m.MessageId=r.MessageId "
        "LEFT JOIN crm_channels2.SendJob q ON q.InstitutionId=r.InstitutionId AND q.QueueId=r.QueueId "
        "LEFT JOIN crm_channels2.ExternalMessage x ON x.InstitutionId=r.InstitutionId AND x.IntegrationId=r.IntegrationId AND x.MessageId=m.MessageId "
        "WHERE anchor.InstitutionId=? AND anchor.QueueId=? AND anchor.IdentityId=? AND anchor.IntegrationId=? "
        "AND m.Direction='outgoing' AND (m.CreatedAt>original.CreatedAt OR (m.CreatedAt=original.CreatedAt AND m.Sequence>original.Sequence)) "
        "AND ((q.State IN('queued','sending','uncertain')) OR (q.ExternalId IS NOT NULL AND q.State IN('accepted','sent','delivered','read')) "
        "OR (x.ExternalId IS NOT NULL AND JSON_VALUE(x.Payload,'$.meta_outgoing')='true' "
        "AND JSON_VALUE(x.Payload,'$.source') IN('meta_confirmed_outgoing','wa_app_echo','wa_history_out'))) "
        "ORDER BY m.CreatedAt DESC,m.Sequence DESC", db.institution(s), queue, p["SourceIdentityId"], p["SourceIntegrationId"])
    if newer:
        raise HTTPException(409, "campaign_source_output_changed")
    replied = db.one(c,
        "SELECT TOP(1) m.MessageId FROM crm_channels2.SendJob anchor "
        "JOIN crm.Message original ON original.MessageId=anchor.MessageId "
        "JOIN crm_channels2.ExternalIdentity i ON i.InstitutionId=anchor.InstitutionId "
        "LEFT JOIN crm_workspace.Merge g ON g.SourceContactId=i.ContactId AND g.Active=1 "
        "JOIN crm_channels2.MessageRoute r ON r.InstitutionId=i.InstitutionId AND r.IdentityId=i.IdentityId "
        "JOIN crm.Message m ON m.MessageId=r.MessageId "
        "WHERE anchor.InstitutionId=? AND anchor.QueueId=? AND COALESCE(g.TargetContactId,i.ContactId)=? "
        "AND r.ActorKind='external' AND m.Direction='incoming' "
        "AND (m.CreatedAt>original.CreatedAt OR (m.CreatedAt=original.CreatedAt AND m.Sequence>original.Sequence)) "
        "AND NOT EXISTS(SELECT 1 FROM crm_channels2.ExternalMessage x WHERE x.InstitutionId=r.InstitutionId "
        "AND x.IntegrationId=r.IntegrationId AND x.MessageId=m.MessageId "
        "AND JSON_VALUE(x.Payload,'$.source') IN('wa_history_import','wa_history_in','wa_history_out')) "
        "ORDER BY m.CreatedAt DESC,m.Sequence DESC", db.institution(s), queue, p["CanonicalContactId"])
    if replied:
        raise HTTPException(409, "campaign_response_received")


def observed(c, s, p, queue):
    """Receipt authority for a frozen original output, never a browser timestamp."""
    return db.one(c,
        "SELECT q.QueueId,MIN(r.CreatedAt) AS ObservedAt FROM crm_channels2.SendJob q "
        "JOIN crm_channels2.WebhookEvent r ON r.InstitutionId=q.InstitutionId AND r.IntegrationId=q.IntegrationId "
        "AND r.ProviderEventId COLLATE Latin1_General_100_BIN2=q.ExternalId "
        "AND r.Kind='status' AND r.Status='processed' AND JSON_VALUE(r.Payload,'$.text') IN('sent','delivered','read') "
        "WHERE q.InstitutionId=? AND q.QueueId=? AND q.IdentityId=? AND q.IntegrationId=? "
        "AND q.State IN('sent','delivered','read') GROUP BY q.QueueId",
        db.institution(s), queue, p.get("SourceIdentityId", p["IdentityId"]),
        p.get("SourceIntegrationId", p["IntegrationId"]))
