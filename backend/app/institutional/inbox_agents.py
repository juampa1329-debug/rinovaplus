"""Read-only agent attribution for Inbox pages; never resolve or run an agent."""

from app.institutional import db


def available(settings):
    tables = settings.ticket.get("table_map", {})
    return all(name in tables for name in ("crm_agents.Profile", "crm_agents.Execution", "crm_agents5.Program"))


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
        "FROM crm_agents.Execution e WHERE e.ConversationId IS NOT NULL AND e.State='completed') ranked "
        "WHERE ranked.AgentRank=1 AND ranked.AgentId=?)))"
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
        "LEFT JOIN crm_inbox.Assignment ia ON ia.ConversationId=v.ConversationId OUTER APPLY(SELECT TOP(1) "
        "AgentId,CreatedAt FROM crm_agents.Execution WHERE ConversationId=v.ConversationId "
        "AND State='completed' ORDER BY CreatedAt DESC,RequestId DESC) e "
        "WHERE v.ConversationId IN(" + ",".join("?" for _ in items) + ")",
        *[v["conversationId"] for v in items])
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
