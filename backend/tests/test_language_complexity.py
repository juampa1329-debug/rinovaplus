from copy import deepcopy
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.institutional import language_stages as stages
from app.modules.agents.domain import SimulationRequest
from app.modules.agents.simulation_route import apply
from app.modules.agents.skill_policy import for_turn
from app.modules.ai.domain.resilience import LanguageResilience
from test_language_stages import document


def policy():
    return LanguageResilience.model_validate({**document(), "routing_mode": "turn_complexity"})


@pytest.mark.parametrize("question,expected", [
    ("Hola", "routine"), ("¿Cuánto es el abono y las cuotas?", "routine"),
    ("Quiero inscribirme", "routine"), ("Recuérdame la dirección", "routine"),
    ("¿Cuánto dura Software?", "routine"), ("Quiero abrir mi negocio", "routine"),
    ("Gracias", "routine"), ("¿Puedo pagar con tarjeta?", "routine"),
    ("No tengo para pagar el abono", "complex"), ("Voy a revisar otras opciones", "complex"),
    ("Si abono más, ¿pueden reducir mis cuotas?", "complex"),
    ("¿Pueden cambiar la fecha de pago?", "complex"),
    ("Antes dijiste que costaba menos", "complex"),
    ("¿Me haces descuento?\nHola", "complex"),
])
@pytest.mark.parametrize("stage", [None, {"key": "nuevo"}, {"key": "objeciones"}])
def test_current_need_not_crm_stage_selects_cost_route(question, expected, stage):
    selected, trace = stages.choose(policy(), for_turn(question), stage)
    assert trace["route"] == expected
    assert selected.model == ("google/opening" if expected == "routine" else "anthropic/commercial")
    assert question not in str(trace)


def test_missing_policy_context_is_conservative_and_short_reply_keeps_unresolved_objection():
    assert stages.choose(policy())[1]["route"] == "complex"
    history = [{"direction": "incoming", "text": "Me parece caro"}]
    assert stages.choose(policy(), for_turn("sí", history=history))[1]["route"] == "complex"
    resolved = history + [{"direction": "outgoing", "text": "Información aclarada"},
                          {"direction": "incoming", "text": "¿Qué horarios tienen?"}]
    assert stages.choose(policy(), for_turn("gracias", history=resolved))[1]["route"] == "routine"


def test_both_models_use_approved_backup_directly_without_paid_commercial_detour(monkeypatch):
    from app.institutional import language_resilience as runtime
    from uuid import uuid4
    monkeypatch.setattr(runtime, "setting", lambda *_: {"revision": 41, "document": {"language_resilience": policy().model_dump()}})
    monkeypatch.setattr(runtime, "one", lambda *_: {"SecretId": str(uuid4()), "VersionNo": 1, "Nonce": b"", "Ciphertext": b""})
    monkeypatch.setattr(runtime, "institution", lambda *_: "fixture")
    monkeypatch.setattr(runtime, "key", lambda *_: b"fixture")
    monkeypatch.setattr(runtime, "unseal", lambda *_: "fixture")
    for question in ("Hola", "Me parece caro"):
        turn = for_turn(question)
        snapshot = runtime.snapshot(None, None, turn=turn)
        assert [v["model"] for v in snapshot["routes"]] == ["anthropic/backup"]
        selected = {"configuration": {"max_tokens": 700}, "binding": "fixture"}
        stages.compose(SimpleNamespace(agent_turn_policy=turn), selected, {"document": {"language_resilience": policy().model_dump()}})
        assert selected["configuration"]["fallback_model"] == "anthropic/backup"
        assert selected["configuration"]["max_tokens"] == 4000
        assert selected["configuration"]["primary_model"] == snapshot["primary"]["model"]


@pytest.mark.parametrize("override,limit,expected", [(None, 8192, 4000), (2000, 8192, 2000), (4000, 8192, 4000), (None, 2048, 2048)])
def test_trial_inherits_effective_cap_and_retains_exact_model_and_authority(override, limit, expected):
    saved = {"configuration": {"max_tokens": 700, "primary_model": "old", "capabilities": ["program.read"], "allow_reply": False}, "binding": "fixture"}
    original = deepcopy(saved)
    trial = {"primary_model": "anthropic/trial", "output_limit": limit, "output_tokens_override": override}
    selected = apply(saved, trial)
    stages.compose(None, selected, {"document": {"language_resilience": policy().model_dump()}})
    assert saved == original
    assert selected["configuration"]["max_tokens"] == expected
    assert selected["configuration"]["primary_model"] == "anthropic/trial"
    assert selected["configuration"]["allow_reply"] is False
    assert selected["configuration"]["capabilities"] == ["program.read"]
    assert selected["binding"] != "fixture"


def test_complexity_requires_two_models_but_no_stage_list_and_trial_accepts_4000():
    assert LanguageResilience.model_validate({**policy().model_dump(), "opening_stage_keys": []})
    with pytest.raises(ValidationError):
        LanguageResilience.model_validate({**policy().model_dump(), "opening": None})
    from uuid import uuid4
    request = SimulationRequest(agent_id=uuid4(), config_version=1, question="Hola", request_id=uuid4(), provider_override="openrouter", model_override="anthropic/trial", output_tokens_override=4000)
    assert request.output_tokens_override == 4000


def test_failed_routine_inference_uses_backup_with_same_context_and_4000_budget():
    import asyncio
    import json
    import httpx2 as httpx
    from app.institutional import grounded_replies
    from app.institutional.language_resilience import execute
    from app.modules.ai.infrastructure.providers import ProviderGateway
    main, _ = stages.choose(policy(), for_turn("¿Cuánto es el abono?"))
    saved = {"primary": main.model_dump(), "routes": [v.model_dump() for v in stages.backups(policy(), main)], "keys": {"openrouter": "fixture"}}
    calls, reservations, trace = [], [], {}
    def transport(request):
        if request.method == "GET":
            return httpx.Response(200, json={"data": [{"id": v["model"], "context_length": 200000, "architecture": {"output_modalities": ["text"]}, "pricing": {"prompt": "0", "completion": "0"}, "supported_parameters": ["max_tokens", "response_format"], "top_provider": {"max_completion_tokens": 8000}} for v in [saved["primary"], *saved["routes"]]]})
        body = json.loads(request.content)
        calls.append(body)
        if body["model"] == main.model:
            return httpx.Response(503, json={"error": {"message": "fixture unavailable"}})
        return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": '{"decision":"responder","text":"Respuesta con fuentes","crm_observations":[]}'}}], "usage": {"prompt_tokens": 20000, "completion_tokens": 100}})
    gateway = ProviderGateway(saved["keys"], httpx.MockTransport(transport))
    body = grounded_replies.request_body({"system": "Skills y fuentes completas", "query": "Contexto completo de prueba"}, 4000)
    async def unused_legacy():
        raise AssertionError("The saved primary must supersede the old profile")
    result = asyncio.run(execute(unused_legacy, "gemini", "old", body, saved, lambda: None, lambda *a: reservations.append(a), trace, gateway=gateway))
    assert grounded_replies.parse(result) == "Respuesta con fuentes"
    assert [v["model"] for v in calls] == ["google/opening", "anthropic/backup"]
    assert all(v["max_tokens"] == 4000 for v in calls)
    assert calls[0]["messages"] == calls[1]["messages"]
    assert len(reservations) == 2 and trace["fallback_used"]
