import json
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.institutional import channel_events, financial_guidance, sales_context, siie_agent
from app.institutional import whatsapp_notices as notices
from test_grounded_social_replies import test_message_worker_sends_generated_text_or_hands_off as worker


@pytest.mark.parametrize("body,origin,expected", [
    ("¡Hola! Quiero más información", None, "conserva texto legible"),
    ("[unsupported]", {"authority": "signed_ad_referral_not_program_facts", "headline": "Electrónica"}, "conserva texto legible"),
    ("[unsupported]", {"authority": "untrusted"}, "WhatsApp no entregó"),
    ("[unsupported]", None, "WhatsApp no entregó"),
])
def test_unavailable_attachment_does_not_discard_legible_ad_context(body, origin, expected):
    value = {"query": json.dumps({"anuncio_de_origen": origin}), "system": "base", "components": {}, "fingerprint": "old"}
    notices.enrich(value, body)
    assert expected in value["system"]
    assert "pide que lo reenvíe" not in value["system"]
    assert value["fingerprint"] != "old" and value["components"]["system"]


def test_revoke_is_a_readable_notice_and_never_starts_a_model_turn():
    assert notices.display("[revoke]") == "Mensaje eliminado por el contacto"
    assert notices.display("[revoke]", "outgoing") == "Mensaje eliminado"
    assert notices.display("[unsupported]") == notices.UNAVAILABLE
    assert notices.display("consulta normal") == "consulta normal"
    assert not channel_events.replyable_message("whatsapp", {"type": "revoke", "id": "wamid.synthetic"})
    assert channel_events.bounded_provider({"revoke": {"original_message_id": "wamid.original"}, "unsupported": {"type": "link_preview"}}) == {
        "revoke": {"original_message_id": "wamid.original"}, "unsupported": {"type": "link_preview"}}


def test_transport_diagnostic_exposes_structure_without_customer_or_ad_copy():
    value = {"type": "unsupported", "unsupported": {"type": "link_preview"},
        "text": {"body": "private customer text"}, "errors": [{"code": 131051, "message": "private error"}],
        "referral": {"source_id": "123", "source_type": "ad", "headline": "private copy"}}
    assert notices.diagnostic_code(value) == "whatsapp_unsupported_link_preview_text1_referral1_error131051"
    assert notices.diagnostic_code({"type": "unsupported", "errors": None, "unsupported": {"type": []}}) == "whatsapp_unsupported_unknown_text0_referral0_errorother"
    assert notices.diagnostic_code({"type": "text"}) is None


def test_whatsapp_system_notice_is_visible_without_starting_a_customer_turn(monkeypatch):
    from datetime import datetime
    from app.institutional import contact_lifecycle, comment_private

    statements = []

    def execute(sql, *args):
        statements.append((sql, args))
        return SimpleNamespace(fetchone=lambda: (1, "open", "ai") if "SELECT 1,State" in sql else None)

    monkeypatch.setattr(channel_events, "institution", lambda _: "institution")
    monkeypatch.setattr(channel_events, "message_time", lambda *_: datetime(2026, 12, 19))
    monkeypatch.setattr(channel_events, "one", lambda *_: {"IdentityId": "identity", "ContactId": "contact", "ConversationId": "chat"})
    monkeypatch.setattr(contact_lifecycle, "retired_identity", lambda *_: None)
    monkeypatch.setattr(comment_private, "incoming_source", lambda *_: None)
    provider = {"type": "system", "id": "wamid.synthetic"}
    channel_events.incoming(SimpleNamespace(execute=execute), SimpleNamespace(), {
        "Channel": "whatsapp", "IntegrationId": "account",
    }, {"author": "CO.synthetic", "text": "[system]", "external": provider["id"], "provider": provider})

    assert notices.display("[system]") == notices.SYSTEM
    assert notices.diagnostic_code(provider) == "whatsapp_system_notice"
    assert not channel_events.replyable_message("whatsapp", provider)
    assert any("[system]" in args for _, args in statements)
    assert any("wa_system_notice" in str(args) for _, args in statements)
    assert not any("LastIncomingAt" in sql or "Unread" in sql for sql, _ in statements)


def test_new_routes_use_existing_inbox_and_administrative_permissions():
    from app.institutional.api import core_permission
    assert core_permission("/api/institution/service-recovery", "GET") == ("inbox.read", "inbox")
    assert core_permission("/api/institution/service-recovery", "POST") == ("inbox.write", "inbox")
    assert core_permission("/api/institution/diagnostics/whatsapp-notices", "GET") == ("users.manage", None)


def test_ad_card_uses_actual_referral_and_rejects_arbitrary_preview_hosts():
    from app.institutional.sales_referrals import card
    value = {"referral": {"source_id": "123", "source_type": "ad", "headline": "Mantenimiento", "body": "3 semestres",
        "source_url": "https://fb.me/ad", "image_url": "https://scontent.xx.fbcdn.net/preview.jpg", "ctwa_clid": "not-for-display"}}
    assert card(value) == {"headline": "Mantenimiento", "body": "3 semestres", "source_url": "https://fb.me/ad", "image_url": "https://scontent.xx.fbcdn.net/preview.jpg"}
    value["referral"]["image_url"] = "https://fbcdn.net.attacker.example/image"
    assert "image_url" not in card(value)
    assert card({"type": "unsupported"}) is None


def test_draft_and_automatic_context_share_unavailable_ad_guidance(monkeypatch):
    from app.institutional import grounded_replies as replies
    monkeypatch.setattr(replies, "setting", lambda *_: {"document": {}, "revision": 1})
    monkeypatch.setattr(replies, "rows", lambda *_: [])
    monkeypatch.setattr(replies, "search", lambda *_: [])
    monkeypatch.setattr(replies, "effective", lambda *_: {"shared": [], "conversation": []})
    monkeypatch.setattr(replies, "Catalog", lambda *_: SimpleNamespace(read_context=lambda *_: {"material": {}}))
    referral = {"authority": "signed_ad_referral_not_program_facts", "headline": "Electrónica", "source_id": "123"}
    value = replies.context(None, SimpleNamespace(), "[unsupported]",
                            selection={"configuration": {}, "ad_referral": referral})
    assert "conserva texto legible o una referencia autenticada" in value["system"]
    assert json.loads(value["query"])["anuncio_de_origen"] == referral


def test_ad_origin_uses_verified_exact_event_when_projection_has_no_referral(monkeypatch):
    from pglast import parse_sql
    from app.institutional import sales_referrals as referrals
    from app.institutional.operations_policy import layout
    from app.institutional.postgres_dialect import postgres_sql
    query = []
    reference = {"source_id": "123", "headline": "Mantenimiento", "ctwa_clid": "private-click"}
    def one(_c, sql, *params):
        query.append(sql)
        parse_sql(postgres_sql(sql, layout()["tables"]).replace("%s", "NULL"))
        assert params == ("institution", "thread", 7)
        return {"Payload": "{}", "EventPayload": json.dumps({"provider": {"referral": reference}}), "MessageId": "ad", "Sequence": 6}
    monkeypatch.setattr(referrals.db, "one", one)
    monkeypatch.setattr(referrals.db, "institution", lambda *_: "institution")
    monkeypatch.setattr(referrals, "links", lambda *_: {"items": [], "revision": 0})
    result = referrals.origin(None, None, "thread", 7)
    assert result["headline"] == "Mantenimiento" and result["sequence"] == 6
    assert "ctwa_clid" not in result
    assert "r.Authentication='verified'" in query[0] and "w.IntegrationId=x.IntegrationId" in query[0]
    assert "w.ProviderEventId COLLATE Latin1_General_100_BIN2=x.ExternalId" in query[0]
    assert "w.Kind='message'" in query[0] and "m.Direction='incoming'" in query[0]


@pytest.mark.parametrize("question", ["Podrían confirmarme si ya aparece el pago de la primera cuota",
    "Por favor podrían enviarme el volante de la siguiente cuota", "Envíame mi volante"])
def test_paused_pilot_explains_without_claiming_a_payment_or_issuing_pdf(question):
    reply = financial_guidance.unavailable_fallback({"siie_service_context": {"entorno": "test"}}, question)
    assert "no realices pagos" in reply and "No necesitas repetir" in reply
    assert "No tengo una confirmación actual" in reply
    assert financial_guidance.unavailable_fallback({"siie_tool_context": {"public": {"entorno": "test"}}}, question) is None


@pytest.mark.parametrize("question", ["Quiero hablar con un asesor sobre mi volante", "Quiero un reembolso",
    "Cambia mi plan de pago", "hola", "No quiero un volante"])
def test_real_human_requests_exceptions_and_negations_do_not_get_paused_service_fallback(question):
    assert financial_guidance.unavailable_fallback({}, question) is None


def test_first_installment_does_not_route_to_early_childhood():
    program = {"program_id": 1, "name": "ATENCION INTEGRAL A PRIMERA INFANCIA / PREESCOLAR"}
    assert sales_context.matches([program], {}, "¿Aparece el pago de la primera cuota?") == []
    assert sales_context.matches([program], {}, "Me interesa primera infancia") == [program]


@pytest.mark.parametrize("mismatch", [None, "identity", "conversation", "integration"])
def test_closed_service_context_is_scoped_and_has_no_financial_details(monkeypatch, mismatch):
    data = {k: str(uuid4()) for k in ("identity", "conversation", "integration")}
    private = {"environment": {"base_url": "https://siieplus.online/SIIEWebPlusTest/"},
        "sender": {"identity_id": data["identity"], "conversationId": data["conversation"], "channelAccountId": data["integration"]},
        "registration": {"documento": "must-not-be-disclosed"}, "order": {"id": "private"}}
    if mismatch:
        field = {"identity": "identity_id", "conversation": "conversationId", "integration": "channelAccountId"}[mismatch]
        private["sender"][field] = str(uuid4())
    monkeypatch.setattr(siie_agent.environments, "configured", lambda: True)
    monkeypatch.setattr(siie_agent.environments, "require", lambda _: None)
    monkeypatch.setattr(siie_agent.db, "institution", lambda _: "fixture")
    monkeypatch.setattr(siie_agent.db, "rows", lambda *_: [{"Section": "sf:" + uuid4().hex}])
    monkeypatch.setattr(siie_agent.finance, "flow", lambda *_: {"private": private})
    value = siie_agent.service_scope(None, SimpleNamespace(), data)
    assert value == (None if mismatch else {"entorno": "test", "tools_available": False})


@pytest.mark.parametrize("answer", [None, "Ya confirmé tu pago y generé el PDF."])
@pytest.mark.parametrize("interrupted", [False, True])
def test_worker_replies_to_paused_pilot_without_handoff_or_tools(monkeypatch, answer, interrupted):
    monkeypatch.setattr(siie_agent, "AgentFinance", lambda *_: pytest.fail("Paused pilot must never run financial tools"))
    worker(monkeypatch, answer=answer, with_backup=False, with_projection=False, interrupted=interrupted,
           payment_case=("Por favor podrían enviarme el volante de la siguiente cuota", "paused_test"))
