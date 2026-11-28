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
REMARKETING_PENDING = (
    "EXISTS(SELECT 1" + REMARKETING_SOURCE
    + " AND NOT EXISTS(SELECT 1 FROM crm.Message reply WHERE reply.ConversationId=v.ConversationId "
    "AND reply.Direction='incoming' AND reply.Sequence>bm.Sequence))"
)


def remarketing_view(queue, *, campaigns=True):
    source = _REMARKETING_START + (_CRM_SOURCE if campaigns else "") + ")"
    if queue == "remarketing_pending":
        return ("EXISTS(SELECT 1" + source
                + " AND NOT EXISTS(SELECT 1 FROM crm.Message reply WHERE reply.ConversationId=v.ConversationId "
                "AND reply.Direction='incoming' AND reply.Sequence>bm.Sequence))")
    if queue == "remarketing_origin":
        return "EXISTS(SELECT 1" + source + ")"
    return None
