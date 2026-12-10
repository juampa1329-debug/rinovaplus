import hashlib
import json
from contextlib import contextmanager
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.institutional import prospect_phone_matches as matches
from app.institutional.prospect_import import Entry, entry_hash


def source(**changes):
    return Entry.model_validate({
        "ref": "PRE-1234567890abcdef", "name": "Nombre en Excel", "phone": "+573001234567",
        "email": "origen@example.org", "programs": ["Turismo"], "stages": ["Pendiente de calificación"],
        "channels": "Excel", "source_files": "ejemplo.xlsx", "notes": ["Fuente sintética revisada"],
        "first_date": "2026-11-01", "last_date": "2026-12-10", **changes,
    })


def person(**changes):
    return {
        "ContactId": "00000000-0000-0000-0000-000000000001", "Name": "Nombre conservado",
        "Phone": "3001234567", "Stage": "Calificación", "Interests": "Inglés", "CustomValues": json.dumps({
            "pre_import_ref": "original", "pre_import_hash": "original_hash", "correo_preinscripcion": "actual@example.org",
            "pre_fecha": "2026-10-01", "pre_ultima_fecha": "2026-12-01", "pre_asesor": "Asesor previo",
            "pre_programas": "Inglés", "_noContact": True, "otra_clave": "conservar",
        }), **changes,
    }


def stub_plan(monkeypatch, *, roots=None):
    p = person()
    monkeypatch.setattr(matches, "receipt", lambda *a: None)
    monkeypatch.setattr(matches, "candidates", lambda *a: roots if roots is not None else [p])
    monkeypatch.setattr(matches, "primary", lambda c, contact: contact)
    monkeypatch.setattr(matches.db, "one", lambda *a: p)
    monkeypatch.setattr(matches.db, "bound_hash", lambda s, b, purpose: hashlib.sha256(json.dumps(b, sort_keys=True).encode()).digest())
    return p


def test_exact_phone_integrates_interests_without_replacing_identity_source_or_restrictions():
    p, e = person(), source(advisor="Otro asesor")
    proposed = matches.proposed(p, e)
    values = proposed["custom"]
    assert proposed["interests"] == "Inglés | Turismo"
    assert values["pre_programas"] == "Inglés | Turismo"
    assert values["pre_import_ref"] == "original" and values["pre_import_hash"] == "original_hash"
    assert values["correo_preinscripcion"] == "actual@example.org" and values["pre_asesor"] == "Asesor previo"
    assert values["pre_fecha"] == "2026-10-01" and values["pre_ultima_fecha"] == "2026-12-10"
    assert values["_noContact"] is True and values["otra_clave"] == "conservar"
    assert set(proposed) == {"custom", "interests"}


def test_overflow_preserves_existing_values_and_source_notes_remain_available():
    p = person(Interests="x" * 300, CustomValues=json.dumps({"pre_programas": "y" * 500, "pre_fecha": "fecha desconocida"}))
    value = matches.proposed(p, source())
    assert value["interests"] == p["Interests"]
    assert value["custom"]["pre_programas"] == "y" * 500
    assert value["custom"]["pre_fecha"] == "fecha desconocida"


def test_phone_is_required_and_name_or_email_alone_never_selects_a_contact(monkeypatch):
    stub_plan(monkeypatch, roots=[])
    assert matches.plan(None, None, source())["state"] == "review"
    monkeypatch.setattr(matches, "candidates", lambda *a: pytest.fail("Invalid phone must not search"))
    assert matches.plan(None, None, source(phone="@persona"))["state"] == "review"


def test_different_names_in_source_do_not_overwrite_the_unique_phone_identity(monkeypatch):
    p = stub_plan(monkeypatch)
    result = matches.plan(None, None, source(review=["Nombres distintos comparten teléfono"]))
    assert result["state"] == "match" and result["contact_id"] == p["ContactId"]
    assert result["contact_name"] == "Nombre conservado"
    assert "_binding" not in matches.public(result)


def test_multiple_canonical_roots_require_reversible_identity_review(monkeypatch):
    p = person()
    stub_plan(monkeypatch, roots=[p, {**p, "ContactId": str(uuid4())}])
    result = matches.plan(None, None, source())
    assert result["state"] == "review" and len(result["candidates"]) == 2


def test_existing_aliases_resolve_to_one_canonical_and_deleted_contact_is_not_restored(monkeypatch):
    p = stub_plan(monkeypatch, roots=[person(), {**person(), "ContactId": str(uuid4())}])
    monkeypatch.setattr(matches, "primary", lambda *a: p["ContactId"])
    assert matches.plan(None, None, source())["state"] == "match"
    monkeypatch.setattr(matches.db, "one", lambda *a: person(CustomValues='{"_rinovaDeleted":true}'))
    assert matches.plan(None, None, source())["state"] == "review"


def test_durable_source_receipt_prevents_reintegration_with_a_new_operation(monkeypatch):
    e = source()
    monkeypatch.setattr(matches, "receipt", lambda *a: {"entry_hash": entry_hash(e), "contact_id": person()["ContactId"]})
    monkeypatch.setattr(matches, "candidates", lambda *a: pytest.fail("Receipt should short circuit"))
    assert matches.plan(None, None, e)["state"] == "integrated"
    assert matches.plan(None, None, source(programs=["Cocina"]))["state"] == "review"


def test_commit_requires_explicit_confirmation_and_bounded_unique_sources():
    item = {"entry": source(), "signature": "a" * 64}
    for changes in [{"confirmed": "true"}, {"confirmed": False}, {"items": [item] * 11}, {"items": [item, item]}]:
        with pytest.raises(ValidationError):
            matches.Apply.model_validate({"operation_id": str(uuid4()), "batch_id": str(uuid4()), "confirmed": True, "items": [item], **changes})


@pytest.mark.parametrize("stale", [False, True])
def test_commit_is_compare_and_swap_durable_and_does_not_send_or_grant(monkeypatch, stale):
    executed = []
    c = SimpleNamespace(rowcount=1, execute=lambda sql, *p: executed.append((sql, p)))
    @contextmanager
    def tx(*a, **kwargs):
        assert kwargs["permission"] == "crm.write"
        yield c
    monkeypatch.setattr(matches, "transaction", tx)
    monkeypatch.setattr(matches, "authorize", lambda *a: {"UserId": str(uuid4())})
    monkeypatch.setattr(matches.db, "institution", lambda *a: str(uuid4()))
    monkeypatch.setattr(matches.db, "replay", lambda *a: (b"digest", None))
    monkeypatch.setattr(matches.db, "record_operation", lambda *a: None)
    monkeypatch.setattr(matches.db, "audit", lambda *a, **k: None)
    stub_plan(monkeypatch)
    e = source()
    signature = matches.plan(c, None, e)["signature"]
    body = matches.Apply(operation_id=str(uuid4()), batch_id=str(uuid4()), confirmed=True,
                         items=[matches.Item(entry=e, signature="f" * 64 if stale else signature)])
    result = matches.apply(None, body)
    assert result["contacts_created"] == result["messages_created"] == result["consents_granted"] == 0
    sql = "\n".join(q for q, _ in executed)
    assert all(word not in sql for word in ["crm.Message", "SendJob", "Consent", "ControlMode", "Stage=", "Phone=", "Name="])
    assert result["items"][0]["state"] == ("review" if stale else "integrated")
    assert ("INSERT crm_workspace.Note" in sql) is not stale
    assert ("INSERT crm_access.SettingHistory" in sql) is not stale
    if not stale:
        assert "COALESCE(CustomValues,'{}')=?" in sql


def test_replay_does_not_access_contact_data(monkeypatch):
    @contextmanager
    def tx(*a, **k):
        yield None
    monkeypatch.setattr(matches, "transaction", tx)
    monkeypatch.setattr(matches, "authorize", lambda *a: {"UserId": str(uuid4())})
    prior = {"items": [{"state": "integrated"}]}
    monkeypatch.setattr(matches.db, "replay", lambda *a: (b"digest", prior))
    monkeypatch.setattr(matches, "plan", lambda *a: pytest.fail("Replayed write must not run"))
    body = matches.Apply(operation_id=str(uuid4()), batch_id=str(uuid4()), confirmed=True,
                         items=[matches.Item(entry=source(), signature="a" * 64)])
    assert matches.apply(None, body) == prior


def duplicate_rows(monkeypatch, *, grouped=False, both_grouped=False):
    first = person(Stage="Calificación")
    second = person(ContactId="00000000-0000-0000-0000-000000000002", Stage="Matriculado", Interests="Cocina", CustomValues='{"pre_programas":"Cocina","_noContact":true}')
    def rows(c, sql, *params):
        if "FROM crm.Contact" in sql:
            return [first, second]
        if "FROM crm_workspace.Merge" in sql:
            return [{"SourceContactId": str(uuid4()), "TargetContactId": p["ContactId"]} for p in ([first, second] if both_grouped else [first] if grouped else [])]
        return [{"ContactId": first["ContactId"]}]
    monkeypatch.setattr(matches.db, "rows", rows)
    return first, second


def test_unification_preserves_advanced_primary_all_interests_and_opt_out_metadata(monkeypatch):
    first, second = duplicate_rows(monkeypatch)
    result = matches.duplicate_plan(None, [first["ContactId"], second["ContactId"]], source())
    assert result["person"]["ContactId"] == second["ContactId"]
    assert result["person"]["Stage"] == "Matriculado"
    assert result["sources"] == [first["ContactId"]]
    assert set(result["proposal"]["interests"].split(" | ")) == {"Cocina", "Inglés", "Turismo"}
    assert result["proposal"]["custom"]["_noContact"] is True


@pytest.mark.parametrize("both", [False, True])
def test_unification_does_not_split_existing_groups_or_hide_an_advanced_record(monkeypatch, both):
    first, second = duplicate_rows(monkeypatch, grouped=True, both_grouped=both)
    assert matches.duplicate_plan(None, [first["ContactId"], second["ContactId"]], source()) is None


def test_multiple_root_plan_requires_explicit_opt_in_and_binds_both_records(monkeypatch):
    first, second = duplicate_rows(monkeypatch)
    monkeypatch.setattr(matches, "receipt", lambda *a: None)
    monkeypatch.setattr(matches, "candidates", lambda *a: [first, second])
    monkeypatch.setattr(matches, "primary", lambda c, contact: contact)
    monkeypatch.setattr(matches.db, "bound_hash", lambda s, b, purpose: hashlib.sha256(json.dumps(b, sort_keys=True).encode()).digest())
    assert matches.plan(None, None, source())["state"] == "review"
    approved = matches.plan(None, None, source(), True)
    assert approved["state"] == "match" and approved["merge_count"] == 1
    assert approved["contact_id"] == second["ContactId"]
    second["Stage"] = "Inscripción"
    assert matches.plan(None, None, source(), True)["signature"] != approved["signature"]


def test_phone_unification_requires_recent_authority_and_calls_reversible_workspace_merge(monkeypatch):
    executed, merged = [], []
    c = SimpleNamespace(rowcount=1, execute=lambda sql, *p: executed.append(sql))
    @contextmanager
    def tx(*args, **kwargs):
        assert kwargs["recent"] is True and kwargs["permission"] == "crm.write"
        yield c
    monkeypatch.setattr(matches, "transaction", tx)
    monkeypatch.setattr(matches, "authorize", lambda *a: {"UserId": str(uuid4())})
    monkeypatch.setattr(matches.db, "institution", lambda *a: str(uuid4()))
    monkeypatch.setattr(matches.db, "replay", lambda *a: (b"digest", None))
    monkeypatch.setattr(matches.db, "record_operation", lambda *a: None)
    monkeypatch.setattr(matches.db, "audit", lambda *a, **k: None)
    first, second = duplicate_rows(monkeypatch)
    monkeypatch.setattr(matches, "receipt", lambda *a: None)
    monkeypatch.setattr(matches, "candidates", lambda *a: [first, second])
    monkeypatch.setattr(matches, "primary", lambda c, contact: contact)
    monkeypatch.setattr(matches.db, "bound_hash", lambda s, b, purpose: hashlib.sha256(json.dumps(b, sort_keys=True).encode()).digest())
    e = source()
    signed = matches.plan(c, None, e, True)
    body = matches.Apply(operation_id=str(uuid4()), batch_id=str(uuid4()), confirmed=True, unify_exact_phone=True,
                         items=[matches.Item(entry=e, signature=signed["signature"])])
    native = SimpleNamespace(apply=lambda c, action, resource, command, actor: merged.append((action, command.sourceContactId, command.targetContactId)))
    result = matches.apply(None, body, native)
    assert merged == [("merge", first["ContactId"], second["ContactId"])]
    assert result["items"][0]["merge_count"] == 1
    assert all(word not in "\n".join(executed) for word in ["DELETE", "crm.Message", "Consent", "Stage=", "Name=", "Phone=", "ControlMode"])
