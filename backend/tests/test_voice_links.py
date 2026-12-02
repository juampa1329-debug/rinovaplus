import json
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.institutional import reply_delivery, voice_audio, voice_links
from app.institutional import whatsapp_gemini as messaging


@pytest.mark.parametrize("url", [
    "https://siieplus.online/SIIEWEBPLUS/PreIcfes/Inscripcion.html?grupo=1&modo=test#datos",
    "http://example.test/form%20name?a=1&b=2",
    "www.cbn.edu.co/inscripciones", "cbn.edu.co", "wa.me/573001234567",
    "ftp://example.test/archivo.pdf", "maps://maps.example.test/ruta",
    "mailto:admisiones@example.test", "tel:+573001234567", "sms:+573001234567",
    "geo:11.24,-74.20", "admisiones@example.test",
])
def test_actionable_addresses_are_kept_exact_in_text_and_never_spoken(url):
    spoken, companion = voice_links.separate(f"El curso dura 120 horas. Consulta {url}.")
    assert "120 horas" in spoken and url not in spoken
    assert companion == "Enlace:\n" + url
    assert voice_links.separate(spoken)[1] == ""


def test_markdown_labels_parentheses_and_repeated_links():
    url = "https://example.test/requisitos_(G1)?a=1#pasos"
    spoken, companion = voice_links.separate(
        f"Son 120 horas. [Formulario de inscripción]({url}). También ({url})."
    )
    assert "Formulario de inscripción" in spoken and url not in spoken
    assert companion == "Enlace:\nFormulario de inscripción:\n" + url
    assert "120 horas" in spoken


def test_all_different_links_are_preserved_in_order():
    urls = ["https://example.test/form?g=1", "https://example.test/form?g=2", "https://maps.example.test/sede"]
    spoken, companion = voice_links.separate("Inscríbete y ubica la sede: " + "\n".join(urls))
    assert all(url not in spoken and companion.count(url) == 1 for url in urls)
    assert [companion.index(url) for url in urls] == sorted(companion.index(url) for url in urls)


@pytest.mark.parametrize("text", [
    "https://example.test/form", "<https://example.test/form>",
    "[Formulario](https://example.test/form)",
    "https://example.test/a\nhttps://example.test/b",
])
def test_link_only_replies_need_no_voice(text):
    assert voice_links.separate(text)[0] == ""


@pytest.mark.parametrize("text", [
    "El abono es $220.000 y son 120 horas.", "A1 y A2 en un semestre; versión 3.1.",
    "Adjunto volante.pdf y requisitos.docx. ¿Tienes dudas?",
    "¡Hola! 😊 Tus clases son de 3 a 6 p. m.",
])
def test_information_without_links_is_unchanged(text):
    assert voice_links.separate(text) == (text, "")


def test_mixed_plan_orders_one_note_then_clickable_text_and_keeps_full_urls():
    url = "https://example.test/form?dato=" + "x" * 700
    parts = reply_delivery.plan_voice("Son 120 horas.", "Enlace:\n" + url,
        {"chars_per_message": 80, "typing_ms": 1500, "fragment_delay_ms": 4000}, "whatsapp")
    assert len(parts) == 2
    assert [p["kind"] for p in parts] == ["audio", "text"]
    assert [p["index"] for p in parts] == [0, 1]
    assert [p["delay_ms"] for p in parts] == [1500, 5500]
    assert parts[1]["text"] == "Enlace:\n" + url
    assert all(p["total"] == 2 for p in parts)
    assert len({p["id"] for p in parts}) == 2


@pytest.mark.parametrize("part_kind,media,expected", [
    ("audio", "fixture-media", None), ("text", None, None),
    ("audio", None, "voice_media_mismatch"), ("text", "fixture-media", "voice_media_mismatch"),
    (None, "fixture-media", None), (None, None, "voice_media_mismatch"),
])
def test_dispatch_binds_media_to_the_trusted_part_and_preserves_legacy(monkeypatch, part_kind, media, expected):
    settings = SimpleNamespace(ticket={"context": [[1, str(uuid4())]]})
    data = {"conversation": str(uuid4()), "voiceMedia": "fixture-media", "voiceOperation": str(uuid4())}
    record = {"conversation": data["conversation"], "media": "fixture-media", "profile": {}, "credential": "fixture-key"}
    monkeypatch.setattr(voice_audio, "one", lambda *_: {"ResultMetadata": json.dumps(record)})
    monkeypatch.setattr(voice_audio, "policy", lambda *_: SimpleNamespace(enabled=True, allows=lambda _: True))
    monkeypatch.setattr(voice_audio, "choose_profile", lambda *_a, **_kw: True)
    monkeypatch.setattr(voice_audio, "stored_key", lambda *_: ("unused", "fixture-key"))
    part = {"kind": part_kind} if part_kind else None
    payload = {"mediaId": media} if media else {}
    if expected:
        with pytest.raises(HTTPException, match=expected):
            voice_audio.authorize_dispatch(None, settings, data, payload, part)
    else:
        voice_audio.authorize_dispatch(None, settings, data, payload, part)
        # A text companion does not bypass revocation of the voice policy.
        monkeypatch.setattr(voice_audio, "choose_profile", lambda *_a, **_kw: None)
        with pytest.raises(HTTPException, match="voice_configuration_changed"):
            voice_audio.authorize_dispatch(None, settings, data, payload, part)


def test_unseparated_link_cannot_reserve_or_call_paid_synthesis(monkeypatch):
    monkeypatch.setattr(voice_audio, "transaction", lambda *_a, **_kw: pytest.fail("No reservation or synthesis allowed"))
    assert voice_audio.generate(None, {}, {}, "Abre https://example.test/form", None, [], lambda: None) == (None, "voice_links_require_text")


def test_real_dispatch_keeps_voice_and_link_order_and_stops_both_in_human(monkeypatch):
    settings = SimpleNamespace(ticket={"context": [[1, str(uuid4())]]})
    parts = reply_delivery.plan_voice("Son 120 horas.", "https://example.test/form", {}, "whatsapp")
    data = {"response_parts": parts, "voiceMedia": "fixture-media", "voiceOperation": str(uuid4()),
            "identity": str(uuid4()), "conversation": str(uuid4()), "generation": "grounded-v1",
            "incoming": str(uuid4()), "external_incoming": "wamid.fixture", "modelBinding": {}, "contextBinding": "current"}
    state = {"human": False, "previous": "queued"}
    def source(*_):
        if state["human"]:
            raise HTTPException(409, "gemini_whatsapp_control_or_history_changed")
        return {}, {}, {}
    monkeypatch.setattr(messaging, "source", source)
    monkeypatch.setattr(messaging, "model_config", lambda *_: ({}, {}, {}))
    monkeypatch.setattr(messaging, "reply_context", lambda *_: {"fingerprint": "current"})
    monkeypatch.setattr(messaging, "one", lambda *_: {"ResultMetadata": json.dumps(data)})
    monkeypatch.setattr(reply_delivery, "one", lambda *_: {"State": state["previous"], "Spaced": 1})
    record = {"conversation": data["conversation"], "media": data["voiceMedia"], "profile": {}, "credential": "fixture-key"}
    monkeypatch.setattr(voice_audio, "one", lambda *_: {"ResultMetadata": json.dumps(record)})
    monkeypatch.setattr(voice_audio, "policy", lambda *_: SimpleNamespace(enabled=True, allows=lambda _: True))
    monkeypatch.setattr(voice_audio, "choose_profile", lambda *_a, **_kw: True)
    monkeypatch.setattr(voice_audio, "stored_key", lambda *_: ("unused", "fixture-key"))
    def dispatch(index):
        part = parts[index]
        messaging.dispatch_authorized(None, settings,
            {"MessageId": part["id"], "IdentityId": data["identity"], "IntegrationId": str(uuid4())},
            {"body": part["text"], "automationId": str(uuid4()), "replyPartIndex": index,
             "typingMessageId": data["external_incoming"], **({"mediaId": data["voiceMedia"]} if index == 0 else {})})
    dispatch(0)
    with pytest.raises(HTTPException, match="reply_group_waiting_previous"):
        dispatch(1)
    state["previous"] = "accepted"
    dispatch(1)
    state["human"] = True
    for index in (0, 1):
        with pytest.raises(HTTPException, match="gemini_whatsapp_control_or_history_changed"):
            dispatch(index)
