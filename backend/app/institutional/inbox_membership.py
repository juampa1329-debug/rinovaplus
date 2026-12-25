"""Read comment/broadcast membership once per authorized listing snapshot."""
import json

from app.institutional.db import uid


COMMENT_ORIGINS = (
    "SELECT DISTINCT om.ConversationId FROM crm.Message om "
    "JOIN crm_channels2.ExternalMessage ox ON ox.MessageId=om.MessageId "
    "JOIN crm_channels2.Integration oi ON oi.InstitutionId=ox.InstitutionId "
    "AND oi.IntegrationId=ox.IntegrationId "
    "WHERE oi.Channel IN('messenger','instagram') "
    "AND (JSON_VALUE(ox.Payload,'$.private_queue_id') IS NOT NULL "
    "OR (JSON_VALUE(ox.Payload,'$.comment_source.authority')='cbn-comment-private-v1' "
    "AND NOT (JSON_VALUE(ox.Payload,'$.comment_source.comment_id') LIKE 'private:%')) "
    "OR (om.Direction='outgoing' AND JSON_VALUE(ox.Payload,'$.meta_outgoing')='true' "
    "AND om.Body LIKE '%Gracias por comentar nuestro video de PRE-ICFES CBN.%'))"
)
# PostgreSQL only: subtract inbound conversations once, not one index probe
# per attempt. EXCEPT also collapses retries and repeated sends to the same chat.
BROADCASTS_PENDING = (
    "SELECT bm.ConversationId FROM crm.Message bm "
    "JOIN crm_channels2.SendJob bq ON bq.MessageId=bm.MessageId "
    "JOIN crm_broadcast7.Attempt ba ON ba.InstitutionId=bq.InstitutionId AND ba.QueueId=bq.QueueId "
    "WHERE bm.Direction='outgoing' "
    "EXCEPT SELECT bi.ConversationId FROM crm.Message bi WHERE bi.Direction='incoming'"
)


def filters(c, queue):
    # These are the exact existing origin predicates, including their joins.
    # Do not infer inbound activity from a send, receipt, reaction or program.
    comment = COMMENT_ORIGINS
    if queue != "comment_origin":
        comment = ("WITH base AS MATERIALIZED (" + comment + ") SELECT ConversationId FROM base "
            "WHERE NOT EXISTS(SELECT 1 FROM crm.Message incoming "
            "WHERE incoming.ConversationId=base.ConversationId AND incoming.Direction='incoming')")
    memberships = []
    for query in (comment, BROADCASTS_PENDING):
        memberships.append(json.dumps(list(dict.fromkeys(uid(str(v[0])) for v in c.execute(query).fetchall()))))
    operator = "IN" if queue in {"comment_origin", "comment_pending"} else "NOT IN"
    return [
        "v.ConversationId " + operator + "(SELECT CONVERT(uniqueidentifier,value) FROM OPENJSON(?))",
        "v.ConversationId NOT IN(SELECT CONVERT(uniqueidentifier,value) FROM OPENJSON(?))",
    ], memberships
