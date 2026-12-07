"""Guarded, capability-aware engine routes, reserved per attempted inference.

No audio is forwarded to a text model. Known rejections may select the next
approved route. Opt-in timeout recovery applies only to text generation before
any channel dispatch, with the original reservation retained.
"""

import asyncio
import base64
import copy
import json
import math
from time import monotonic

from fastapi import HTTPException

from app.institutional.crypto import unseal
from app.institutional.db import institution, key, one, uid
from app.institutional.settings import setting
from app.institutional.store import transaction
from app.modules.ai.domain.resilience import LanguageResilience, can_failover
from app.modules.ai.infrastructure.providers import AiError, ProviderGateway


def snapshot(c, settings, *, turn=None, crm_stage=None, media_route=None, vision_route=None):
    value = setting(c, settings, "ai")
    policy = LanguageResilience.model_validate(value["document"].get("language_resilience", {}))
    result = {"revision": value["revision"], "routes": [], "keys": {}, "credentials": {},
              "fallback_on_timeout": policy.enabled and policy.fallback_on_timeout, "primary": None}
    if not policy.enabled:
        return result
    from app.institutional.language_stages import choose, backups
    primary, routing = choose(policy, turn, crm_stage)
    if media_route or vision_route:
        from app.modules.ai.domain.resilience import LanguageRoute
        primary = LanguageRoute.model_validate(media_route or vision_route)
        routing = {"source": "configured_media_engine", "route": "transcription" if media_route else "vision"}
    result["routing"] = routing
    routes = backups(policy, primary, interpretation=bool(media_route or vision_route))
    if media_route:
        # A text-fallback approval does not silently authorize forwarding raw
        # voice to another provider. Media stays with its selected destination.
        routes = [r for r in routes if r.provider == primary.provider]
    for index, route in enumerate(([primary] if primary else []) + routes):
        secret = one(c, "SELECT * FROM crm_access.Secret WHERE InstitutionId=? AND Scope='provider' "
                     "AND OwnerRef=? AND Kind='api_key' AND State='staged'", institution(settings), route.provider)
        if primary and index == 0:
            result["primary"] = route.model_dump()
        else:
            result["routes"].append(route.model_dump())
        if not secret:
            continue
        identity = uid(str(secret["SecretId"]))
        result["keys"][route.provider] = unseal(key(settings), {
            "institution": institution(settings), "scope": "provider", "owner": route.provider,
            "kind": "api_key", "version": secret["VersionNo"], "secret_id": identity,
        }, secret["Nonce"], secret["Ciphertext"])
        result["credentials"][route.provider] = (identity, secret["VersionNo"])
    return result


def assert_snapshot(c, settings, saved):
    if setting(c, settings, "ai")["revision"] != saved["revision"]:
        raise HTTPException(409, "language_backup_configuration_changed")
    for provider, identity in saved["credentials"].items():
        secret = one(c, "SELECT SecretId,VersionNo FROM crm_access.Secret WHERE InstitutionId=? "
                     "AND Scope='provider' AND OwnerRef=? AND Kind='api_key' AND State='staged'",
                     institution(settings), provider)
        if not secret or (uid(str(secret["SecretId"])), secret["VersionNo"]) != identity:
            raise HTTPException(409, "language_backup_configuration_changed")


def reservation(settings, saved, route, incoming, outgoing):
    from app.institutional.comment_ai import reserve_budget

    with transaction(settings, True, anonymous=True) as c:
        assert_snapshot(c, settings, saved)
        budget = setting(c, settings, "budgets")["document"]
        reserve_budget(c, settings, "tokens", incoming + outgoing, budget["daily_tokens"])
        micros = max(1, math.ceil(incoming * route["input_usd_per_million"] + outgoing * route["output_usd_per_million"]))
        reserve_budget(c, settings, "usd", micros / 1000000, budget["daily_usd_micros"] / 1000000)


async def compatible(gateway, route, body):
    parts = [part for content in body["contents"] for part in content["parts"]]
    images = [part for part in parts if part.get("inlineData", {}).get("mimeType", "").startswith("image/")]
    audio = [part for part in parts if part.get("inlineData", {}).get("mimeType", "").startswith("audio/")]
    if (images or audio) and route["provider"] not in {"gemini", "openrouter"}:
        raise AiError("language_backup_modality_unsupported", 409)
    for content in body["contents"]:
        message_content(content, allow_audio=is_transcription(body))  # Validate before catalog/reservation/paid IO.
    models = await gateway.models(route["provider"], account_catalog=True, **({"kind": "audio"} if audio else {"kind": "vision"} if images else {}))
    model = next((m for m in models if m.id == route["model"]), None)
    if not model:
        raise AiError("language_backup_model_unavailable", 409)
    details = gateway.catalog_details.get(route["provider"], {}).get(route["model"], {})
    incoming = (len(json.dumps(body, ensure_ascii=False).encode()) + 512 if not images and not audio else
                sum(len(part.get("text", "").encode()) for part in parts)
                + len(json.dumps(body.get("systemInstruction", {}), ensure_ascii=False).encode())
                + 512 + 32_768 * len(images) + 10_240 * len(audio))
    outgoing = body["generationConfig"]["maxOutputTokens"]
    context = details.get("context_length")
    if ((route["provider"] in {"gemini", "openrouter"} and (not context or not model.output_limit))
            or context and incoming + outgoing > context
            or model.output_limit and outgoing > model.output_limit
            or incoming > 200_000 or outgoing > 8000):
        raise AiError("language_backup_context_incompatible", 409)
    if route["provider"] == "openrouter":
        if "response_format" not in details.get("supported_parameters", []):
            raise AiError("language_backup_parameters_incompatible", 409)
        for field in ("input_usd_per_million", "output_usd_per_million"):
            price = details.get(field)
            if price is None or price > route[field]:
                raise AiError("language_backup_price_exceeds_limit", 409)
        if details.get("request_usd") not in (None, 0):
            raise AiError("language_backup_price_exceeds_limit", 409)
        route["include_temperature"] = model.temperature
        if "reasoning" in details.get("supported_parameters", []) and "low" in details.get("reasoning_efforts", []):
            route["reasoning_effort"] = "low"
    return incoming, outgoing


def is_transcription(body):
    schema = body.get("generationConfig", {}).get("responseSchema", {})
    return (set(schema.get("properties", {})) == {"intelligible", "text"}
            and set(schema.get("required", [])) == {"intelligible", "text"}
            and not body.get("tools"))


def message_content(content, *, allow_audio=False):
    """Validated inline media only; never arbitrary caller URLs or files."""
    parts = content["parts"]
    if all(set(part) == {"text"} and isinstance(part["text"], str) for part in parts):
        return "\n".join(part["text"] for part in parts)
    texts, images, audios = [], [], []
    audio_formats = {"audio/ogg": "ogg", "audio/mpeg": "mp3", "audio/wav": "wav", "audio/x-wav": "wav",
                     "audio/webm": "webm", "audio/flac": "flac", "audio/mp4": "m4a", "audio/aac": "aac"}
    for part in parts:
        if set(part) == {"text"} and isinstance(part["text"], str):
            texts.append(part["text"])
            continue
        inline = part.get("inlineData")
        if (set(part) != {"inlineData"} or not isinstance(inline, dict)
                or set(inline) != {"mimeType", "data"}
                or inline.get("mimeType") not in {"image/jpeg", "image/png", "image/webp", *audio_formats}
                or not isinstance(inline.get("data"), str)
                or len(inline["data"]) > (10_666_668 if inline.get("mimeType") in audio_formats else 5_333_336)):
            raise AiError("language_backup_text_only", 409)
        try:
            raw = base64.b64decode(inline["data"], validate=True)
        except ValueError:
            raise AiError("language_backup_image_invalid", 409) from None
        if not 0 < len(raw) <= (8_000_000 if inline["mimeType"] in audio_formats else 4_000_000) or content.get("role") == "model":
            raise AiError("language_backup_image_invalid", 409)
        if inline["mimeType"] in audio_formats:
            if not allow_audio:
                raise AiError("language_backup_audio_not_authorized", 409)
            audios.append({"type": "input_audio", "input_audio": {"data": inline["data"], "format": audio_formats[inline["mimeType"]]}})
            continue
        images.append({"type": "image_url", "image_url": {
            "url": "data:" + inline["mimeType"] + ";base64," + inline["data"], "detail": "auto"}})
    if len(images) > 3 or len(audios) > 1 or images and audios:
        raise AiError("language_backup_image_invalid", 409)
    return [{"type": "text", "text": "\n".join(texts)}, *images, *audios]


async def generate(gateway, route, body, guard):
    guard()
    if route["provider"] not in {"gemini", "openrouter"}:
        from app.institutional.engine_requests import generate as adapter_request
        return await adapter_request(gateway, route, body, guard)
    if route["provider"] == "gemini":
        # Deliberately one POST per route; no hidden retry cycle.
        return await gateway.request("gemini", "POST", "models/" + route["model"] + ":generateContent", body)
    system = "\n".join(p.get("text", "") for p in body.get("systemInstruction", {}).get("parts", []))
    schema = body["generationConfig"].get("responseSchema", {})
    system += "\nDevuelve sólo JSON válido con este contrato: " + json.dumps(schema, ensure_ascii=False)
    messages = [{"role": "system", "content": system}]
    for content in body["contents"]:
        messages.append({"role": "assistant" if content.get("role") == "model" else "user",
                         "content": message_content(content, allow_audio=is_transcription(body))})
    response_format = {"type": "json_object"}
    if (set(schema.get("properties", {})) in ({"decision", "text"}, {"decision", "text", "crm_observations"})
            and schema["properties"]["decision"].get("enum") in (["responder"], ["responder", "revisar"], ["responder", "revisar", "esperar"])):
        # JSON mode alone does not enforce the responder/revisar dispatch
        # contract. The same schema is used for the primary and each backup.
        properties = {
            "decision": {"type": "string", "enum": schema["properties"]["decision"]["enum"]},
            "text": {"type": "string", "description": "Respuesta completa, como máximo 3000 caracteres; nunca inventes datos."},
        }
        if not route["model"].startswith("anthropic/"):
            properties["text"]["maxLength"] = 3000
        if "crm_observations" in schema["properties"]:
            properties["crm_observations"] = {
                "type": "array", "description": "Como máximo 8 observaciones sustentadas en el mensaje; usa [] si no hay ninguna.",
                "items": {"type": "object", "additionalProperties": False,
                          "required": ["field", "value", "quote"], "properties": {
                              "field": {"type": "string", "enum": schema["properties"]["crm_observations"]["items"]["properties"]["field"]["enum"]},
                              "value": {"type": "string"}, "quote": {"type": "string"}}},
            }
            if not route["model"].startswith("anthropic/"):
                properties["crm_observations"]["maxItems"] = 8
        response_format = {"type": "json_schema", "json_schema": {
            "name": "rinova_grounded_reply", "strict": True,
            "schema": {"type": "object", "additionalProperties": False,
                       "required": list(properties), "properties": properties},
        }}
    if set(schema.get("properties", {})) == {"decision", "intent", "delivery", "program_id", "text"}:
        # Keep the private/public decision contract on the backup too. JSON mode
        # alone guarantees syntax, not the fields or enums used by dispatch.
        properties = {
            name: {**value, "type": value["type"].lower()}
            for name, value in schema["properties"].items()
        }
        if route["model"].startswith("anthropic/"):
            # Claude rejects string-length constraints in the provider schema.
            # Retain the limit in instructions and validate it before dispatch.
            properties["text"]["description"] = "Información privada entre400y750 caracteres, nunca más de900. Apoyo público: una frase natural de hasta180 caracteres."
        else:
            properties["text"]["maxLength"] = 900
        response_format = {"type": "json_schema", "json_schema": {
            "name": "rinova_comment_delivery", "strict": True,
            "schema": {"type": "object", "required": schema["required"],
                       "additionalProperties": False, "properties": properties},
        }}
    data = await gateway.request("openrouter", "POST", "chat/completions", {
        "model": route["model"], "messages": messages, "max_tokens": body["generationConfig"]["maxOutputTokens"],
        **({"temperature": body["generationConfig"].get("temperature", 0.3)} if route.get("include_temperature", True) else {}),
        **({"reasoning": {"effort": route["reasoning_effort"]}} if route.get("reasoning_effort") else {}),
        "response_format": response_format,
        "provider": {"allow_fallbacks": False, "require_parameters": True, "data_collection": "deny",
                     "max_price": {"prompt": route["input_usd_per_million"], "completion": route["output_usd_per_million"]}},
    })
    try:
        choice, usage = data["choices"][0], data.get("usage", {})
        text = choice["message"]["content"]
        if choice.get("finish_reason") == "length":
            raise AiError("language_reply_truncated", 502)
        if choice.get("finish_reason") in {"content_filter", "error", "tool_calls"}:
            raise AiError("language_reply_incomplete", 502)
        if choice["finish_reason"] != "stop" or not isinstance(text, str) or not text.strip() or len(text) > 32000:
            raise ValueError()
        result = {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": text}]}}],
                  "usageMetadata": {"promptTokenCount": usage.get("prompt_tokens"), "candidatesTokenCount": usage.get("completion_tokens")}}
        if "crm_observations" in schema.get("properties", {}):
            from app.institutional.grounded_replies import parse
            try:
                parse(result, allow_wait="esperar" in schema["properties"]["decision"].get("enum", []))
            except (ValueError, KeyError, IndexError, TypeError):
                raise AiError("language_reply_invalid_contract", 502) from None
        return result
    except (KeyError, IndexError, TypeError, ValueError):
        raise AiError("language_backup_invalid_response", 502) from None


def timeout_recovery_allowed(error, provider, body, saved):
    """Only pure, completed-local text attempts; never replay a channel/tool POST."""
    if (saved.get("fallback_on_timeout") is not True
            or error.code not in {"provider_response_timeout", "provider_timeout_or_network", "provider_protocol_failure"}
            or body.get("tools") or body.get("stream") or not body.get("contents")):
        return False
    return all(isinstance(content.get("parts"), list) and content["parts"]
               and all(set(part) == {"text"} and isinstance(part["text"], str) for part in content["parts"])
               for content in body["contents"])


def rejection_wait(error):
    value = getattr(error, "retry_after", None)
    if type(value) not in {int, float} or value < 0:
        return None
    return min(86401, math.ceil(value)) if math.isfinite(value) else 86401


async def execute(primary, provider, model, body, saved, guard, reserve, trace, *, gateway=None):
    """One complete answer; tracing excludes prompt, secrets and customer data."""
    gateway = gateway or ProviderGateway(saved["keys"])
    if saved.get("routing"):
        trace["routing"] = saved["routing"]
    repair_used = False

    def text_only():
        return (not body.get("tools") and not body.get("stream") and bool(body.get("contents"))
                and all(content.get("parts") and all(set(part) == {"text"} and isinstance(part["text"], str)
                    for part in content["parts"]) for content in body["contents"]))

    def completed_invalid(error):
        return text_only() and error.code in {
            "language_reply_truncated", "language_reply_invalid_contract", "language_backup_invalid_response",
        }

    async def routed(route, request):
        nonlocal repair_used
        guard()
        incoming, outgoing = await compatible(gateway, route, request)
        guard()
        reserve(route, incoming, outgoing)
        try:
            return await generate(gateway, route, request, guard)
        except AiError as error:
            if error.code != "language_reply_truncated" or repair_used or not text_only():
                raise
            # A returned truncation is known completed generation, not an
            # uncertain channel POST. One fresh, reserved inference, same route
            # and output cap; never dispatch the partial text or replay a send.
            repair_used = True
            recovery = {"provider": route["provider"], "model": route["model"],
                        "reason": error.code, "state": "started", "reservation_retained": True}
            trace.setdefault("completion_recoveries", []).append(recovery)
            concise = copy.deepcopy(request)
            concise.setdefault("systemInstruction", {}).setdefault("parts", []).append({"text":
                "RECUPERACIÓN DE SALIDA: devuelve el contrato JSON completo. Respuesta breve de hasta 900 caracteres, "
                "sin perder la pregunta actual ni inventar hechos. Máximo 2 observaciones CRM breves o []. "
                "Termina el JSON dentro del límite; no expliques este ajuste al cliente."})
            try:
                guard()
                incoming, outgoing = await compatible(gateway, route, concise)
                guard()
                reserve(route, incoming, outgoing)
                result = await generate(gateway, route, concise, guard)
                guard()
                recovery["state"] = "completed"
                return result
            except AiError as failure:
                recovery.update(state="failed", code=failure.code)
                raise

    if saved.get("primary"):
        preferred = dict(saved["primary"])
        provider, model = preferred["provider"], preferred["model"]

        async def configured_primary():
            return await routed(preferred, body)

        primary = configured_primary
    attempts = trace.setdefault("attempts", [])
    started = monotonic()
    seen = {(provider, model)}
    try:
        guard()
        result = await primary()
        attempts.append({"provider": provider, "model": model, "state": "completed", "role": "primary"})
        trace.update(provider=provider, model=model, fallback_used=False)
        trace["latency_ms"] = round((monotonic() - started) * 1000)
        return result
    except AiError as error:
        timeout_recovery = timeout_recovery_allowed(error, provider, body, saved)
        attempts.append({"provider": provider, "model": model, "state": "uncertain" if timeout_recovery else "failed", "code": error.code, "upstream_status": error.upstream_status, "role": "primary",
                         "retry_after_seconds": rejection_wait(error),
                         **({"consumption_may_be_billed": True, "reservation_retained": True} if timeout_recovery else {})})
        preflight_rejected = error.code.startswith("language_backup_") and error.status == 409
        if not can_failover(error, credential_fallback=True) and not timeout_recovery and not preflight_rejected and not completed_invalid(error):
            raise
        if timeout_recovery:
            trace["timeout_recovery"] = True
        original = error
    try:
        # Leave time for voice/outbox work inside the worker's 180 s lease.
        async with asyncio.timeout(max(0.001, min(90, 120 - (monotonic() - started)))):
            for configured in saved["routes"]:
                route = dict(configured)
                pair = (route["provider"], route["model"])
                if pair in seen:
                    continue
                seen.add(pair)
                attempt = {"provider": pair[0], "model": pair[1], "role": "fallback"}
                attempts.append(attempt)
                try:
                    result = await routed(route, body)
                    guard()
                    attempt["state"] = "completed"
                    trace.update(provider=pair[0], model=pair[1], fallback_used=True)
                    return result
                except AiError as error:
                    attempt.update(state="failed", code=error.code, upstream_status=error.upstream_status,
                                   retry_after_seconds=rejection_wait(error))
                    # Catalog/capability checks have not performed inference.
                    if not (error.code.startswith("language_backup_") and error.status == 409) and not can_failover(error, credential_fallback=True) and not completed_invalid(error):
                        raise
                    if can_failover(error, credential_fallback=True) or completed_invalid(error):
                        original = error  # Report the final real rejection, not only the simulated primary fault.
            raise original
    except TimeoutError:
        raise AiError("language_backup_timeout", 504) from None
    finally:
        trace["latency_ms"] = round((monotonic() - started) * 1000)
