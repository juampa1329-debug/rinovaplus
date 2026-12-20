"""A signed reply to accepted campaign outreach can start a commercial AI turn."""

import json
import re
import unicodedata

from app.institutional import db

LABEL = "Hablar con Juan Pablo"
VOUCHER_BUTTONS = {"quiero mi volante", "solicitar mi volante"}
POLICY = (
    "\nINICIO COMERCIAL DESDE CAMPAÑA: sólo cuando inicio_comercial_campana con entry_turn=true acredita el botón "
    "'Hablar con Juan Pablo', ese botón por sí solo solicita iniciar la atención comercial de IA, "
    "no derivar a una persona ni usar revisar. En su turno de entrada preséntate brevemente con el "
    "nombre de atención indicado; entry_turn=false significa seguimiento sin esta excepción ni nueva presentación. "
    "En ese inicio usa Juan Pablo, de CBN, y conecta con el programa de la campaña y la meta del contacto. "
    "Presentación breve: 'Soy Juan Pablo, de CBN'; no agregues una explicación técnica de tu rol que nadie pidió. "
    "Si preguntan por tu naturaleza o solicitan una persona real, responde con transparencia y ofrece atención humana. "
    "Ese nombre es la presentación del agente, no prueba de identidad de un empleado ni de que seas humano. "
    "Continúa con las skills de apertura, descubrimiento, valor, objeciones y cierre según la consulta. "
    "No vuelques todos los precios ni preguntes de nuevo qué programa interesa si está identificado. "
    "Usa el nombre conocido del contacto y una sola pregunta útil. Si este mismo inicio ya recibió "
    "una respuesta conversacional con presentación, continúa sin repetirla. La plantilla saliente de marketing "
    "no cuenta como esa presentación: preséntate en la primera respuesta posterior al botón. "
    "La campaña aporta contexto, nunca sustituye la ficha vigente "
    "para precios, fechas y beneficios. Un cambio explícito de programa prevalece sobre la campaña. "
    "Si otro mensaje pide expresamente una persona real, atención humana o una queja, respeta la "
    "derivación; esta excepción no permite levantar el modo Humano ni inventar una transferencia."
)


def advisor_entry(text):
    if not isinstance(text, str):
        return False
    value = "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(c))
    return " ".join(re.findall(r"\w+", value)) == "hablar con juan pablo"


def contextual_entry(text):
    if not isinstance(text, str):
        return ""
    value = "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(c))
    title = " ".join(re.findall(r"\w+", value))
    return title if title in {
        "hablar con juan pablo", "conocer el programa", "ver plan de pagos",
        "ver jornadas", "ver proxima oferta", *VOUCHER_BUTTONS,
    } else ""


def entry_turn(campaign, question, sequence, pending=None):
    return bool(campaign and campaign["sequence"] == sequence and advisor_entry(question)
                and all(advisor_entry(v) for v in (pending or [])))


def origin(c, settings, conversation, history):
    incoming = next((m for m in reversed(history) if m["Direction"] == "incoming" and contextual_entry(m["Body"])), None)
    if not incoming:
        return None
    postgres = getattr(settings, "postgres_profile", False)
    query = (
        ("WITH base AS MATERIALIZED (SELECT MessageId,ConversationId,Sequence FROM crm.Message "
         "WHERE ConversationId=? AND MessageId=? AND Direction='incoming') " if postgres else "")
        + ("SELECT " if postgres else "SELECT TOP(1) ")
        + "m.MessageId,m.Sequence,e.Payload,r.Snapshot,b.CampaignId,b.Name,"
        "JSON_VALUE(b.Document,'$.purpose') AS Purpose FROM "
        + ("base" if postgres else "crm.Message") + " m "
        "JOIN crm_channels2.ExternalMessage x ON x.MessageId=m.MessageId "
        "JOIN crm_channels2.MessageRoute ir ON ir.InstitutionId=x.InstitutionId "
        "AND ir.IntegrationId=x.IntegrationId AND ir.MessageId=m.MessageId "
        "JOIN crm_channels2.WebhookEvent e ON e.InstitutionId=x.InstitutionId AND e.IntegrationId=x.IntegrationId "
        "AND e.Kind='message' AND e.Status='processed' "
        "AND e.ProviderEventId COLLATE Latin1_General_100_BIN2=x.ExternalId "
        "JOIN crm_channels2.SendJob q ON q.InstitutionId=x.InstitutionId AND q.IntegrationId=x.IntegrationId "
        "AND (JSON_VALUE(e.Payload,'$.provider.context.id') IS NULL OR "
        "q.ExternalId=JSON_VALUE(e.Payload,'$.provider.context.id') COLLATE Latin1_General_100_BIN2) "
        "JOIN crm.Message om ON om.MessageId=q.MessageId AND om.ConversationId=m.ConversationId AND om.Sequence<m.Sequence "
        "JOIN crm_broadcast7.Attempt a ON a.InstitutionId=q.InstitutionId AND a.QueueId=q.QueueId "
        "JOIN crm_broadcast7.Recipient r ON r.InstitutionId=a.InstitutionId AND r.RecipientId=a.RecipientId "
        "AND r.IdentityId=ir.IdentityId AND r.CurrentQueueId=q.QueueId "
        "JOIN crm_broadcast7.Campaign b ON b.InstitutionId=r.InstitutionId AND b.CampaignId=r.CampaignId "
        "AND b.IntegrationId=q.IntegrationId "
        "WHERE x.InstitutionId=? "
        + ("" if postgres else "AND m.ConversationId=? AND m.MessageId=? AND m.Direction='incoming' ")
        + "AND q.ExternalId IS NOT NULL AND q.State IN('accepted','sent','delivered','read') "
        "ORDER BY om.Sequence DESC,e.CreatedAt DESC"
        + (" OFFSET 0 ROWS FETCH NEXT 1 ROWS ONLY" if postgres else "")
    )
    args = (db.institution(settings), conversation, incoming["MessageId"])
    if postgres:
        # The exact incoming message is already authoritative. Materialize it
        # before joining receipt history, retaining all account/recipient/context
        # checks and the ordering that selects the accepted original campaign.
        args = (conversation, incoming["MessageId"], args[0])
    row = db.one(c, query, *args)
    if not row:
        return None
    from app.institutional.channel_events import whatsapp_reply_text
    provider = json.loads(row["Payload"]).get("provider", {})
    native_title = whatsapp_reply_text(provider)
    title = contextual_entry(native_title)
    if not title or title != contextual_entry(incoming["Body"]):
        return None
    from app.institutional.broadcast_registered_notice import PURPOSE

    registered_voucher = title in VOUCHER_BUTTONS
    reply_to = provider.get("context")
    if registered_voucher and (row["Purpose"] != PURPOSE or not isinstance(reply_to, dict) or not reply_to.get("id")):
        return None
    snapshot = json.loads(row["Snapshot"])
    profile = snapshot.get("audience_profile", {})
    return {
        "authority": "accepted_broadcast_button_v1", "button": native_title[:100],
        "campaign_id": str(row["CampaignId"]), "campaign_name": row["Name"][:160],
        "source_message_id": str(row["MessageId"]), "sequence": row["Sequence"],
        "program_hint": "PRE-ICFES" if registered_voucher else profile.get("program", "")[:200],
        "schedule_hint": profile.get("schedule", "")[:100],
        "routing_text": snapshot.get("body", "")[:1600],
        "academic_confirmation": False,
        **({"registered_voucher": True} if registered_voucher else {}),
    }


def enrich(c, settings, conversation, selected, sequence):
    """The verified button also applies to confirmed or manually assigned agents."""
    if selected.get("campaign_reply"):
        return selected
    from app.institutional.sales_context import history
    campaign = origin(c, settings, conversation, history(c, conversation, sequence))
    if not campaign:
        return selected
    campaign.pop("routing_text", None)
    return {**selected, "campaign_reply": campaign}
