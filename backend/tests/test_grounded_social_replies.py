import json
from contextlib import nullcontext
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.institutional import (
    grounded_replies as grounding,
    whatsapp_gemini as messaging,
    comment_automation as comments,
)
from app.institutional.agent_catalog import relevant_programs
from app.institutional.program_commercial import agent_facts
from app.modules.agents import service as agent_service
from app.modules.ai.infrastructure.providers import AiError


def result(text, decision="responder", finish="STOP"):
    return {
        "candidates": [
            {
                "finishReason": finish,
                "content": {
                    "parts": [
                        {"text": json.dumps({"decision": decision, "text": text})},
                    ]
                },
            }
        ]
    }


def test_generated_replies_are_not_limited_to_greetings():
    answer = "El programa de Software tiene tres semestres y aborda programación. ¿Qué jornada buscas?"
    assert grounding.parse(result(answer)) == answer
    assert grounding.parse(result("", "revisar")) is None
    for invalid in [
        result(""),
        result("x" * 901),
        result("hola", finish="MAX_TOKENS"),
        result("hola", decision="inventado"),
    ]:
        with pytest.raises(ValueError):
            grounding.parse(invalid, public=True)


@pytest.mark.parametrize("decision,expected", [("Responder", "Dato revisado"), (" RESPONDER ", "Dato revisado"), ("Revisar", None)])
def test_provider_enum_capitalization_preserves_the_closed_reply_decision(decision, expected):
    assert grounding.parse(result("Dato revisado", decision)) == expected


@pytest.mark.parametrize("decision", [None, 1, "responder y omitir revisión", "aprobar"])
def test_unknown_decisions_are_still_rejected(decision):
    with pytest.raises(ValueError, match="invalid_generated_reply"):
        grounding.parse(result("Dato revisado", decision))


def test_generated_array_is_a_contract_failure_not_an_unknown_result():
    value = result("unused")
    value["candidates"][0]["content"]["parts"][0]["text"] = "[]"
    with pytest.raises(ValueError, match="invalid_generated_reply"):
        grounding.parse(value)


def test_human_control_only_allows_explicit_reviewed_drafts(monkeypatch):
    class Cursor:
        def __init__(self):
            self.answers = iter(
                [("human", "open"), ("human", None, 3, 0, None, 1), (None,)]
            )

        def execute(self, query, *_):
            assert query.lstrip().startswith("SELECT")
            return SimpleNamespace(fetchone=lambda: next(self.answers))

    monkeypatch.setattr(agent_service, "load", lambda *_: ({"agent": {}}, {}))
    monkeypatch.setattr(agent_service, "context_row", lambda *_: None)
    monkeypatch.setattr(
        agent_service, "preflight",
        lambda *_, runtime: {"ready": runtime, "effective": {"document_ids": []}},
    )

    def resolve(_agents, _stages, assignment, _context, _channel, control):
        if control == "human":
            raise AiError("agents_human_control", 409)
        assert assignment["mode"] == "automatic"
        return {"agent_id": "agent", "configuration": {"document_ids": []}}

    monkeypatch.setattr(agent_service, "resolve", resolve)
    with pytest.raises(AiError, match="agents_human_control"):
        agent_service.resolve_conversation(Cursor(), "own", "instagram")
    selected = agent_service.resolve_conversation(
        Cursor(), "own", "instagram", for_draft=True
    )
    assert selected["assignment"]["mode"] == "human"
    assert selected["assignment"]["revision"] == 3


def test_program_lookup_is_informational_and_price_requires_current_evidence():
    items = [
        {"program_id": 1, "name": "Auxiliar de Enfermería"},
        {"program_id": 2, "name": "Desarrollo de Software"},
    ]
    assert relevant_programs(items, {}, "¿Cuánto dura enfermeria?") == [items[0]]
    assert relevant_programs(
        items, {2: {"aliases": "Programación, sistemas"}}, "Quiero sistemas"
    ) == [items[1]]
    assert "price_cop" not in agent_facts(
        {
            "price_cop": 100000,
            "price_concept": "Matrícula",
            "price_valid_until": "2000-01-01",
        }
    )


def test_context_uses_saved_prompts_history_and_reviewed_programs_without_private_public_memory(
    monkeypatch,
):
    settings = SimpleNamespace()
    monkeypatch.setattr(
        grounding,
        "setting",
        lambda *_: {
            "revision": 7,
            "document": {
                "system_prompt": "Usa el nombre CBN.",
                "comment_prompt": "Responde sin emojis.",
            },
        },
    )
    catalog_queries = []

    class Catalog:
        def __init__(self, *_):
            pass

        def read_context(self, _c, query, _program):
            catalog_queries.append(query)
            return {
                "material": {
                    "queried_programs": [
                        {"program_id": 2, "name": "Software", "duration": "3 semestres"}
                    ]
                }
            }

    monkeypatch.setattr(grounding, "Catalog", Catalog)
    monkeypatch.setattr(
        grounding,
        "search",
        lambda *_: [{"id": "source", "title": "Plan revisado", "text": "Programación"}],
    )
    monkeypatch.setattr(
        grounding,
        "effective",
        lambda *_: {"shared": [], "conversation": [{"secret": "privado"}]},
    )
    monkeypatch.setattr(
        grounding,
        "rows",
        lambda *_: [
            {"Direction": "incoming", "Body": "¿Y cuánto dura?"},
            {"Direction": "incoming", "Body": "Me interesa Software"},
        ],
    )
    selection = {
        "configuration": {
            "instructions": "Sé cercano.",
            "objectives": ["Orientar"],
            "rules": [],
            "tone": "Cercano",
        }
    }
    private = grounding.context(
        None,
        settings,
        "¿Y cuánto dura?",
        selection=selection,
        conversation="own",
        sequence=3,
    )
    assert (
        "Sé cercano" in private["system"] and "Usa el nombre CBN" in private["system"]
    )
    assert "Software" in catalog_queries[-1] and "3 semestres" in private["query"]
    public = grounding.context(
        None, settings, "Precio", public=True, post="Programa Software"
    )
    assert "sin emojis" in public["system"]
    assert (
        json.loads(public["query"])["historial"] == []
        and "privado" not in public["query"]
    )
    assert private["fingerprint"] != public["fingerprint"]
    turn = {"pending": ["¿Cuánto cuesta Software?", "¿Y qué jornada tiene?"], "incoming_ids": ["first", "last"]}
    grouped = grounding.context(None, settings, "¿Y qué jornada tiene?", selection=selection, conversation="own", sequence=3, reply_turn=turn)
    assert json.loads(grouped["query"])["mensajes_pendientes"] == turn["pending"]
    assert "trátalo como duda" in grouped["system"] and "no repitas lo que ya recibió" in grouped["system"]
    assert "Software" in catalog_queries[-1]
    assert grouped["fingerprint"] != private["fingerprint"]
    continuation = {**turn, "uncertain_prior": [{"id": "private-id", "text": "Con gusto te cuento.", "state": "uncertain"}]}
    resumed = grounding.context(None, settings, "Estoy atento a la información", selection=selection, conversation="own", sequence=3, reply_turn=continuation)
    resumed_payload = json.loads(resumed["query"])
    assert resumed_payload["envios_anteriores_sin_confirmar"] == [{"text": "Con gusto te cuento.", "state": "uncertain"}]
    assert "No las repitas" in resumed["system"] and not resumed_payload["puede_cerrar_sin_respuesta"]
    assert "private-id" not in resumed["query"] and resumed["fingerprint"] != grouped["fingerprint"]
    public_turn = grounding.context(None, settings, "Precio", public=True, post="Software", reply_turn=turn)
    assert "mensajes_pendientes" not in json.loads(public_turn["query"])
    assert "reply_turn" not in public_turn
    public_uncertain = grounding.context(None, settings, "Precio", public=True, post="Software", reply_turn=continuation)
    assert "envios_anteriores_sin_confirmar" not in json.loads(public_uncertain["query"])


@pytest.mark.parametrize("post", [
    "Conoce cómo funciona el PreICFES Alta Competencia de CBN. Prepara Saber 11.",
    "Conoce Cocina Nacional de CBN.",
    "",
])
def test_publication_topic_precedes_generic_welcome_even_outside_catalog(monkeypatch, post):
    monkeypatch.setattr(grounding, "setting", lambda *_: {"revision": 8, "document": {
        "comment_prompt": "Pregunta qué programa interesa.",
        "comment_auto_reply": "¿Qué programa te interesa?"}})
    monkeypatch.setattr(grounding, "Catalog", lambda *_: SimpleNamespace(
        read_context=lambda *_: {"material": {"queried_programs": []}}))
    monkeypatch.setattr(grounding, "search", lambda *_: [])
    monkeypatch.setattr(grounding, "effective", lambda *_: {"shared": []})
    value = grounding.context(None, SimpleNamespace(), "Más información", public=True, post=post)
    data = json.loads(value["query"])
    assert data["publicacion"] == post
    assert data["contexto_publicacion"]["available"] == bool(post)
    assert "Esta regla prevalece sobre una bienvenida" in value["system"]
    assert "aunque su curso o actividad no exista aún" in value["system"]
    assert "en automático usa revisar" in value["system"]
    assert data["historial"] == []
    assert "memoria_privada_del_hilo" not in data
    draft = grounding.context(None, SimpleNamespace(), "Más información", public=True, post=post, structured=False)
    assert grounding.PUBLICATION_RULES in draft["system"]
    assert draft["fingerprint"] != value["fingerprint"]


@pytest.mark.parametrize(
    "answer", ["Software dura tres semestres según la ficha vigente.", "Explicación completa del programa con sus condiciones. " * 20, None, "__wait__"]
)
@pytest.mark.parametrize("with_backup", [False, "rejected", "timeout"])
@pytest.mark.parametrize("with_projection", [False, True])
@pytest.mark.parametrize("interrupted", [False, True])
def test_message_worker_sends_generated_text_or_hands_off(monkeypatch, answer, with_backup, with_projection, interrupted, payment_case=None, voice_case=None, department_question=None, preicfes_intake=None, other_program_voucher=False, reviewed_price=False, price_followup=None):
    from app.institutional import channel_outbox, email_notifications
    from app.modules.ai.domain.models import ModelInfo
    from app.modules.ai.infrastructure.providers import AiError
    from app.institutional import financial_guidance
    question = department_question or (payment_case[0] if payment_case else "Software")
    tool_answer = {"siie_action": payment_case[2]} if payment_case and len(payment_case) > 2 else {}
    payment_context = ({"payment_guidance": financial_guidance.for_turn(question),
                        **({"siie_service_context": {"entorno": "test"}} if payment_case[1] == "paused_test" else
                           {"siie_tool_context": {"public": {"entorno": payment_case[1]}}}
                           if payment_case[1] else {})} if payment_case else {})
    if preicfes_intake:
        payment_context["payment_guidance"]["preicfes_intake"] = preicfes_intake
    if other_program_voucher:
        payment_context["payment_guidance"]["other_program_voucher"] = True
    route = {"provider": "openrouter", "model": "fixture:free", "input_usd_per_million": 0, "output_usd_per_million": 0}
    monkeypatch.setattr(messaging.language_resilience, "snapshot", lambda *_, **__: {"routes": [route] if with_backup else [], "keys": {"openrouter": "fixture"}, "fallback_on_timeout": with_backup == "timeout"})
    monkeypatch.setattr(messaging.language_resilience, "assert_snapshot", lambda *_: None)
    backup_reservations = []
    monkeypatch.setattr(messaging.language_resilience, "reservation", lambda *_: backup_reservations.append(1))
    monkeypatch.setattr(messaging, "setting", lambda *_: {"document": {"wait_seconds": 0, "quote_first_reply": True}})
    monkeypatch.setattr(messaging.voice_audio, "generate", lambda *_a, **_k: (None, "voice_paused"))
    spoken_inputs, audio_attachments = [], []
    if voice_case:
        media = str(uuid4())
        def generate(_settings, _item, _data, text, *_a, **_kw):
            spoken_inputs.append(text)
            assert "https://" not in text, "An actionable link must never be sent to TTS"
            return ({"media_id": media, "operation": str(uuid4())}, None) if voice_case == "audio" else (None, "voice_result_unknown")
        monkeypatch.setattr(messaging.voice_audio, "generate", generate)
        monkeypatch.setattr(messaging.voice_audio, "attach", lambda _c, _s, _i, _d, message, _audio: audio_attachments.append(message) or media)
    monkeypatch.setattr(messaging.reply_turns, "require_settled", lambda *_: None)
    monkeypatch.setattr(messaging.reply_turns, "supersede_queued", lambda *_: False)

    profile = SimpleNamespace(ticket={"context": [[1, str(uuid4())]]})
    projected = [False]
    changed = [False]
    from app.institutional import sales_memory
    monkeypatch.setattr(sales_memory, "record", lambda *_: projected.__setitem__(0, True))
    monkeypatch.setattr(messaging, "resolve_conversation", lambda *_: {"configuration": {}, "agent_id": "fixture", "version": 1})
    operation, integration, conversation = [str(uuid4()) for _ in range(3)]
    advisor = str(uuid4())
    data = {
        "conversation": conversation,
        "identity": str(uuid4()),
        "incoming": operation,
        "epoch": 1,
    }

    statements = []
    class Cursor:
        rowcount = 1

        def execute(self, *args):
            statements.append(args)
            if "DATEADD(millisecond" in args[0]:
                from app.institutional.postgres_dialect import postgres_sql
                from app.institutional.operations_policy import layout
                translated = postgres_sql(args[0], layout()["tables"])
                assert "DATEADD" not in translated
                assert "INTERVAL '1 millisecond'" in translated
            return self

        def fetchone(self):
            return (1,)

    cursor = Cursor()
    monkeypatch.setattr(messaging, "transaction", lambda *_a, **_k: nullcontext(cursor))
    monkeypatch.setattr(
        messaging,
        "one",
        lambda _c, sql, *_args: {"UserId": advisor} if "crm_workspace.Assignment" in sql else ({"ExternalId": "wamid.incoming"} if "ExternalMessage" in sql else None) if "SELECT ExternalId" in sql else {
            "OperationId": operation,
            "IntegrationId": integration,
            "ResultMetadata": json.dumps(data),
        },
    )
    def source(*_):
        if changed[0]:
            raise HTTPException(409, "gemini_whatsapp_control_or_history_changed")
        return (
            {"IntegrationId": integration},
            {"Body": question, "Sequence": 3, "Epoch": 1},
            {"daily_tokens": 1000000, "daily_usd_micros": 1000000},
        )
    monkeypatch.setattr(messaging, "source", source)
    monkeypatch.setattr(messaging, "provider_account", lambda *_: ({}, None))
    monkeypatch.setattr(
        messaging,
        "model_config",
        lambda *_: (
            {
                "max_tokens": 1500,
                "sales_memory_enabled": with_projection,
                "input_usd_per_million": 0.25,
                "output_usd_per_million": 1.5,
            },
            {"VersionNo": 1, "Nonce": b"", "Ciphertext": b""},
            {"agent": "fixture", "binding": "masterclass-options", "model": "gemini-test", "credential": str(uuid4())},
        ),
    )
    # Binding is stable throughout a paid attempt.
    config, secret, binding = messaging.model_config()
    monkeypatch.setattr(messaging, "model_config", lambda *_: (config, secret,
        {**binding, "binding": "customer-declared-interest"} if projected[0] else binding))
    monkeypatch.setattr(
        messaging,
        "reply_context",
        lambda *_: {
            "system": "Prompt de ventas",
            "query": "Software: 3 semestres",
            "fingerprint": "after-own-projection" if projected[0] else "reviewed",
            **payment_context,
            **({"department_reply": answer} if department_question else {}),
            **({"reviewed_price_reply": answer} if reviewed_price else {}),
            **({"reviewed_price_followup": price_followup} if price_followup else {}),
            **({"reply_turn": {"pending": ["Gracias"], "can_wait": True, "quote_incoming": operation, "quote_external": "wamid.incoming"}} if answer == "__wait__" else {}),
        },
    )
    monkeypatch.setattr(messaging, "unseal", lambda *_: "test-only")
    monkeypatch.setattr(messaging, "key", lambda *_: b"test-only")
    monkeypatch.setattr(messaging, "reserve_budget", lambda *_: None)
    recorded, sent, handoffs, intents = [], [], [], []
    alerts = []
    monkeypatch.setattr(email_notifications, "queue_handoff_alert", lambda _c, _s, *args: alerts.append(args))
    monkeypatch.setattr(
        messaging, "finish", lambda *args: recorded.append(args[5]) or True
    )
    monkeypatch.setattr(
        channel_outbox,
        "enqueue",
        lambda *args, **_kw: intents.append(args[5]) or sent.append(args[5]["body"]) or str(uuid4()),
    )
    from app.modules.inbox.application import state

    monkeypatch.setattr(state, "change_control", lambda *_: handoffs.append(True))
    from app.institutional import phone_handoff

    timers = []
    monkeypatch.setattr(phone_handoff, "start_ai_handoff", lambda *args: timers.append(args[2:]))

    class Gateway:
        def __init__(self, *_):
            assert not (department_question or preicfes_intake or other_program_voucher or reviewed_price), "Reviewed replies need no language inference"
            self.catalog_details = {"openrouter": {"fixture:free": {"context_length": 100000, "supported_parameters": ["response_format"], "input_usd_per_million": 0, "output_usd_per_million": 0}}}

        async def models(self, *_a, **_kw):
            return [ModelInfo(id="fixture:free", name="Prueba", temperature=True, output_limit=8000)]

        async def request(self, provider, method, path, body):
            assert provider == "openrouter" and method == "POST" and path == "chat/completions"
            changed[0] = interrupted
            return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({"decision": "esperar" if answer == "__wait__" else "responder" if answer else "revisar", "text": "" if answer == "__wait__" else answer or "", **tool_answer})}}]}

        async def gemini_generation(self, model, body, before_attempt):
            before_attempt()
            assert body["systemInstruction"]["parts"][0]["text"] == "Prompt de ventas"
            if with_backup:
                if with_backup == "timeout":
                    raise AiError("provider_response_timeout", 504)
                raise AiError("provider_model_unavailable", 502, upstream_status=404)
            changed[0] = interrupted
            value = result("" if answer == "__wait__" else answer or "", "esperar" if answer == "__wait__" else "responder" if answer else "revisar")
            body = json.loads(value["candidates"][0]["content"]["parts"][0]["text"])
            value["candidates"][0]["content"]["parts"][0]["text"] = json.dumps({**body, **tool_answer})
            return value

    assert messaging.Worker(profile, Gateway).once()
    if interrupted:
        assert not sent and not handoffs and not alerts
        assert not any(v[0].startswith("INSERT crm.Message") for v in statements)
        assert "response_parts" not in recorded[-1]
        return
    expected = answer if answer and answer != "__wait__" else ""
    if price_followup and expected:
        expected += "\n\n" + price_followup
    recover_orientation = payment_case and answer != "__wait__" and (answer is None or payment_case[1] == "test" or bool(tool_answer))
    recovered = financial_guidance.review_fallback(payment_context) if recover_orientation else None
    if recovered:
        expected = recovered
        assert recorded[-1]["financial_guidance_fallback"] is True
        assert "no debes pagarlo" in expected if payment_case[1] == "test" else "Davivienda" in expected
    unavailable = financial_guidance.unavailable_fallback(payment_context, question) if answer != "__wait__" else None
    if unavailable:
        recovered = expected = unavailable
        assert recorded[-1]["siie_service_unavailable_notice"] is True
    if preicfes_intake:
        recovered = expected = financial_guidance.preicfes_intake_notice(payment_context, question)["text"]
        assert "tipo y número de documento" in expected
        assert not recorded[-1].get("siie_tool_action")
    if other_program_voucher:
        recovered = expected = financial_guidance.other_program_voucher_notice()
        assert not handoffs and not recorded[-1].get("siie_tool_action")
    if handoffs:
        assert sent == [messaging.HANDOFF_NOTICE]
        assert intents == [{"origin": messaging.ORIGIN, "automationId": operation, "body": messaging.HANDOFF_NOTICE, "handoffNotice": True}]
        assert not recorded[-1]["reply"] and not recorded[-1]["response_parts"]
    elif voice_case == "audio":
        assert len(sent) == 2 and len(audio_attachments) == 1
        assert "120 horas" in spoken_inputs[0] and "120 horas" in sent[0]
        assert "https://siie.example.test/inscripcion?grupo=1&modo=test#datos" in sent[1]
        assert intents[0]["mediaId"] == media and "mediaId" not in intents[1]
        assert recorded[-1]["response_parts"][0]["id"] == audio_attachments[0]
    else:
        assert "".join("".join(sent).split()) == "".join(expected.split())
        if voice_case:
            assert not audio_attachments and all("mediaId" not in v for v in intents)
    assert bool(handoffs) == (answer is None and not recovered)
    assert bool(timers) == bool(handoffs)
    tasks = [v for v in statements if v[0].startswith("INSERT crm_workspace.Task")]
    assert bool(tasks) == bool(handoffs)
    if tasks:
        from uuid import UUID, uuid5
        from pglast import parse_sql
        from app.institutional.operations_policy import layout
        from app.institutional.postgres_dialect import postgres_sql
        sql, *params = tasks[0]
        assert sql.count("?") == len(params)
        parse_sql(postgres_sql(sql, layout()["tables"]).replace("%s", "NULL"))
        expected_task = str(uuid5(UUID(operation), "admissions-handoff"))
        assert params[0] == params[-1] == recorded[-1]["handoff_task"] == expected_task
        assert params[2] == conversation and "NOT EXISTS" in sql
        assert params[3] == advisor
        assert alerts == [(expected_task, advisor, conversation, "handoff", integration)]
        assert "'pending','high',SYSUTCDATETIME()" in sql
        expected_notice = str(uuid5(UUID(operation), "admissions-handoff-notice"))
        assert recorded[-1]["handoff_notice"] == expected_notice
    else:
        assert not alerts
    if with_projection and sent and not handoffs:
        rebound = [json.loads(v[1]) for v in statements if v[0].startswith("UPDATE crm_channels2.ProviderOperation SET ResultMetadata=")]
        assert rebound[-1]["contextBinding"] == "after-own-projection"
        assert rebound[-1]["own_projection_context_refreshed"] is True
        assert rebound[-1]["response_parts"] == recorded[-1]["response_parts"]
        # Choosing a program retires the prior masterclass suggestion. The
        # effective agent/model did not change; its own CRM write must not
        # cancel the first queued fragment at the dispatch frontier.
        monkeypatch.setattr(messaging, "one", lambda *_: {"ResultMetadata": json.dumps(rebound[-1])})
        messaging.dispatch_authorized(cursor, profile,
            {"MessageId": rebound[-1]["reply"], "IdentityId": data["identity"], "IntegrationId": integration},
            {**intents[0], "automationId": operation})
        assert rebound[-1]["modelBinding"] == {**binding, "binding": "customer-declared-interest"}
        assert rebound[-1]["own_projection_binding_refreshed"] is True
    assert recorded[-1]["generation"] == "grounded-v1"
    generated = answer.strip() if answer and answer != "__wait__" else None
    if generated and price_followup:
        generated += "\n\n" + price_followup
    assert recorded[-1]["generated_text"] == (recovered or generated)
    assert len(backup_reservations) == int(bool(with_backup))
    if with_backup:
        assert recorded[-1]["language_execution"]["fallback_used"]
    if with_backup == "timeout":
        assert recorded[-1]["language_execution"]["attempts"][0]["state"] == "uncertain"
    if not handoffs:
        assert [part["text"] for part in recorded[-1]["response_parts"]] == sent
        assert len([v for v in statements if v[0].startswith("UPDATE crm_channels2.SendJob SET DueAt=")]) == len(sent)
        if sent:
            assert intents[0]["replyToMessageId"] == "wamid.incoming"
            assert intents[0]["replyToInternalId"] == operation
            assert all("replyToMessageId" not in value for value in intents[1:])


@pytest.mark.parametrize("mutation", ["", "text", "identity", "message", "operation", "extra"])
def test_only_the_exact_handoff_notice_can_dispatch_without_a_model(monkeypatch, mutation):
    identity, notice, integration, operation = [str(uuid4()) for _ in range(4)]
    metadata = {"identity": identity, "handoff_notice": notice, "epoch": 9}
    job = {"IdentityId": identity, "MessageId": notice, "IntegrationId": integration}
    intent = {"origin": messaging.ORIGIN, "body": messaging.HANDOFF_NOTICE,
              "automationId": operation, "handoffNotice": True, "controlEpoch": 10}
    code = "gemini_handoff"
    if mutation == "text":
        intent["body"] = "Una respuesta generada"
    if mutation == "extra":
        intent["mediaId"] = str(uuid4())
    if mutation == "identity":
        job["IdentityId"] = str(uuid4())
    if mutation == "message":
        job["MessageId"] = str(uuid4())
    if mutation == "operation":
        code = None
    reads = []
    monkeypatch.setattr(messaging, "one", lambda *_: {"ResultCode": code, "ResultMetadata": json.dumps(metadata)})
    monkeypatch.setattr(messaging, "source", lambda *args, **kwargs: reads.append((args, kwargs)))
    profile = SimpleNamespace(ticket={"context": [[1, str(uuid4())]]})
    if mutation:
        with pytest.raises(HTTPException, match="gemini_whatsapp_intent_mismatch"):
            messaging.dispatch_authorized(None, profile, job, intent)
        assert not reads
    else:
        messaging.dispatch_authorized(None, profile, job, intent)
        assert reads == [((None, profile, integration, metadata), {"handoff_notice": notice})]


@pytest.mark.parametrize("channel", ["whatsapp", "instagram", "messenger"])
def test_handoff_notice_checks_the_new_human_epoch_and_whether_staff_replied(monkeypatch, channel):
    from pglast import parse_sql
    from app.institutional.operations_policy import layout
    from app.institutional.postgres_dialect import postgres_sql

    integration, conversation, identity, incoming, notice = [str(uuid4()) for _ in range(5)]
    data = {"conversation": conversation, "identity": identity, "incoming": incoming, "epoch": 9, "channel": channel}
    profile = SimpleNamespace(ticket={"context": [[1, str(uuid4())]]})
    monkeypatch.setattr(messaging, "available", lambda *_: True)
    monkeypatch.setattr(messaging, "configuration", lambda *_: {"OutboundEnabled": True, "ModuleEnabled": True})
    monkeypatch.setattr(messaging, "account", lambda *_: {"Channel": channel, "RequestedStatus": "connected",
                                                         "VerifiedStatus": "verified", "ApplicationState": "active"})
    monkeypatch.setattr(messaging, "setting", lambda *_: {"document": {"enabled": {"agents": True, "inbox": True}, "daily_messages": 100}})
    context = {"Body": "Necesito la ayuda de un asesor", "Epoch": 10}

    def read(_c, sql, *params):
        assert params[1:] == (integration, identity, conversation, incoming, notice)
        assert "v.ControlMode='human'" in sql
        assert "other.Direction='outgoing'" in sql and "other.Sequence>m.Sequence" in sql
        assert "m.CreatedAt>=DATEADD(hour,-24" in sql
        parse_sql(postgres_sql(sql, layout()["tables"]).replace("%s", "NULL"))
        return context

    monkeypatch.setattr(messaging, "one", read)
    messaging.source(None, profile, integration, data, handoff_notice=notice)
    context["Epoch"] += 1
    with pytest.raises(HTTPException, match="gemini_whatsapp_handoff_obsolete"):
        messaging.source(None, profile, integration, data, handoff_notice=notice)


@pytest.mark.parametrize("voice_case", ["audio", "synthesis_failed"])
def test_voice_worker_keeps_registration_link_clickable_and_fallback_complete(monkeypatch, voice_case):
    test_message_worker_sends_generated_text_or_hands_off(
        monkeypatch,
        "El curso dura 120 horas. Inscríbete aquí: https://siie.example.test/inscripcion?grupo=1&modo=test#datos",
        False, False, False, voice_case=voice_case,
    )


def test_voice_worker_sends_a_link_only_answer_as_text_without_synthesis(monkeypatch):
    test_message_worker_sends_generated_text_or_hands_off(
        monkeypatch, "https://siie.example.test/inscripcion?grupo=1&modo=test#datos",
        False, False, False, voice_case="links_only",
    )


@pytest.mark.parametrize("question", [
    "¿Dónde puedo solicitar mi diploma?",
    "Certificado de notas",
    "Sábana de notas",
    "¿Qué correo tiene Tesorería?",
])
def test_department_reply_is_sent_through_regular_outbox_without_inference(monkeypatch, question):
    from app.institutional.institution_contacts import department_reply

    answer = department_reply(question)
    assert answer
    test_message_worker_sends_generated_text_or_hands_off(
        monkeypatch, answer, False, False, False, department_question=question,
    )


def test_reviewed_price_uses_regular_outbox_without_handoff(monkeypatch):
    test_message_worker_sends_generated_text_or_hands_off(
        monkeypatch, "El primer semestre cuesta $4.796.000 COP en ambas jornadas.",
        False, False, False, reviewed_price=True,
    )


def test_mixed_turn_keeps_the_schedule_reply_and_adds_the_verified_prices(monkeypatch):
    test_message_worker_sends_generated_text_or_hands_off(
        monkeypatch, "La jornada diurna puede tener clases por la tarde.",
        False, False, False,
        price_followup="El plan financiado comienza con un abono de $490.000 COP.",
    )


def test_meta_native_reply_does_not_silence_gemini_but_crm_send_does(monkeypatch):
    profile = SimpleNamespace(ticket={"context": [[1, str(uuid4())]]})
    monkeypatch.setattr(comments, "available", lambda *_: True)
    monkeypatch.setattr(
        comments,
        "configuration",
        lambda *_: {"OutboundEnabled": True, "ModuleEnabled": True},
    )
    monkeypatch.setattr(
        comments,
        "setting",
        lambda *_: {
            "document": {
                "enabled": True,
                "provider": "gemini",
                "model": "gemini-test",
                "comment_mode": "auto",
            }
        },
    )
    monkeypatch.setattr(
        comments,
        "account",
        lambda *_: {
            "RequestedStatus": "connected",
            "VerifiedStatus": "verified",
            "ApplicationState": "active",
        },
    )
    monkeypatch.setattr(
        comments,
        "one",
        lambda *_: {
            "Body": "Software",
            "RowVersion": b"version",
            "Payload": '{"_crm":{"state":"new"}}',
            "ExternalId": "comment",
        },
    )

    class Cursor:
        queued = False

        def execute(self, query, *_):
            assert "SendJob" in query and "SocialComment response" not in query
            return SimpleNamespace(fetchone=lambda: (1,) if self.queued else None)

    cursor = Cursor()
    data = {"comment": str(uuid4()), "version": b"version".hex()}
    assert comments.current(cursor, profile, str(uuid4()), data)[2] == "Software"
    cursor.queued = True
    with pytest.raises(HTTPException, match="comment_auto_already_answered"):
        comments.current(cursor, profile, str(uuid4()), data)


@pytest.mark.parametrize("change", ["agent", "model", "credential", "configuration"])
def test_own_crm_projection_cannot_rebind_a_different_agent_model_key_or_configuration(monkeypatch, change):
    config = {"provider": "gemini", "instructions": "Reviewed", "allow_reply": True}
    binding = {"agent": "same-agent", "binding": "masterclass-options", "model": "gemini-test", "credential": "same-key"}
    current = {**binding, "binding": "customer-declared-interest"}
    current_config = dict(config)
    if change == "configuration":
        current_config["allow_reply"] = False
    else:
        current[change] = "changed"
    monkeypatch.setattr(messaging, "model_config", lambda *_: (current_config, {}, current))
    with pytest.raises(HTTPException, match="gemini_whatsapp_model_changed"):
        messaging.projection_model_binding(None, None, {}, config, binding)


def test_generated_dm_cannot_dispatch_with_changed_text_or_changed_context(monkeypatch):
    operation, reply, identity = [str(uuid4()) for _ in range(3)]
    data = {
        "reply": reply,
        "identity": identity,
        "generation": "grounded-v1",
        "generated_text": "Software dura tres semestres.",
        "modelBinding": {"model": "gemini-test"},
        "contextBinding": "current",
    }
    monkeypatch.setattr(
        messaging, "one", lambda *_: {"ResultMetadata": json.dumps(data)}
    )
    monkeypatch.setattr(messaging, "source", lambda *_: ({}, {}, {}))
    monkeypatch.setattr(
        messaging, "model_config", lambda *_: ({}, {}, data["modelBinding"])
    )
    monkeypatch.setattr(
        messaging, "reply_context", lambda *_: {"fingerprint": "current"}
    )
    settings = SimpleNamespace(ticket={"context": [[1, str(uuid4())]]})
    job = {"MessageId": reply, "IdentityId": identity, "IntegrationId": str(uuid4())}
    payload = {"automationId": operation, "body": data["generated_text"]}
    messaging.dispatch_authorized(None, settings, job, payload)
    with pytest.raises(HTTPException, match="gemini_whatsapp_intent_mismatch"):
        messaging.dispatch_authorized(
            None, settings, job, {**payload, "body": "Texto alterado"}
        )
    monkeypatch.setattr(
        messaging, "reply_context", lambda *_: {"fingerprint": "new-program-price"}
    )
    with pytest.raises(HTTPException, match="gemini_reply_context_changed"):
        messaging.dispatch_authorized(None, settings, job, payload)
    monkeypatch.setattr(messaging, "reply_context", lambda *_: {"fingerprint": "current"})
    monkeypatch.setattr(messaging, "model_config", lambda *_: ({}, {}, {"model": "different-model"}))
    with pytest.raises(HTTPException, match="gemini_whatsapp_model_changed"):
        messaging.dispatch_authorized(None, settings, job, payload)


def test_generated_public_reply_must_match_the_confirmed_operation(monkeypatch):
    operation = str(uuid4())
    data = {
        "comment": str(uuid4()),
        "operation": operation,
        "revision": 4,
        "generation": "grounded-v1",
        "generated_text": "Contamos con Software. ¿Qué te gustaría conocer?",
        "contextBinding": "current",
    }
    monkeypatch.setattr(
        comments, "one", lambda *_: {"ResultMetadata": json.dumps(data)}
    )
    monkeypatch.setattr(
        comments,
        "current",
        lambda *_: ({}, {"revision": 4}, "Software", "old-greeting"),
    )
    monkeypatch.setattr(
        comments, "comment_context", lambda *_: {"fingerprint": "current"}
    )
    settings = SimpleNamespace(ticket={"context": [[1, str(uuid4())]]})
    job = {
        "OperationId": operation,
        "CommentId": data["comment"],
        "IntegrationId": str(uuid4()),
        "QueueId": str(uuid4()),
    }
    comments.authorize_send(None, settings, job, {"body": data["generated_text"]})
    with pytest.raises(HTTPException, match="comment_auto_policy_changed"):
        comments.authorize_send(None, settings, job, {"body": "old-greeting"})


def test_composed_global_prompt_is_not_duplicated_in_private_reply(monkeypatch):
    monkeypatch.setattr(grounding, "setting", lambda *_: {"revision": 7, "document": {"system_prompt": "GLOBAL-REVIEWED"}})
    monkeypatch.setattr(grounding, "Catalog", lambda *_: SimpleNamespace(read_context=lambda *_: {"material": {}}))
    monkeypatch.setattr(grounding, "search", lambda *_: [])
    monkeypatch.setattr(grounding, "effective", lambda *_: {"shared": []})
    selection = {"configuration": {"instructions": "GLOBAL-REVIEWED\nSPECIALIST-REVIEWED", "objectives": [], "rules": []}}
    value = grounding.context(None, SimpleNamespace(), "Información del programa", selection=selection)
    assert value["system"].count("GLOBAL-REVIEWED") == 1
    assert "SPECIALIST-REVIEWED" in value["system"]
