import { useContext } from "react";
import { Icon } from "../shared/Icon";
import {
  ErrorFeedbackContext,
  type ErrorGuidance,
  type OperationFailure,
} from "./ErrorFeedback";

const details: Record<string, [string, string, string]> = {
  csrf_required: [
    "La sesión de esta pestaña cambió",
    "La verificación de sesión no coincide con la sesión vigente. No se ejecutó la operación y el borrador se conserva.",
    "Recarga RinovaPlus y consulta la versión guardada antes de volver a editar.",
  ],
  deployment_origin_required: [
    "La ventana no presentó el origen autorizado",
    "El servidor rechazó la operación antes de ejecutarla porque no llegó desde el origen autorizado de RinovaPlus.",
    "Abre RinovaPlus directamente en su dominio. No cambies permisos ni desactives las protecciones de origen.",
  ],
  local_access_required: [
    "No se pudo validar esta ventana",
    "Falta la verificación del cliente de RinovaPlus. No se ejecutó la operación.",
    "Recarga la aplicación desde su dominio y conserva tu borrador.",
  ],
  outbound_storage_wait: [
    "El envío espera al servidor",
    "El mensaje sigue en cola. RinovaPlus volverá a comprobar la conversación antes de enviarlo.",
    "No hace falta volver a enviarlo; consulta su estado en unos segundos.",
  ],
  storage_busy: [
    "La operación se detuvo al esperar la base de datos",
    "El servidor estaba procesando otras operaciones. Este registro conserva el resultado de aquel intento.",
    "Consulta el último mensaje y el diagnóstico antes de preparar una respuesta nueva; no repitas un envío sin confirmar.",
  ],
  broadcast_template_refresh_required: [
    "Actualiza la verificación de la plantilla",
    "El mensaje sigue en cola porque hace falta comprobar de nuevo su estado actual en Meta.",
    "En Mensajería masiva → Plantillas WhatsApp, selecciona la cuenta y pulsa Sincronizar con Meta. La cola volverá a comprobar la aprobación antes de continuar.",
  ],
  outbound_reservation_review_required: [
    "La reserva del envío requiere revisión",
    "El CRM no puede confirmar que la reserva anterior permita un nuevo intento seguro.",
    "Revisa el historial del envío y la actividad del canal antes de repetirlo.",
  ],
  whatsapp_billing_issue: [
    "Meta rechazó el envío por facturación",
    "La cuenta de WhatsApp tiene un problema de pago. Puede deberse a saldo insuficiente, un método de pago vencido o una cuenta de facturación sin configurar.",
    "Abre Facturación y pagos en Meta, verifica el saldo y el método asociado a esta cuenta, y vuelve a enviar después de corregirlo.",
  ],
  whatsapp_reply_window_closed: [
    "Venció el plazo para responder por WhatsApp",
    "La ventana de conversación de 24 horas está cerrada. Meta limita las respuestas libres cuando el contacto lleva más de 24 horas sin escribir.",
    "Usa una plantilla aprobada o espera que el contacto vuelva a escribir.",
  ],
  whatsapp_recipient_unreachable: [
    "WhatsApp no pudo entregar el mensaje",
    "Meta indicó que el destinatario no pudo recibir este mensaje.",
    "Comprueba que el número siga activo en WhatsApp y confirma con el contacto por otro canal si es necesario.",
  ],
  whatsapp_rate_limit: [
    "WhatsApp limitó temporalmente el envío",
    "Meta recibió demasiadas solicitudes de esta cuenta en un intervalo corto.",
    "Espera unos minutos, comprueba el estado del mensaje y reintenta si figura como fallido.",
  ],
  whatsapp_media_upload_failed: [
    "WhatsApp rechazó el adjunto",
    "Meta no pudo guardar el archivo para enviarlo.",
    "Prepara otro archivo del mismo tipo y comprueba el formato y el tamaño antes de enviarlo.",
  ],
  media_sticker_invalid: [
    "El sticker necesita otro formato",
    "El sticker debe ser WebP de 512 × 512 píxeles. Si es animado, debe durar hasta 10 segundos, con al menos 8 milisegundos por fotograma y hasta 600 fotogramas.",
    "Exporta un WebP estático de hasta 100 KB o animado de hasta 500 KB con esos límites y adjúntalo de nuevo.",
  ],
  media_sticker_limit: [
    "El sticker supera el tamaño permitido",
    "Los stickers WebP estáticos pueden pesar hasta 100 KB y los animados hasta 500 KB.",
    "Reduce la calidad o el peso del WebP, conserva 512 × 512 píxeles y vuelve a adjuntarlo.",
  ],
  campaign_video_limit: [
    "El video supera los límites del Inbox",
    "El video puede durar hasta 120 segundos y medir hasta 1920 × 1080 píxeles.",
    "Recorta o reduce la resolución del video y vuelve a adjuntarlo.",
  ],
  media_size_limit: [
    "El adjunto supera el límite",
    "El archivo original o el archivo preparado por RinovaPlus supera los 5 MB.",
    "Comprime o recorta el archivo, verifica que pese hasta 5 MB y vuelve a adjuntarlo.",
  ],
  inbox_recording_failed: [
    "No se pudo preparar la grabación",
    "",
    "Comprueba el micrófono y su permiso en el navegador. También puedes adjuntar un archivo de audio desde el clip.",
  ],
  inbox_file_size: [
    "El tamaño del archivo no es válido",
    "",
    "Elige otro archivo o reduce su tamaño.",
  ],
  delivery_uncertain: [
    "El envío sigue sin confirmar",
    "RinovaPlus no tiene confirmación de que el canal haya aceptado el mensaje.",
    "Revisa la actividad del canal antes de repetir el envío para evitar que el contacto lo reciba dos veces.",
  ],
  outbound_paused: [
    "El envío del canal está pausado",
    "RinovaPlus detuvo los envíos de esta cuenta.",
    "En Ajustes → Webhooks, revisa Permitir salida de cuentas verificadas.",
  ],
  outbound_setup_required: [
    "El mensaje espera la habilitación de los envíos",
    "La salida de cuentas verificadas está pausada y el cupo diario de mensajes está en cero. RinovaPlus conserva el mensaje en cola.",
    "Revisa Mensajes al día en Ajustes → Límites técnicos y Permitir salida de cuentas verificadas en Ajustes → Webhooks.",
  ],
  outbound_budget_disabled: [
    "El límite diario de mensajes está en cero",
    "La institución tiene deshabilitado el envío por el límite diario.",
    "Consulta a un administrador para revisar Mensajes al día en Ajustes → Límites técnicos.",
  ],
  outbound_budget_exhausted: [
    "Se agotó el límite diario de mensajes",
    "La institución alcanzó su tope interno de envíos.",
    "Espera al próximo período o consulta a un administrador para ajustar el límite.",
  ],
  queued_actor_authority_revoked: [
    "El envío requiere una autorización actual",
    "La sesión que autorizó este mensaje ya no está vigente y el envío sigue pendiente.",
    "En Canales, abre la cuenta, entra a Actividad y recuperación y autoriza el envío pendiente.",
  ],
  account_paused_or_unverified: [
    "La cuenta del canal requiere revisión",
    "La cuenta de esta conversación está pausada o el proveedor todavía no la ha verificado.",
    "Abre Ajustes → Canales y revisa el estado de la cuenta antes de repetir el envío.",
  ],
  meta_access_token_expired: [
    "Caducó el acceso a Meta",
    "La credencial de la cuenta venció.",
    "Actualiza el Access Token en Ajustes → Canales y verifica la cuenta.",
  ],
  instagram_business_agent_owns_thread: [
    "Meta mantiene el control de esta conversación",
    "Instagram rechazó el envío porque el hilo está controlado por Meta Business Agent.",
    "Revisa el enrutamiento de conversaciones en Meta. RinovaPlus debe recibir el control antes de responder; no repitas este envío.",
  ],
  comment_auto_review_required: [
    "La IA dejó el comentario para revisión",
    "La generación terminó, pero este resultado no creó una respuesta automática. No acredita un privado ni un comentario enviado.",
    "Vuelve al comentario, revisa su contexto y los envíos actuales antes de responder. Las solicitudes comerciales deben atenderse por privado cuando corresponda.",
  ],
  channel_media_not_supported: [
    "El canal no admite este adjunto",
    "El formato solicitado no está disponible para esta conexión.",
    "Elige un tipo de archivo compatible o envía un mensaje de texto.",
  ],
  rate_limited: [
    "Límite temporal de solicitudes",
    "RinovaPlus recibió demasiadas solicitudes en poco tiempo.",
    "Espera hasta un minuto y pulsa Enviar de nuevo. Puedes seguir editando el borrador.",
  ],
};
details.messaging_response_window_closed = [
  "Venció la ventana de respuesta del canal",
  "El contacto lleva más de 24 horas sin escribir. Este mensaje permanece en cola y todavía no se ha enviado.",
  "Espera una nueva entrada del contacto o revisa la atención humana en Meta Business Suite. Si respondes por otro medio, cancela primero este envío pendiente para evitar duplicados. Las plantillas aprobadas corresponden a WhatsApp.",
];
details.operator_cancelled = [
  "Envío retirado por un operador",
  "El mensaje se canceló antes del primer intento y su historial se conserva.",
  "No se volverá a enviar automáticamente.",
];
details.provider_outcome_unknown = details.delivery_uncertain;
details.provider_result_unknown = details.delivery_uncertain;
details.send_lease_expired = details.delivery_uncertain;
details.provider_response_timeout = [
  "El modelo agotó el tiempo de respuesta",
  "El proveedor no confirmó una respuesta dentro del plazo.",
  "Revisa el intento de respaldo en Diagnósticos y la configuración de OpenRouter. No repitas una salida que ya esté confirmada.",
];
details.provider_timeout_or_network = details.provider_response_timeout;
details.language_reply_truncated = [
  "El modelo devolvió una respuesta cortada",
  "La generación terminó al alcanzar su límite de salida. Ese texto incompleto no se envió al contacto.",
  "Diagnósticos muestra la recuperación breve y los respaldos configurados. Si se agotaron, atiende la consulta pendiente sin repetir envíos confirmados.",
];
details.language_reply_invalid_contract = [
  "La respuesta del modelo no pudo validarse",
  "El contenido recibido no cumplió el formato requerido para una respuesta segura. No se envió ese contenido.",
  "Revisa los respaldos en Diagnósticos y atiende la consulta si ninguno pudo completarla.",
];
details.language_backup_invalid_response =
  details.language_reply_invalid_contract;
details.language_reply_incomplete = details.language_reply_invalid_contract;
details.openrouter_payment_required = [
  "OpenRouter rechazó la consulta por saldo o cupo",
  "La cuenta o la API key no tuvo crédito disponible para ese intento.",
  "Revisa Credits y el límite de la clave en OpenRouter. Tener una tarjeta guardada no acredita saldo disponible.",
];
details.media_story_source_unavailable = [
  "No está disponible la fuente de la historia",
  "El evento conservado no incluye una mención recuperable.",
  "Consulta la historia en Instagram. No se fabricará una imagen ni se enviará una respuesta automática a este evento.",
];
details.gemini_reply_context_changed = [
  "La respuesta perdió vigencia antes de enviarse",
  "El contexto o la configuración cambió después de preparar esta respuesta. RinovaPlus la detuvo antes de enviarla.",
  "Consulta el diagnóstico del hilo. Si no hubo otra respuesta, revisa la recuperación; no reenvíes fragmentos antiguos por separado.",
];
details.reply_context_replanned = [
  "El turno se preparó de nuevo",
  "Este borrador no se envió. Se puso una nueva generación en cola para releer el contexto vigente.",
  "Consulta el nuevo turno y sus recibos en Diagnósticos; no reenvíes estas partes descartadas.",
];
details.gemini_whatsapp_control_or_history_changed = [
  "La conversación cambió antes del envío",
  "Entró otro mensaje, cambió el control IA/Humano o venció la ventana de respuesta. Esta salida no se envió.",
  "Revisa el último mensaje y el modo actual de atención. El diagnóstico permite distinguir el motivo exacto.",
];
details.gemini_whatsapp_model_changed = [
  "Cambió la selección del agente antes del envío",
  "La selección o configuración actual ya no coincide con la que preparó esta respuesta. Esta salida se detuvo antes de enviarse.",
  "Consulta el diagnóstico del hilo y el último mensaje antes de recuperar la atención. Este aviso no significa falta de saldo ni desconexión de WhatsApp.",
];
details.human_control_changed = [
  "La atención pasó a Humano",
  "Se canceló una respuesta automática para respetar la atención humana.",
  "Responde desde Humano o vuelve a IA para atender entradas nuevas.",
];
details.gemini_handoff = [
  "La IA derivó la consulta a atención humana",
  "La conversación pasó a Humano. Consulta los recibos del hilo para saber si el contacto recibió un aviso o una respuesta.",
  "Revisa el último mensaje y responde desde el Inbox. Consulta las tareas del CRM; no repitas mensajes ya entregados.",
];
details.gemini_whatsapp_handoff_obsolete = [
  "El aviso de derivación ya no corresponde",
  "La atención humana ya avanzó, cambió el control del chat o se cerró la ventana de respuesta.",
  "Consulta el hilo para ver el estado actual.",
];
details.gemini_whatsapp_previous_part_not_sent = [
  "Se detuvo el resto de la respuesta",
  "La parte anterior no llegó a enviarse o quedó sin confirmar.",
  "Revisa el motivo de la primera parte antes de recuperar la respuesta completa.",
];

export function explainInboxError({
  code,
  message,
  status,
}: OperationFailure): ErrorGuidance {
  const guide =
    code && Object.hasOwn(details, code) ? details[code] : undefined;
  const [title, detail, nextStep] = guide ?? [
    "No se pudo completar la operación",
    message || "El canal no devolvió una causa específica para este resultado.",
    status === 403
      ? "Pide a un administrador que confirme los permisos de tu cuenta."
      : status === 409 || status === 503
        ? "Consulta el estado actual antes de repetir la operación. El borrador permanece en el hilo."
        : "Revisa la conexión y la actividad de la cuenta en Ajustes → Canales.",
  ];
  return { title, detail: detail || message, nextStep };
}

const statuses: Record<string, [string, string?]> = {
  queued: ["En cola"],
  sending: ["Enviando"],
  accepted: ["Aceptado por el canal"],
  sent: ["Enviado", "check"],
  delivered: ["Entregado", "doubleCheck"],
  read: ["Leído", "doubleCheck"],
  cancelled: ["Cancelado"],
};

export function MessageDelivery({
  state,
  reason,
  readReceiptAt,
  unsentDraft,
  whatsapp,
}: {
  state: string;
  reason?: string;
  readReceiptAt?: string | null;
  unsentDraft?: boolean;
  whatsapp?: boolean;
}) {
  const report = useContext(ErrorFeedbackContext);
  if (state === "queued" && reason === "outbound_storage_wait") {
    return (
      <small
        className="inbox-delivery"
        data-state="queued"
        title="El mensaje se conserva en cola y se comprobará de nuevo antes de enviarlo."
      >
        Esperando al servidor
      </small>
    );
  }
  if ((state === "cancelled" || state === "failed") && unsentDraft) {
    const contextChanged =
      reason === "gemini_whatsapp_control_or_history_changed" ||
      reason === "reply_turn_superseded";
    return (
      <small
        className="inbox-delivery"
        data-state="discarded"
        title={
          contextChanged
            ? "Rinova descartó este fragmento antes de enviarlo al contacto porque cambió el hilo. Consulta la respuesta posterior."
            : "Borrador descartado antes de enviarlo al contacto. El historial se conserva para diagnóstico."
        }
      >
        {contextChanged ? "Descartado · conversación actualizada" : "Descartado · no enviado"}
      </small>
    );
  }
  const blocked = state === "queued" && !!reason;
  if (
    blocked ||
    state === "failed" ||
    state === "uncertain" ||
    state === "cancelled"
  ) {
    return (
      <button
        type="button"
        className="inbox-delivery-alert"
        onClick={(event) =>
          report?.(
            {
              code: state === "uncertain" ? "delivery_uncertain" : reason,
              message:
                state === "failed"
                  ? "El canal marcó el mensaje como fallido."
                  : state === "cancelled"
                    ? "El envío se canceló antes de completarse. Consulta el diagnóstico de la conversación."
                    : "",
            },
            event.currentTarget,
          )
        }
      >
        <Icon name="warning" />
        {blocked
          ? "En cola · ver motivo"
          : state === "cancelled"
            ? "Cancelado · ver motivo"
            : state === "failed"
              ? "No enviado"
              : "Sin confirmar"}
      </button>
    );
  }
  const [label, icon] = Object.hasOwn(statuses, state)
    ? statuses[state]
    : ["Pendiente de confirmar"];
  const whatsappReceipt = whatsapp && (state === "delivered" || state === "read");
  const text = whatsappReceipt
    ? state === "read"
      ? "Leído por el contacto"
      : "Entregado al contacto"
    : label;
  const readDate =
    state === "read" && readReceiptAt
      ? `Recibo de lectura del proveedor registrado ${new Date(readReceiptAt).toLocaleString("es-CO")}`
      : "";
  const detail = whatsappReceipt
    ? [
        readDate,
        "Estado informado por WhatsApp para el destinatario. La sincronización con el teléfono de la línea se gestiona por separado.",
      ]
        .filter(Boolean)
        .join(". ")
    : readDate || undefined;
  return (
    <small className="inbox-delivery" data-state={state} title={detail}>
      {icon && <Icon name={icon} />}
      {text}
    </small>
  );
}
