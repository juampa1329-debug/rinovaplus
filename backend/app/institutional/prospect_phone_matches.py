"""Reviewed Excel data integration into an existing, exact-phone CRM identity.

This never creates contacts, changes conversation control or grants/sends messages.
The source receipt is durable across requests; existing import references stay intact.
"""

import hmac
import json
from datetime import date
from types import SimpleNamespace
from typing import Literal
from uuid import NAMESPACE_URL, uuid4, uuid5

from fastapi import HTTPException
from pydantic import Field, field_validator, model_validator

from app.institutional import db
from app.institutional.auth import authorize
from app.institutional.models import Strict
from app.institutional.policy import request_authority
from app.institutional.prospect_import import Batch, Entry, entry_hash, normalize, phone
from app.institutional.store import transaction
from app.institutional.workspace import primary
from app.sql_workspace import Identifier

PURPOSE = "prospect.phone_match"


class Item(Strict):
    entry: Entry
    signature: str = Field(pattern=r"^[a-f0-9]{64}$")


class Review(Batch):
    unify_exact_phone: bool = Field(default=False, strict=True)


class Apply(Strict):
    operation_id: Identifier
    batch_id: Identifier
    confirmed: Literal[True]
    items: list[Item] = Field(min_length=1, max_length=10)
    unify_exact_phone: bool = Field(default=False, strict=True)

    @field_validator("confirmed", mode="before")
    @classmethod
    def explicit(cls, value):
        if value is not True:
            raise ValueError("phone_match_confirmation_required")
        return value

    @model_validator(mode="after")
    def distinct(self):
        if len({item.entry.ref for item in self.items}) != len(self.items):
            raise ValueError("duplicate_import_reference")
        return self


def receipt_section(entry):
    return "pm-" + uuid5(NAMESPACE_URL, PURPOSE + ":" + entry.ref).hex


def receipt(c, settings, entry):
    found = db.one(
        c, "SELECT Document FROM crm_access.Setting WHERE InstitutionId=? AND Section=?",
        db.institution(settings), receipt_section(entry),
    )
    return json.loads(found["Document"]) if found else None


def candidates(c, settings, number):
    # An authenticated channel phone is usable too; a name, email or @handle isn't.
    return db.rows(
        c,
        "SELECT TOP(101) p.ContactId,p.Name,p.Phone FROM crm.Contact p WHERE "
        "REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(p.Phone COLLATE Latin1_General_100_BIN2,"
        "'+',''),' ',''),'-',''),'(',''),')','') IN(?,?) OR EXISTS(SELECT 1 FROM "
        "crm_channels2.ExternalIdentity x WHERE x.ContactId=p.ContactId AND "
        "x.InstitutionId=? AND x.ExternalId=?) ORDER BY p.ContactId",
        number[1:], number[3:], db.institution(settings), number[1:],
    )


def combine(previous, additions, limit):
    values = [v.strip() for v in str(previous or "").split("|") if v.strip()]
    known = {normalize(v) for v in values}
    for item in additions:
        if item.strip() and normalize(item) not in known:
            values.append(item.strip())
            known.add(normalize(item))
    proposed = " | ".join(values)
    return proposed if len(proposed.encode("utf-16-le")) // 2 <= limit else previous


def proposed(person, entry):
    custom = dict(json.loads(person["CustomValues"] or "{}"))
    current = dict(custom)
    # Existing scalar identity, source reference, stage, advisor and restrictions win.
    for key, value in {
        "correo_preinscripcion": entry.email,
        "pre_ultima_gestion": entry.management_date,
        "pre_asesor": entry.advisor,
        "pre_estado": " | ".join(entry.stages),
    }.items():
        if value and not current.get(key):
            custom[key] = value
    for key, value, select in [
        ("pre_fecha", entry.first_date, min),
        ("pre_ultima_fecha", entry.last_date, max),
    ]:
        old = current.get(key, "")
        try:
            valid_old = not old or date.fromisoformat(old).isoformat() == old
        except (ValueError, TypeError):
            valid_old = False
        if value and valid_old:
            custom[key] = select(old, value) if old else value
    for key, additions in {
        "pre_programas": entry.programs,
        "pre_canal": [entry.channels],
        "pre_origen": [entry.source_files],
    }.items():
        custom[key] = combine(current.get(key, ""), additions, 500)
    interests = combine(person["Interests"] or "", entry.programs, 300)
    return {"custom": custom, "interests": interests}


def duplicate_plan(c, roots, entry):
    """A reversible, shallow group; unrelated global workspace writes don't bind it."""
    slots = ",".join("?" for _ in roots)
    people = db.rows(c, "SELECT ContactId,Name,Phone,Stage,Interests,CustomValues FROM crm.Contact WHERE ContactId IN (" + slots + ") ORDER BY ContactId", *roots)
    people = [{**p, "ContactId": str(p["ContactId"]).lower()} for p in people]
    groups = db.rows(c, "SELECT SourceContactId,TargetContactId FROM crm_workspace.Merge WHERE Active=1 AND TargetContactId IN (" + slots + ") ORDER BY SourceContactId", *roots)
    if len(people) != len(roots) or any(json.loads(p["CustomValues"] or "{}").get("_rinovaDeleted") is True for p in people):
        return None
    grouped = {str(g["TargetContactId"]).lower() for g in groups}
    if len(grouped) > 1 or len(groups) + len(roots) - 1 > 99:
        return None
    # A student/advanced record must remain the principal; a messaging history wins
    # among ordinary prospects. No original stage, name, ID or conversation moves.
    priority = {"Matriculado": 100, "Inscripción": 90, "Programa definido": 80,
                "Propuesta y financiación": 70, "Dudas y objeciones": 60,
                "Cerrado sin matrícula": 50}
    incoming = db.rows(c, "SELECT DISTINCT v.ContactId FROM crm.Conversation v WHERE v.ContactId IN (" + slots + ") AND EXISTS(SELECT 1 FROM crm.Message m WHERE m.ConversationId=v.ConversationId AND m.Direction='incoming')", *roots)
    active = {str(v["ContactId"]).lower() for v in incoming}
    ranked = sorted(people, key=lambda p: (-priority.get(p["Stage"], 0), str(p["ContactId"]).lower() not in active, str(p["ContactId"]).lower()))
    target = next((p for p in people if str(p["ContactId"]).lower() in grouped), ranked[0])
    if priority.get(target["Stage"], 0) < priority.get(ranked[0]["Stage"], 0):
        return None
    programs = list(entry.programs)
    for person in people:
        original = str(json.loads(person["CustomValues"] or "{}").get("pre_programas") or "")
        programs.extend(v.strip() for text in [person["Interests"] or "", original] for v in text.split("|") if v.strip())
    integrated_source = entry.model_copy(update={"programs": list(dict.fromkeys(programs))})
    return {"person": target, "proposal": proposed(target, integrated_source),
            "sources": [str(p["ContactId"]).lower() for p in people if p is not target],
            "people": [{**p, "ContactId": str(p["ContactId"]).lower()} for p in people],
            "groups": [{k: str(v).lower() for k, v in g.items()} for g in groups],
            "incoming": sorted(active)}


def plan(c, settings, entry, unify=False):
    saved = receipt(c, settings, entry)
    if saved:
        if saved.get("entry_hash") == entry_hash(entry):
            return {"ref": entry.ref, "state": "integrated", "reason": "Fuente ya integrada; no se repite", "contact_id": saved["contact_id"], "merge_count": saved.get("merge_count", 0)}
        return {"ref": entry.ref, "state": "review", "reason": "La referencia tiene otros datos integrados; revisar su procedencia"}
    number = phone(entry.phone)
    if not number:
        return {"ref": entry.ref, "state": "review", "reason": "Sin teléfono válido para una coincidencia exacta"}
    found = candidates(c, settings, number)
    roots = sorted({primary(c, str(row["ContactId"])) for row in found})
    if not roots:
        return {"ref": entry.ref, "state": "review", "reason": "No coincide el teléfono; nombre o correo no autorizan una fusión"}
    merging = duplicate_plan(c, roots, entry) if unify and 1 < len(roots) <= 8 and len(found) <= 100 else None
    if len(found) > 100 or len(roots) != 1 and not merging:
        return {"ref": entry.ref, "state": "review", "reason": "Varias fichas principales comparten teléfono; requieren unificación reversible", "candidates": roots}
    person = merging["person"] if merging else db.one(c, "SELECT ContactId,Name,Phone,Interests,CustomValues FROM crm.Contact WHERE ContactId=?", roots[0])
    if not person or json.loads(person["CustomValues"] or "{}").get("_rinovaDeleted") is True:
        return {"ref": entry.ref, "state": "review", "reason": "La ficha principal no está disponible; no se restaura automáticamente"}
    proposal = merging["proposal"] if merging else proposed(person, entry)
    target = str(person["ContactId"]).lower()
    binding = {
        "entry_hash": entry_hash(entry), "contact_id": target,
        "previous_custom": person["CustomValues"], "previous_interests": person["Interests"] or "",
        "matches": sorted(str(v["ContactId"]).lower() for v in found),
        "proposal": proposal,
        "unification": merging,
    }
    return {
        "ref": entry.ref, "state": "match", "reason": (f"Teléfono exacto: unificación reversible de {len(roots)} fichas y acumulación de sus datos" if merging else "Teléfono exacto: integrar en la ficha existente"),
        "contact_id": target, "contact_name": person["Name"],
        "previous_interests": person["Interests"] or "", "interests": proposal["interests"],
        "source_review": entry.review, "signature": db.bound_hash(settings, binding, PURPOSE).hex(),
        "merge_count": len(merging["sources"]) if merging else 0,
        "_binding": binding,
    }


def public(value):
    return {key: item for key, item in value.items() if not key.startswith("_")}


def preview(settings, body):
    with transaction(settings, False, permission="crm.write") as c:
        authorize(c, settings, request_authority.get(), "crm.write")
        return {"items": [public(plan(c, settings, e, body.unify_exact_phone)) for e in body.entries], "messages_created": 0, "consents_granted": 0}


def apply(settings, body, workspace=None):
    with transaction(settings, True, permission="crm.write", recent=body.unify_exact_phone) as c:
        actor = authorize(c, settings, request_authority.get(), "crm.write")
        actor_id = db.uid(str(actor["UserId"]))
        digest, prior = db.replay(c, settings, actor_id, body.operation_id, PURPOSE, body.batch_id, body.model_dump())
        if prior is not None:
            return prior
        results = []
        for item in body.items:
            entry = item.entry
            current = plan(c, settings, entry, body.unify_exact_phone)
            if current["state"] != "match":
                results.append(public(current))
                continue
            if not hmac.compare_digest(current["signature"], item.signature):
                results.append({"ref": entry.ref, "state": "review", "reason": "La ficha cambió después de la revisión; vuelve a contrastar"})
                continue
            binding, contact = current["_binding"], current["contact_id"]
            merging = binding["unification"]
            if merging:
                if not workspace or not body.unify_exact_phone:
                    raise HTTPException(409, "prospect_phone_unification_required")
                for source in merging["sources"]:
                    workspace.apply(c, "merge", str(uuid4()), SimpleNamespace(sourceContactId=source, targetContactId=contact), actor_id)
            custom = json.dumps(binding["proposal"]["custom"], ensure_ascii=False)
            c.execute(
                "UPDATE crm.Contact SET Interests=?,CustomValues=?,UpdatedAt=SYSUTCDATETIME() "
                "WHERE ContactId=? AND COALESCE(Interests,'')=? AND COALESCE(CustomValues,'{}')=?",
                binding["proposal"]["interests"], custom, contact, binding["previous_interests"], binding["previous_custom"] or "{}",
            )
            if c.rowcount != 1:
                raise HTTPException(409, "prospect_phone_match_changed")
            notes = [
                "Datos de Excel integrados por coincidencia exacta de teléfono, revisada por el titular. "
                "Referencia: " + entry.ref + ". Nombre en origen: " + entry.name + ". "
                "Se conservan nombre, teléfono, etapa, asesor, conversaciones y restricciones de la ficha. "
                "Los campos existentes prevalecen; el detalle de origen no acredita conversación ni matrícula.",
                *entry.notes,
            ]
            if merging:
                notes.append("Unificación reversible de fichas por coincidencia exacta del teléfono, según orden del titular. "
                             "No acredita identidad legal ni cambia SIIE; se conservan los nombres, etapas, documentos e historiales originales. "
                             + json.dumps({"originales": [{"contact_id": p["ContactId"], "nombre": p["Name"]} for p in merging["people"]]}, ensure_ascii=False))
            for note in notes:
                c.execute("INSERT crm_workspace.Note(NoteId,ContactId,InstitutionId,AuthorId,Body) VALUES(?,?,?,?,?)",
                          str(uuid4()), contact, db.institution(settings), actor_id, note)
            document = json.dumps({"ref": entry.ref, "entry_hash": entry_hash(entry), "contact_id": contact, "batch_id": body.batch_id, "merge_count": current["merge_count"]})
            c.execute("INSERT crm_access.Setting(InstitutionId,Section,Document,Revision,UpdatedAt,UpdatedBy) VALUES(?,?,?,1,SYSUTCDATETIME(),?)",
                      db.institution(settings), receipt_section(entry), document, actor_id)
            c.execute("INSERT crm_access.SettingHistory(InstitutionId,Section,Revision,Document,RecordedAt,ActorId) VALUES(?,?,1,?,SYSUTCDATETIME(),?)",
                      db.institution(settings), receipt_section(entry), document, actor_id)
            results.append({"ref": entry.ref, "state": "integrated", "reason": "Datos y procedencia integrados en la ficha existente", "contact_id": contact, "contact_name": current["contact_name"], "merge_count": current["merge_count"]})
        c.execute("UPDATE crm_workspace.State SET Revision=Revision+1 WHERE StateId=1")
        result = {"items": results, "contacts_created": 0, "messages_created": 0, "consents_granted": 0}
        db.record_operation(c, settings, actor_id, body.operation_id, PURPOSE, body.batch_id, digest, result)
        db.audit(c, settings, actor_id, PURPOSE, body.batch_id, count=sum(v["state"] == "integrated" for v in results), fields=["interests", "customValues", "source_notes"])
        return result


def install(app, settings, workspace):
    prefix = "/api/institution/workspace/prospect-import"

    @app.post(prefix + "/phone-preview")
    def phone_preview(body: Review):
        return preview(settings, body)

    @app.post(prefix + "/phone-commit")
    def phone_commit(body: Apply):
        return apply(settings, body, workspace)
