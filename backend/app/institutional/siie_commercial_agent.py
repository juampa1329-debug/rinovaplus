"""Quote and deliver commercial vouchers through the ordinary WhatsApp worker."""

import hashlib
import json
import os
import re
import unicodedata
from datetime import timedelta

from fastapi import HTTPException

from app.institutional import (
    db,
    financial_guidance,
    siie_api,
    siie_chat_test,
    siie_environment,
    siie_records,
)
from app.institutional.agent_catalog import Catalog, preparatory_program
from app.institutional.program_commercial import agent_facts, read_profile
from app.institutional.reply_delivery import ACCEPTED
from app.institutional.siie_commercial_client import (
    CommercialClient,
    collection,
    positive,
)
from app.institutional.siie_commercial_vouchers import (
    VoucherFlow,
    enrollment_key,
    enrollment_slice,
)
from app.institutional.siie_identity import (
    document_declarations,
    document_input,
    identity_input,
    type_input,
)
from app.institutional.siie_onboarding import recent_declarations
from app.institutional.store import transaction

MISSING_QUOTE = (
    "Para darte un volante con el valor vigente, dime de qué programa "
    "quieres consultar los planes de pago."
)
PENDING_VOUCHER = (
    "Tu elección ya quedó confirmada. El volante sigue pendiente de verificación "
    "en SIIE. Un asesor revisará el trámite y continuará contigo por este chat."
)
QUOTE_INSTRUCTIONS = (
    "👉 Dime cuál eliges. Puedes responder *Opción 1*, *de contado* o *en cuotas*, "
    "según los planes que te mostré. Si hay varios planes de esa modalidad, "
    "indica el número de la opción."
)
REFERENCES_INSTRUCTIONS = (
    "👉 Elige el número de la modalidad que prefieres, por ejemplo *Opción 1*."
)
ASSIGNED_OPTIONS_INSTRUCTIONS = "👉 Indica el número del programa cuyo volante necesitas."


def enabled(data):
    if os.getenv("SIIE_COMMERCIAL_VOUCHERS_ENABLED") != "true":
        return False
    pilot = os.getenv("SIIE_COMMERCIAL_VOUCHER_PILOT_CHAT", "").strip()
    return pilot in {"", "*"} or data.get("conversation") == pilot


def normalized(value):
    return " ".join(
        re.findall(
            r"[a-z0-9]+",
            "".join(
                letter
                for letter in unicodedata.normalize("NFKD", value.casefold())
                if not unicodedata.combining(letter)
            ),
        )
    )


def offer_matches(program, label):
    if preparatory_program({"name": label}):
        return False
    name, offer = normalized(program), normalized(label)
    if (" " + name + " ") in (" " + offer + " "):
        return True
    english = {"ingles", "proeficiencia en ingles", "proficiencia en ingles"}
    return name in english and re.search(r"\bingles\b", offer) is not None


def registered_programs(client, declaration, programs, verify_owner):
    catalog = client.catalogs()
    verified = []
    registrations, unresolved = set(), []
    for program in programs:
        offers = {}
        for entry in collection(catalog, "ofertas"):
            label = entry.get("nombre")
            if isinstance(label, str) and offer_matches(program, label):
                key = (
                    positive(entry.get("valor")),
                    positive(entry.get("idPeriodo", catalog.get("idPeriodo"))),
                )
                shift = entry.get("jornada")
                offers[key] = (
                    f"{label} · {shift}" if isinstance(shift, str) and shift else label
                )
        if not 1 <= len(offers) <= 6:
            unresolved.append(program)
            continue
        matches = []
        for (offer, period), label in offers.items():
            try:
                found = client.registration(catalog, declaration, offer, period)
            except HTTPException as error:
                if error.detail == "siie_commercial_registration_ambiguous":
                    matches = []
                    break
                if error.detail != "siie_commercial_registration_not_found":
                    raise
            else:
                matches.append((found, label))
        if len(matches) != 1:
            unresolved.append(program)
            continue
        registration, label = matches[0]
        if not verify_owner(registration):
            unresolved.append(program)
            continue
        identity = enrollment_key(client.environment, registration)
        if identity in registrations:
            continue
        registrations.add(identity)
        verified.append((registration, label))
    return verified, unresolved


def registered_test_programs(client, declaration, verify_owner):
    catalog = client.catalogs()
    verified, unresolved, seen = [], [], set()
    for entry in collection(catalog, "ofertas"):
        label = entry.get("nombre")
        if not isinstance(label, str) or preparatory_program({"name": label}):
            continue
        offer = positive(entry.get("valor"))
        period = positive(entry.get("idPeriodo") or catalog.get("idPeriodo"))
        if (offer, period) in seen:
            continue
        seen.add((offer, period))
        try:
            registration = client.registration(catalog, declaration, offer, period)
        except HTTPException as error:
            if error.detail == "siie_commercial_registration_ambiguous":
                unresolved.append(label)
            elif error.detail != "siie_commercial_registration_not_found":
                raise
        else:
            if verify_owner(registration):
                shift = entry.get("jornada")
                verified.append((registration, f"{label} · {shift}" if shift else label))
    return verified, unresolved


def quote_options(client, verified, unresolved, *, assigned=()):
    choices = list(assigned[:8])
    unresolved.extend(item["label"] for item in assigned[8:])
    for registration, label in verified:
        plans = client.plans(registration)
        if not plans or len(choices) + len(plans) > 8:
            unresolved.append(label)
            continue
        choices.extend(
            {"label": label, "registration": registration, "plan": item}
            for item in plans
        )
        if len(choices) < 8 and (cash := ordinary_cash_choice(plans)):
            choices.append({"label": label, "registration": registration, "cash_request": cash})
    return choices, unresolved


def ordinary_cash_choice(plans):
    ordinary = {(plan["idPlan"], plan["valorOrdinario"]) for plan in plans if plan.get("valorOrdinario")}
    if len(ordinary) != 1:
        return None
    plan_id, amount = next(iter(ordinary))
    if any(quoted_mode(plan) == "contado" for plan in plans):
        return None
    return {"idPlan": plan_id, "amount_cop": amount}


def program_title(value):
    words = normalized(value.split(" · ", 1)[0]).split()
    if words and words[-1] in {"diurna", "diurno", "nocturna", "nocturno"}:
        words.pop()
    title = " ".join(word for word in words if word not in {"y", "de", "del", "la", "el", "los", "las"})
    return "ingles" if title in {"proeficiencia en ingles", "proficiencia en ingles"} else title


def apply_program_financial_labels(settings, data, verified, choices):
    """Match the current CRM card to the live SIIE catalogue of each verified enrollment."""
    if not verified:
        return
    with transaction(settings, anonymous=True) as c:
        actor(c, settings, data)
        programs = Catalog(settings).programs(c, 0, 300)["items"]
        for registration, label in verified:
            title = program_title(label)
            shift = re.search(r"\b(diurn|nocturn)[ao]\b", normalized(label))
            matches = [program for program in programs if title and program_title(program["name"]) == title
                       and program["authority"] != "synthetic_demo" and (
                           not shift or shift[1] in normalized(program["schedule"] or "")
                       )]
            if len(matches) != 1:
                continue
            program_id = matches[0]["program_id"]
            facts = agent_facts(read_profile(c, settings, program_id))
            if facts.get("siie_period_id") and str(facts["siie_period_id"]) != str(registration["idPeriodo"]):
                continue
            if facts.get("siie_offer_id") and not re.fullmatch(
                str(registration["idOferta"]) + r"(?:-n[1-9]\d*)?", str(facts["siie_offer_id"])
            ):
                continue
            native = [option for option in choices
                      if option["registration"] == registration and "plan" in option and not option.get("assigned")]
            local = card_payment_options(facts)
            match_card_options(program_id, local, native)
            if any(option["plan"].get("valorOrdinario") for option in native):
                cash_tariff = next((tariff for tariff in local if tariff["mode"] == "contado"), None)
                if cash_tariff and cash_tariff["valid_until"]:
                    for option in choices:
                        if option["registration"] != registration or option.get("assigned"):
                            continue
                        amount = (option.get("cash_request") or {}).get("amount_cop") or option.get("plan", {}).get("valorOrdinario")
                        if amount == cash_tariff["total"]:
                            option["crm_cash_valid_until"] = cash_tariff["valid_until"]


def card_payment_options(facts):
    options = []
    cash = facts.get("full_cost_cash_cop")
    concept = facts.get("price_concept", "")
    if cash is None and ("contado" in normalized(concept).split() or facts.get("payment_mode") == "cash"):
        cash = facts.get("price_cop")
    if type(cash) is int and cash > 0:
        options.append({"mode": "contado", "name": concept or "Contado", "external_id": None,
                        "total": cash, "schedule": ((cash, None),), "valid_until": facts.get("price_valid_until")})
    for plan in facts.get("financial_plans", []):
        initial, total = plan.get("initial_payment_cop"), plan.get("total_cost_cop")
        schedule = ((initial, plan.get("initial_payment_due_date")), *(
            (row.get("amount_cop"), row.get("due_date")) for row in plan.get("installments", [])
        ))
        if total is not None or any(type(amount) is int for amount, _ in schedule):
            options.append({"mode": "financiado", "name": plan["name"], "external_id": plan["external_id"],
                            "total": total, "schedule": schedule, "valid_until": plan.get("valid_until")})
    return options


def payment_terms_match(local, plan):
    schedule = plan["detalles"]
    if local["mode"] != quoted_mode(plan) or len(local["schedule"]) != len(schedule):
        return False
    if local["total"] is not None and local["total"] != sum(row["valor"] for row in schedule):
        return False
    return all(amount == row["valor"] and (due is None or due == row["fechaPago"])
               for (amount, due), row in zip(local["schedule"], schedule, strict=True))


def match_card_options(program_id, local, native):
    """Only a one-to-one match can label an ID returned by SIIE for this offer."""
    matches = [
        [index for index, choice in enumerate(native) if payment_terms_match(option, choice["plan"])]
        for option in local
    ]
    unlinked = []
    for option, indices in zip(local, matches, strict=True):
        if len(indices) != 1 or sum(indices[0] in candidates for candidates in matches) != 1:
            unlinked.append(option)
            continue
        native[indices[0]]["crm_plan"] = {
            "program_id": program_id, "external_id": option["external_id"], "name": option["name"],
        }
    return unlinked


def cash_catalog_references(choices):
    """Show SIIE's ordinary cash price separately from an assignable schedule."""
    from app.institutional.siie_agent import payment_amount, payment_date

    enrollments = {}
    for choice in choices:
        if not choice.get("assigned"):
            enrollment = choice["registration"]
            key = enrollment["idOferta"], enrollment["idPeriodo"]
            enrollments.setdefault(key, []).append(choice)
    messages = []
    for options in enrollments.values():
        if any(option.get("cash_request") for option in options):
            continue
        ordinary = {option["plan"]["valorOrdinario"] for option in options if "valorOrdinario" in option["plan"]}
        cash_plans = {sum(row["valor"] for row in option["plan"]["detalles"])
                      for option in options if quoted_mode(option["plan"]) == "contado"}
        pending = ordinary - cash_plans
        if not pending:
            continue
        label = options[0]["label"]
        head = f"💵 *Contado en SIIE · {label}*\n"
        if len(ordinary) > 1:
            messages.append(head + "SIIE publica varios valores ordinarios para esta oferta. Hace falta confirmar la tarifa aplicable.")
            continue
        amount = next(iter(pending))
        validity = {option["crm_cash_valid_until"] for option in options if option.get("crm_cash_valid_until")}
        note = (f" Vigencia según la ficha de CBN hasta el {payment_date(next(iter(validity)))}."
                if len(validity) == 1 else "")
        messages.append(head + payment_amount(amount) + "." + note
                        + " Para emitir el volante de contado, falta que SIIE confirme el cronograma de pago único.")
    return messages


def current_voucher_states(settings, data, environment, verified, *, flow=None):
    states = []
    if flow:
        for registration, label in verified:
            try:
                current = flow.lookup(registration)
            except HTTPException as error:
                if error.detail not in {"siie_commercial_assignment_review", "siie_commercial_voucher_review"}:
                    raise
                current = {"can_assign": False}
            assigned = bool(current.get("assignment"))
            if current.get("pending"):
                state = "pending"
            elif current.get("voucher"):
                state = "issued"
            elif assigned:
                state = "assigned"
            else:
                state = "unconfirmed" if current["can_assign"] else "review"
            states.append({"registration": registration, "label": label, "state": state,
                           "plan": current.get("plan"), "assigned": assigned,
                           **({"reconciled_next": True} if current.get("reconciled_next") else {})})
        return states
    with transaction(settings, anonymous=True) as c:
        actor(c, settings, data)
        for registration, label in verified:
            record = siie_records.get(
                c, settings, "cv", enrollment_key(environment, registration)
            )
            stored = record["private"] if record else {}
            if stored and stored["registration"] != enrollment_slice(registration):
                raise HTTPException(409, "siie_commercial_registration_changed")
            state = (
                "pending"
                if stored.get("pending")
                else "issued"
                if stored.get("voucher")
                else "assigned"
                if stored.get("assignment")
                else "unconfirmed"
            )
            states.append(
                {
                    "registration": registration,
                    "label": label,
                    "state": state,
                    "plan": stored.get("plan"),
                    "assigned": bool(stored.get("assignment") and stored.get("plan")),
                }
            )
    return states


def voucher_status_message(verified, unresolved):
    captions = {
        "pending": "hay una operación pendiente de confirmación en SIIE.",
        "issued": "Rinova tiene un volante emitido para esta inscripción.",
        "assigned": "el plan está asignado y el volante sigue pendiente.",
        "unconfirmed": "Rinova aún no tiene un volante confirmado.",
        "review": "SIIE debe confirmar el plan correspondiente a este programa.",
    }
    lines = ["Encontré tu inscripción en SIIE. 📄"]
    lines.extend(
        f"• {item['label']}: " + (
            "el plan está asignado y SIIE tiene pendiente confirmar el volante."
            if item["state"] == "pending" and item["assigned"]
            else captions[item["state"]]
        )
        for item in verified
    )
    if unresolved:
        lines.append(
            "Un asesor revisará la inscripción de " + ", ".join(unresolved) + "."
        )
    return "\n\n".join(lines)


def plan_details(enrollment, plan):
    from app.institutional.siie_agent import payment_amount, payment_date

    name = plan.get("nombre") or f"Plan {plan['idPlan']}"
    rows = [
        f"• {row['concepto'].capitalize()}: {payment_amount(row['valor'])}"
        f" — {payment_date(row['fechaPago'])}"
        for row in plan["detalles"]
    ]
    if (
        (enrollment["idOferta"], enrollment["idPeriodo"], plan["idPlan"])
        == (1207, 129, 745)
        and plan["detalles"]
        and plan["detalles"][0]["valor"] == 700_000
        and normalized(plan["detalles"][0]["concepto"]) == "abono inicial"
    ):
        name = "Financiado A1+A2"
        rows.append(
            "El abono incluye $440.000 de matrícula y $260.000 del libro "
            "Interchange Cambridge."
        )
    return name, rows


def assigned_plan_message(label, enrollment, plan, *, local_name=None):
    name, rows = plan_details(enrollment, plan)
    if not rows:
        return f"💳 *Plan asignado en SIIE · {label}*\n{local_name or name}"
    if len("\n".join(rows)) > 3000:
        rows = [*rows[:8], f"Primeros 8 de {len(plan['detalles'])} conceptos del cronograma."]
    return f"💳 *Plan asignado en SIIE · {label}*\n{local_name or name}\n\n" + "\n".join(rows)


def quote_message(choices, unresolved):
    from app.institutional.siie_agent import payment_amount, payment_date

    all_assigned = bool(choices) and all(option.get("assigned") for option in choices)
    cash_references = cash_catalog_references(choices)
    cash_request_available = any(option.get("cash_request") for option in choices)
    lines = [
        "✅ Encontré tu inscripción en SIIE. Te comparto las opciones de pago vigentes."
        if not all_assigned
        else "✅ Encontré tus inscripciones y sus planes asignados en SIIE."
    ]
    if choices and cash_references and not all_assigned:
        lines = ["✅ Encontré tu inscripción en SIIE. Estas son las opciones habilitadas para emitir tu volante."]
    if cash_request_available:
        lines = ["✅ Encontré tu inscripción en SIIE. Estas son tus modalidades de pago."]
    if not choices:
        lines = ["✅ Encontré tu inscripción. SIIE aún debe habilitar sus opciones para emitir el volante."]
    for index, option in enumerate(choices, 1):
        title = f"💳 *Opción {index} · {option['label']}*\n"
        if option.get("assigned"):
            lines.append(title + "Ya tiene plan asignado. Elige esta opción para recibir su volante.")
        elif cash := option.get("cash_request"):
            validity = option.get("crm_cash_valid_until")
            lines.append(title + "Contado · " + payment_amount(cash["amount_cop"])
                         + (f"\nVigencia según la ficha de CBN hasta el {payment_date(validity)}." if validity else "")
                         + "\nAl elegir contado, consultaré el detalle del pago único en SIIE.")
        else:
            name, rows = plan_details(option["registration"], option["plan"])
            if local := option.get("crm_plan"):
                name = local["name"]
            total = sum(row["valor"] for row in option["plan"]["detalles"])
            lines.append(title + name + "\n" + "\n".join([*rows, f"Total: {payment_amount(total)}"]))
    lines.extend(cash_references)
    if unresolved:
        lines.append(
            "Un asesor revisará la inscripción de " + ", ".join(unresolved) + "."
        )
    if all_assigned:
        lines.append(ASSIGNED_OPTIONS_INSTRUCTIONS)
    elif choices:
        lines.append(REFERENCES_INSTRUCTIONS if cash_references or cash_request_available else QUOTE_INSTRUCTIONS)
    return "\n\n".join(lines)


def catalog_document(c, settings, data):
    sender = {
        "conversationId": data["conversation"],
        "channelAccountId": data["integration"],
        "identity_id": data["identity"],
    }
    notes = recent_declarations(c, settings, sender)[:8]
    candidate = next(document_declarations(notes), None)
    if candidate:
        _, number_message, type_message = candidate
        for note in notes:
            if str(note["MessageId"]).lower() in (number_message, type_message):
                return candidate
            if document_input(note["Body"]) or type_input(note["Body"]):
                return None
    return None


def test_financial_refresh(c, settings, data, body, *, voucher_request=False):
    generation = data.get("siie_chat_test_generation")
    if not generation or not (voucher_request or re.fullmatch(
        r"(?:muestrame|quiero ver|consultar|ver) (?:todos los |todas las |los |las )?"
        r"(?:planes|opciones)(?: de pago)?(?: por favor)?", normalized(body)
    )):
        return None
    candidate = catalog_document(c, settings, data)
    if not candidate:
        return None
    _, number_message, type_message = candidate
    after_activation = db.one(
        c, "SELECT COUNT(*) AS Matches FROM crm.Message m JOIN crm.Message activation "
           "ON activation.ConversationId=m.ConversationId AND m.Sequence>activation.Sequence "
           "WHERE m.ConversationId=? AND activation.MessageId=? AND m.Direction='incoming' "
           "AND m.MessageId IN(?,?)",
        data["conversation"], generation, number_message, type_message or number_message,
    )
    return candidate if after_activation and after_activation["Matches"] == len({number_message, type_message or number_message}) else None


def document_binding(settings, candidate):
    return db.bound_hash(settings, candidate, "siie.commercial.test-document").hex()


def accepted_quote(c, settings, data, index):
    from app.institutional.whatsapp_gemini import ACTION

    incoming = db.one(
        c,
        "SELECT CreatedAt FROM crm.Message WHERE MessageId=? AND ConversationId=? "
        "AND Direction='incoming'",
        data["incoming"],
        data["conversation"],
    )
    if not incoming:
        return None
    selected_at = incoming["CreatedAt"]
    item = db.one(
        c,
        "SELECT TOP(1) ResultMetadata FROM crm_channels2.ProviderOperation "
        "WHERE InstitutionId=? AND IntegrationId=? AND Action=? AND Status='confirmed' "
        "AND JSON_VALUE(ResultMetadata,'$.conversation')=? "
        "AND JSON_VALUE(ResultMetadata,'$.identity')=? "
        "AND JSON_VALUE(ResultMetadata,'$.siie_commercial_quote.environment.base_url') "
        "IS NOT NULL AND CreatedAt>=? AND CreatedAt<=? "
        "ORDER BY CreatedAt DESC,OperationId DESC",
        db.institution(settings),
        data["integration"],
        ACTION,
        data["conversation"],
        data["identity"],
        selected_at - timedelta(minutes=30),
        selected_at,
    )
    if not item:
        return None
    value = json.loads(item["ResultMetadata"])
    quote = value["siie_commercial_quote"]
    if (
        value["epoch"] != data["epoch"]
        or value.get("siie_chat_test") != data.get("siie_chat_test")
        or value.get("siie_chat_test_generation") != data.get("siie_chat_test_generation")
        or quote["environment"] != siie_environment.current().document()
        or (index is not None and not 1 <= index <= len(quote["choices"]))
        or not value.get("response_parts")
    ):
        return None
    pilot = siie_chat_test.require(data, c, settings)
    catalog_pilot = pilot and pilot.get("search_test_catalog") is True
    if catalog_pilot:
        candidate = catalog_document(c, settings, data)
        if not candidate or quote.get("test_document") != document_binding(settings, candidate):
            return None
    # The option cards already show their numbers. A standalone reminder is
    # instructional only; every fragment carrying actual terms still needs a receipt.
    parts = value["response_parts"]
    if len(parts) > 1 and parts[-1].get("text") in {
        QUOTE_INSTRUCTIONS, REFERENCES_INSTRUCTIONS, ASSIGNED_OPTIONS_INSTRUCTIONS,
    }:
        parts = parts[:-1]
    if not delivered_parts(c, settings, data, parts):
        return None
    choices = quote["choices"]
    if catalog_pilot:
        choices = [{**choice, "test_document": quote["test_document"]} for choice in choices]
    return choices if index is None else choices[index - 1]


def delivered_parts(c, settings, data, parts):
    for part in parts:
        receipt = db.one(
            c,
            "SELECT j.State FROM crm_channels2.SendJob j "
            "JOIN crm.Message outgoing ON outgoing.MessageId=j.MessageId "
            "JOIN crm.Message incoming "
            "ON incoming.ConversationId=outgoing.ConversationId "
            "AND incoming.Sequence>outgoing.Sequence "
            "WHERE j.InstitutionId=? AND j.IntegrationId=? "
            "AND j.MessageId=? AND incoming.MessageId=?",
            db.institution(settings),
            data["integration"],
            part["id"],
            data["incoming"],
        )
        if not receipt or receipt["State"] not in ACCEPTED:
            return False
    return True


def plan_code(body):
    found = re.fullmatch(
        r"(?:plan )?c ?([1-8])", selection_text(body)
    )
    return int(found[1]) if found else None


def selection_text(body):
    if "?" in body or "¿" in body:
        return ""
    text = normalized(body).removesuffix(" por favor")
    return re.sub(
        r"^(?:si )?(?:(?:es|elijo|prefiero|quiero|escojo|me quedo con|voy a pagar) )?"
        r"(?:(?:el|la) )?", "", text
    )


PAYMENT_ALIASES = {
    "contado": {"contado", "de contado", "de una", "de una vez", "todo de una", "todo de una vez",
                "pago unico", "un solo pago", "pago completo"},
    "financiado": {"financiado", "financiada", "financiacion", "en cuotas", "a cuotas", "por cuotas"},
}


def payment_mode(value):
    phrase = re.sub(r"^(?:plan|opcion|pagar|pago) ", "", value)
    return next((mode for mode, aliases in PAYMENT_ALIASES.items()
                 if value in aliases or phrase in aliases), None)


def quoted_mode(plan):
    words = set(normalized(plan["nombre"]).split())
    schedule = plan["detalles"]
    if ("contado" in words or normalized(plan["nombre"]) == "pago unico"
            or len(schedule) == 1 and payment_mode(normalized(schedule[0]["concepto"])) == "contado"):
        return "contado"
    if words.intersection({"financiado", "financiada", "financiacion", "cuotas"}) or any(
        "cuota" in normalized(row["concepto"]).split() for row in plan["detalles"]
    ):
        return "financiado"
    return None


def quoted_name_matches(title, name):
    title = normalized(title).removeprefix("plan ")
    return title == name or (
        re.fullmatch(r"[a-z]{1,3}[0-9]{1,3}", name) is not None
        and title.partition(" ")[0] == name
    )


def quote_selection(c, settings, data, body):
    if index := plan_code(body):
        option = accepted_quote(c, settings, data, index)
        return {"choice": option, "index": index} if option else {"quote_required": True}
    answer = selection_text(body)
    number = re.fullmatch(r"(?:(?:opcion|plan) )?([1-8])", answer)
    mode = payment_mode(answer)
    named = answer.startswith(("plan ", "financi")) or re.fullmatch(r"[a-z]{1,3}[0-9]{1,3}", answer)
    if not answer or len(answer) > 100 or not (number or mode or named):
        return None
    options = accepted_quote(c, settings, data, None)
    if not options:
        return None
    if number:
        index = int(number[1])
        return {"choice": options[index - 1], "index": index} if index <= len(options) else {"choice_unclear": True}
    name = answer.removeprefix("plan ")
    matches = [
        (index, option) for index, option in enumerate(options, 1)
        if not option.get("assigned") and (
            mode == "contado" if option.get("cash_request") else
            (quoted_mode(option["plan"]) == mode if mode else
             quoted_name_matches(option["plan"]["nombre"], name)
             or quoted_name_matches(option.get("crm_plan", {}).get("name", ""), name))
        )
    ]
    if len(matches) == 1:
        index, option = matches[0]
        if mode and option.get("number_required"):
            return {"choice_unclear": True}
        return {"choice": option, "index": index}
    if matches:
        return {"choice_unclear": True}
    if mode == "contado" and (cash := cash_catalog_references(options)):
        return {"cash_available": cash}
    if mode or re.fullmatch(r"(?:plan )?[a-z]{1,3}[0-9]{1,3}", answer):
        return {"choice_unavailable": True}
    return None


def resolve_cash_plan(plans, expected):
    matches = [plan for plan in plans
               if plan["idPlan"] == expected["idPlan"] and quoted_mode(plan) == "contado"
               and len(plan["detalles"]) == 1 and plan["detalles"][0]["valor"] == expected["amount_cop"]]
    return matches[0] if len(matches) == 1 else None


def confirms_voucher(body):
    return bool(
        re.fullmatch(
            r"(?:si(?: confirmo)?|claro|de acuerdo|confirmo)(?: por favor)?",
            normalized(body),
        )
    )


def delivered_confirmation(c, settings, data, prior):
    parts = prior.get("response_parts")
    if (
        prior["epoch"] != data["epoch"]
        or not parts
        or not re.search(
            r"\b(?:deseas|quieres) que (?:solicite|genere)\b.{0,90}\bvolante\b",
            normalized(prior.get("generated_text") or ""),
        )
    ):
        return False
    latest = db.one(
        c,
        "SELECT TOP(1) previous.MessageId FROM crm.Message previous "
        "JOIN crm.Message incoming ON incoming.ConversationId=previous.ConversationId "
        "AND incoming.Sequence>previous.Sequence "
        "WHERE previous.ConversationId=? AND incoming.MessageId=? "
        "ORDER BY previous.Sequence DESC",
        data["conversation"],
        data["incoming"],
    )
    return bool(
        latest
        and db.uid(str(latest["MessageId"])) == parts[-1]["id"]
        and delivered_parts(c, settings, data, parts)
    )


def recover_choice(c, settings, data, body):
    """Recover an explicit choice followed by clarification or confirmation."""
    if not enabled(data):
        return None
    confirmation = confirms_voucher(body)
    program = re.fullmatch(
        r"(?:(?:es |quiero )?(?:el|la) de )?([a-z0-9 ]{3,80})", normalized(body)
    )
    if not (confirmation or program):
        return None
    from app.institutional.whatsapp_gemini import ACTION

    previous = db.one(
        c,
        "SELECT TOP(1) m.MessageId,m.Body,p.ResultMetadata FROM crm.Message m "
        "JOIN crm.Message current_input "
        "ON current_input.ConversationId=m.ConversationId "
        "AND current_input.Sequence>m.Sequence "
        "JOIN crm_channels2.MessageRoute r ON r.MessageId=m.MessageId "
        "LEFT JOIN crm_channels2.ProviderOperation p "
        "ON p.InstitutionId=r.InstitutionId "
        "AND p.IntegrationId=r.IntegrationId AND p.OperationId=m.MessageId "
        "AND p.Action=? AND p.Status='confirmed' "
        "WHERE r.InstitutionId=? AND r.IntegrationId=? AND r.IdentityId=? "
        "AND r.ActorKind='external' AND m.Direction='incoming' "
        "AND m.ConversationId=? AND current_input.MessageId=? "
        "AND m.CreatedAt>=DATEADD(hour,-24,SYSUTCDATETIME()) ORDER BY m.Sequence DESC",
        ACTION,
        db.institution(settings),
        data["integration"],
        data["identity"],
        data["conversation"],
        data["incoming"],
    )
    if not previous or not previous["ResultMetadata"]:
        return None
    prior = json.loads(previous["ResultMetadata"])
    selection = db.uid(str(previous["MessageId"]))
    if (
        prior.get("incoming") != selection
        or prior.get("siie_chat_test") != data.get("siie_chat_test")
        or prior.get("siie_chat_test_generation") != data.get("siie_chat_test_generation")
        or type(prior.get("epoch")) is not int
        or prior["epoch"] > data["epoch"]
        or prior.get("siie_document")
        or prior.get("siie_commercial_quote")
        or prior.get("siie_tool_action")
        or prior.get("siie_tool_error_code")
    ):
        return None
    if confirmation:
        if not delivered_confirmation(c, settings, data, prior):
            return None
    elif prior.get("generated_text") != MISSING_QUOTE:
        return None
    recovered = quote_selection(
        c, settings, {**data, "incoming": selection, "epoch": prior["epoch"]}, previous["Body"]
    ) or {}
    choice = recovered.get("choice")
    if not choice or (
        not confirmation and not offer_matches(program[1], choice["label"])
    ):
        return None
    return {
        "choice": choice,
        "index": recovered["index"],
        "recovered_selection": selection,
        "recovery_reply": body,
    }


def actor(c, settings, data):
    from app.institutional.whatsapp_gemini import source

    if not enabled(data):
        raise HTTPException(409, "siie_commercial_disabled")
    source(c, settings, data["integration"], data)


def source_confirms_owner(
    receipt, identification, declaration, route_phone, environment
):
    from app.institutional.prospect_import import phone

    if not receipt or not route_phone:
        return False
    private = receipt["private"]
    event = private.get("event", {})
    if (
        event.get("event_type") != "registration.created"
        or event.get("documento") != declaration["number"]
        or phone(event.get("persona", {}).get("celular") or "") != route_phone
    ):
        return False
    origin = private.get("received_environment")
    if origin == environment:
        return True
    # A legacy signed registration can corroborate a contact the CRM already
    # verified. A receipt explicitly belonging to Test cannot validate a live chat.
    return (
        origin is None
        and financial_guidance.environment_name(environment) == "produccion"
        and identification.get("number_status") == "matched_siie"
        and identification.get("type") == declaration["type"]
        and identification.get("number") == declaration["number"]
    )


def owner_evidence(c, settings, data, declaration):
    from app.institutional.prospect_import import phone
    from app.institutional.siie_preicfes import verified_wa_id
    from app.institutional.siie_webhook import person_ref
    from app.institutional.workspace import primary

    live = db.one(
        c,
        "SELECT ExternalId,ContactId FROM crm_channels2.ExternalIdentity "
        "WHERE InstitutionId=? AND IntegrationId=? AND IdentityId=? "
        "AND ConversationId=?",
        db.institution(settings),
        data["integration"],
        data["identity"],
        data["conversation"],
    )
    if not live:
        raise HTTPException(409, "siie_commercial_sender_changed")
    route_phone = phone(
        verified_wa_id(
            c,
            settings,
            data["identity"],
            data["integration"],
            data["conversation"],
            str(live["ExternalId"]),
        )
    )
    environment = siie_environment.current().document()
    profile = siie_records.get(c, settings, "sg", primary(c, str(live["ContactId"])))
    private = profile["private"] if profile else {}
    record = siie_records.get(
        c, settings, "sl", person_ref(settings, {"documento": declaration["number"]})
    )
    snapshot = record["private"].get("snapshot", {}) if record else {}
    references = {
        value for value in (private.get("event_id"), snapshot.get("event_id")) if value
    }
    matched = any(
        source_confirms_owner(
            siie_records.get(c, settings, "se", ref),
            private.get("identification") or {},
            declaration,
            route_phone,
            environment,
        )
        for ref in references
    )
    return {"route_phone": route_phone, "existing_match": matched}


def owner_matches(evidence, registration, environment, *, pilot=None):
    from app.institutional.prospect_import import phone

    route_phone = evidence["route_phone"]
    if pilot and not siie_chat_test.allows_registration(pilot, registration):
        return False
    if (pilot and pilot.get("allow_test_document") is True and siie_environment.chat_test_active()
            and environment == siie_environment.Environment(siie_environment.TEST_ORIGIN).document()):
        return True
    if evidence["existing_match"]:
        return True
    if not route_phone:
        return False
    try:
        result = siie_api.read(
            "student", {key: registration[key] for key in ("idEstudiante", "idPeriodo")}
        )
    except HTTPException as error:
        if error.status_code != 404:
            raise HTTPException(502, "siie_commercial_identity_unavailable") from None
        return False
    if result["environment"] != environment:
        return False
    native_phone = result["data"]["estudiante"].get("celular")
    return phone(native_phone or "") == route_phone


def request(c, settings, data, body, grounded):
    pilot = siie_chat_test.require(data, c, settings)
    with siie_environment.chat_test(pilot):
        return _request(c, settings, data, body, grounded, pilot)


def _request(c, settings, data, body, grounded, pilot):
    if not enabled(data) or data.get("channel", "whatsapp") != "whatsapp":
        return None
    selection = quote_selection(c, settings, data, body)
    if selection:
        return selection
    reviewed_resume = data.get("input_kind") == "siie_commercial_resume"
    if (
        reviewed_resume
        or confirms_voucher(body)
        or normalized(body).startswith(("el de ", "la de "))
    ):
        recovered = recover_choice(c, settings, data, body)
        if recovered:
            return recovered
        if reviewed_resume:
            raise HTTPException(409, "siie_commercial_quote_changed")
    guidance = grounded.get("payment_guidance", {})
    if pilot and pilot.get("search_test_catalog") is True:
        from app.institutional.siie_agent import next_voucher_request, pdf_request

        heard = grounded.get("siie_request_body", body) if grounded.get("audio_transcribed") else body
        if heard != body and (
            re.fullmatch(r"(?:opcion|plan) (?:uno|dos|tres|cuatro|cinco|seis|siete|ocho)", selection_text(heard))
            or quote_selection(c, settings, data, heard)
            or confirms_voucher(heard) and recover_choice(c, settings, data, heard)
        ):
            return {"written_choice_required": True}
        status_only = bool(guidance.get("voucher_status") or financial_guidance.other_program_voucher_status(heard, []))
        paid_and_requested = re.fullmatch(
            r"\s*(?:ya\s+)?pagu[eé](?:\s+(?:el abono|el volante|(?:la|esta|esa) (?:primera |segunda |tercera )?cuota))?\s*[,!.]\s*(.+)",
            heard, re.I | re.S,
        )
        explicit_next = next_voucher_request(heard) or bool(paid_and_requested and pdf_request(paid_and_requested[1]))
        next_installment = bool(guidance.get("voucher_next_installment") or explicit_next)
        candidate = catalog_document(c, settings, data) if document_input(body) or type_input(body) else None
        if candidate and str(data["incoming"]).lower() not in candidate[1:]:
            candidate = None
        candidate = candidate or test_financial_refresh(
            c, settings, data, heard,
            voucher_request=status_only or next_installment or pdf_request(heard) or bool(guidance.get("other_program_voucher")),
        )
        if candidate:
            return {
                "declaration": candidate[0],
                "test_document": document_binding(settings, candidate),
                "status_only": status_only,
                "next_installment": next_installment,
                **({"next_voucher_requested": True} if explicit_next else {}),
            }
        if document_input(body):
            return {"document_required": "type"}
        if type_input(body):
            return {"document_required": "number"}
        return {"document_required": "both"}
    if not guidance.get("other_program_voucher"):
        return None
    programs = grounded.get("commercial_voucher_programs", ())
    if not programs:
        return None
    sender = {
        "conversationId": data["conversation"],
        "channelAccountId": data["integration"],
        "identity_id": data["identity"],
    }
    notes = recent_declarations(c, settings, sender)[:8]
    current_document_input = bool(document_input(body) or type_input(body))
    latest = next((note for note in notes if document_input(note["Body"]) or type_input(note["Body"])), None)
    latest_id = str(latest["MessageId"]).lower() if latest else None
    declarations = [
        (value, (number_message, type_message))
        for value, number_message, type_message in document_declarations(notes)
        if not pilot or siie_chat_test.allows_document(pilot, value)
    ]
    if current_document_input:
        declarations = [(value, messages) for value, messages in declarations
                        if str(data["incoming"]).lower() in messages]
    elif latest_id and not any(latest_id in messages for _, messages in declarations):
        declarations = []
    documents = {
        (value["type"], value["number"])
        for value, _ in declarations
    }
    status_only = bool(guidance.get("voucher_status"))
    next_installment = bool(guidance.get("voucher_next_installment"))
    if len(documents) != 1:
        missing = (
            "type"
            if not documents and document_input(body) and not identity_input(body)
            else ("number" if not documents and type_input(body) else "both")
        )
        return {
            "document_required": missing,
            "status_only": status_only,
            "next_installment": next_installment,
        }
    kind, number = documents.pop()
    declaration = {"type": kind, "number": number}
    return {
        "programs": programs,
        "declaration": declaration,
        "owner": owner_evidence(c, settings, data, declaration),
        "status_only": status_only,
        "next_installment": next_installment,
    }


def run(settings, data, intent, guard):
    config = siie_chat_test.configured_entry(data)
    if isinstance(config, dict) and config.get("chat_commands") is True:
        with transaction(settings, anonymous=True) as c:
            pilot = siie_chat_test.require(data, c, settings)
    else:
        pilot = siie_chat_test.require(data)
    with siie_environment.chat_test(pilot):
        return siie_chat_test.notice(_run(settings, data, intent, guard, pilot), pilot)


def _run(settings, data, intent, guard, pilot):
    from app.institutional.siie_agent import store_verified_pdf

    if pilot and not siie_api.configured("admissions"):
        return "La conexión con SIIE Test aún está pendiente de configuración."
    if intent.get("written_choice_required"):
        return "Escuché tu elección. Confírmame por texto la opción que prefieres para continuar con el mismo trámite."
    if intent.get("document_required"):
        purpose = "Para consultar tu volante"
        if intent.get("next_installment"):
            purpose = "Para consultar el estado de la siguiente cuota de tu volante"
        elif intent.get("status_only"):
            purpose = "Para consultar el estado de tu volante"
        if intent["document_required"] == "type":
            return (
                f"{purpose}, ¿qué tipo de documento usaste en el "
                "formulario? Puedes responder cédula de ciudadanía, tarjeta de "
                "identidad u otro tipo."
            )
        if intent["document_required"] == "number":
            return (
                f"{purpose}, dime el número registrado en el formulario."
            )
        return (
            f"{purpose}, compárteme el tipo y número del documento "
            "que usaste en el formulario."
        )
    if intent.get("quote_required"):
        if pilot and pilot.get("search_test_catalog") is True:
            return ("Ese código necesita una oferta vigente para el documento de este ensayo. "
                    "Envíame el tipo y número de documento para mostrarte las opciones de nuevo.")
        return MISSING_QUOTE
    if intent.get("choice_unclear"):
        return "👉 Dime el número de la opción que prefieres de las que te envié. Si son dos programas, elige uno a la vez."
    if intent.get("choice_unavailable"):
        return ("Esa alternativa requiere habilitación en SIIE para esta inscripción. "
                "Para emitir el volante ahora, elige una de las opciones numeradas que te compartí.")
    if intent.get("cash_available"):
        return "\n\n".join(intent["cash_available"])
    guard()
    environment = siie_environment.current()
    client = CommercialClient(environment)
    try:
        choice = intent.get("choice")
        catalog_pilot = bool(pilot and pilot.get("search_test_catalog") is True)
        binding = (choice or intent).get("test_document") if catalog_pilot else None
        reuse_assignment = False
        request_next = False
        if not choice:
            if pilot and not siie_chat_test.allows_document(pilot, intent["declaration"]):
                raise HTTPException(409, "siie_commercial_test_document_mismatch")
            if catalog_pilot:
                verified, unresolved = registered_test_programs(
                    client, intent["declaration"],
                    lambda registration: owner_matches(
                        {"route_phone": None, "existing_match": False},
                        registration, environment.document(), pilot=pilot,
                    ),
                )
            else:
                verified, unresolved = registered_programs(
                    client, intent["declaration"], intent["programs"],
                    lambda registration: owner_matches(
                        intent["owner"], registration, environment.document(), pilot=pilot,
                    ),
                )
            if not verified:
                raise HTTPException(409, "siie_commercial_offer_review")
            def verify_lookup(cursor):
                actor(cursor, settings, data)
                if catalog_pilot:
                    require_document_binding(cursor, settings, data, binding)

            lookup_flow = VoucherFlow(settings, client, verify_lookup, guard) if client.plan_lookup_enabled else None
            states = current_voucher_states(settings, data, environment, verified, flow=lookup_flow)
            one_assignment = len(states) == 1 and not unresolved and (
                states[0]["state"] in {"assigned", "issued"} and states[0]["assigned"]
            )
            request_next = bool(pilot and lookup_flow and one_assignment and intent.get("next_voucher_requested"))
            if intent.get("status_only") or (intent.get("next_installment") and not request_next):
                message = voucher_status_message(states, unresolved)
                if lookup_flow and intent.get("next_installment"):
                    message += "\n\nPara continuar con la siguiente cuota, SIIE debe confirmar el pago de la anterior."
                return message
            if one_assignment:
                choice = states[0]
                reuse_assignment = True
            else:
                pending = [item for item in states if item["state"] == "pending"]
                assigned = [
                    item for item in states
                    if item["state"] in {"assigned", "issued"} and item["assigned"]
                ]
                available = [
                    (item["registration"], item["label"])
                    for item in states
                    if item["state"] == "unconfirmed"
                ]
                unresolved.extend(item["label"] for item in states if item["state"] == "review")
                options, unresolved = quote_options(client, available, unresolved, assigned=assigned)
                if not options:
                    if pending:
                        return voucher_status_message(pending, unresolved)
                    if not pilot:
                        data["siie_needs_review"] = True
                    return quote_message([], unresolved)
                apply_program_financial_labels(settings, data, available, options)
                data["siie_commercial_quote"] = {
                    "environment": environment.document(),
                    "choices": options,
                    **({"test_document": binding} if catalog_pilot else {}),
                }
                if unresolved and not pilot:
                    data["siie_needs_review"] = True
                quote = quote_message(options, unresolved)
                if pending:
                    return voucher_status_message(pending, []) + "\n\n" + quote
                return quote

        def verify(cursor):
            actor(cursor, settings, data)
            if catalog_pilot:
                require_document_binding(cursor, settings, data, binding)
            if reuse_assignment:
                # This request already verified the document against the
                # active SIIE enrollment and the current WhatsApp identity.
                return
            if intent.get("recovered_selection"):
                matches = (
                    recover_choice(cursor, settings, data, intent["recovery_reply"])
                    == intent
                )
            else:
                matches = (
                    accepted_quote(cursor, settings, data, intent["index"]) == choice
                )
            if not matches:
                raise HTTPException(409, "siie_commercial_quote_changed")

        flow = VoucherFlow(settings, client, verify, guard)
        registration = choice["registration"]
        if pilot and not siie_chat_test.allows_registration(pilot, registration):
            raise HTTPException(409, "siie_commercial_test_registration_mismatch")
        cash = choice.get("cash_request")
        selected_plan = choice.get("plan")
        cash_amount = None
        if cash:
            with flow.tx() as c:
                verify(c)
            data["siie_commercial_cash_choice"] = {
                "environment": environment.document(), "registration": registration,
                "idPlan": cash["idPlan"], "amount_cop": cash["amount_cop"],
                "source_message": intent.get("recovered_selection") or data["incoming"],
            }
            selected_plan = resolve_cash_plan(client.plans(registration), cash)
            if not selected_plan:
                from app.institutional.siie_agent import payment_amount

                if not pilot:
                    data["siie_needs_review"] = True
                return ("Registré tu elección de contado por " + payment_amount(cash["amount_cop"])
                        + ". SIIE todavía debe confirmar el pago único para que pueda enviarte el volante.")
            cash_amount = cash["amount_cop"]
        elif (not reuse_assignment and not choice.get("assigned") and quoted_mode(selected_plan) == "contado"
                and len(selected_plan["detalles"]) == 1):
            cash_amount = selected_plan["detalles"][0]["valor"]
        receipt, assigned_plan = flow.issue(
            registration, selected_plan, require_assignment=reuse_assignment or choice.get("assigned", False),
            **({"cash_amount": cash_amount} if cash_amount is not None else {}),
            **({"next_installment": True} if request_next and not choice.get("reconciled_next") else {}),
        )
        still_pending = request_next and receipt.get("previous_detail") == receipt["idDetallePlanEst"]
        pdf = flow.pdf(receipt)
        digest = hashlib.sha256(pdf).hexdigest()
        # Follow the same validated MediaAsset and outbox path as PRE-ICFES.
        commercial_id = enrollment_key(environment, registration)
        document = store_verified_pdf(
            settings,
            data,
            flow.tx,
            verify,
            guard,
            {
                "flow_id": commercial_id,
                "pdf": pdf,
                "order": {
                    "orderId": str(receipt["idVolante"]),
                    "pdf": {"version": digest, "sha256": digest},
                },
            },
            filename="volante-cbn-test.pdf" if pilot else "volante-cbn.pdf",
            reserve_exact_size=bool(pilot),
        )
        if document.get("already_queued"):
            if still_pending:
                return "SIIE indica que la misma cuota sigue pendiente. Ya hay un envío registrado para su volante."
            return "Ya hay un envío registrado para ese volante."
        data["siie_document"] = {
            **document, "commercial": True,
            **({"test_document": binding} if catalog_pilot else {}),
        }
        local_name = None
        if (assigned_plan["idPlan"] == selected_plan["idPlan"]
                and assigned_plan["detalles"] == selected_plan["detalles"]):
            local_name = choice.get("crm_plan", {}).get("name")
        data["siie_document_preface"] = assigned_plan_message(
            choice["label"], registration, assigned_plan, local_name=local_name,
        )
        production = (
            financial_guidance.environment_name(environment.document()) == "produccion"
        )
        data["siie_document_followups"] = (
            [financial_guidance.CASH_MESSAGE, financial_guidance.CARD_MESSAGE]
            if production
            else []
        )
        if request_next:
            if still_pending:
                return f"SIIE indica que la misma cuota sigue pendiente. Aquí tienes su volante de *{choice['label']}*."
            return f"📄 Aquí tienes el volante de la cuota pendiente que indicó SIIE para *{choice['label']}*."
        return f"📄 Aquí tienes el volante de *{choice['label']}*." + (
            ""
            if production or pilot
            else " Es un volante de prueba. Por favor, no realices ningún pago."
        )
    except HTTPException as error:
        if pilot and error.detail == "media_storage_quota":
            data["siie_tool_error_code"] = error.detail
            return ("Tu volante ya está disponible en SIIE Test. RinovaPlus alcanzó el límite de "
                    "almacenamiento y no pudo adjuntar el PDF. Podrás pedir el mismo volante cuando haya espacio.")
        if not str(error.detail).startswith("siie_commercial_"):
            raise
        data["siie_tool_error_code"] = error.detail
        if error.detail == "siie_commercial_no_pending_installments":
            if (choice or {}).get("plan", {}).get("detalles"):
                return "SIIE informa que tu plan está pagado. Actualmente no hay otra cuota para generar un volante."
            return "SIIE no encontró una cuota pendiente para tu plan. La consulta de la inscripción no trajo el detalle de las cuotas para verificar el estado del pago."
        if error.detail == "siie_commercial_plan_lookup_unavailable":
            if pilot:
                return ("Encontré tu inscripción, pero SIIE Test no pudo consultar el plan en este momento. "
                        "Cuando se restablezca la consulta, puedes pedirme el volante en este chat. "
                        "Ya tengo el documento que usaste en el formulario.")
            data["siie_needs_review"] = True
            return "Encontré tu inscripción. Admisiones revisará el plan con SIIE para continuar con el volante."
        if error.detail == "siie_commercial_voucher_review":
            if pilot:
                return "Tu plan está asignado. SIIE Test aún no permite emitir el volante de ese plan."
            data["siie_needs_review"] = True
            return "Tu plan está asignado. Un asesor revisará con SIIE la emisión de tu volante."
        if pilot:
            if pilot.get("search_test_catalog") is True and error.detail == "siie_commercial_offer_review":
                return ("No encontré una inscripción comercial de Test con ese documento en las ofertas "
                        "vigentes. Puedes revisar el tipo y el número o probar otro documento de Test.")
            if error.detail == "siie_commercial_assignment_review":
                return ("Recibí tu elección. SIIE todavía debe confirmar qué plan quedó asignado a esta "
                        "inscripción para poder recuperar o emitir el volante de prueba.")
            if error.detail in {
                "siie_commercial_operation_unconfirmed",
                "siie_commercial_operation_needs_reconciliation",
            }:
                if choice and not reuse_assignment:
                    return ("Registré tu elección. SIIE Test aún no confirmó el trámite. "
                            "El PDF del volante sigue pendiente.")
                return "Tu solicitud de volante quedó pendiente de confirmación en SIIE Test."
            return ("No pude continuar con el volante de prueba. Revisa que la inscripción ficticia, "
                    "el programa y el período coincidan con el piloto.")
        data["siie_needs_review"] = True
        if choice and error.detail in {
            "siie_commercial_operation_unconfirmed",
            "siie_commercial_operation_needs_reconciliation",
        }:
            return PENDING_VOUCHER
        if error.detail == "siie_commercial_offer_review":
            return (
                "No pude confirmar una inscripción única para ese programa. "
                "Un asesor revisará el programa, la jornada y el período contigo."
            )
        return (
            "SIIE todavía no confirmó el volante de ese programa. "
            "Un asesor revisará tu inscripción para continuar."
        )


def require_document_binding(c, settings, data, binding):
    candidate = catalog_document(c, settings, data)
    if not candidate or binding != document_binding(settings, candidate):
        raise HTTPException(409, "siie_commercial_test_document_mismatch")


def authorize_dispatch(c, settings, data, payload, part):
    pilot = siie_chat_test.require(data, c, settings)
    with siie_environment.chat_test(pilot):
        if pilot and pilot.get("search_test_catalog") is True:
            require_document_binding(c, settings, data, data["siie_document"].get("test_document"))
        _authorize_dispatch(c, settings, data, payload, part)


def _authorize_dispatch(c, settings, data, payload, part):
    actor(c, settings, data)
    document = data["siie_document"]
    attachment = not part or part.get("kind") in {None, "document"}
    if payload.get("mediaId") != (document["media_id"] if attachment else None):
        raise HTTPException(409, "siie_agent_document_mismatch")
    record = siie_records.get(c, settings, "cv", document["flow_id"])
    if (
        not record
        or str(record["private"].get("voucher", {}).get("idVolante"))
        != document["order_id"]
    ):
        raise HTTPException(409, "siie_agent_document_mismatch")
    environment = siie_environment.current()
    if (
        enrollment_key(environment, record["private"]["registration"])
        != document["flow_id"]
    ):
        raise HTTPException(409, "siie_environment_changed")
