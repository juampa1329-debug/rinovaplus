"""Reversible identity grouping requires an authenticated number and exact full name."""

import json
import re
import unicodedata
from uuid import uuid4

from app.institutional import db


def full_name(value):
    value = " ".join(unicodedata.normalize("NFKC", value or "").casefold().split())
    parts = value.split()
    if len(parts) < 2 or any(not part.replace("-", "").replace("'", "").isalpha() for part in parts):
        return ""
    if value in {"no tiene nombre", "sin nombre", "no registra"} or "whatsapp" in parts:
        return ""
    return value


def phone(value):
    if not re.fullmatch(r"[+\d ()-]+", value or ""):
        return ""
    digits = re.sub(r"\D", "", value)
    return digits if re.fullmatch(r"[1-9]\d{7,14}", digits) else ""


def link_exact_person(c, settings, aliases, effect):
    from app.institutional.broadcasts import consent
    from app.institutional.commercial_followup import read, CASES
    from app.institutional.contact_preference import blocked
    from app.institutional.siie_classification import blocked as registered
    from app.institutional.whatsapp_aliases import context_keys, reviewed_person

    if not 1 < len(context_keys(aliases)) <= 2 or len(aliases) > 4 or reviewed_person(aliases):
        return False
    verified_phone = phone(effect.get("author", ""))
    contacts = sorted({str(v["ContactId"]).lower() for v in aliases})
    if not verified_phone or len(contacts) != 2 or not effect.get("whatsapp_user_id"):
        return False
    if any(v.get("ConversationState") != "open" or v.get("ControlMode") != "ai" for v in aliases):
        return False
    # Do not modify an existing group or resolve a shared family phone by name alone.
    if db.one(c, "SELECT TOP(1) MergeId FROM crm_workspace.Merge WHERE Active=1 AND "
              "(SourceContactId IN(?,?) OR TargetContactId IN(?,?))", *contacts, *contacts):
        return False
    people = db.rows(c, "SELECT ContactId,Name,Phone,Stage,Type,CustomValues FROM crm.Contact "
                     "WITH(UPDLOCK,HOLDLOCK) WHERE ContactId IN(?,?) ORDER BY ContactId", *contacts)
    if len(people) != 2:
        return False
    names = {full_name(p["Name"]) for p in people}
    if len(names) != 1 or "" in names or any(phone(p["Phone"]) != verified_phone for p in people):
        return False
    for p in people:
        if (p["Stage"] not in {"Nuevo", "Calificación", "Seguimiento"}
                or "estudiante" in str(p.get("Type") or "").casefold()
                or "matriculad" in str(p.get("Type") or "").casefold()
                or json.loads(p.get("CustomValues") or "{}").get("_rinovaDeleted") is True
                or blocked(c, settings, str(p["ContactId"]))
                or registered(c, settings, str(p["ContactId"]), p["Phone"])
                or read(c, settings, str(p["ContactId"]))[0].get("state") in CASES):
            return False
    if any((consent(c, settings, str(v["IdentityId"])) or {}).get("State") == "revoked" for v in aliases):
        return False
    # Keep the authenticated sender's original thread. Grouping never copies data,
    # changes stages, authorizes marketing, or rewrites either route/history.
    exact = next((v for v in aliases if v["ExternalId"] == effect["author"]), None)
    if not exact:
        return False
    target = str(exact["ContactId"]).lower()
    source = next(v for v in contacts if v != target)
    merge_id = str(uuid4())
    c.execute("INSERT crm_workspace.Merge(MergeId,SourceContactId,TargetContactId,Active) VALUES(?,?,?,1)",
              merge_id, source, target)
    c.execute("UPDATE crm_workspace.State SET Revision=Revision+1 WHERE StateId=1")
    db.audit(c, settings, None, "whatsapp.identity_auto_link", merge_id,
             count=2, reason="authenticated_phone_exact_full_name")
    return True
