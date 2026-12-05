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
    " Si pide un volante y todavía no hay un trámite verificado, solicita el documento que usó "
    "en el formulario y su tipo, sin exigir un formato: un número solo requiere preguntar si "
    "es cédula, tarjeta de identidad u otro. El backend intenta localizar la inscripción por el "
    "WhatsApp autenticado y, como alternativa, por ese documento exacto. Un teléfono distinto "
    "requiere confirmar el documento antes de consultar planes o enviar PDF. No adivines tipo, "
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
        r"(?:en\s+que|en\s+cual|cualquier|cuales?|que)\s+bancos?\b|"
        r"\bcomo\b.{0,40}(?:pagar|consignar|usar.{0,15}volante)|"
        r"\bque\b.{0,45}(?:despues|una vez|luego).{0,45}(?:pag|consign)|"
        r"(?:despues|una vez|luego).{0,35}(?:pag|consign).{0,40}\bque\b",
        text,
    )
    return {"version": VERSION, "informational_only": bool(procedural and not excluded)}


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
