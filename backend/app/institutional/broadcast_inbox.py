"""Keep unanswered campaign outreach in campaigns until a real inbound exists."""

BROADCAST_PENDING = (
    "(EXISTS(SELECT 1 FROM crm.Message bm "
    "JOIN crm_channels2.SendJob bq ON bq.MessageId=bm.MessageId "
    "JOIN crm_broadcast7.Attempt ba ON ba.InstitutionId=bq.InstitutionId "
    "AND ba.QueueId=bq.QueueId "
    "WHERE bm.ConversationId=v.ConversationId AND bm.Direction='outgoing') "
    "AND NOT EXISTS(SELECT 1 FROM crm.Message bi "
    "WHERE bi.ConversationId=v.ConversationId AND bi.Direction='incoming'))"
)

# Only durable campaign links establish outreach origin. A greeting, program
# name, delivery receipt, or provider echo is never evidence of a customer reply.
_REMARKETING_START = (
    " FROM crm.Message bm JOIN crm_channels2.SendJob bq ON bq.MessageId=bm.MessageId "
    "WHERE bm.ConversationId=v.ConversationId AND bm.Direction='outgoing' AND ("
    "EXISTS(SELECT 1 FROM crm_broadcast7.Attempt ba WHERE ba.InstitutionId=bq.InstitutionId "
    "AND ba.QueueId=bq.QueueId)"
)
_CRM_SOURCE = (
    " OR EXISTS(SELECT 1 FROM crm_campaign8.Event ce "
    "WHERE ce.InstitutionId=bq.InstitutionId AND ce.Kind='native_chat' "
    "AND JSON_VALUE(ce.Document,'$.queue_id')=LOWER(CONVERT(varchar(36),bq.QueueId)))"
)
REMARKETING_SOURCE = _REMARKETING_START + _CRM_SOURCE + ")"
REMARKETING_ORIGIN = "EXISTS(SELECT 1" + REMARKETING_SOURCE + ")"
# Only a later incoming message answers this specific campaign.
_UNANSWERED = (
    " AND NOT EXISTS(SELECT 1 FROM crm.Message reply WHERE reply.ConversationId=bm.ConversationId "
    "AND reply.Direction='incoming' AND reply.Sequence>bm.Sequence)"
)
REMARKETING_PENDING = "EXISTS(SELECT 1" + REMARKETING_SOURCE + _UNANSWERED + ")"


def _postgres_remarketing_view(campaigns, unanswered):
    # Collect eligible message IDs once. A correlated OR would scan the
    # native campaign events repeatedly during both the count and the page.
    messages = (
        "SELECT bq.MessageId FROM crm_channels2.SendJob bq "
        "JOIN crm_broadcast7.Attempt ba ON ba.InstitutionId=bq.InstitutionId AND ba.QueueId=bq.QueueId"
    )
    if campaigns:
        messages += (
            " UNION ALL SELECT bq.MessageId FROM crm_channels2.SendJob bq "
            "JOIN crm_campaign8.Event ce ON ce.InstitutionId=bq.InstitutionId "
            "AND JSON_VALUE(ce.Document,'$.queue_id')=LOWER(CONVERT(varchar(36),bq.QueueId)) "
            "WHERE ce.Kind='native_chat'"
        )
    return (
        "v.ConversationId IN (SELECT bm.ConversationId FROM crm.Message bm "
        "WHERE bm.Direction='outgoing' AND bm.MessageId IN (" + messages + ")" + unanswered + ")"
    )


def remarketing_view(queue, *, campaigns=True, postgres=False):
    if queue not in {"remarketing_pending", "remarketing_origin"}:
        return None
    unanswered = _UNANSWERED if queue == "remarketing_pending" else ""
    if postgres:
        return _postgres_remarketing_view(campaigns, unanswered)
    source = _REMARKETING_START + (_CRM_SOURCE if campaigns else "") + ")"
    return "EXISTS(SELECT 1" + source + unanswered + ")"
