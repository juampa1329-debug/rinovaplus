"""Reviewed payment orientation, without authority to settle or alter a payment."""

import re
import unicodedata
from urllib.parse import urlsplit

VERSION = "cbn-payment-guidance-v2"
BANK = "Davivienda"
BANK_LOCATIONS = ("Centro Comercial Buenavista", "Centro Comercial Las Olas")
CASH_MESSAGE = (
    "🏦 PAGO EN EFECTIVO\n\nPuedes pagar en efectivo en Davivienda. En Santa Marta tienes puntos en los "
    "centros comerciales Buenavista y Las Olas. Lleva tu volante, que ya contiene los datos de recaudo.\n\n"
    "🖨️ Si vas a imprimir el volante, hazlo en una impresora láser."
)
CARD_MESSAGE = (
    "💳 PAGO EN LA SEDE\n\nSi prefieres pagar en nuestra sede de la avenida del Libertador, "
    "recibimos únicamente tarjetas débito o crédito.\n\nEl efectivo se recibe sólo en el banco. 😊"
)
MISSING_DETAILS = (
    "canal y procedimiento para reportar el comprobante",
)
POLICY = (
    "\nORIENTACIÓN FINANCIERA COMPARTIDA " + VERSION + ": en cualquier agente/etapa, dónde pagar, "
    "banco, volante y pospago son orientación: responde; no la derives sólo por mencionar pago. "
    "Volante oficial: efectivo sólo en Davivienda; en sede sólo tarjeta débito/crédito. "
    "Impresión láser. El PDF trae el recaudo: no pedir cuenta/convenio/NIT. Si falta, obtenerlo por su trámite. "
    "Trámite verificado entorno=test: primero no pagar, sin instrucciones de consignación. "
    "Sin contexto verificado, advertencia Test condicional; no infieras entorno por configuración, "
    "número, cita o cliente. Conserva el volante existente. Comprobante/PDF no confirma pago ni "
    "matrícula: conservarlo y usar canal revisado, sin pedir datos bancarios personales. Confirmar, "
    "conciliar, devolver, modificar, excepciones o persona: revisión humana. No afirmes gestiones "
    "que el backend no ejecutó."
    " La gestión automática de volantes está disponible para PRE-ICFES. Si pide un volante "
    "de otro programa, orienta a Tesorería y evita pedirle el documento por este chat. "
    "Para un volante de PRE-ICFES sin trámite verificado, solicita el documento que usó "
    "en el formulario y su tipo, sin exigir un formato: un número solo requiere preguntar si "
    "es cédula, tarjeta de identidad u otro. La inscripción se verifica por ese documento exacto. "
    "Si el WhatsApp es distinto del registrado en el formulario, usa el documento declarado en este chat. No adivines tipo, "
    "no pidas repetir el formulario y no muestres nombre o documento de un tercero antes de verificar."
)


def _normalized(value):
    return "".join(c for c in unicodedata.normalize("NFKD", value.casefold())
                   if not unicodedata.combining(c))


def for_turn(question, *, public=False, reply_turn=None):
    """Only an unambiguous procedural question may recover a model's empty review."""
    texts = [str(question)]
    for item in (reply_turn or {}).get("pending", []):
        if not isinstance(item, str):
            return {"version": VERSION, "informational_only": False}
        texts.append(item)
    text = _normalized("\n".join(texts))
    excluded = (
        public or len(text) > 6000
        or re.search(r"(?:quiero|necesito|hablar|contactar|pasame|comunica|atienda).{0,50}"
                     r"(?:humano|persona|asesor|tesoreria|contabilidad)|\bllamame\b", text)
        or re.search(r"reembols|devolu|concili|excepcion|reajust|renegoci|descuent|"
                     r"(?:cambi|modific|baj|reduc).{0,35}(?:cuota|plan|pago)|"
                     r"(?:confirma|verifica|revisa|aplico|registrado|recibieron|llego).{0,40}(?:pago|consign|transfer)|"
                     r"(?:pago|consign|transfer).{0,40}(?:confirma|verifica|aplicado|registrado|recibido)|"
                     r"\bya\s+(?:lo\s+)?(?:pague|consigne|transferi|pago|hice)|"
                     r"\b(?:pague|consigne|transferi)\s+(?:ayer|hoy)|"
                     r"(?:cedula|identidad).{0,35}(?:cambi|corrig|verifica)", text)
    )
    procedural = re.search(
        r"\bdonde\b.{0,65}(?:pag|consign|banco)|"
        r"\b(?:formas?|medios?|maneras?)\s+de\s+pago\b|"
        r"(?:en\s+que|en\s+cual|cualquier|cuales?|que)\s+bancos?\b|"
        r"\bcomo\b.{0,40}(?:pagar|consignar|usar.{0,15}volante)|"
        r"\bque\b.{0,45}(?:despues|una vez|luego).{0,45}(?:pag|consign)|"
        r"(?:despues|una vez|luego).{0,35}(?:pag|consign).{0,40}\bque\b",
        text,
    )
    return {"version": VERSION, "informational_only": bool(procedural and not excluded)}


def preicfes_intake_context(history, selected, candidates):
    from app.institutional.agent_catalog import preparatory_program
    from app.institutional.siie_agent import pdf_request

    programs = [selected] if selected and selected.get("name") else candidates
    if not programs or not all(p.get("name") and preparatory_program(p) for p in programs):
        return {}
    registered = False
    asked = False
    for message in history:
        text = _normalized(message["text"])
        if message["direction"] == "incoming" and not re.search(r"\bno\s+(?:me inscribi|llene|diligencie|complete)\b", text):
            registered |= bool(re.search(r"\b(?:me inscribi|ya (?:estoy inscrit[oa]|(?:llene|diligencie|complete) (?:el|mi) formulario))\b", text))
        if message["direction"] == "outgoing":
            asked |= bool(re.search(r"\btipo y (?:el )?numero de documento\b", text))
    return {
        "declared_registration": registered,
        "document_requested": asked,
        "recent_voucher_request": any(
            message["direction"] == "incoming" and pdf_request(message["text"])
            for message in history[-8:]
        ),
    }


def other_program_voucher_status(question, history):
    from app.institutional.siie_identity import document_input, identity_input, type_input

    text = _normalized(question)
    if re.search(
        r"\b(?:estado de|como va|que paso con|que ha pasado con|"
        r"(?:ya )?(?:esta listo|esta disponible|salio|emitieron|generaron))"
        r".{0,35}\bvolante\b|\bvolante\b.{0,32}"
        r"\b(?:esta listo|esta disponible|esta emitido|sigue pendiente)\b",
        text,
    ):
        return True
    previous = next((_normalized(v["text"]) for v in reversed(history[-6:])
                     if v["direction"] == "outgoing"), "")
    return "para consultar el estado de tu volante" in previous and bool(
        document_input(question) or identity_input(question) or type_input(question)
    )


def other_program_voucher_next(question, history):
    from app.institutional.siie_agent import next_voucher_request
    from app.institutional.siie_identity import document_input, identity_input, type_input

    text = _normalized(question)
    return bool(
        next_voucher_request(question)
        or "volante" in text
        and re.search(r"\b(?:siguiente|proxima|segunda|tercera|cuarta) cuota\b", text)
        or (document_input(question) or identity_input(question) or type_input(question))
        and next(
            ("estado de la siguiente cuota" in _normalized(message["text"])
             for message in reversed(history[-6:]) if message["direction"] == "outgoing"),
            False,
        )
    )


def other_program_voucher_context(question, history, selected, candidates):
    """Recognize a current request outside the PRE-ICFES payment integration."""
    from app.institutional.agent_catalog import preparatory_program
    from app.institutional.siie_agent import pdf_request
    from app.institutional.siie_identity import document_input, identity_input, type_input

    programs = [selected] if selected and selected.get("name") else candidates
    text = _normalized(str(question))
    if (not programs or any(not p.get("name") or preparatory_program(p) for p in programs)
            or preparatory_program({"name": text})
            or re.search(r"\b(?:no quiero|no necesito|si necesito|reembolso|devolucion|ya pague|ya hice el pago|ya consigne)\b", text)):
        return False
    if other_program_voucher_status(question, history) or pdf_request(text) or other_program_voucher_next(question, history) or re.search(
        r"\b(?:quiero|necesito|solicito|enviame|mandame|generame|puedes|podrias)\b.{0,48}\bvolante\b",
        text,
    ):
        return True
    previous = next((_normalized(v["text"]) for v in reversed(history[-6:])
                     if v["direction"] == "outgoing"), "")
    next_step = re.search(
        r"\b(?:que (?:sigue|hago|debo hacer)(?: ahora| despues)?|siguiente paso|"
        r"como (?:puedo |debo |hago para )?(?:pagar|consignar|hacer el pago)|"
        r"donde (?:puedo |debo )?(?:pagar|consignar))\b", text,
    )
    declaration = (
        r"(?:me inscribi|me acabo de inscribir|estoy inscrit[oa]|hice mi inscripcion|"
        r"(?:llene|diligencie|complete|envie) (?:el|mi) formulario)"
    )
    inputs = [_normalized(v["text"]) for v in history[-12:] if v["direction"] == "incoming"]
    registered = next((not re.search(r"\bno\s+(?:ya\s+)?" + declaration, value)
                       for value in [text, *reversed(inputs)]
                       if re.search(r"\b" + declaration + r"\b", value)), False)
    if next_step and registered and not re.search(
        r"\b(?:con el volante|tengo (?:el|mi) volante|despues de pagar|aqui tienes el volante)\b",
        text + "\n" + previous,
    ):
        return True
    if "volante" not in previous or preparatory_program({"name": previous}):
        return False
    if re.fullmatch(r"\s*(?:si|claro|de acuerdo)(?:[, ]+por favor)?[.!\s]*", text):
        return bool(re.search(r"\b(?:deseas|quieres|gustaria)\b.{0,65}\bvolante\b", previous))
    return bool(re.search(r"\b(?:cedula|documento|identidad)\b", previous)
                and (document_input(question) or identity_input(question) or type_input(question)))


def other_program_voucher_notice():
    from app.institutional.institution_contacts import CBN_AREAS

    area = CBN_AREAS["Tesorería"]
    return (
        "Para obtener el volante de ese programa, comunícate con Tesorería de CBN para que "
        "revise tu inscripción y te indique cómo recibir el PDF. "
        "Menciona el programa, la jornada y el plan de pago que elegiste. "
        "Si ya compartiste tu documento aquí, evita enviarlo de nuevo por este chat.\n\n"
        f"📞 {area['phone']}\n✉️ {area['emails'][0]}"
    )


def preicfes_intake_notice(context, question):
    """Guide a private payment request before a scoped SIIE grant exists."""
    guidance = context.get("payment_guidance", {})
    stage = guidance.get("preicfes_intake")
    if (context.get("siie_tool_context") or context.get("siie_preparation_pending")
            or context.get("siie_service_context", {}).get("entorno") == "test"):
        return None
    value = _normalized(str(question))
    if len(value) > 1500 or re.search(
        r"\b(?:humano|asesor|tesoreria|contabilidad|reembolso|devolucion|reajuste|renegociar)\b|"
        r"\b(?:ya pague|ya hice el pago|no me contacten)\b", value,
    ):
        return None
    from app.institutional.siie_agent import explicit_mode, next_voucher_request, pdf_request
    from app.institutional.siie_identity import document_input, identity_input, type_input

    requested = pdf_request(question) or next_voucher_request(question)
    if not stage:
        if requested and not guidance.get("other_program_identified"):
            return {"text": "Si el volante es de PRE-ICFES, compárteme el tipo y número de documento que usaste en el formulario "
                            "para verificar tu inscripción. Si es de otro programa, dime cuál para orientarte.", "review": False}
        return None
    if stage["document_requested"]:
        if identity_input(question) or context.get("siie_document_declared"):
            return {"text": "Gracias. La verificación de tu inscripción de PRE-ICFES quedó pendiente. "
                            "Admisiones revisará la coincidencia en SIIE antes de enviarte el volante.", "review": True}
        if document_input(question):
            return {"text": "Gracias. ¿Ese número es de cédula de ciudadanía, tarjeta de identidad u otro documento? "
                            "Puedes responder sólo el tipo.", "review": False}
        if type_input(question):
            return {"text": "Gracias. Compárteme sólo el número del documento que usaste en el formulario.", "review": False}
    continued = stage.get("recent_voucher_request") and re.fullmatch(
        r"\s*(?:si[,!.]?\s+)?(?:ya (?:me inscribi|estoy inscrit[oa]|"
        r"(?:hice|realice|complete) (?:mi|la) inscripcion|(?:llene|diligencie|complete) (?:el|mi) formulario)"
        r"|(?:el |la )?(?:volante|consignacion|primer abono))[.!\s]*", value,
    )
    if (requested or continued
            or stage["declared_registration"] and (
                any(explicit_mode(question, mode) for mode in ("CONTADO", "FINANCIADO"))
                or guidance["informational_only"])):
        return {"text": "Para verificar tu inscripción y continuar con el volante de PRE-ICFES, "
                        "¿me confirmas el tipo y número de documento que usaste en el formulario? "
                        "Puedes enviarlos por este chat sin llenar el formulario otra vez.", "review": False}
    return None


def environment_name(environment):
    path = urlsplit(environment.get("base_url", "")).path.casefold()
    if path == "/siiewebplustest/":
        return "test"
    if path == "/siiewebplus/":
        return "produccion"
    return "desconocido"


def review_fallback(context):
    """Safe orientation only; never overrides wait, human requests or financial tools."""
    if context.get("payment_guidance", {}).get("informational_only") is not True:
        return None
    scope = context.get("siie_tool_context", {}).get("public", {})
    if scope.get("entorno") == "test":
        return (
            "Ese volante es de SIIE Test y no debes pagarlo. Estamos comprobando el proceso; "
            "no corresponde realizar ninguna consignación con ese documento."
        )
    return (
        "Si el volante está marcado como SIIE Test, no lo pagues.\n\n"
        "Para un volante oficial, puedes hacer el pago en " + BANK + " llevando el volante, "
        "que ya contiene los datos necesarios. En Santa Marta están los puntos del Centro "
        "Comercial Buenavista y del Centro Comercial Las Olas; confirma su horario antes de ir.\n\n"
        "El efectivo se recibe sólo en el banco. Si lo imprimes, usa una impresora láser. "
        "En nuestra sede de la avenida del Libertador sólo recibimos tarjetas débito o crédito.\n\n"
        "Después del pago, conserva el comprobante. Tesorería debe verificar el pago antes "
        "de confirmarlo; tener el volante no significa que ya esté pagado."
    )


def unavailable_fallback(context, question):
    """A truthful reply when financial tools are unavailable, without a takeover."""
    if context.get("siie_tool_context"):
        return None
    text = _normalized(str(question))
    if len(text) > 1500 or re.search(
        r"humano|asesor|persona|tesoreria|contabilidad|reembols|devolu|reajust|renegoci|"
        r"(?:cambi|modific).{0,35}(?:cuota|plan|pago)", text):
        return None
    from app.institutional.siie_agent import pdf_request, next_voucher_request
    voucher = pdf_request(text) or next_voucher_request(text)
    status = bool(re.search(
        r"(?:confirm|verific|revis|aparece|aplico|registr).{0,55}(?:pago|cuota)|"
        r"(?:pago|cuota).{0,35}(?:aparece|aplicado|registrado)", text))
    if not voucher and not status:
        return None
    if context.get("siie_service_context", {}).get("entorno") == "test":
        return (
            "Estamos continuando un piloto de SIIE Test: no realices pagos. La gestión automática "
            "de este trámite está pausada y debe habilitarse para continuar la prueba. "
            "No tengo una confirmación actual del pago ni he generado otro volante. "
            "No necesitas repetir la inscripción ni elegir el plan otra vez."
        )
    return (
        "No tengo habilitada una consulta verificada de tu trámite para confirmar el pago o "
        "enviar otro volante en este momento. No he confirmado ningún recaudo ni generado un PDF. "
        "Indícame el tipo y número de documento que usaste en el formulario para verificar "
        "la inscripción, sin volver a diligenciarla."
    )
