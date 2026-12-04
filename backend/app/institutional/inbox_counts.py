"""Global unread badges in one set read, preserving channel precedence."""


def unread_query(*, operational):
    # Scope remains all unread conversations, independent of the page/filter.
    # Rank after joining Integration: an orphan identity did not qualify in the
    # original scalar subquery either. Multiple identities never multiply counts.
    modern = (
        ",connected AS (SELECT ci.ConversationId,ca.Channel,"
        "ROW_NUMBER() OVER(PARTITION BY ci.ConversationId ORDER BY ci.IdentityId) AS position "
        "FROM base unread JOIN crm_channels2.ExternalIdentity ci ON ci.ConversationId=unread.ConversationId "
        "JOIN crm_channels2.Integration ca ON ca.InstitutionId=ci.InstitutionId AND ca.IntegrationId=ci.IntegrationId)"
        if operational else ""
    )
    channel = "COALESCE(" + ("connected.Channel," if operational else "") + "legacy.Channel,'local')"
    return (
        "WITH base AS MATERIALIZED (SELECT ConversationId FROM crm.Conversation WHERE Unread=1),"
        "legacy AS (SELECT i.ConversationId,i.Channel,"
        "ROW_NUMBER() OVER(PARTITION BY i.ConversationId ORDER BY i.IdentityId) AS position "
        "FROM base unread JOIN crm_channels.ExternalIdentity i ON i.ConversationId=unread.ConversationId)"
        + modern + " SELECT " + channel + " AS Channel,COUNT(*) FROM base unread "
        "LEFT JOIN legacy ON legacy.ConversationId=unread.ConversationId AND legacy.position=1 "
        + ("LEFT JOIN connected ON connected.ConversationId=unread.ConversationId AND connected.position=1 " if operational else "")
        + "GROUP BY " + channel
    )


def unread_counts(c, *, operational):
    return dict(c.execute(unread_query(operational=operational)).fetchall())
