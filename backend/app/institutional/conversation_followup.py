"""Conversation evidence for phone arrivals, independent of Excel imports."""

import re

from app.institutional import db
from app.institutional.agent_catalog import normalized

BATCH = 48


def candidates(c, s, after=None):
    # Page identities before opening message histories. Ordering by a stable
    # UUID allows the review to progress even when a page has no clear case.
    return db.rows(c,
        "SELECT TOP(48) i.IdentityId,COALESCE(g.TargetContactId,i.ContactId) AS ContactId "
        "FROM crm_channels2.ExternalIdentity i JOIN crm_channels2.Integration a "
        "ON a.InstitutionId=i.InstitutionId AND a.IntegrationId=i.IntegrationId "
        "JOIN crm.Conversation v ON v.ConversationId=i.ConversationId AND v.State<>'closed' "
        "LEFT JOIN crm_workspace.Merge g ON g.SourceContactId=i.ContactId AND g.Active=1 "
        "JOIN crm.Contact p ON p.ContactId=COALESCE(g.TargetContactId,i.ContactId) "
        "LEFT JOIN crm_access.Setting cp ON cp.InstitutionId=i.InstitutionId "
        "AND cp.Section=CONCAT('cp-',REPLACE(LOWER(CONVERT(varchar(36),p.ContactId)),'-','')) "
        "WHERE i.InstitutionId=? AND a.Channel='whatsapp' "
        "AND i.LastIncomingAt>=DATEADD(day,-30,SYSUTCDATETIME()) "
        "AND p.Stage IN('Nuevo','Calificación','Seguimiento') "
        "AND (cp.Document IS NULL OR JSON_VALUE(cp.Document,'$.state') IN('information_requested','information_sent')) "
        + ("AND i.IdentityId>? " if after else "") + "ORDER BY i.IdentityId",
        db.institution(s), *((db.uid(after),) if after else ()))


def classify(incoming, outgoing, answered):
    if answered:
        text = normalized(outgoing or "")
        if len(text) >= 100 and re.search(r"\b(programa|curso|formacion|carrera|pre.?icfes|semestres?)\b", text) and re.search(
            r"\b(?:\d+|un|uno|dos|tres|cuatro|cinco|seis|ocho|doce)\s*(?:semestres?|meses|horas|diplomas?|titulos?)\b"
            r"|\b(?:abono|cuota|inversion|contado|financiado|precio|costo)\b.{0,70}\d[\d., ]{2,}"
            r"|\$\s*\d|\b\d[\d., ]{2,}\s*(?:pesos|cop)\b", text
        ):
            return "information_sent"
    else:
        text = normalized(incoming or "")
        if re.search(r"\b(informacion|precio|costo|costos|cuanto|horarios?|beca)\b", text) or re.search(
            r"\b(quiero|quisiera|necesito|me interesa|me gustaria|deseo)\b.{0,80}\b(programa|curso|carrera)\b", text
        ):
            return "information_requested"
    return None


def signals(c, s, contact=None):
    if contact is None:
        raise ValueError("conversation_followup_contact_required")
    # At most one latest authenticated input and one acknowledged output per
    # conversation; no scan of every message body and no model calls. Already
    # reviewed source messages and advanced cases are excluded before LIMIT.
    after = "(mo.CreatedAt>mi.CreatedAt OR (mo.CreatedAt=mi.CreatedAt AND mo.Sequence>mi.Sequence))"
    values = db.rows(c,
        "SELECT TOP(24) p.ContactId,mi.MessageId AS IncomingId,mi.Body AS IncomingBody,mi.CreatedAt AS IncomingAt,"
        "mo.MessageId AS OutgoingId,mo.Body AS OutgoingBody,mo.CreatedAt AS OutgoingAt,mo.ReceiptState,mi.Sequence AS IncomingSequence,mo.Sequence AS OutgoingSequence,"
        "i.ConversationId,cp.Document AS Progress "
        "FROM crm_channels2.ExternalIdentity i "
        "JOIN crm_channels2.Integration account ON account.InstitutionId=i.InstitutionId AND account.IntegrationId=i.IntegrationId "
        "LEFT JOIN crm_workspace.Merge g ON g.SourceContactId=i.ContactId AND g.Active=1 "
        "JOIN crm.Contact p ON p.ContactId=COALESCE(g.TargetContactId,i.ContactId) "
        "JOIN crm.Conversation v ON v.ConversationId=i.ConversationId AND v.State<>'closed' "
        "LEFT JOIN crm_access.Setting cp ON cp.InstitutionId=i.InstitutionId "
        "AND cp.Section=CONCAT('cp-',REPLACE(LOWER(CONVERT(varchar(36),p.ContactId)),'-','')) "
        "CROSS APPLY(SELECT TOP(1) m.MessageId,m.Body,m.CreatedAt,m.Sequence FROM crm.Message m "
        "JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId AND r.InstitutionId=i.InstitutionId "
        "AND r.IdentityId=i.IdentityId AND r.ActorKind='external' "
        "WHERE m.ConversationId=i.ConversationId AND m.Direction='incoming' "
        "AND NOT EXISTS(SELECT 1 FROM crm_channels2.ExternalMessage x WHERE x.InstitutionId=i.InstitutionId "
        "AND x.MessageId=m.MessageId AND JSON_VALUE(x.Payload,'$.source') IN('wa_history_import','wa_history_in','wa_history_out')) "
        "ORDER BY m.Sequence DESC) mi "
        "OUTER APPLY(SELECT TOP(1) m.MessageId,m.Body,m.CreatedAt,m.Sequence,"
        "CASE WHEN q.ExternalId IS NOT NULL THEN q.State ELSE 'accepted' END AS ReceiptState "
        "FROM crm.Message m JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
        "AND r.InstitutionId=i.InstitutionId AND r.IdentityId=i.IdentityId "
        "LEFT JOIN crm_channels2.SendJob q ON q.InstitutionId=r.InstitutionId AND q.QueueId=r.QueueId "
        "LEFT JOIN crm_channels2.ExternalMessage xm ON xm.InstitutionId=r.InstitutionId "
        "AND xm.IntegrationId=r.IntegrationId AND xm.MessageId=m.MessageId "
        "WHERE m.ConversationId=i.ConversationId AND m.Direction='outgoing' "
        "AND ((q.ExternalId IS NOT NULL AND q.State IN('accepted','sent','delivered','read')) "
        "OR (xm.ExternalId IS NOT NULL AND JSON_VALUE(xm.Payload,'$.meta_outgoing')='true' "
        "AND JSON_VALUE(xm.Payload,'$.source') IN('meta_confirmed_outgoing','wa_app_echo','wa_history_out'))) "
        "ORDER BY m.CreatedAt DESC,m.Sequence DESC) mo "
        "WHERE i.InstitutionId=? AND account.Channel='whatsapp' "
        + ("AND p.ContactId=? " if contact else "") +
        "AND p.Stage IN('Nuevo','Calificación','Seguimiento') "
        "AND (cp.Document IS NULL OR JSON_VALUE(cp.Document,'$.state') IN('information_requested','information_sent')) "
        "AND mi.CreatedAt>=DATEADD(day,-30,SYSUTCDATETIME()) "
        "AND ((" + after + " AND (mo.Body LIKE '%semestre%' OR mo.Body LIKE '%horas%' "
        "OR mo.Body LIKE '%cuota%' OR mo.Body LIKE '%abono%' OR mo.Body LIKE '%horario%' OR mo.Body LIKE '%financi%')) "
        "OR ((mo.MessageId IS NULL OR NOT " + after + ") AND (mi.Body LIKE '%informa%' OR mi.Body LIKE '%precio%' "
        "OR mi.Body LIKE '%costo%' OR mi.Body LIKE '%cuanto%' OR mi.Body LIKE '%cuánto%' OR mi.Body LIKE '%horario%' "
        "OR mi.Body LIKE '%programa%' OR mi.Body LIKE '%curso%' OR mi.Body LIKE '%carrera%' OR mi.Body LIKE '%beca%'))) "
        "AND (cp.Document IS NULL OR JSON_VALUE(cp.Document,'$.message_id')<>"
        "CASE WHEN " + after + " THEN LOWER(CONVERT(varchar(36),mo.MessageId)) "
        "ELSE LOWER(CONVERT(varchar(36),mi.MessageId)) END) "
        "ORDER BY mi.CreatedAt DESC,i.IdentityId", db.institution(s), *((contact,) if contact else ()))
    result = []
    seen = set()
    for row in values:
        answered = row.get("OutgoingAt") is not None and (
            row["OutgoingAt"] > row["IncomingAt"] or (
                row["OutgoingAt"] == row["IncomingAt"] and row["OutgoingSequence"] > row["IncomingSequence"]
            )
        )
        state = classify(row["IncomingBody"], row.get("OutgoingBody"), answered)
        key = db.uid(str(row["ContactId"]))
        if not state or key in seen:
            continue
        seen.add(key)
        result.append({
            "contact_id": key, "state": state,
            "message_id": db.uid(str(row["OutgoingId"] if answered else row["IncomingId"])),
            "conversation_id": db.uid(str(row["ConversationId"])),
            "observed_at": db.utc(row["OutgoingAt"] if answered else row["IncomingAt"]),
            "receipt_state": row.get("ReceiptState") if answered else None,
            "quote": (row.get("OutgoingBody") if answered else row["IncomingBody"])[:400],
            "previous_question": "",
        })
    return result
