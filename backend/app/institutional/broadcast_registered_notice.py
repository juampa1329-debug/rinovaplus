"""A scoped, expiring registered PRE-ICFES notice; never general acquisition."""

import json
import re
from datetime import datetime, timezone

from app.institutional.broadcast_audience import normalized

PURPOSE = "registered_preicfes_voucher"
TEMPLATE = "cbn_preicfes_inscritos_volante_17dic_juan_pablo_v1"
EXPIRES = datetime(2026, 12, 18, 5, tzinfo=timezone.utc)


def scoped(document):
    filters = document.get("filters", {})
    ids = filters.get("contact_ids", [])
    return bool(
        document.get("purpose") == PURPOSE
        and filters.get("audience_mode") == "contacts"
        and 0 < len(ids) <= 100
        and len({str(v).lower() for v in ids}) == len(ids)
        and not document.get("sent_stage")
    )


def exclusion(document, template, person, progress, *, now=None):
    """Return a reason unless the explicit registration notice fits this person."""
    if not scoped(document):
        return "registered_notice_scope_required"
    if not template or template.get("Name") != TEMPLATE or template.get("Category") != "MARKETING" or template.get("Language") != "es":
        return "registered_notice_template_required"
    if (now or datetime.now(timezone.utc)) >= EXPIRES:
        return "registered_notice_expired"
    if str(person["ContactId"]).lower() not in {str(v).lower() for v in document["filters"]["contact_ids"]}:
        return "registered_notice_scope_required"
    try:
        custom = json.loads(person.get("CustomValues") or "{}")
    except (ValueError, TypeError):
        return "registered_notice_source_required"
    if not isinstance(custom, dict):
        return "registered_notice_source_required"
    states = {normalized(v) for v in str(custom.get("pre_estado", "")).split("|")}
    if (
        normalized(person.get("Stage", "")) == "matriculado"
        or "matriculado segun origen" in states
        or progress.get("state") == "payment_reported"
    ):
        return "registered_notice_payment_review_or_enrolled"
    if (
        "inscrito segun origen" not in states
        or "negociacion no aceptada" in states
        or "inscritos pre icfes.xlsx" not in {normalized(v) for v in str(custom.get("pre_origen", "")).split("|")}
        or "preicfes" not in re.sub(r"[^a-z]", "", normalized(custom.get("pre_programas", "")))
        or normalized(person.get("Stage", "")) != "inscripcion"
    ):
        return "registered_notice_source_required"
    if re.search(r"\b(prueba|test)\b|no matricular", normalized(person.get("Name", ""))):
        return "registered_notice_internal_test"
    return None


def prior_effects(c, settings, template_id, contact_ids, *, sending_queue=None):
    """Accepted or uncertain work is retained across campaigns and sender routes."""
    from app.institutional import db

    return {
        str(v["ContactId"]).lower()
        for v in db.rows(
            c,
            "SELECT DISTINCT COALESCE(g.TargetContactId,r.ContactId) AS ContactId "
            "FROM crm_broadcast7.Recipient r JOIN crm_broadcast7.Campaign b "
            "ON b.InstitutionId=r.InstitutionId AND b.CampaignId=r.CampaignId "
            "JOIN crm_broadcast7.Attempt a ON a.InstitutionId=r.InstitutionId AND a.RecipientId=r.RecipientId "
            "JOIN crm_channels2.SendJob q ON q.InstitutionId=a.InstitutionId AND q.QueueId=a.QueueId "
            "LEFT JOIN crm_workspace.Merge g ON g.SourceContactId=r.ContactId AND g.Active=1 "
            "WHERE r.InstitutionId=? AND b.TemplateId=? "
            "AND COALESCE(g.TargetContactId,r.ContactId) IN "
            "(SELECT CONVERT(uniqueidentifier,value) FROM OPENJSON(?)) "
            "AND (q.ExternalId IS NOT NULL OR q.State IN('sending','uncertain'))"
            + (" AND (q.QueueId<>? OR q.ExternalId IS NOT NULL OR q.State<>'sending')" if sending_queue else ""),
            db.institution(settings), template_id, json.dumps(contact_ids),
            *([sending_queue] if sending_queue else []),
        )
    }
