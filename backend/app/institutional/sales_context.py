"""Commercial interest routing, separate from a confirmed academic Context."""

import json
import re
from difflib import SequenceMatcher

from app.institutional.agent_catalog import Catalog, normalized, admission_question, preparatory_program
from app.institutional.db import institution, rows
from app.modules.agents.domain import digest, resolve
from app.modules.ai.infrastructure.providers import AiError

STOP = set("a al de del el la los las y en un una para por programa programas tecnico tecnica laboral auxiliar quiero interesa informacion saber conocer estudiar curso me mi mis yo tu tus se es si no lo le les nos sobre como que ofrecen tienen cbn corporacion bolivariana norte primer".split())
STOP.update({"proceso", "procesos", "avanzar", "avance", "opcion", "opciones", "formas", "medios", "pago", "pagos"})

UNAVAILABLE_SPECIALIST = {
    "agents_owner_unavailable_or_ambiguous",
    "agents_parent_or_agent_unavailable",
    "agents_channel_not_allowed",
}


def routing_label(value):
    return re.sub(r"\bpre[\s-]*icfes\b", "preicfes", normalized(value))


def schedule_answer(value):
    text = normalized(value).strip(" .!¡?¿")
    match = re.fullmatch(
        r"(?:(?:jornada|en|la|por|prefiero|quiero)\s+)*"
        r"(nocturna|nocturno|noche|diurna|diurno|dia)",
        text,
    )
    if match:
        return "nocturn" if match[1] in {"nocturna", "nocturno", "noche"} else "diurn"
    return None


def matches(programs, profiles, text):
    text = routing_label(text)
    text = re.sub(r"\bprimera\s+(?=cuota\b)", "", text)
    # An explicit change takes precedence over a program being declined.
    text = re.split(r"\b(?:prefiero|mejor quiero|ahora quiero|sino)\b", text)[-1]
    if re.search(r"\b(?:no quiero|no me interesa)\b", text):
        return []
    words = {word for word in re.findall(r"[a-z0-9]+", text) if len(word) >= 3} - STOP
    scores = []
    for p in programs:
        if admission_question(text) and preparatory_program(p):
            continue
        names = set(re.findall(r"[a-z0-9]+", routing_label(p["name"]))) - STOP
        aliases = [routing_label(v.strip()) for v in re.split(r"[,;\n]", profiles.get(p["program_id"], {}).get("aliases", "")) if v.strip()]
        exact_alias = any(len(alias) >= 3 and alias not in STOP and re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", text) for alias in aliases)
        score = sum(2 for word in words if word in names)
        if not score:
            score = sum(1 for word in words if len(word) >= 6 and any(
                len(name) >= 6 and abs(len(name) - len(word)) <= 2 and SequenceMatcher(None, word, name).ratio() >= .88 for name in names
            ))
        if exact_alias:
            score += 8
        if score:
            schedule = normalized(p.get("schedule") or "")
            if re.search(r"\b(?:noche|nocturna|nocturno)\b", text) and "nocturn" not in schedule:
                continue
            if re.search(r"\b(?:dia|diurna|diurno)\b", text) and "diurn" not in schedule:
                continue
            scores.append((score, p))
    if not scores:
        return []
    # A literal alias for another programme must not disappear just because
    # one name also contributes an extra matching token (Inglés y Turismo).
    explicit = []
    for _, program in scores:
        labels = [program["name"], *re.split(r"[,;\n]", profiles.get(program["program_id"], {}).get("aliases", ""))]
        if any(len(label) >= 3 and label not in STOP
               and re.search(r"(?<!\w)" + re.escape(label) + r"(?!\w)", text)
               for label in (routing_label(v.strip()) for v in labels)):
            explicit.append(program)
    if explicit:
        return explicit
    maximum = max(score for score, _ in scores)
    return [p for score, p in scores if score == maximum]


def interest(programs, profiles, history):
    shift = None
    for index in range(len(history)-1, -1, -1):
        message = history[index]
        if message["Direction"] != "incoming":
            continue
        shift = shift or schedule_answer(message["Body"])
        found = matches(programs, profiles, message["Body"])
        if found:
            # The latest program remains the reference of a later shift
            # answer. A previous programme in the same burst cannot override it.
            narrowed = [
                p for p in found if shift and shift in normalized(p.get("schedule") or "")
            ] if len({normalized(p["name"]) for p in found}) == 1 else []
            if len(narrowed) == 1:
                found = narrowed
            elif not re.search(r"\b(?:prefiero|mejor quiero|ahora|sino|no quiero|no me interesa)\b", normalized(message["Body"])):
                for earlier in reversed(history[:index]):
                    if earlier["Direction"] != "incoming":
                        break
                    if re.search(r"\b(?:otro programa|cambiar de programa|no quiero|no me interesa)\b", normalized(earlier["Body"])):
                        break
                    found = list({v["program_id"]: v for v in [*matches(programs, profiles, earlier["Body"]), *found]}.values())
            multiple = len({normalized(v["name"]) for v in found}) > 1
            return {"program_id": found[0]["program_id"] if len(found) == 1 else None,
                    "candidates": [{k: v.get(k) for k in ("program_id", "name", "schedule")} for v in found],
                    "source_message_id": str(message["MessageId"]), "sequence": message["Sequence"],
                    "status": "multiple_program_inquiry" if multiple else "declared_interest" if len(found) == 1 else "needs_clarification", "academic_confirmation": False}
        if re.search(r"\b(?:no quiero|no me interesa|otro programa|cambiar de programa)\b", normalized(message["Body"])):
            return {"program_id": None, "candidates": [], "status": "needs_clarification", "academic_confirmation": False,
                    "sequence": message["Sequence"], "source_message_id": str(message["MessageId"])}
    return None


def ad_catalogue_candidates(programs, profiles, referral, messages):
    """Resolve only catalogue labels in an authenticated referral, never its prices."""
    if (referral.get("authority") != "signed_ad_referral_not_program_facts"
            or referral.get("source_type") not in {"ad", "post"}
            or not re.fullmatch(r"[0-9]{1,40}", str(referral.get("source_id", "")))):
        return []
    found = []
    # The headline names the advertised offer. Its body can mention related
    # occupations or programmes; consult that body only if the title is generic.
    from app.institutional.whatsapp_contact_form import ad_schools

    for field in ("headline", "body"):
        if field == "body" and len(ad_schools(referral)) >= 2:
            break
        copy = normalized(str(referral.get(field) or ""))
        for program in programs:
            labels = [program["name"], *re.split(r"[,;\n]", profiles.get(program["program_id"], {}).get("aliases", ""))]
            labels = [normalized(label.strip()) for label in labels]
            if any(len(label) >= 4 and label not in STOP
                   and re.search(r"(?<!\w)" + re.escape(label) + r"(?!\w)", copy) for label in labels):
                found.append(program)
        if found:
            break
    # A customer's separate schedule answer can narrow one advertised family.
    # Outgoing messages cannot assign a customer's interest or preferred shift.
    if len({normalized(p["name"]) for p in found}) == 1 and len(found) > 1:
        for message in reversed(messages):
            if message["Direction"] != "incoming" or message["Sequence"] < referral["sequence"]:
                continue
            shift = schedule_answer(message["Body"])
            if shift:
                return [p for p in found if shift in normalized(p.get("schedule") or "")] or found
    return found


def history(c, conversation, sequence=None, limit=80):
    boundary = getattr(c, "context_cutoff", lambda _: 0)(conversation)
    messages = list(reversed(rows(c,
        f"SELECT TOP({int(limit)}) MessageId,Direction,Body,Sequence,CreatedAt FROM crm.Message WHERE ConversationId=? "
        + ("AND Sequence>? " if boundary else "")
        + ("AND Sequence<=? " if sequence is not None else "") + "ORDER BY Sequence DESC",
        conversation, *((boundary,) if boundary else ()), *((sequence,) if sequence is not None else ()))))
    return getattr(c, "audio_history", lambda _, values: values)(conversation, messages)


def catalog_data(c, settings):
    programs = [p for p in Catalog(settings).programs(c, 0, 300)["items"] if p["authority"] != "synthetic_demo"]
    values = rows(c, "SELECT Section,Document FROM crm_access.Setting WHERE InstitutionId=? AND Section LIKE 'program-commercial-%'", institution(settings))
    profiles = {int(v["Section"].split("program-commercial-")[-1]): json.loads(v["Document"])
                for v in values if v["Section"].split("program-commercial-")[-1].isdigit()}
    return programs, profiles


def configure(c, settings):
    from app.institutional.broadcast_conversation import enrich
    c.campaign_reply_context = lambda conversation, selected, sequence: enrich(c, settings, conversation, selected, sequence)
    from app.institutional.institution_contacts import directory, sources
    c.public_contact_context = lambda: directory(c, settings)
    c.public_contact_sources = lambda: sources(directory(c, settings))
    from app.institutional.conversation_scope import configure as configure_scope
    configure_scope(c, settings)
    c.agent_catalog = Catalog(settings)
    from app.institutional.sales_contact import personalization
    c.contact_personalization = lambda conversation, sequence: personalization(c, settings, conversation, sequence)

    def commercial(agents, stages, assignment, channel, conversation):
        guides = [a for a in agents.values() if a["level"] == "guide" and a["state"] == "active" and a["enabled"]]
        if len(guides) != 1 or not guides[0]["configuration"].get("sales_routing_enabled"):
            return None
        programs, profiles = catalog_data(c, settings)
        from app.institutional.masterclass_interests import orientation
        suggested = orientation(c, settings, conversation)
        if suggested:
            ids = {v["program_id"] for v in suggested["programs"]}
            suggested["programs"] = [{k: p.get(k, "") for k in ("program_id", "name", "school", "schedule")}
                                     for p in programs if p["program_id"] in ids]
            suggested = suggested if suggested["programs"] else None
        # Bind only to incoming messages: our queued reply cannot change its own route.
        seq = c.execute("SELECT COALESCE(MAX(Sequence),0) FROM crm.Message WHERE ConversationId=? AND Direction='incoming'", conversation).fetchval()
        messages = history(c, conversation, seq)
        detected = interest(programs, profiles, messages)
        from app.institutional.broadcast_conversation import origin as campaign_origin
        campaign = campaign_origin(c, settings, conversation, messages)
        if campaign:
            topic = matches(programs, profiles, campaign.pop("routing_text"))
            found = matches(programs, profiles, campaign["program_hint"] + " " + campaign["schedule_hint"])
            if topic:
                overlap = [p for p in found if p in topic]
                found = overlap or topic
            if found and (not detected or campaign["sequence"] > detected.get("sequence", 0)):
                detected = {"program_id": found[0]["program_id"] if len(found) == 1 else None, "candidates": found,
                            "status": "campaign_reply_context", "academic_confirmation": False,
                            "source_message_id": campaign["source_message_id"], "sequence": campaign["sequence"]}
        from app.institutional.sales_referrals import origin
        referral = origin(c, settings, conversation, seq)
        if referral and referral.get("sequence", 0) <= c.context_cutoff(conversation):
            referral = None
        if referral and (not detected or referral["sequence"] > detected.get("sequence", 0)):
            mapped = referral.get("program_id")
            found = ([p for p in programs if p["program_id"] == mapped] if mapped
                     else ad_catalogue_candidates(programs, profiles, referral, messages))
            if found:
                detected = {"program_id": found[0]["program_id"] if len(found) == 1 else None,
                            "candidates": found,
                            "status": ("ad_program_mapping" if mapped else "ad_catalogue_context") if len(found) == 1 else "needs_clarification",
                            "academic_confirmation": False,
                            "source_message_id": referral["source_message_id"], "sequence": referral["sequence"]}
        # An imported/reviewed interest is a retrieval hint, not an academic
        # assignment. Generic replies need it when no customer message names
        # the program. Never override a newer explicit change/clarification or
        # restore the old profile after a deliberate conversation reset.
        if not detected and not suggested and not c.context_cutoff(conversation):
            from app.institutional.sales_contact import contact
            person = contact(c, conversation)
            found = matches(programs, profiles, person.get("Interests") or "") if person else []
            if found:
                detected = {"program_id": found[0]["program_id"] if len(found) == 1 else None,
                            "candidates": found, "status": "crm_interest_context",
                            "academic_confirmation": False, "sequence": 0,
                            "source": "current_canonical_crm_interest"}
        if not detected or not detected.get("program_id"):
            value = resolve(agents, stages, assignment, None, channel)
        else:
            try:
                value = resolve(agents, stages, assignment, {"program_id": detected["program_id"], "stage_id": None}, channel)
            except AiError as error:
                if error.code not in UNAVAILABLE_SPECIALIST:
                    raise
                value = resolve(agents, stages, assignment, None, channel)
                detected = {**detected, "specialist_unavailable": True}
        specialists = {}
        if detected and detected["status"] == "multiple_program_inquiry":
            for candidate in detected["candidates"][:6]:
                program_id = candidate["program_id"]
                try:
                    specialist = resolve(agents, stages, assignment, {"program_id": program_id, "stage_id": None}, channel)
                except AiError:
                    # A specialist can't block the other programs' catalogue facts.
                    continue
                config = specialist["configuration"]
                if "sources.read" in config["capabilities"] and "knowledge" in config["memories"]:
                    specialists[program_id] = {
                        "agent_id": specialist["agent_id"],
                        "binding": specialist["binding"],
                        "document_ids": config["document_ids"],
                    }
            value["commercial_specialists"] = specialists
        value["commercial_interest"] = detected
        value["ad_referral"] = referral
        value["campaign_reply"] = campaign
        value["masterclass_orientation"] = suggested
        binding = [value["binding"], detected, referral, campaign, suggested, seq]
        if specialists:
            binding.append(specialists)
        value["binding"] = digest(binding)
        value["reason"] = "commercial_interest" if detected and detected.get("program_id") and not detected.get("specialist_unavailable") else "commercial_clarification"
        return value

    c.agent_commercial_resolution = commercial
