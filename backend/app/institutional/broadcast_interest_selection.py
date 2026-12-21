"""One reviewed invitation to choose among declared interests, not a degree offer."""
import json

PURPOSE = "interest_selection"
TEMPLATE = "cbn_orientacion_varios_intereses_juan_pablo_v1"


def scoped(document):
    audience = document.get("filters", {})
    ids = audience.get("contact_ids", [])
    return bool(document.get("purpose") == PURPOSE
                and audience.get("audience_mode") == "contacts"
                and 0 < len(ids) <= 500
                and len(set(map(str.lower, ids))) == len(ids)
                and not document.get("sent_stage"))


def exclusion(document, template, person):
    if not scoped(document):
        return "interest_selection_scope_required"
    if not template or (template.get("Name"), template.get("Category"), template.get("Language")) != (TEMPLATE, "MARKETING", "es"):
        return "interest_selection_template_required"
    custom = json.loads(person.get("CustomValues") or "{}")
    interests = custom.get("pre_programas") or person.get("Interests") or ""
    if len({v.strip().casefold() for v in interests.split("|") if v.strip()}) < 2:
        return "interest_selection_multiple_interests_required"
    return None
