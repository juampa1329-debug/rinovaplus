import { useMemo, useState } from "react";
import { Button, Notice, SelectField } from "../shared/ui";
import { useResource, ResourceState } from "./Settings";
import { explainInboxError } from "./InboxDelivery";
import { MissingReplies } from "./MissingReplies";
import { ContinuityPilot } from "./ContinuityPilot";
import { PriceAudit } from "./PriceAudit";

function WhatsAppNotices({ conversation }: { conversation: string }) {
  const [opened, setOpened] = useState(false);
  return opened ? (
    <WhatsAppNoticeResults conversation={conversation} />
  ) : (
    <Button variant="secondary" onClick={() => setOpened(true)}>
      Revisar contenido recibido de WhatsApp
    </Button>
  );
}

function WhatsAppNoticeResults({ conversation }: { conversation: string }) {
  const data = useResource<{
    items: { id: string; code: string; at: string }[];
  }>(
    `diagnostics/whatsapp-notices?conversation_id=${encodeURIComponent(conversation)}`,
  );
  if (!data.value) return <ResourceState error={data.error} />;
  return (
    <section aria-label="Contenido recibido de WhatsApp">
      <p>
        Lectura del recibo verificado: sólo tipo de evento y presencia de texto
        o referencia de anuncio. text0/referral0 indican que esos campos no
        llegaron en ese evento. No muestra mensajes ni datos personales.
      </p>
      {!data.value.items.length && (
        <p>
          No hay eventos de contenido no disponible o eliminación en este
          filtro.
        </p>
      )}
      <ul>
        {data.value.items.map((v) => (
          <li key={v.id}>
            {new Date(v.at).toLocaleString("es-CO")} · <code>{v.code}</code>
          </li>
        ))}
      </ul>
    </section>
  );
}

type Entry = {
  id: string;
  section: string;
  action: string;
  state: string;
  code?: string;
  at: string;
  channel: string;
  account: string;
  provider?: string;
  model?: string;
  fallback_used?: boolean;
  completion_recoveries?: {
    provider: string;
    model: string;
    reason: string;
    state: string;
    code?: string;
  }[];
  context_changes?: string[];
  context_replans?: number;
  context_recovery_scheduled?: boolean;
  language_retry_count?: number;
  language_retry_wait_seconds?: number | null;
  language_attention_task_created?: boolean;
  uncertain_continuation_count?: number;
  uncertain_echo_parts_skipped?: number;
  own_projection_context_refreshed?: boolean;
  own_projection_binding_refreshed?: boolean;
  handoff_task_created?: boolean;
  handoff_notice_queued?: boolean;
  campaign_entry_context?: boolean;
  masterclass_context?: boolean;
  siie_tool_error_code?: string | null;
  attempt_count?: number;
  provider_error?: {
    http_status?: number;
    provider_code?: number;
    provider_subcode?: number;
  };
  social_intent?: string;
  social_delivery?: "private" | "public" | "review" | "";
  conversation_id?: string;
  attempts?: {
    provider: string;
    model: string;
    state: string;
    code?: string;
  }[];
};
const sections = [
  { value: "", label: "Todas las secciones" },
  { value: "ai", label: "Inteligencia artificial" },
  { value: "outbound", label: "Envíos" },
  { value: "webhook", label: "Recepción y webhooks" },
  { value: "channel", label: "Conexiones y cuentas" },
];
const stateLabels: Record<string, string> = {
  confirmed: "Confirmado",
  processed: "Procesado",
  cancelled: "Cancelado",
  abandoned: "Detenido",
  failed: "Fallido",
  uncertain: "Sin confirmar",
  pending: "Pendiente",
  queued: "En cola",
  running: "En curso",
  accepted: "Aceptado",
  sent: "Enviado",
  delivered: "Entregado",
  read: "Leído",
  quarantined: "Revisión necesaria",
};
export function DiagnosticsWorkspace() {
  const parameters = new URLSearchParams(
    window.location.hash.split("?")[1] ?? "",
  );
  const selectedConversation = parameters.get("conversation") ?? "";
  const selectedComment = selectedConversation
    ? ""
    : (parameters.get("comment") ?? "");
  const data = useResource<{ items: Entry[]; limit_per_section: number }>(
    `diagnostics${selectedConversation ? `?conversation_id=${encodeURIComponent(selectedConversation)}` : selectedComment ? `?comment_id=${encodeURIComponent(selectedComment)}` : ""}`,
  );
  const [section, setSection] = useState(""),
    [channel, setChannel] = useState(""),
    [onlyProblems, setOnlyProblems] = useState(false);
  const items = useMemo(
    () =>
      (data.value?.items ?? []).filter(
        (v) =>
          (!section || v.section === section) &&
          (!channel || v.channel === channel) &&
          (!onlyProblems ||
            [
              "cancelled",
              "abandoned",
              "failed",
              "uncertain",
              "quarantined",
            ].includes(v.state) ||
            ["gemini_handoff", "comment_auto_review_required"].includes(
              v.code ?? "",
            )),
      ),
    [data.value, section, channel, onlyProblems],
  );
  if (!data.value) return <ResourceState error={data.error} />;
  return (
    <section
      aria-label="Diagnósticos de RinovaPlus"
      className="diagnostics-workspace"
    >
      <header>
        <h2>Qué está pasando en RinovaPlus</h2>
        <p>
          Sigue la recepción, la generación de IA y el envío. Consultar este
          registro no reenvía mensajes ni consume modelos.
        </p>
      </header>
      <div className="form-grid">
        <SelectField
          id="diagnostic-section"
          label="Sección"
          value={section}
          options={sections}
          onChange={(e) => setSection(e.target.value)}
        />
        <SelectField
          id="diagnostic-channel"
          label="Canal"
          value={channel}
          options={[
            { value: "", label: "Todos los canales" },
            ...["whatsapp", "instagram", "messenger", "facebook"].map(
              (value) => ({ value, label: value }),
            ),
          ]}
          onChange={(e) => setChannel(e.target.value)}
        />
        <label>
          <input
            type="checkbox"
            checked={onlyProblems}
            onChange={(e) => setOnlyProblems(e.target.checked)}
          />{" "}
          Sólo incidencias
        </label>
        <Button variant="secondary" onClick={() => void data.reload()}>
          Actualizar diagnóstico
        </Button>
      </div>
      <p>
        {items.length} registros visibles · hasta {data.value.limit_per_section}{" "}
        recientes por sección. Las fechas se muestran en tu zona horaria.
      </p>
      {selectedConversation && (
        <p>
          Filtrado por conversación.{" "}
          <a href="#/settings/diagnostics">Ver todos los registros</a>
        </p>
      )}
      {selectedComment && (
        <p>
          Filtrado por comentario.{" "}
          <a href={`#/comments/${encodeURIComponent(selectedComment)}`}>
            Volver al comentario
          </a>{" "}
          · <a href="#/settings/diagnostics">Ver todos los registros</a>
        </p>
      )}
      {data.error && <Notice error>{data.error}</Notice>}
      {!selectedComment && !selectedConversation && <PriceAudit />}
      {!selectedComment && (
        <MissingReplies conversation={selectedConversation} />
      )}
      {!selectedComment && (
        <MissingReplies conversation={selectedConversation} advisor />
      )}
      {!selectedComment && (
        <MissingReplies conversation={selectedConversation} service />
      )}
      {selectedConversation && !selectedComment && (
        <WhatsAppNotices
          key={selectedConversation}
          conversation={selectedConversation}
        />
      )}
      {selectedConversation && (
        <ContinuityPilot conversation={selectedConversation} />
      )}
      {!items.length && <Notice>No hay registros para estos filtros.</Notice>}
      <ol className="diagnostic-timeline">
        {items.map((item) => {
          const simulated = item.code?.startsWith(
            "continuity_pilot_simulated_",
          );
          const issue =
            [
              "cancelled",
              "abandoned",
              "failed",
              "uncertain",
              "quarantined",
            ].includes(item.state) ||
            ["gemini_handoff", "comment_auto_review_required"].includes(
              item.code ?? "",
            );
          const explanation = explainInboxError({
            code: item.code,
            message:
              "Consulta la cuenta y la conversación antes de repetir una operación.",
          });
          return (
            <li key={`${item.section}:${item.id}`} data-problem={issue}>
              <article>
                <header>
                  <strong>{item.account}</strong>
                  <span>
                    {simulated ? "Simulación · " : ""}
                    {item.code === "comment_auto_review_required"
                      ? "Requiere revisión"
                      : item.code === "gemini_handoff"
                        ? "Derivado a Humano"
                        : (stateLabels[item.state] ?? item.state)}
                  </span>
                  <time dateTime={item.at}>
                    {new Date(item.at).toLocaleString("es-CO")}
                  </time>
                </header>
                <p>
                  {sections.find((v) => v.value === item.section)?.label} ·{" "}
                  {item.channel}
                  {item.attempt_count !== undefined &&
                    (simulated
                      ? " · 1 intento sintético · 0 envíos a WhatsApp"
                      : ` · ${item.attempt_count} intentos de envío`)}
                </p>
                {simulated && (
                  <p>
                    Registro de prueba aislado, sin llamada al canal. Las
                    respuestas posteriores se verifican por separado.
                  </p>
                )}
                {issue && !simulated && (
                  <>
                    <h3>{explanation.title}</h3>
                    <p>{explanation.detail}</p>
                    <p>
                      <strong>Qué hacer:</strong> {explanation.nextStep}
                    </p>
                  </>
                )}
                {item.model && (
                  <p>
                    {item.provider} · {item.model}
                    {item.fallback_used && " · respondió el respaldo"}
                  </p>
                )}
                <details>
                  <summary>Ver detalle técnico</summary>
                  <p>
                    Acción: {item.action}. Código: {item.code || "sin error"}.
                    Referencia: {item.id}
                  </p>
                  {item.provider_error &&
                    Object.keys(item.provider_error).length > 0 && (
                      <p>
                        Respuesta del canal: HTTP{" "}
                        {item.provider_error.http_status ?? "sin dato"}; código{" "}
                        {item.provider_error.provider_code ?? "sin dato"};
                        subcódigo{" "}
                        {item.provider_error.provider_subcode ?? "sin dato"}.
                      </p>
                    )}
                  {item.social_delivery && (
                    <p>
                      Decisión del comentario:{" "}
                      {item.social_intent || "sin clasificación"} · destino{" "}
                      {
                        (
                          {
                            private: "privado",
                            public: "público",
                            review: "revisión",
                          } as const
                        )[item.social_delivery]
                      }
                      .
                    </p>
                  )}
                  {item.section === "ai" && (
                    <p>
                      Contexto del botón comercial:{" "}
                      {item.campaign_entry_context
                        ? "incluido"
                        : "no acreditado"}
                      . Opciones de masterclass:{" "}
                      {item.masterclass_context ? "incluidas" : "no incluidas"}.
                    </p>
                  )}
                  {!!item.context_changes?.length && (
                    <p>
                      Partes del contexto que cambiaron:{" "}
                      {item.context_changes.join(", ")}
                    </p>
                  )}
                  {item.context_recovery_scheduled && (
                    <p>
                      Se puso un nuevo turno en cola para reconstruir el
                      contexto. Su envío se verifica por separado.
                    </p>
                  )}
                  {!!item.language_retry_count && (
                    <p>
                      Recuperación de IA: {item.language_retry_count} de 2.
                      {item.code === "language_retry_wait" && ` Próximo intento tras ${item.language_retry_wait_seconds} segundos, sujeto al estado actual del chat.`}
                      {" "}No repite mensajes enviados ni operaciones de pago.
                    </p>
                  )}
                  {item.language_attention_task_created && (
                    <p>Se creó una tarea prioritaria para responder la consulta pendiente tras fallar la recuperación de IA.</p>
                  )}
                  {!!item.uncertain_continuation_count && (
                    <p>
                      Se preparó la continuidad de una entrada nueva conservando{" "}
                      {item.uncertain_continuation_count} envíos anteriores sin
                      confirmar. Esos envíos no se repitieron ni se marcaron
                      como entregados.
                    </p>
                  )}
                  {!!item.uncertain_echo_parts_skipped && (
                    <p>
                      Se retiraron {item.uncertain_echo_parts_skipped} partes
                      repetidas antes de preparar la respuesta.
                    </p>
                  )}
                  {!!item.context_replans && (
                    <p>
                      Revisión automática del contexto: {item.context_replans}.
                      Se releen los mensajes y las instrucciones vigentes antes
                      de responder.
                    </p>
                  )}
                  {item.own_projection_context_refreshed && (
                    <p>
                      La ficha se actualizó y la autorización quedó ligada a esa
                      misma versión, dentro de la transacción.
                    </p>
                  )}
                  {item.own_projection_binding_refreshed && (
                    <p>
                      Se actualizó el interés declarado conservando el mismo
                      agente, modelo y permisos de respuesta.
                    </p>
                  )}
                  {item.handoff_task_created && (
                    <p>
                      Se creó una tarea prioritaria en CRM para atender esta
                      derivación. Esto no acredita un mensaje enviado.
                    </p>
                  )}
                  {item.handoff_notice_queued && (
                    <p>Se puso un aviso de derivación en cola. Consulta su recibo en el hilo.</p>
                  )}
                  {item.siie_tool_error_code && (
                    <p>
                      Trámite PRE-ICFES detenido: {item.siie_tool_error_code}.
                      Consulta su operación guardada antes de repetir una
                      emisión.
                    </p>
                  )}
                  {item.attempts?.map((a, i) => (
                    <p key={i}>
                      {a.provider} · {a.model} · {a.state} {a.code}
                    </p>
                  ))}
                  {item.completion_recoveries?.map((a, i) => (
                    <p key={`recovery-${i}`}>
                      Recuperación de salida truncada · {a.provider} · {a.model}{" "}
                      · {a.state} {a.code}
                    </p>
                  ))}
                </details>
              </article>
            </li>
          );
        })}
      </ol>
      <p>
        Voces, informes, modelos y usuarios conservan sus historiales en{" "}
        <a href="#/settings/voice">Voces y audios</a>,{" "}
        <a href="#/settings/notifications">Correos</a>,{" "}
        <a href="#/agents">Agentes</a> y{" "}
        <a href="#/settings/audit">Auditoría</a>.
      </p>
    </section>
  );
}
