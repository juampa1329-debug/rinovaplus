import json
from types import SimpleNamespace

import pytest

from app.institutional import channel_events, whatsapp_contact_form as form


def message(raw=None, *, identifier="wamid.form", sender="573000000001"):
    details = {
        "screen_0_Name_0": "  Lucía  Pérez  ",
        "screen_0_Email_1": "lucia@example.invalid",
        "flow_token": "synthetic-token",
        "document": "123456789",
    }
    return {
        "id": identifier,
        "from": sender,
        "type": "interactive",
        "interactive": {"type": "nfm_reply", "nfm_reply": {
            "response_json": json.dumps(details) if raw is None else raw,
        }},
    }


def envelope(*messages):
    return {"entry": [{"id": "account", "changes": [{"field": "messages", "value": {
        "messaging_product": "whatsapp",
        "metadata": {"phone_number_id": "phone-id"},
        "messages": messages,
    }}]}]}


@pytest.mark.parametrize("name_key,email_key", form.ADMISSIONS_FIELDS)
def test_normalization_carries_only_a_flag_for_the_contact_form(name_key, email_key):
    provider = message(json.dumps({
        name_key: "  Lucía  Pérez  ", email_key: "lucia@example.invalid",
        "flow_token": "synthetic-token", "document": "123456789",
    }))
    effect = channel_events.normalize("meta", envelope(provider))[0]
    assert effect["whatsapp_contact_form"] is True
    assert form.contact_details(provider) == {"name": "Lucía Pérez", "email": "lucia@example.invalid"}
    stored = json.dumps(effect)
    assert all(v not in stored for v in ("screen_0_", "synthetic-token", "lucia@example.invalid", "123456789"))


def test_general_ad_overview_lists_its_areas_and_preserves_program_routing():
    ad = {
        "source_type": "ad",
        "authority": "signed_ad_referral_not_program_facts",
        "body": "Salud, Tecnología, Logística, Gastronomía, Administración, Turismo "
                "y nuestro Centro de Idiomas. #Educación",
    }
    reply = form.school_overview(ad, False)
    assert all("• " + school in reply for school in (
        "Salud", "Tecnología", "Logística", "Gastronomía", "Administración", "Turismo", "Centro de Idiomas",
    ))
    assert "• Educación" not in reply and "¿Cuál escuela o programa" in reply
    assert form.school_overview(ad, True) is None
    assert form.school_overview({**ad, "program_id": 10}, False) is None
    assert form.school_overview({**ad, "authority": ""}, False) is None
    assert form.school_overview({**ad, "body": "Técnico Auxiliar en Salud Oral"}, False) is None


@pytest.mark.parametrize("raw", [
    "invalid json",
    "[]",
    '{"screen_0_Name_0":"Lucia","screen_0_Email_1":"invalid"}',
    '{"screen_0_Name_0":"Lucia","screen_0_Email_1":"a@example.invalid","screen_0_Email_1":"b@example.invalid"}',
    '{"screen_0_Name_0":"https://example.invalid","screen_0_Email_1":"a@example.invalid"}',
    '{"screen_0__0":"Lucia","screen_0_Email_1":"a@example.invalid"}',
    '{"screen_0__0":"Lucia","screen_0__1":"invalid"}',
    '{"screen_0_Name_0":"Lucia","screen_0_Email_1":"a@example.invalid","screen_0__0":"Sara","screen_0__1":"b@example.invalid"}',
    '{"name":"Lucia","email":"a@example.invalid"}',
])
def test_unknown_or_invalid_form_fields_neither_become_text_nor_trigger_a_reply(raw):
    provider = message(raw)
    effect = channel_events.normalize("meta", envelope(provider))[0]
    assert form.contact_details(provider) is None
    assert "whatsapp_contact_form" not in effect
    assert not channel_events.replyable_message("whatsapp", effect["provider"])


@pytest.mark.parametrize("case", ["match", "wrong_sender", "wrong_account", "ambiguous", "purged"])
def test_form_is_restored_from_the_verified_envelope_for_its_exact_message(monkeypatch, case):
    observed = []

    def read(_c, sql, *params):
        observed.append((sql, params))
        if case != "purged":
            return dict(ReceiptId="receipt", EndpointId="endpoint", BodyNonce=b"n", BodyCiphertext=b"c")

    received = message(sender="other" if case == "wrong_sender" else "573000000001")
    messages = [received, message(identifier="wamid.sibling")] if case != "ambiguous" else [received, received]
    monkeypatch.setattr(form.db, "one", read)
    monkeypatch.setattr(form.db, "institution", lambda _: "institution")
    monkeypatch.setattr(form.db, "key", lambda _: b"key")
    monkeypatch.setattr(form, "body_owner", lambda *args: args[1:])
    monkeypatch.setattr(form, "unseal", lambda *_: json.dumps(envelope(*messages)))
    verified = form.from_receipt(None, None, {"ReceiptId": "receipt", "EndpointId": "endpoint"}, {
        "author": "573000000001", "route": "other" if case == "wrong_account" else "phone-id", "external": "wamid.form",
    })
    assert bool(verified) == (case == "match")
    assert "Authentication='verified'" in observed[0][0]
    assert observed[0][1] == ("institution", "receipt", "endpoint")


@pytest.mark.parametrize("name,email,enabled,deleted,changes", [
    ("573000000001", "", True, False, True),
    ("Nombre validado", "", True, False, True),
    ("Nombre validado", "existente@example.invalid", True, False, False),
    ("Nombre validado", "", False, False, False),
    ("573000000001", "", True, True, False),
])
def test_fills_only_available_fields_on_the_canonical_crm_contact(
    monkeypatch, name, email, enabled, deleted, changes
):
    from app.institutional import workspace

    writes = []
    c = SimpleNamespace(execute=lambda *args: writes.append(args))
    fields = {"_rinovaDeleted": deleted, "unrelated": "keep", form.EMAIL_FIELD: email}
    monkeypatch.setattr(workspace, "primary", lambda _c, identity: "canonical")
    monkeypatch.setattr(form.db, "one", lambda _c, _sql, identity: {
        "Name": name, "Phone": "573000000001", "CustomValues": json.dumps(fields),
    } if identity == "canonical" else None)
    monkeypatch.setattr(form, "read_configuration", lambda *_a, **_kw: (
        SimpleNamespace(fields=[SimpleNamespace(active=enabled, key=form.EMAIL_FIELD)]), None,
    ))
    form.apply(c, {"ContactId": "source", "ExternalId": "573000000001"}, {
        "name": "Lucía Pérez", "email": "lucia@example.invalid",
    })
    assert bool(writes) == changes
    if changes:
        _, saved, values, contact = writes[0]
        assert saved == ("Lucía Pérez" if name == "573000000001" else name)
        assert json.loads(values) == {**fields, form.EMAIL_FIELD: "lucia@example.invalid"}
        assert contact == "canonical"
