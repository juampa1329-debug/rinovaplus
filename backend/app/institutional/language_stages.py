"""Central model inheritance; program skills and authority remain on the agent."""

import json

from app.institutional.db import one
from app.modules.ai.domain.resilience import LanguageResilience
from app.modules.agents.domain import digest


def policy(document):
    return LanguageResilience.model_validate(document.get("language_resilience", {}))


def capability_route(document, kind):
    """An explicitly selected interpretation model, independent of sales stage."""
    from app.modules.ai.domain.resilience import LanguageRoute
    media = document.get("media", {})
    provider = media.get("audio_provider", "gemini") if kind == "audio" else document.get("vision_analysis_provider", "gemini")
    model = media.get("audio_model" if kind == "audio" else "vision_model")
    value = policy(document)
    if not model or not value.enabled or not value.primary:
        return None
    reviewed = next((r for r in [value.opening, value.primary, *value.routes]
                     if r and (r.provider, r.model) == (provider, model)), value.primary)
    return LanguageRoute(provider=provider, model=model,
                         input_usd_per_million=reviewed.input_usd_per_million,
                         output_usd_per_million=reviewed.output_usd_per_million)


def stage(c, conversation):
    if not conversation:
        return None
    person = one(c, "SELECT p.Stage FROM crm.Conversation v JOIN crm.Contact p ON "
                 "p.ContactId=COALESCE((SELECT TargetContactId FROM crm_workspace.Merge "
                 "WHERE SourceContactId=v.ContactId AND Active=1),v.ContactId) "
                 "WHERE v.ConversationId=?", conversation)
    config = one(c, "SELECT Document,Revision FROM crm_config.Configuration WHERE ConfigurationId=1")
    if not person or not config:
        return None
    current = next((s for s in json.loads(config["Document"]).get("stages", [])
                    if s.get("active", True) and person["Stage"] in (s["key"], s["label"])), None)
    return {"key": current["key"] if current else None, "revision": config["Revision"]}


def choose(value, turn=None, crm_stage=None):
    if not value.enabled or not value.primary:
        return None, None
    phase = (turn or {}).get("turn_plan", {}).get("phase")
    if value.routing_mode == "turn_complexity":
        plan = (turn or {}).get("turn_plan", {})
        routine = bool(value.opening and plan.get("model_complexity") == "routine")
        return (value.opening if routine else value.primary), {
            "source": "institutional_language_policy", "stage": (crm_stage or {}).get("key"),
            "phase": phase, "route": "routine" if routine else "complex",
            "routing_mode": value.routing_mode,
            "complexity_reasons": plan.get("model_complexity_reasons", ["missing_turn_context"]),
        }
    # The current question/whole pending turn overrides an early CRM stage.
    # Missing context and objections never downgrade to an opening model.
    opening = bool(value.opening and crm_stage and crm_stage.get("key") in value.opening_stage_keys
                   and phase in {"orientation", "specific_information", "value_alignment"}
                   and not {"pricing", "objection", "comparison", "decision", "decision_support", "followup", "escalation"}.intersection((turn or {}).get("reasons", [])))
    return (value.opening if opening else value.primary), {
        "source": "institutional_language_policy", "stage": (crm_stage or {}).get("key"),
        "phase": phase, "route": "opening" if opening else "commercial",
    }


def configuration(config, route, backup=None, max_tokens=None):
    result = {**config, **route.model_dump(), "primary_model": route.model,
              "fallback_model": backup.model if backup else "",
              "fallback_provider": backup.provider if backup else None,
              "fallback_input_usd_per_million": backup.input_usd_per_million if backup else None,
              "fallback_output_usd_per_million": backup.output_usd_per_million if backup else None}
    result.pop("model", None)
    if max_tokens is not None:
        result["max_tokens"] = max_tokens
    return result


def compose(c, selected, configured, conversation=None):
    # Explicit P22 trials retain their exact model and do not alter production.
    value = policy(configured["document"])
    if "trial_temperature_supported" in selected:
        maximum = selected.get("trial_output_tokens_override")
        if maximum is None:
            maximum = value.reply_max_tokens if value.enabled and value.primary else selected["configuration"]["max_tokens"]
        if selected.get("trial_output_limit"):
            maximum = min(maximum, selected["trial_output_limit"])
        selected["configuration"] = {**selected["configuration"], "max_tokens": maximum}
        selected["binding"] = digest([selected.get("binding"), "trial_effective_output", maximum])
        return
    route, trace = choose(value, getattr(c, "agent_turn_policy", None), stage(c, conversation) if value.opening else None)
    if route:
        backup = next(iter(backups(value, route)), None)
        selected["configuration"] = configuration(selected["configuration"], route, backup, value.reply_max_tokens)
        selected["language_routing"] = trace
        selected["binding"] = digest([selected.get("binding"), route.model_dump(), trace])


def backups(value, route, *, interpretation=False):
    routes = list(value.routes)
    if route and value.primary and route != value.primary and (interpretation or value.routing_mode == "crm_stages"):
        routes.insert(0, value.primary)
    return [candidate for index, candidate in enumerate(routes)
            if candidate != route and candidate not in routes[:index]]
