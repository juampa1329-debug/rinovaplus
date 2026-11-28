"""Bounded receipt discovery and delivery-based campaign follow-up evidence."""

import json
from datetime import timedelta

from app.institutional.db import institution, rows, one
from app.institutional.campaign_models import now

BATCH = 24


def campaign_origin(doc):
    return doc.get("followup_origin", "conversation") == "delivered_campaign"


def needs_inbound(doc):
    return doc.get("followup_only", False) and not campaign_origin(doc)


def delivery_sql():
    # The original campaign must really exist, not a synthetic flow campaign.
    # Recipient snapshots bind the program that was actually offered.
    return (
        "AND EXISTS(SELECT 1 FROM crm_broadcast7.Attempt a "
        "JOIN crm_broadcast7.Recipient r ON r.InstitutionId=a.InstitutionId AND r.RecipientId=a.RecipientId "
        "JOIN crm_broadcast7.Campaign b ON b.InstitutionId=r.InstitutionId AND b.CampaignId=r.CampaignId "
        "WHERE a.InstitutionId=q.InstitutionId AND a.QueueId=q.QueueId "
        "AND r.IdentityId=q.IdentityId AND b.IntegrationId=q.IntegrationId "
        "AND JSON_VALUE(b.Document,'$.flow_id') IS NULL "
        "AND JSON_VALUE(r.Snapshot,'$.audience_profile.program')=p.Program "
        "AND NOT EXISTS(SELECT 1 FROM crm_campaign8.Step fs WHERE fs.InstitutionId=b.InstitutionId AND fs.NativeCampaignId=b.CampaignId)) "
    )


def reply_sql():
    # A reply through a verified sibling identity also ends this person's silence.
    return (
        "AND NOT EXISTS(SELECT 1 FROM crm_channels2.ExternalIdentity ri "
        "LEFT JOIN crm_workspace.Merge rg ON rg.SourceContactId=ri.ContactId AND rg.Active=1 "
        "JOIN crm_channels2.MessageRoute ir ON ir.InstitutionId=ri.InstitutionId AND ir.IdentityId=ri.IdentityId "
        "JOIN crm.Message im ON im.MessageId=ir.MessageId "
        "WHERE ri.InstitutionId=q.InstitutionId AND ri.IntegrationId=q.IntegrationId "
        "AND COALESCE(rg.TargetContactId,ri.ContactId)=p.ContactId "
        "AND ir.ActorKind='external' AND im.Direction='incoming' AND im.CreatedAt>=q.CreatedAt) "
    )


def eligible_job(c, s, doc, trigger, ids, *, identity=None):
    """Read only exact, bounded jobs; never aggregate the entire receipt history."""
    if not ids:
        return None
    if len(ids) > BATCH:
        raise ValueError("campaign_inactivity_batch_limit")
    from app.institutional.campaign_replacement import silence

    statuses = "'delivered','read'" if campaign_origin(doc) else "'sent','delivered','read'"
    query = (
        "WITH base AS " + ("MATERIALIZED " if getattr(s, "postgres_profile", False) else "") + "("
        "SELECT q.* FROM crm_channels2.SendJob q WHERE q.InstitutionId=? AND q.IntegrationId=? "
        "AND q.QueueId IN(SELECT CONVERT(uniqueidentifier,value) FROM OPENJSON(?))) "
        "SELECT q.QueueId,q.IdentityId,q.CreatedAt,MIN(receipt.CreatedAt) AS ObservedAt "
        "FROM base q JOIN crm_channels2.ExternalIdentity i ON i.InstitutionId=q.InstitutionId AND i.IdentityId=q.IdentityId "
        "LEFT JOIN crm_workspace.Merge g ON g.SourceContactId=i.ContactId AND g.Active=1 "
        "JOIN crm.Contact p ON p.ContactId=COALESCE(g.TargetContactId,i.ContactId) "
        "JOIN crm_channels2.WebhookEvent receipt ON receipt.InstitutionId=q.InstitutionId "
        "AND receipt.IntegrationId=q.IntegrationId AND receipt.ProviderEventId COLLATE Latin1_General_100_BIN2=q.ExternalId "
        "AND receipt.Kind='status' AND receipt.Status='processed' AND JSON_VALUE(receipt.Payload,'$.text') IN(" + statuses + ") "
        "WHERE q.State IN(" + statuses + ") "
        "AND (i.LastIncomingAt IS NULL OR i.LastIncomingAt<=DATEADD(minute,?,SYSUTCDATETIME())) "
        + ("AND i.LastIncomingAt IS NOT NULL AND EXISTS(SELECT 1 FROM crm_channels2.MessageRoute inbound "
           "JOIN crm.Message received ON received.MessageId=inbound.MessageId WHERE inbound.InstitutionId=q.InstitutionId "
           "AND inbound.IntegrationId=q.IntegrationId AND inbound.IdentityId=q.IdentityId "
           "AND inbound.ActorKind='external' AND received.Direction='incoming' AND received.CreatedAt<=q.CreatedAt) " if needs_inbound(doc) else "")
        + (delivery_sql() + reply_sql() if campaign_origin(doc) else "")
        + ("AND q.IdentityId=? " if identity else "")
        + "AND NOT EXISTS(SELECT 1 FROM crm_channels2.SendJob newer JOIN crm.Message later ON later.MessageId=newer.MessageId "
        "JOIN crm.Message anchor ON anchor.MessageId=q.MessageId WHERE newer.InstitutionId=q.InstitutionId "
        "AND newer.IntegrationId=q.IntegrationId AND newer.IdentityId=q.IdentityId AND later.ConversationId=anchor.ConversationId "
        "AND later.Sequence>anchor.Sequence AND newer.State IN('queued','sending','uncertain','accepted','sent','delivered','read')) "
        "AND NOT EXISTS(SELECT 1 FROM crm_campaign8.Event link WHERE link.InstitutionId=q.InstitutionId "
        "AND link.Kind='native_chat' AND JSON_VALUE(link.Document,'$.queue_id')=LOWER(CONVERT(varchar(36),q.QueueId))) "
        "AND NOT EXISTS(SELECT 1 FROM crm_broadcast7.Attempt a JOIN crm_broadcast7.Recipient r "
        "ON r.InstitutionId=a.InstitutionId AND r.RecipientId=a.RecipientId JOIN crm_campaign8.Step step "
        "ON step.InstitutionId=r.InstitutionId AND step.NativeCampaignId=r.CampaignId "
        "WHERE a.InstitutionId=q.InstitutionId AND a.QueueId=q.QueueId) "
        "AND NOT EXISTS(SELECT 1 FROM crm_campaign8.Event e WHERE e.InstitutionId=q.InstitutionId AND e.Kind='signal' AND (e.RecordId=? "
        + ("OR EXISTS(SELECT 1 FROM crm_campaign8.Record t JOIN crm_campaign8.Record f ON f.InstitutionId=t.InstitutionId "
           "AND LOWER(CONVERT(varchar(36),f.RecordId))=JSON_VALUE(t.Document,'$.flow_id') WHERE t.InstitutionId=e.InstitutionId "
           "AND t.RecordId=e.RecordId AND t.Kind='trigger' AND JSON_VALUE(f.Document,'$.integration_id')=LOWER(CONVERT(varchar(36),q.IntegrationId)) "
           "AND JSON_VALUE(f.Document,'$.followup_only')='true' AND JSON_VALUE(f.Document,'$.exit_on_response')='true' "
           "AND JSON_VALUE(f.Document,'$.entry_conditions.followup_states[0]') IS NULL) " if silence(doc) else "")
        + ") AND JSON_VALUE(e.Document,'$.inactivity_queue_id')=LOWER(CONVERT(varchar(36),q.QueueId))) "
        "GROUP BY q.QueueId,q.IdentityId,q.CreatedAt,i.LastIncomingAt HAVING MIN(receipt.CreatedAt)<=DATEADD(minute,?,SYSUTCDATETIME()) "
        "AND (i.LastIncomingAt IS NULL OR i.LastIncomingAt<=MIN(receipt.CreatedAt)) ORDER BY q.CreatedAt,q.QueueId OFFSET 0 ROWS FETCH NEXT 1 ROWS ONLY"
    )
    return one(c, query, institution(s), doc["integration_id"], json.dumps([str(x) for x in ids]),
               -trigger["idle_minutes"], *((identity,) if identity else ()), trigger["RecordId"], -trigger["idle_minutes"])


def frontier(c, s, doc, after=None):
    """Keyset scan; wrap to revisit late receipts. Cursor carries no authority."""
    conditions = doc.get("entry_conditions", {})
    args = [institution(s), doc["integration_id"]]
    sql = (
        "SELECT TOP(24) q.QueueId,q.CreatedAt FROM crm_channels2.SendJob q "
        "JOIN crm_channels2.ExternalIdentity i ON i.InstitutionId=q.InstitutionId AND i.IdentityId=q.IdentityId "
        "LEFT JOIN crm_workspace.Merge g ON g.SourceContactId=i.ContactId AND g.Active=1 "
        "JOIN crm.Contact p ON p.ContactId=COALESCE(g.TargetContactId,i.ContactId) "
        "WHERE q.InstitutionId=? AND q.IntegrationId=? AND q.State IN('sent','delivered','read') "
    )
    for key, positive in (("program_ids", True), ("excluded_program_ids", False)):
        if conditions.get(key):
            sql += "AND p.ProgramId " + ("IN" if positive else "NOT IN") + "(SELECT TRY_CONVERT(int,value) FROM OPENJSON(?)) "
            args.append(json.dumps(conditions[key]))
    if campaign_origin(doc):
        sql += "AND q.State IN('delivered','read') " + delivery_sql()
    if after:
        sql += "AND (q.CreatedAt>? OR (q.CreatedAt=? AND q.QueueId>?)) "
        args.extend([after[0], after[0], after[1]])
    sql += "ORDER BY q.CreatedAt,q.QueueId"
    return rows(c, sql, *args)


def anchor(c, s, doc, p, queue_id=None):
    """Frozen original delivery, rechecked at enrollment and immediately before send."""
    sql = (
        "SELECT TOP(1) q.QueueId,MIN(receipt.CreatedAt) AS ObservedAt "
        "FROM crm_channels2.SendJob q JOIN crm_channels2.ExternalIdentity i ON i.InstitutionId=q.InstitutionId AND i.IdentityId=q.IdentityId "
        "LEFT JOIN crm_workspace.Merge g ON g.SourceContactId=i.ContactId AND g.Active=1 "
        "JOIN crm.Contact p ON p.ContactId=COALESCE(g.TargetContactId,i.ContactId) "
        "JOIN crm_channels2.WebhookEvent receipt ON receipt.InstitutionId=q.InstitutionId AND receipt.IntegrationId=q.IntegrationId "
        "AND receipt.ProviderEventId COLLATE Latin1_General_100_BIN2=q.ExternalId AND receipt.Kind='status' "
        "AND receipt.Status='processed' AND JSON_VALUE(receipt.Payload,'$.text') IN('delivered','read') "
        "WHERE q.InstitutionId=? AND q.IntegrationId=? AND q.IdentityId=? AND q.State IN('delivered','read') "
        + ("AND q.QueueId=? " if queue_id else "") + delivery_sql() + reply_sql()
        + "GROUP BY q.QueueId,q.CreatedAt ORDER BY q.CreatedAt DESC,q.QueueId DESC"
    )
    return one(c, sql, institution(s), doc["integration_id"], p["IdentityId"], *((queue_id,) if queue_id else ()))


def entry_phase(observed_at, moment=None):
    moment = moment or now()
    hours = (moment - observed_at).total_seconds() / 3600
    index = 4 if hours >= 60 else 2 if hours >= 36 else 0
    return index, max(moment, observed_at + timedelta(hours={0: 8, 2: 36, 4: 60}[index]))


def absolute_wait(run, step_index):
    context = json.loads(run["Context"])
    if context.get("source_delivered_at") and step_index in (1, 3):
        from datetime import datetime
        stamp = datetime.fromisoformat(context["source_delivered_at"])
        return stamp + timedelta(hours=36 if step_index == 1 else 60)
    return None
