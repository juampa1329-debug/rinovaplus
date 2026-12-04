"""Read-only agent attribution for Inbox pages; never resolve or run an agent."""

import json

from app.institutional import db


def available(settings):
    tables = settings.ticket.get("table_map", {})
    return all(name in tables for name in ("crm_agents.Profile", "crm_channels2.ProviderOperation", "crm_agents5.Program"))


def filter_membership(c, settings, agent):
    # Compute the accepted-reply relation ONCE in this authorized read snapshot.
    # Nesting it in the listing's count/page predicate lets PostgreSQL repeat the
    # JSON/queue joins for every candidate and exceeded the native 8s deadline.
    # A single bound JSON array also avoids SQL Server's 2100-parameter ceiling.
    if getattr(c, "dialect", None) == "postgresql":
        # PostgreSQL's compatibility JSON_VALUE expands a safe cast into many
        # parses of a large ResultMetadata document. Select the last accepted
        # generation first, then inspect that one document per conversation.
        sql = (
            "WITH base AS MATERIALIZED (SELECT DISTINCT ON (m.ConversationId) m.ConversationId,op.ResultMetadata "
            "FROM crm.Message m JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
            "AND r.InstitutionId=? AND r.ActorKind='bot' JOIN crm_channels2.SendJob j "
            "ON j.QueueId=r.QueueId AND j.InstitutionId=r.InstitutionId AND j.MessageId=m.MessageId "
            "AND j.State IN('accepted','sent','delivered','read') JOIN crm_channels2.ProviderOperation op "
            "ON op.OperationId=CASE WHEN pg_input_is_valid(j.Payload::jsonb->>'automationId','uuid') "
            "THEN (j.Payload::jsonb->>'automationId')::uuid END "
            "AND op.InstitutionId=j.InstitutionId AND op.IntegrationId=j.IntegrationId "
            "WHERE m.Direction='outgoing' AND op.Action='whatsapp_gemini_intro' "
            "AND op.ActorRef='system:gemini-whatsapp' AND op.Status='confirmed' "
            "ORDER BY m.ConversationId,m.Sequence DESC,op.OperationId DESC) "
            "SELECT v.ConversationId FROM crm.Conversation v "
            "LEFT JOIN crm_agents.Assignment ma ON ma.ConversationId=v.ConversationId "
            "LEFT JOIN crm_inbox.Assignment ia ON ia.ConversationId=v.ConversationId "
            "LEFT JOIN base latest ON latest.ConversationId=v.ConversationId "
            "WHERE (ma.Mode='manual' AND ia.AiAgentId=?) OR "
            "((ma.Mode IS NULL OR ma.Mode<>'manual') "
            "AND lower(latest.ResultMetadata::jsonb#>>'{modelBinding,agent}')=?)"
        )
    else:
        sql = (
        "WITH base AS (SELECT e.ConversationId,e.AgentId,"
        "ROW_NUMBER() OVER(PARTITION BY e.ConversationId ORDER BY e.Sequence DESC,e.RequestId DESC) AS rn "
        "FROM (" + executions() + ") e) SELECT v.ConversationId FROM crm.Conversation v "
        "LEFT JOIN crm_agents.Assignment ma ON ma.ConversationId=v.ConversationId "
        "LEFT JOIN crm_inbox.Assignment ia ON ia.ConversationId=v.ConversationId "
        "LEFT JOIN base latest ON latest.ConversationId=v.ConversationId AND latest.rn=1 "
        "WHERE (ma.Mode='manual' AND ia.AiAgentId=?) OR "
        "((ma.Mode IS NULL OR ma.Mode<>'manual') AND latest.AgentId=?)"
        )
    matches = db.rows(c, sql, db.institution(settings), agent, agent)
    ids = sorted({str(row["ConversationId"]).lower() for row in matches})
    return (
        "v.ConversationId IN(SELECT CONVERT(uniqueidentifier,value) FROM OPENJSON(?))",
        json.dumps(ids),
    )


def executions():
    # Follow the indexed outgoing message -> queue -> operation relationship.
    # Do not search every operation's JSON conversation field for each page.
    # Only an actual accepted reply supplies historical attribution; a draft or
    # an empty handoff is not an agent currently answering the conversation.
    return (
        "SELECT m.ConversationId,TRY_CONVERT(uniqueidentifier,JSON_VALUE(op.ResultMetadata,'$.modelBinding.agent')) AS AgentId,"
        "m.CreatedAt,m.Sequence,op.OperationId AS RequestId FROM crm.Message m "
        "JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId AND r.InstitutionId=? AND r.ActorKind='bot' "
        "JOIN crm_channels2.SendJob j ON j.QueueId=r.QueueId AND j.InstitutionId=r.InstitutionId "
        "AND j.MessageId=m.MessageId AND j.State IN('accepted','sent','delivered','read') "
        "JOIN crm_channels2.ProviderOperation op ON op.OperationId=TRY_CONVERT(uniqueidentifier,JSON_VALUE(j.Payload,'$.automationId')) "
        "AND op.InstitutionId=j.InstitutionId "
        "AND op.IntegrationId=j.IntegrationId WHERE m.Direction='outgoing' "
        "AND op.Action='whatsapp_gemini_intro' AND op.ActorRef='system:gemini-whatsapp' AND op.Status='confirmed'"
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
        "LEFT JOIN crm_inbox.Assignment ia ON ia.ConversationId=v.ConversationId OUTER APPLY (SELECT TOP(1) "
        "latest.AgentId,latest.CreatedAt FROM (" + executions() + ") latest "
        "WHERE latest.ConversationId=v.ConversationId ORDER BY latest.Sequence DESC,latest.RequestId DESC) e "
        "WHERE v.ConversationId IN(" + ",".join("?" for _ in items) + ")",
        db.institution(settings), *[v["conversationId"] for v in items])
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
