"""Read-only agent attribution for Inbox pages; never resolve or run an agent."""

from app.institutional import db


def available(settings):
    tables = settings.ticket.get("table_map", {})
    return all(name in tables for name in ("crm_agents.Profile", "crm_channels2.ProviderOperation", "crm_agents5.Program"))


def predicate():
    # The same precedence is used by populate: protected manual assignment,
    # otherwise the most recent completed execution. Filter before pagination.
    return (
        "((EXISTS(SELECT 1 FROM crm_agents.Assignment ma JOIN crm_inbox.Assignment ia "
        "ON ia.ConversationId=ma.ConversationId WHERE ma.ConversationId=v.ConversationId "
        "AND ma.Mode='manual' AND ia.AiAgentId=?)) OR (NOT EXISTS(SELECT 1 FROM "
        "crm_agents.Assignment ma WHERE ma.ConversationId=v.ConversationId AND ma.Mode='manual') "
        "AND v.ConversationId IN(SELECT ranked.ConversationId FROM(SELECT e.ConversationId,e.AgentId,"
        "ROW_NUMBER() OVER(PARTITION BY e.ConversationId ORDER BY e.CreatedAt DESC,e.RequestId DESC) AS AgentRank "
        "FROM (" + executions() + ") e) ranked WHERE ranked.AgentRank=1 AND ranked.AgentId=?)))"
    )


def executions():
    # Follow the indexed outgoing message -> queue -> operation relationship.
    # Do not search every operation's JSON conversation field for each page.
    # Only an actual accepted reply supplies historical attribution; a draft or
    # an empty handoff is not an agent currently answering the conversation.
    return (
        "SELECT m.ConversationId,TRY_CONVERT(uniqueidentifier,JSON_VALUE(op.ResultMetadata,'$.modelBinding.agent')) AS AgentId,"
        "m.CreatedAt,op.OperationId AS RequestId FROM crm.Message m "
        "JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId AND r.InstitutionId=? AND r.ActorKind='bot' "
        "JOIN crm_channels2.SendJob j ON j.QueueId=r.QueueId AND j.InstitutionId=r.InstitutionId "
        "AND j.MessageId=m.MessageId AND j.State IN('accepted','sent','delivered','read') "
        "JOIN crm_channels2.ProviderOperation op ON op.OperationId=TRY_CONVERT(uniqueidentifier,JSON_VALUE(j.Payload,'$.automationId')) "
        "AND op.InstitutionId=j.InstitutionId "
        "AND op.IntegrationId=j.IntegrationId WHERE m.Direction='outgoing' "
        "AND op.Action='whatsapp_gemini_intro' AND op.ActorRef='system:gemini-whatsapp' AND op.Status='confirmed' "
        "AND TRY_CONVERT(uniqueidentifier,JSON_VALUE(op.ResultMetadata,'$.modelBinding.agent')) IS NOT NULL"
    )


def populate(c, settings, items):
    if not available(settings):
        return []
    agents = db.rows(c,
        "SELECT p.AgentId,a.Name,p.State,p.ProgramId,s.School FROM crm_agents.Profile p "
        "JOIN crm_inbox.Agent a ON a.AgentId=p.AgentId LEFT JOIN crm_agents5.Program s "
        "ON s.InstitutionId=? AND s.ProgramId=p.ProgramId ORDER BY a.Name,p.AgentId",
        db.institution(settings))
    options = [{"id": str(a["AgentId"]).lower(), "name": a["Name"], "school": a["School"] or "",
                "state": a["State"]} for a in agents]
    if not items:
        return options
    values = db.rows(c,
        "SELECT v.ConversationId,ma.Mode,ia.AiAgentId,e.AgentId AS LastAgentId,e.CreatedAt AS LastAgentAt "
        "FROM crm.Conversation v LEFT JOIN crm_agents.Assignment ma ON ma.ConversationId=v.ConversationId "
        "LEFT JOIN crm_inbox.Assignment ia ON ia.ConversationId=v.ConversationId LEFT JOIN (SELECT latest.*,"
        "ROW_NUMBER() OVER(PARTITION BY latest.ConversationId ORDER BY latest.CreatedAt DESC,latest.RequestId DESC) AS AgentRank "
        "FROM (" + executions() + ") latest WHERE latest.ConversationId IN(" + ",".join("?" for _ in items) + ")) e "
        "ON e.ConversationId=v.ConversationId AND e.AgentRank=1 "
        "WHERE v.ConversationId IN(" + ",".join("?" for _ in items) + ")",
        db.institution(settings), *[v["conversationId"] for v in items], *[v["conversationId"] for v in items])
    by_id = {str(v["ConversationId"]).lower(): v for v in values}
    catalog = {v["id"]: v for v in options}
    for item in items:
        value = by_id.get(str(item["conversationId"]).lower())
        if not value:
            continue
        manual = value["Mode"] == "manual"
        key = value["AiAgentId"] if manual else value["LastAgentId"]
        agent = catalog.get(str(key).lower())
        if agent:
            item["agentAttention"] = {**agent, "source": "manual" if manual else "last_execution",
                                      "at": None if manual else db.utc(value["LastAgentAt"])}
    return options
