"""Customer-initiated service after suppression; never renews marketing consent."""

from app.institutional import db
from app.institutional.contact_intent import opted_out


def canonical(expression):
    return ("COALESCE((SELECT TargetContactId FROM crm_workspace.Merge "
            f"WHERE SourceContactId={expression} AND Active=1),{expression})")


def after_suppression(timestamp, contact, institution):
    """Fixed SQL fragments only; a newer stop in any linked channel wins."""
    return (
        "NOT EXISTS(SELECT 1 FROM crm_campaign8.Event laterStop "
        "JOIN crm_channels2.ExternalIdentity stopped ON stopped.InstitutionId=laterStop.InstitutionId "
        "AND LOWER(CONVERT(varchar(36),stopped.IdentityId))=JSON_VALUE(laterStop.Document,'$.identity_id') "
        f"WHERE laterStop.InstitutionId={institution} AND laterStop.Kind='opt_out' "
        "AND NOT (COALESCE(JSON_VALUE(laterStop.Document,'$.source'),'')='recorded_no_contact_recovery' "
        "AND COALESCE(JSON_VALUE(laterStop.Document,'$.authority'),'')='existing_persisted_no_contact') "
        f"AND {canonical('stopped.ContactId')}={contact} AND laterStop.CreatedAt>={timestamp}) "
        "AND NOT EXISTS(SELECT 1 FROM crm_strategy.EvaluationPlan stopPlan "
        "JOIN crm.Conversation stoppedConversation ON stoppedConversation.ConversationId=stopPlan.ConversationId "
        f"WHERE {canonical('stoppedConversation.ContactId')}={contact} "
        f"AND JSON_VALUE(stopPlan.DocumentJson,'$.noContact')='true' AND stopPlan.CreatedAt>={timestamp})"
    )


def active_sql(conversation="v", *, identity=False):
    """A persisted, routed incoming request, on this conversation and identity."""
    return (
        "EXISTS(SELECT 1 FROM crm_campaign8.Event resumed "
        "JOIN crm_channels2.ExternalIdentity serviceIdentity ON serviceIdentity.InstitutionId=resumed.InstitutionId "
        "AND LOWER(CONVERT(varchar(36),serviceIdentity.IdentityId))=JSON_VALUE(resumed.Document,'$.identity_id') "
        "JOIN crm.Message serviceMessage ON LOWER(CONVERT(varchar(36),serviceMessage.MessageId))="
        "JSON_VALUE(resumed.Document,'$.message_id') "
        "JOIN crm_channels2.MessageRoute serviceRoute ON serviceRoute.InstitutionId=resumed.InstitutionId "
        "AND serviceRoute.IdentityId=serviceIdentity.IdentityId AND serviceRoute.IntegrationId=serviceIdentity.IntegrationId "
        "AND serviceRoute.MessageId=serviceMessage.MessageId AND serviceRoute.ActorKind='external' "
        "WHERE resumed.InstitutionId=? AND resumed.Kind='service_resumed' "
        + ("AND serviceIdentity.IdentityId=? " if identity else "")
        + f"AND serviceIdentity.ConversationId={conversation}.ConversationId "
        f"AND serviceIdentity.ContactId={conversation}.ContactId "
        "AND LEFT(serviceIdentity.ExternalId,8)<>'deleted:' "
        f"AND EXISTS(SELECT 1 FROM crm.Contact liveContact WHERE liveContact.ContactId={canonical(f'{conversation}.ContactId')} "
        "AND COALESCE(JSON_VALUE(liveContact.CustomValues,'$._rinovaDeleted'),'false')<>'true') "
        f"AND serviceMessage.ConversationId={conversation}.ConversationId AND serviceMessage.Direction='incoming' "
        f"AND LOWER(CONVERT(varchar(36),{conversation}.ConversationId))=JSON_VALUE(resumed.Document,'$.conversation_id') "
        "AND " + after_suppression("serviceMessage.CreatedAt", canonical(f"{conversation}.ContactId"), "resumed.InstitutionId")
        + ")"
    )


def allowed(c, settings, conversation, identity):
    return bool(db.one(c, "SELECT 1 AS Allowed FROM crm.Conversation v WHERE v.ConversationId=? "
                       "AND v.State<>'closed' AND " + active_sql(identity=True),
                       conversation, db.institution(settings), identity))


def contact_active(c, settings, contact):
    return bool(db.one(c, "SELECT 1 AS Allowed FROM crm.Conversation v WHERE "
                       + canonical("v.ContactId") + "=? AND v.State<>'closed' AND " + active_sql(),
                       contact, db.institution(settings)))


def close_unrequested(c, settings, contact):
    """Complete old closures without creating a new stop over resumed service."""
    c.execute("UPDATE crm.Conversation SET State='closed',UpdatedAt=SYSUTCDATETIME() "
              "WHERE ConversationId IN(SELECT v.ConversationId FROM crm.Conversation v WHERE "
              + canonical("v.ContactId") + "=? AND v.State<>'closed' AND NOT " + active_sql() + ")",
              contact, db.institution(settings))
    if not c.rowcount:
        return False
    # Dispatch state/epoch fences remain authoritative; only unstarted jobs in
    # the closed conversations are cancelled, never the resumed sibling chat.
    closed = ("SELECT m.MessageId FROM crm.Message m JOIN crm.Conversation v "
              "ON v.ConversationId=m.ConversationId WHERE v.State='closed' AND "
              + canonical("v.ContactId") + "=?")
    c.execute("UPDATE crm_channels2.ProviderOperation SET Status='failed',ResultCode='contact_no_contact' "
              "WHERE InstitutionId=? AND Status='pending' AND OperationId IN "
              "(SELECT OperationId FROM crm_channels2.SendJob WHERE InstitutionId=? "
              "AND State='queued' AND MessageId IN(" + closed + "))",
              db.institution(settings), db.institution(settings), contact)
    c.execute("UPDATE crm_channels2.SendJob SET State='cancelled',LastErrorCode='contact_no_contact',"
              "CompletedAt=SYSUTCDATETIME() WHERE InstitutionId=? AND State='queued' AND MessageId IN("
              + closed + ")", db.institution(settings), contact)
    c.execute("UPDATE crm_workspace.State SET Revision=Revision+1 WHERE StateId=1")
    return True


def receive(c, settings, identity, message):
    from app.institutional.automatic_optout import supported
    if not supported(settings):
        return False
    identity, message = db.uid(str(identity)), db.uid(str(message))
    source = db.one(c,
        "SELECT m.Body,m.ConversationId,v.ContactId,v.State FROM crm.Message m "
        "JOIN crm.Conversation v WITH(UPDLOCK,HOLDLOCK) ON v.ConversationId=m.ConversationId "
        "JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId AND r.ActorKind='external' "
        "JOIN crm_channels2.ExternalIdentity i ON i.InstitutionId=r.InstitutionId "
        "AND i.IntegrationId=r.IntegrationId AND i.IdentityId=r.IdentityId "
        "AND i.ConversationId=v.ConversationId AND i.ContactId=v.ContactId "
        "WHERE r.InstitutionId=? AND r.IdentityId=? AND m.MessageId=? AND m.Direction='incoming' "
        "AND LEFT(i.ExternalId,8)<>'deleted:' "
        "AND EXISTS(SELECT 1 FROM crm.Contact liveContact WHERE liveContact.ContactId=" + canonical("v.ContactId") + " "
        "AND COALESCE(JSON_VALUE(liveContact.CustomValues,'$._rinovaDeleted'),'false')<>'true') "
        "AND m.CreatedAt>=DATEADD(hour,-24,SYSUTCDATETIME()) "
        "AND m.CreatedAt<=DATEADD(minute,5,SYSUTCDATETIME()) "
        "AND NOT EXISTS(SELECT 1 FROM crm_channels2.ExternalMessage historical "
        "WHERE historical.InstitutionId=r.InstitutionId AND historical.MessageId=m.MessageId "
        "AND JSON_VALUE(historical.Payload,'$.source') IN('wa_history_in','wa_history_out')) "
        "AND " + after_suppression("m.CreatedAt", canonical("v.ContactId"), "r.InstitutionId"),
        db.institution(settings), identity, message)
    if not source or source.get("State") not in {"closed", "open"} or opted_out(source["Body"]):
        return False
    from app.institutional.contact_preference import blocked
    from app.institutional.workspace import primary
    if not blocked(c, settings, primary(c, str(source["ContactId"]))):
        return False
    conversation = db.uid(str(source["ConversationId"]))
    if source["State"] == "open" and allowed(c, settings, conversation, identity):
        return False
    c.execute("UPDATE crm.Conversation SET State='open',UpdatedAt=SYSUTCDATETIME() "
              "WHERE ConversationId=? AND State IN('closed','open')", conversation)
    if c.rowcount != 1:
        return False
    c.execute("UPDATE crm_channels.ConversationControl SET Epoch=Epoch+1 WHERE ConversationId=?", conversation)
    from app.institutional.campaigns import event, key
    event(c, settings, "service_resumed", {"identity_id": identity, "message_id": message,
          "conversation_id": conversation, "authority": "authenticated_customer_request",
          "marketing_consent_unchanged": True}, source=key("service-resumed", identity, message))
    c.execute("UPDATE crm_workspace.State SET Revision=Revision+1 WHERE StateId=1")
    return True


def resume_pending(settings):
    """Inspect at most eight recent closed chats, recover at most one request.

    Bound candidate selection before canonical suppression/provenance joins.
    Those are rechecked by receive against one indexed MessageId under writer.
    """
    import json
    from app.institutional.store import transaction
    from app.institutional.contact_preference import blocked
    from app.institutional.workspace import primary
    from app.institutional.channel_operations import account
    from app.institutional.channel_events import replyable_message
    from app.institutional.whatsapp_gemini import schedule
    with transaction(settings, anonymous=True) as c:
        candidates = db.rows(c,
            "SELECT TOP(8) i.IdentityId,i.IntegrationId,i.ContactId,i.ConversationId,m.MessageId,m.Body,x.ExternalId "
            "FROM crm.Conversation v JOIN crm_channels2.ExternalIdentity i ON i.ConversationId=v.ConversationId "
            "AND i.ContactId=v.ContactId JOIN crm.Message m ON m.ConversationId=v.ConversationId "
            "JOIN crm_channels2.MessageRoute r ON r.InstitutionId=i.InstitutionId AND r.IntegrationId=i.IntegrationId "
            "AND r.IdentityId=i.IdentityId AND r.MessageId=m.MessageId AND r.ActorKind='external' "
            "JOIN crm_channels2.ExternalMessage x ON x.InstitutionId=i.InstitutionId AND x.IntegrationId=i.IntegrationId "
            "AND x.MessageId=m.MessageId "
            "WHERE i.InstitutionId=? AND v.State='closed' AND v.ControlMode='ai' AND m.Direction='incoming' "
            "AND LEFT(i.ExternalId,8)<>'deleted:' "
            "AND m.CreatedAt>=DATEADD(hour,-24,SYSUTCDATETIME()) "
            "AND m.CreatedAt<=DATEADD(minute,5,SYSUTCDATETIME()) "
            "AND NOT EXISTS(SELECT 1 FROM crm.Message newer WHERE newer.ConversationId=v.ConversationId "
            "AND newer.Direction='incoming' AND newer.Sequence>m.Sequence) "
            "AND NOT EXISTS(SELECT 1 FROM crm_channels2.ProviderOperation worked "
            "WHERE worked.InstitutionId=i.InstitutionId AND worked.OperationId=m.MessageId) "
            "ORDER BY m.CreatedAt DESC,m.MessageId", db.institution(settings))
        inspected = []
        for candidate in candidates:
            if opted_out(candidate["Body"]) or not blocked(c, settings, primary(c, str(candidate["ContactId"]))):
                continue
            native = db.one(c, "SELECT TOP(1) Payload FROM crm_channels2.WebhookEvent WHERE InstitutionId=? "
                "AND IntegrationId=? AND ProviderEventId COLLATE Latin1_General_100_BIN2=? "
                "AND Kind='message' AND Status='processed' ORDER BY CreatedAt DESC",
                db.institution(settings), candidate["IntegrationId"], candidate["ExternalId"])
            if not native:
                continue
            item = account(c, settings, str(candidate["IntegrationId"]))
            provider = json.loads(native["Payload"]).get("provider", {})
            if not replyable_message(item["Channel"], provider):
                continue
            if item["Channel"] == "whatsapp" and provider.get("type") not in {"text", "button", "interactive", "audio", "image"}:
                continue
            inspected.append((candidate, item))
    for candidate, item in inspected:
        with transaction(settings, True, anonymous=True) as c:
            if not receive(c, settings, candidate["IdentityId"], candidate["MessageId"]):
                continue
            schedule(c, settings, item, candidate, str(candidate["MessageId"]))
        return True
    return False
