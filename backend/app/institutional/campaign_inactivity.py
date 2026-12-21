"""Bounded receipt discovery and delivery-based campaign follow-up evidence."""

import json
from datetime import timedelta

from app.institutional.db import institution, rows, one
from app.institutional.campaign_models import now

BATCH = 24


def catalog_programs(c, s):
    return rows(c, "SELECT cp.ProgramId,cp.Name,cfg.Document AS Profile FROM crm_agents5.Program cp "
                "LEFT JOIN crm_access.Setting cfg ON cfg.InstitutionId=cp.InstitutionId "
                "AND cfg.Section=CONCAT('program-commercial-',cp.ProgramId) "
                "WHERE cp.InstitutionId=? AND cp.Active=1", institution(s))


def labels(program):
    import re
    profile = json.loads(program.get("Profile") or "{}")
    return [program["Name"], *[v.strip() for v in re.split(r"[,;|\n]", profile.get("aliases", "")) if v.strip()]]


def program_args(c, s, ids):
    return (json.dumps(ids), json.dumps(sorted({label.lower() for program in catalog_programs(c, s)
                                               if program["ProgramId"] in ids for label in labels(program)})))


def program_clause():
    # Imported interests are declarations, not academic bindings. Only an exact
    # catalog name may extend the bounded scan; ambiguity is rejected below.
    return ("(p.ProgramId IN(SELECT TRY_CONVERT(int,value) FROM OPENJSON(?)) OR "
            "(p.ProgramId IS NULL AND LOWER(p.Interests) IN(SELECT value FROM OPENJSON(?)))) ")


def project_program(c, s, doc, p):
    """Ephemeral routing projection; never writes a CRM/academic binding."""
    if not doc.get("followup_only") or p.get("ProgramId") is not None or not p.get("Interests"):
        return
    from app.institutional.broadcast_audience import normalized
    declared = normalized(p["Interests"])
    values = catalog_programs(c, s)
    matching = [v for v in values if declared in {normalized(label) for label in labels(v)}]
    names = {normalized(v["Name"]) for v in matching}
    allowed = set(doc.get("entry_conditions", {}).get("program_ids", []))
    chosen = [v for v in matching if not allowed or v["ProgramId"] in allowed]
    if len(names) == 1 and chosen:
        p["ProgramId"] = min(v["ProgramId"] for v in chosen)
        p["Program"] = chosen[0]["Name"]
        p["DeclaredFollowupProgram"] = True
        p["DeclaredFollowupLabels"] = sorted({label for v in chosen for label in labels(v)})


def offered_program(p, result):
    if not result:
        return False
    from app.institutional.broadcast_audience import normalized
    profile = json.loads(result.get("SourceSnapshot") or "{}")
    expected = normalized(p.get("Program") or "")
    if not expected:
        return False
    if normalized(profile.get("audience_profile", {}).get("program", "")) == expected:
        return True
    # Historical imported campaigns had no academic Program in their chart
    # snapshot. Bind a clear current declaration to the immutable sent body.
    import re
    return bool(p.get("DeclaredFollowupProgram") and any(re.search(
        r"(?<!\w)" + re.escape(normalized(label)) + r"(?!\w)", normalized(profile.get("body", "")))
        for label in p.get("DeclaredFollowupLabels", [expected])))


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
        "AND COALESCE(JSON_VALUE(b.Document,'$.purpose'),'promotion')<>'interest_selection' "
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
    from app.institutional.campaign_sources import account_scope, account_match_sql
    account_sql, account_arg = account_scope(doc)

    statuses = "'delivered','read'" if campaign_origin(doc) else "'sent','delivered','read'"
    postgres = getattr(s, "postgres_profile", False)
    receipt_join = (
        "JOIN crm_channels2.WebhookEvent receipt ON receipt.InstitutionId=q.InstitutionId "
        "AND receipt.IntegrationId=q.IntegrationId AND receipt.ProviderEventId COLLATE Latin1_General_100_BIN2=q.ExternalId "
        "AND receipt.Kind='status' AND receipt.Status='processed' AND JSON_VALUE(receipt.Payload,'$.text') IN(" + statuses + ") "
    )
    # Aggregate only these <=24 jobs' authentic receipts before evaluating the
    # reply/newer-send/signal fences. Otherwise the PostgreSQL plan can repeat
    # those fences once per status receipt. The writer uses the same checks.
    observed = "observed.ObservedAt" if postgres else "MIN(receipt.CreatedAt)"
    query = (
        "WITH base AS " + ("MATERIALIZED " if postgres else "") + "("
        "SELECT q.* FROM crm_channels2.SendJob q WHERE q.InstitutionId=? "
        "AND " + account_sql +
        "AND q.QueueId IN(SELECT CONVERT(uniqueidentifier,value) FROM OPENJSON(?))) "
        + (",observed AS MATERIALIZED (SELECT q.QueueId,MIN(receipt.CreatedAt) AS ObservedAt FROM base q "
           + receipt_join + "GROUP BY q.QueueId) " if postgres else "")
        + "SELECT q.QueueId,q.IdentityId,q.CreatedAt," + observed + " AS ObservedAt "
        "FROM base q JOIN crm_channels2.ExternalIdentity i ON i.InstitutionId=q.InstitutionId AND i.IdentityId=q.IdentityId "
        "LEFT JOIN crm_workspace.Merge g ON g.SourceContactId=i.ContactId AND g.Active=1 "
        "JOIN crm.Contact p ON p.ContactId=COALESCE(g.TargetContactId,i.ContactId) "
        + ("JOIN observed ON observed.QueueId=q.QueueId " if postgres else receipt_join)
        + "WHERE q.State IN(" + statuses + ") "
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
           "AND t.RecordId=e.RecordId AND t.Kind='trigger' AND " + account_match_sql() + " "
           "AND JSON_VALUE(f.Document,'$.followup_only')='true' AND JSON_VALUE(f.Document,'$.exit_on_response')='true' "
           "AND JSON_VALUE(f.Document,'$.entry_conditions.followup_states[0]') IS NULL) " if silence(doc) else "")
        + ") AND JSON_VALUE(e.Document,'$.inactivity_queue_id')=LOWER(CONVERT(varchar(36),q.QueueId))) "
        + ("AND " if postgres else "GROUP BY q.QueueId,q.IdentityId,q.CreatedAt,i.LastIncomingAt HAVING ")
        + observed + "<=DATEADD(minute,?,SYSUTCDATETIME()) "
        "AND (i.LastIncomingAt IS NULL OR i.LastIncomingAt<=" + observed + ") ORDER BY q.CreatedAt,q.QueueId OFFSET 0 ROWS FETCH NEXT 1 ROWS ONLY"
    )
    return one(c, query, institution(s), account_arg, json.dumps([str(x) for x in ids]),
               -trigger["idle_minutes"], *((identity,) if identity else ()), trigger["RecordId"], -trigger["idle_minutes"])


def frontier(c, s, doc, after=None):
    """Keyset scan; wrap to revisit late receipts. Cursor carries no authority."""
    conditions = doc.get("entry_conditions", {})
    from app.institutional.campaign_sources import account_scope
    account_sql, account_arg = account_scope(doc)
    args = [institution(s), account_arg]
    postgres = bool(getattr(s, "postgres_profile", False) and after)
    scope = ("WHERE q.InstitutionId=? AND " + account_sql +
             "AND q.State IN('sent','delivered','read') ")
    keyset = "AND (q.CreatedAt>? OR (q.CreatedAt=? AND q.QueueId>?)) " if after else ""
    # Only cursor pages had this measured regression; keep the first-page plan.
    # Preserve every qualifying candidate (no early TOP), without repeating the
    # send-history range for each identity in the PostgreSQL join plan.
    prefix = ""
    if postgres:
        prefix = ("WITH base AS MATERIALIZED (SELECT q.InstitutionId,q.IntegrationId,q.QueueId,"
                  "q.IdentityId,q.State,q.CreatedAt FROM crm_channels2.SendJob q " + scope + keyset + ") ")
        if after:
            args.extend([after[0], after[0], after[1]])
    sql = (
        prefix + ("SELECT " if postgres else "SELECT TOP(24) ")
        + "q.QueueId,q.CreatedAt FROM " + ("base" if postgres else "crm_channels2.SendJob") + " q "
        "JOIN crm_channels2.ExternalIdentity i ON i.InstitutionId=q.InstitutionId AND i.IdentityId=q.IdentityId "
        "LEFT JOIN crm_workspace.Merge g ON g.SourceContactId=i.ContactId AND g.Active=1 "
        "JOIN crm.Contact p ON p.ContactId=COALESCE(g.TargetContactId,i.ContactId) "
        + ("WHERE 1=1 " if postgres else scope)
    )
    for key, positive in (("program_ids", True), ("excluded_program_ids", False)):
        if conditions.get(key):
            if positive and doc.get("followup_only"):
                sql += "AND " + program_clause()
                args.extend(program_args(c, s, conditions[key]))
            else:
                sql += "AND " + ("(" if not positive and doc.get("followup_only") else "")
                sql += "p.ProgramId " + ("IN" if positive else "NOT IN") + "(SELECT TRY_CONVERT(int,value) FROM OPENJSON(?))"
                sql += " OR p.ProgramId IS NULL) " if not positive and doc.get("followup_only") else " "
                args.append(json.dumps(conditions[key]))
    if campaign_origin(doc):
        # Do not spend one worker round per historical expired/handed-off job.
        # These are only early rejection checks; reasons() remains authoritative
        # and re-reads consent correction, optout, progress and control at write.
        sql += (
            "AND q.State IN('delivered','read') "
            "AND EXISTS(SELECT 1 FROM crm.Conversation cv WHERE cv.ConversationId=i.ConversationId "
            "AND cv.ContactId=i.ContactId AND cv.ControlMode='ai' AND cv.State<>'closed') "
            "AND EXISTS(SELECT 1 FROM crm_broadcast7.Consent cg WHERE cg.InstitutionId=i.InstitutionId "
            "AND cg.IdentityId=i.IdentityId AND cg.IntegrationId=i.IntegrationId "
            "AND cg.State='granted' AND cg.ExpiresAt>SYSUTCDATETIME() "
            "AND NOT EXISTS(SELECT 1 FROM crm_broadcast7.Consent newer_grant "
            "WHERE newer_grant.InstitutionId=cg.InstitutionId AND newer_grant.IdentityId=cg.IdentityId "
            "AND newer_grant.VersionNo>cg.VersionNo)) "
        ) + delivery_sql()
    if after and not postgres:
        sql += keyset
        args.extend([after[0], after[0], after[1]])
    sql += "ORDER BY q.CreatedAt,q.QueueId"
    if postgres:
        sql += " OFFSET 0 ROWS FETCH NEXT 24 ROWS ONLY"
    return rows(c, sql, *args)


def anchor(c, s, doc, p, queue_id=None):
    """Frozen original delivery, rechecked at enrollment and immediately before send."""
    sql = (
        "SELECT TOP(1) q.QueueId,MIN(receipt.CreatedAt) AS ObservedAt,MAX(source.Snapshot) AS SourceSnapshot "
        "FROM crm_channels2.SendJob q JOIN crm_channels2.ExternalIdentity i ON i.InstitutionId=q.InstitutionId AND i.IdentityId=q.IdentityId "
        "LEFT JOIN crm_workspace.Merge g ON g.SourceContactId=i.ContactId AND g.Active=1 "
        "JOIN crm.Contact p ON p.ContactId=COALESCE(g.TargetContactId,i.ContactId) "
        "JOIN crm_channels2.WebhookEvent receipt ON receipt.InstitutionId=q.InstitutionId AND receipt.IntegrationId=q.IntegrationId "
        "AND receipt.ProviderEventId COLLATE Latin1_General_100_BIN2=q.ExternalId AND receipt.Kind='status' "
        "AND receipt.Status='processed' AND JSON_VALUE(receipt.Payload,'$.text') IN('delivered','read') "
        "JOIN crm_broadcast7.Attempt sa ON sa.InstitutionId=q.InstitutionId AND sa.QueueId=q.QueueId "
        "JOIN crm_broadcast7.Recipient source ON source.InstitutionId=sa.InstitutionId AND source.RecipientId=sa.RecipientId "
        "WHERE q.InstitutionId=? AND q.IntegrationId=? AND q.IdentityId=? AND q.State IN('delivered','read') "
        + ("AND q.QueueId=? " if queue_id else "") + delivery_sql() + reply_sql()
        + "GROUP BY q.QueueId,q.CreatedAt ORDER BY q.CreatedAt DESC,q.QueueId DESC"
    )
    result = one(c, sql, institution(s), doc["integration_id"], p["IdentityId"], *((queue_id,) if queue_id else ()))
    return result if offered_program(p, result) else None


def entry_phase(observed_at, moment=None):
    moment = moment or now()
    hours = (moment - observed_at).total_seconds() / 3600
    index = 4 if hours >= 60 else 2 if hours >= 36 else 0
    return index, max(moment, observed_at + timedelta(hours={0: 8, 2: 36, 4: 60}[index]))


def absolute_wait(run, step_index):
    context = json.loads(run["Context"])
    if step_index == 3 and context.get("recovery_original_closure_at"):
        from datetime import datetime
        return datetime.fromisoformat(context["recovery_original_closure_at"])
    anchor_at = context.get("source_delivered_at") or context.get("source_outgoing_at")
    if anchor_at and step_index in (1, 3):
        from datetime import datetime
        stamp = datetime.fromisoformat(anchor_at)
        return stamp + timedelta(hours=36 if step_index == 1 else 60)
    return None
