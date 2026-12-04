"""Page-scoped risk reads; the rule and evidence boundaries remain unchanged."""

import json
from datetime import timezone

from fastapi import HTTPException

from app.institutional import db


def populate(c, items):
    # Listing already selected/authorized this page. Do not scan the other
    # conversations of a merged contact or reuse evidence across requests.
    from app.institutional.workspace import risk_projection

    if not items:
        return
    ids = list(dict.fromkeys(db.uid(row["conversationId"]) for row in items))
    values = db.rows(c,
        "SELECT v.ConversationId AS SelectedConversationId,v.State,canonical.Stage AS CanonicalStage,"
        "canonical.CustomValues AS CanonicalValues,"
        "(SELECT COALESCE(MAX(m.Sequence),0) FROM crm.Message m "
        "WHERE m.ConversationId=v.ConversationId) AS CurrentSequence,assessment.* "
        "FROM crm.Conversation v JOIN crm.Contact p ON p.ContactId=v.ContactId "
        "LEFT JOIN crm_workspace.Merge merged ON merged.SourceContactId=p.ContactId AND merged.Active=1 "
        "JOIN crm.Contact canonical ON canonical.ContactId=COALESCE(merged.TargetContactId,p.ContactId) "
        "OUTER APPLY(SELECT TOP(1) ca.* FROM crm_marketing.ChurnAssessment ca "
        "WHERE ca.ConversationId=v.ConversationId "
        "ORDER BY ca.AsOfUtc DESC,ca.CreatedAtUtc DESC,ca.AssessmentId) assessment "
        "WHERE v.ConversationId IN(" + ",".join("?" for _ in ids) + ")", *ids)
    now = c.execute("SELECT SYSUTCDATETIME()").fetchval().replace(tzinfo=timezone.utc)
    prepared = {}
    evidence = {}
    for value in values:
        if json.loads(value["CanonicalValues"]).get("_rinovaDeleted") is True:
            raise HTTPException(410, "contact_deleted")
        # assessment.* also includes ConversationId. The outer row is always
        # present even when there is no assessment, so keep a separate key.
        conversation = db.uid(str(value["SelectedConversationId"]))
        stored = value if value.get("AssessmentId") else None
        view = risk_projection(stored, sequence=value["CurrentSequence"],
            stage=value["CanonicalStage"], state=value["State"], now=now)
        if view["status"] == "known":
            try:
                messages = list(dict.fromkeys(db.uid(x) for x in json.loads(value["EvidenceJson"])["evidence_message_ids"]))
                if not 1 <= len(messages) <= 100:
                    raise ValueError("evidence_limit")
                evidence[conversation] = (value, messages)
            except (ValueError, TypeError, KeyError, HTTPException):
                evidence[conversation] = (value, [])
        prepared[conversation] = (value, view)
    assessment_ids = [str(value["AssessmentId"]) for value, messages in evidence.values() if messages]
    valid_context = set()
    if assessment_ids:
        valid_context = {str(row[0]).lower() for row in c.execute(
            "SELECT ca.AssessmentId FROM crm_marketing.ChurnAssessment ca "
            "JOIN crm_marketing.EvaluationRun r ON r.RunId=ca.RunId AND r.State='completed' "
            "JOIN crm_channels.ExternalIdentity i ON i.IdentityId=ca.IdentityId AND i.ConversationId=ca.ConversationId "
            "WHERE ca.AssessmentId IN(" + ",".join("?" for _ in assessment_ids) + ")", *assessment_ids).fetchall()}
    message_ids = list(dict.fromkeys(mid for _, mids in evidence.values() for mid in mids))
    matched = set()
    # A page can reference 2,500 messages. Stay below SQL Server's parameter
    # ceiling and only read those IDs; PostgreSQL uses the same bounded path.
    for start in range(0, len(message_ids), 500):
        chunk = message_ids[start:start + 500]
        matched.update((str(row[0]).lower(), str(row[1]).lower(), str(row[2]).lower()) for row in c.execute(
            "SELECT DISTINCT m.ConversationId,route.IdentityId,m.MessageId FROM crm.Message m "
            "JOIN crm_channels.MessageRoute route ON route.MessageId=m.MessageId "
            "WHERE m.MessageId IN(" + ",".join("?" for _ in chunk) + ")", *chunk).fetchall())
    for conversation, (value, messages) in evidence.items():
        if (not messages or str(value["AssessmentId"]).lower() not in valid_context
                or any((conversation, str(value["IdentityId"]).lower(), mid) not in matched for mid in messages)):
            view = risk_projection(None, sequence=value["CurrentSequence"],
                stage=value["CanonicalStage"], state=value["State"], now=now)
            view["reasons"] = ["La evidencia registrada requiere validar su conversación y su ejecución."]
            prepared[conversation] = (value, view)
    for row in items:
        conversation = db.uid(row["conversationId"])
        if conversation not in prepared:
            # Same read snapshot as listing: disappearance is not a usable risk.
            raise HTTPException(409, "page_changed")
        row["risk"] = dict(prepared[conversation][1], conversationId=conversation,
            scope="contact_group", conversationCount=1, trainedPrediction=False)


def populate_contacts(c, items):
    """Canonical CRM page; preserve all group conversations and legacy ties."""
    from app.institutional.workspace import risk_conversations, risk_projection

    if not items:
        return
    ids = list(dict.fromkeys(db.uid(row["id"]) for row in items))
    slots = ",".join("?" for _ in ids)
    contacts = db.rows(c, "SELECT ContactId,CustomValues FROM crm.Contact WHERE ContactId IN(" + slots + ")", *ids)
    found_contacts = {str(row["ContactId"]).lower(): row for row in contacts}
    for contact in ids:
        if contact not in found_contacts:
            raise HTTPException(404, "client_not_found")
        if json.loads(found_contacts[contact]["CustomValues"]).get("_rinovaDeleted") is True:
            raise HTTPException(410, "contact_deleted")
    merges = db.rows(c, "SELECT TargetContactId,SourceContactId FROM crm_workspace.Merge "
        "WHERE Active=1 AND TargetContactId IN(" + slots + ") ORDER BY SourceContactId", *ids)
    members = {contact: [contact] for contact in ids}
    for row in merges:
        members[str(row["TargetContactId"]).lower()].append(db.uid(str(row["SourceContactId"])))
    groups = {contact: risk_conversations(c, members[contact]) for contact in ids}
    conversations = list(dict.fromkeys(str(v["ConversationId"]).lower() for group in groups.values() for v in group))
    views = {}
    for start in range(0, len(conversations), 500):
        chunk = [{"conversationId": value} for value in conversations[start:start + 500]]
        populate(c, chunk)
        views.update((row["conversationId"], row["risk"]) for row in chunk)
    for row in items:
        group = groups[db.uid(row["id"])]
        projections = [views[str(v["ConversationId"]).lower()] for v in group]
        known = [v for v in projections if v["status"] == "known"]
        unknown = [v for v in projections if v["status"] == "unknown"]
        if known:
            selected = max(known, key=lambda v: v["score"])
        elif projections:
            selected = (unknown or projections)[0]
        else:
            now = c.execute("SELECT SYSUTCDATETIME()").fetchval().replace(tzinfo=timezone.utc)
            selected = risk_projection(None, sequence=0, stage="", state="open", now=now)
        row["risk"] = dict(selected, scope="contact_group", conversationCount=len(group), trainedPrediction=False)
