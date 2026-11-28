"""Resolve provider aliases only when their existing CRM context is identical."""

from fastapi import HTTPException

from app.institutional.db import rows


def matches(c, institution, integration, effect):
    author, user = effect["author"], effect.get("whatsapp_user_id")
    if not user:
        return []
    phone = author if author.isascii() and author.isdigit() else None
    return rows(c,
        "SELECT TOP(101) i.* FROM crm_channels2.ExternalIdentity i "
        "WHERE i.InstitutionId=? AND i.IntegrationId=? AND "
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


def select(aliases, linked, author):
    contexts = context_keys(aliases)
    if len(aliases) > 100 or len(contexts) > 1 or (
        linked and aliases and not context_keys([linked]).issubset(contexts)
    ):
        # Distinct people/threads still require review. No phone-based merge,
        # identity reassignment, history copying, or opt-out bypass.
        raise HTTPException(409, "provider_whatsapp_identity_conflict")
    if not aliases:
        return linked
    return next((v for v in aliases if v["ExternalId"] == author), None) or aliases[0]
