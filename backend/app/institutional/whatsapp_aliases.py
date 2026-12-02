"""Resolve authenticated aliases within an identical or explicitly reviewed person."""

from fastapi import HTTPException

from app.institutional.db import rows


def matches(c, institution, integration, effect):
    author, user = effect["author"], effect.get("whatsapp_user_id")
    if not user:
        return []
    phone = author if author.isascii() and author.isdigit() else None
    return rows(c,
        "SELECT TOP(101) i.*,COALESCE(g.TargetContactId,i.ContactId) AS CanonicalContactId,"
        "v.State AS ConversationState,v.ControlMode FROM crm_channels2.ExternalIdentity i "
        "JOIN crm.Conversation v ON v.ConversationId=i.ConversationId AND v.ContactId=i.ContactId "
        "LEFT JOIN crm_workspace.Merge g ON g.SourceContactId=i.ContactId AND g.Active=1 "
        "WHERE i.InstitutionId=? AND i.IntegrationId=? AND "
        "NOT EXISTS(SELECT 1 FROM crm.Contact retired WHERE retired.ContactId=i.ContactId "
        "AND JSON_VALUE(retired.CustomValues,'$._rinovaDeleted')='true' AND i.ExternalId LIKE 'deleted:%') AND "
        "(i.ExternalId IN(?,?) OR EXISTS(SELECT 1 FROM crm_channels2.MessageRoute r "
        "JOIN crm_channels2.ExternalMessage x ON x.InstitutionId=r.InstitutionId "
        "AND x.IntegrationId=r.IntegrationId AND x.MessageId=r.MessageId "
        "WHERE r.InstitutionId=i.InstitutionId AND r.IntegrationId=i.IntegrationId "
        "AND r.IdentityId=i.IdentityId AND "
        "(JSON_VALUE(x.Payload,'$.whatsappUserId')=? "
        "OR JSON_VALUE(x.Payload,'$.whatsappPhone')=?))) ORDER BY i.IdentityId",
        institution, integration, author, user, user, phone)


def context_keys(aliases):
    return {(str(v["ContactId"]).lower(), str(v["ConversationId"]).lower()) for v in aliases}


def reviewed_person(aliases):
    """An active operator merge is authority; phone/name similarity never is.

    Different threads retain their routes and histories. Require every sibling
    to remain open and AI controlled so selection cannot bypass a human or closure.
    No-contact is still checked on the canonical person by the normal reply path.
    """
    if not 1 < len(context_keys(aliases)) <= 100 or len(aliases) > 100:
        return False
    canonical = {str(v.get("CanonicalContactId") or "").lower() for v in aliases}
    contacts = {str(v["ContactId"]).lower() for v in aliases}
    return (len(canonical) == 1 and "" not in canonical and len(contacts) > 1
            and all(v.get("ConversationState") == "open" and v.get("ControlMode") == "ai"
                    for v in aliases))


def select(aliases, linked, author):
    contexts = context_keys(aliases)
    if len(aliases) > 100 or (len(contexts) > 1 and not reviewed_person(aliases)) or (
        linked and aliases and not context_keys([linked]).issubset(contexts)
    ):
        # Unreviewed people/threads still require review. No phone-based merge,
        # identity reassignment, history copying, or opt-out bypass.
        raise HTTPException(409, "provider_whatsapp_identity_conflict")
    if not aliases:
        return linked
    return next((v for v in aliases if v["ExternalId"] == author), None) or aliases[0]
