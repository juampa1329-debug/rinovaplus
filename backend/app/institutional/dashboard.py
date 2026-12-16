"""Read-only operational aggregates; UTC storage, Bogotá calendar, no provider IO."""

import json
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, Query

from app.institutional.auth import authorize
from app.institutional.comment_threads import table
from app.institutional.db import institution
from app.institutional.policy import request_authority
from app.institutional.store import transaction

BOGOTA = timezone(timedelta(hours=-5))


def window(days, now=None):
    now = now or datetime.now(timezone.utc)
    today = now.astimezone(BOGOTA).replace(hour=0, minute=0, second=0, microsecond=0)
    start = today - timedelta(days=days - 1)
    return start.astimezone(timezone.utc), now.astimezone(timezone.utc)


def permitted(actions, enabled, action, module):
    return action in actions and enabled.get(module, False) is True


def followup_totals(c, settings, since, until, *, include_inbox):
    inst = institution(settings)
    tasks = table(settings, "crm_workspace.Task")
    totals = """SELECT count(*) FILTER (WHERE status='pending') AS pending,
        count(*) FILTER (WHERE status='pending' AND dueat<%s) AS overdue,
        count(*) FILTER (WHERE status='completed' AND updatedat BETWEEN %s AND %s) AS completed,
        count(*) FILTER (WHERE status='pending' AND dueat<%s AND userid IS NULL) AS overdue_unassigned"""
    fields = ("pending", "overdue", "completed", "overdue_unassigned")
    args = (until, since, until, until)
    if not include_inbox:
        counts = c.native(totals + f" FROM {tasks} WHERE institutionid=%s", *args, inst).fetchone()
        return dict(zip(fields, counts, strict=True))

    conversations = table(settings, "crm.Conversation")
    messages = table(settings, "crm.Message")
    routes = table(settings, "crm_channels2.MessageRoute")
    jobs = table(settings, "crm_channels2.SendJob")
    # Group by conversation before looking at messages. Each open task
    # contributes to exactly one group, even when a reply has several parts.
    query = f"""WITH selected_tasks AS MATERIALIZED (
        SELECT conversationid, userid, status, dueat, updatedat FROM {tasks}
        WHERE institutionid=%s AND status IN ('pending','completed')
      ), totals AS ({totals} FROM selected_tasks), open_threads AS (
        SELECT conversationid, count(*) AS task_count,
          count(*) FILTER (WHERE dueat<%s) AS overdue_count,
          count(*) FILTER (WHERE dueat<%s AND userid IS NULL) AS overdue_unassigned
        FROM selected_tasks WHERE status='pending' GROUP BY conversationid
      ), classified AS (
        SELECT opened.task_count, opened.overdue_count, opened.overdue_unassigned, CASE
          WHEN v.state='closed' THEN 'closed'
          WHEN incoming.sequence IS NULL THEN 'unverified'
          WHEN EXISTS (
            SELECT 1 FROM {messages} m JOIN {routes} r ON r.messageid=m.messageid AND r.institutionid=%s
            JOIN {jobs} q ON q.institutionid=r.institutionid AND q.queueid=r.queueid
            WHERE m.conversationid=opened.conversationid AND m.sequence>incoming.sequence
              AND m.direction='outgoing' AND q.externalid IS NOT NULL AND q.state IN ('sent','delivered','read')
              AND CASE WHEN pg_input_is_valid(q.payload::text,'jsonb') THEN
                COALESCE(q.payload::jsonb->>'origin','') NOT IN ('broadcast','campaign','marketing','remarketing')
                AND COALESCE(q.payload::jsonb->>'handoffNotice','false')<>'true'
              ELSE FALSE END
          ) THEN 'confirmed_reply'
          WHEN v.controlmode='human' THEN 'human_unanswered'
          WHEN incoming.createdat>=%s THEN 'recent_unanswered'
          ELSE 'older_unanswered' END AS category
        FROM open_threads opened LEFT JOIN {conversations} v ON v.conversationid=opened.conversationid
        LEFT JOIN LATERAL (
          SELECT m.sequence,m.createdat FROM {messages} m
          JOIN {routes} r ON r.messageid=m.messageid AND r.institutionid=%s AND r.actorkind='external'
          WHERE m.conversationid=opened.conversationid AND m.direction='incoming'
            AND m.body NOT IN ('[reaction]','[revoke]')
          ORDER BY m.sequence DESC LIMIT 1
        ) incoming ON TRUE
      ), grouped AS (
        SELECT category, sum(task_count) AS active, sum(overdue_count) AS due,
          sum(overdue_unassigned) AS unassigned,
          category IN ('human_unanswered','recent_unanswered','older_unanswered') AS unanswered
        FROM classified GROUP BY category
      ) SELECT totals.*, breakdown.* FROM totals CROSS JOIN (
        SELECT COALESCE(jsonb_object_agg(category,due),'{{}}'::jsonb) AS overdue_breakdown,
          COALESCE(sum(active) FILTER (WHERE category='confirmed_reply'),0)::bigint AS answered_pending,
          COALESCE(sum(due) FILTER (WHERE unanswered),0)::bigint AS overdue_attention,
          COALESCE(sum(unassigned) FILTER (WHERE unanswered),0)::bigint AS overdue_attention_unassigned,
          COALESCE(sum(active) FILTER (WHERE category IN ('closed','unverified')),0)::bigint AS review_pending
        FROM grouped
      ) breakdown"""
    counts = c.native(
        query, inst, *args, until, until, inst, until - timedelta(hours=24), inst,
    ).fetchone()
    return dict(zip((*fields, "overdue_breakdown", "answered_pending", "overdue_attention",
                     "overdue_attention_unassigned", "review_pending"), counts, strict=True))


def read(settings, days=7, now=None):
    start, end = window(days, now)
    # Native PG timestamps are UTC without a zone, as in the existing workspace.
    since, until = start.replace(tzinfo=None), end.replace(tzinfo=None)
    with transaction(settings, permission="self") as c:
        actor = authorize(c, settings, request_authority.get())
        actions = json.loads(actor["Actions"])
        document = c.execute("SELECT Document FROM crm_access.Setting WHERE InstitutionId=? AND Section='modules'", institution(settings)).fetchval()
        enabled = json.loads(document)["enabled"]
        if not enabled.get("overview", False):
            raise HTTPException(403, "module_disabled")
        result = {"generated_at": end.isoformat(), "start": start.isoformat(), "end": end.isoformat(), "timezone": "America/Bogota", "days": days, "inbox": None, "followups": None, "comments": None}
        can_read_inbox = permitted(actions, enabled, "inbox.read", "inbox")
        if can_read_inbox:
            messages = table(settings, "crm.Message")
            conversations = table(settings, "crm.Conversation")
            routes = table(settings, "crm_channels2.MessageRoute")
            jobs = table(settings, "crm_channels2.SendJob")
            identities = table(settings, "crm_channels2.ExternalIdentity")
            accounts = table(settings, "crm_channels2.Integration")
            # One row per persisted message. EXISTS avoids receipt/job fan-out;
            # queued/failed/uncertain outgoing messages never count as sent.
            base = f"""WITH activity AS (
              SELECT m.messageid,m.conversationid,m.direction,m.createdat,m.sequence,
                COALESCE((SELECT i.channel FROM {identities} x JOIN {accounts} i
                  ON i.institutionid=x.institutionid AND i.integrationid=x.integrationid
                  WHERE x.institutionid=%s AND x.conversationid=m.conversationid
                  ORDER BY x.identityid LIMIT 1),'local') channel,
                EXISTS(SELECT 1 FROM {jobs} q WHERE q.institutionid=%s
                  AND q.messageid=m.messageid AND q.externalid IS NOT NULL
                  AND q.state IN ('sent','delivered','read')) confirmed,
                EXISTS(SELECT 1 FROM {routes} r WHERE r.institutionid=%s
                  AND r.messageid=m.messageid AND r.actorkind='bot') ai
              FROM {messages} m WHERE m.createdat>=%s AND m.createdat<=%s
            ) """
            args = (institution(settings),) * 3 + (since, until)
            totals = c.native(base + """SELECT
              count(DISTINCT conversationid) FILTER(WHERE direction='incoming'),
              count(DISTINCT a.conversationid) FILTER(WHERE a.direction='incoming' AND EXISTS(
                SELECT 1 FROM activity reply WHERE reply.conversationid=a.conversationid
                AND reply.sequence>a.sequence AND reply.direction='outgoing' AND reply.confirmed)),
              count(*) FILTER(WHERE direction='incoming'),
              count(*) FILTER(WHERE direction='outgoing' AND confirmed),
              count(*) FILTER(WHERE direction='outgoing' AND confirmed AND ai)
              FROM activity a""", *args).fetchone()
            daily = c.native(base + """SELECT (createdat-interval '5 hours')::date AS bucket_date,
              count(*) FILTER(WHERE direction='incoming'),
              count(*) FILTER(WHERE direction='outgoing' AND confirmed)
              FROM activity GROUP BY bucket_date ORDER BY bucket_date""", *args).fetchall()
            channels = c.native(base + """SELECT channel,count(*) FROM activity
              WHERE direction='incoming' GROUP BY channel ORDER BY count(*) DESC,channel""", *args).fetchall()
            states = c.native(f"SELECT controlmode,count(*) FROM {conversations} GROUP BY controlmode").fetchall()
            result["inbox"] = dict(zip(("conversations", "attended", "incoming", "sent", "ai_sent"), totals, strict=True))
            result["inbox"].update(daily=[{"day": str(row[0]), "incoming": row[1], "sent": row[2]} for row in daily], channels=[{"channel": row[0], "count": row[1]} for row in channels], modes=[{"mode": row[0], "count": row[1]} for row in states])
            from app.institutional.comment_threads import incoming_only_sql
            row = c.execute("SELECT COUNT(*) FROM crm_channels2.SocialComment s JOIN crm_channels2.Integration i ON i.InstitutionId=s.InstitutionId AND i.IntegrationId=s.IntegrationId WHERE s.InstitutionId=? AND s.ReceivedAt>=? AND s.ReceivedAt<=?" + incoming_only_sql(), institution(settings), since, until).fetchone()
            result["comments"] = {"received": row[0]}
        if permitted(actions, enabled, "crm.read", "clients"):
            result["followups"] = followup_totals(c, settings, since, until, include_inbox=can_read_inbox)
    return result


def install(app, settings):
    @app.get("/api/institution/dashboard")
    def dashboard(days: int = Query(7, ge=1, le=30)):
        return read(settings, days)
