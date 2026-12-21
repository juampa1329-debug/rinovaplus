import { useEffect, useRef, useState } from "react";
import { Button, Field, Notice, SelectField } from "../shared/ui";
import { useInstitution } from "./api";
import { useDraftGuard } from "./drafts";
import { useResource } from "./Settings";

type Journey = {
  id: string;
  name: string;
  state: string;
  phase: string | null;
  step: number;
  version: number;
  next_due_at: string | null;
  reason: string | null;
};
type Item = {
  identity_id: string;
  contact_id: string;
  name: string;
  phone: string;
  account: string;
  stage: string;
  control_mode: string;
  conversation_state: string;
  no_contact: boolean;
  interests: string;
  reason: string;
  progress: { state?: string; label?: string; next_action?: string };
  incoming: { text: string; at: string } | null;
  outgoing: { text: string; at: string } | null;
  message_type: string;
  journeys: Journey[];
  journeys_truncated: boolean;
  flows: {
    name: string;
    reason: string;
    exclusions?: string[];
    status?: string;
    paused?: boolean;
  }[];
  eligible_flows: number | null;
};
type Page = {
  items: Item[];
  scanned: number;
  skipped_registered: number;
  next_cursor: string | null;
  observed_at: string;
  read_only: boolean;
};

const labels: Record<string, string> = {
  eligible: "Apto en la revisión actual",
  followup_assignment_existing_journey: "Seguimiento ya registrado",
  followup_assignment_unique_approved_flow_required:
    "Revisar flujo o plantilla",
  followup_assignment_multiple_interests: "Varios programas de interés",
  followup_assignment_identity_review: "El número aparece en otra ficha",
  followup_assignment_reply_pending: "Nos corresponde responder",
  followup_assignment_progress_followup:
    "Avance que necesita seguimiento específico",
  followup_assignment_receipt_required:
    "Sin recibo verificable del último envío",
  followup_assignment_excluded: "Excluido de seguimiento comercial",
  followup_assignment_sibling_control:
    "Conversación vinculada con asesor o cerrada",
  campaign_response_received: "La persona ya respondió",
  campaign_source_output_changed: "Hay un envío posterior que revisar",
  followup_assignment_revoked: "Autorización revocada",
  followup_assignment_unregistered_correction:
    "Reservado sin autorización registrada",
  followup_assignment_deleted_profile: "Ficha retirada",
  followup_assignment_history_too_old:
    "Historial fuera de los 90 días revisados",
  no_contact: "Pidió no recibir mensajes",
  source_origin_not_matched: "Este flujo corresponde a otro origen o avance",
  progress_state_not_matched: "El flujo corresponde a otro avance comercial",
  program_or_segment_not_matched: "El programa o segmento no coincide",
  target_optout_or_revoked: "Baja o revocación en la cuenta de destino",
  original_receipt_not_matched:
    "El recibo original no cumple las condiciones del flujo",
  advance_threshold_not_due: "Todavía no corresponde el recordatorio de avance",
  current_step_is_not_meta:
    "El paso actual utiliza texto CRM, no una plantilla Meta",
  meta_template_not_ready: "La plantilla Meta no está aprobada y activa",
  meta_sequence_step_not_ready:
    "Una plantilla de otro paso de la secuencia no está aprobada y activa",
  followup_assignment_approved_sequence_required:
    "Hay que revisar las plantillas de toda la secuencia",
  live_exclusions: "La ficha tiene exclusiones actuales",
  campaign_source_account_not_reviewed:
    "El flujo no incluye esta cuenta u origen en su alcance",
  campaign_cross_account_phone_required:
    "Falta teléfono verificado para cambiar de cuenta",
  campaign_followup_target_route_required:
    "Falta una ruta del 311 para la misma ficha",
  campaign_source_consent_revoked: "La autorización de origen está revocada",
  campaign_source_route_changed: "Cambió la ruta o la ficha vinculada",
  human_control: "Atención humana",
  conversation_closed: "Conversación cerrada",
  genuine_incoming_required: "El flujo requiere un mensaje entrante auténtico",
  campaign_delivered_without_reply_required:
    "Falta entrega de campaña sin respuesta posterior",
  campaign_segment_excluded: "La ficha no cumple el segmento del flujo",
  siie_registered_no_promotions: "Registro SIIE protegido de promociones",
};
const label = (reason: string) =>
  labels[reason] || "Condición que requiere revisión individual";
const states: Record<string, string> = {
  waiting: "En espera",
  queued: "Pendiente de envío",
  paused: "Pausado",
  uncertain: "Resultado incierto",
  completed: "Finalizado",
  cancelled: "Cancelado",
  failed: "Fallido",
};
const kinds: Record<string, string> = {
  costos_pago: "Costos, cuotas o pago",
  formulario_inscripcion: "Formulario o inscripción",
  programa_horarios: "Programa u horarios",
  agradecimiento_confirmacion: "Agradecimiento o confirmación breve",
  saludo: "Saludo",
  sin_texto: "Sin texto; revisar adjunto",
  otro: "Otra consulta",
};
const date = (value: string) =>
  new Date(value).toLocaleString("es-CO", { timeZone: "America/Bogota" });

export function FollowupHeldAudit() {
  const { session } = useInstitution();
  return ["crm.read", "inbox.read", "campaigns.manage"].every((p) =>
    session.actions.includes(p),
  ) ? (
    <Audit />
  ) : null;
}

function Audit() {
  const { call } = useInstitution();
  const options = useResource<{
    accounts: { id: string; name: string; channel: string }[];
  }>("campaigns/options");
  const [target, setTarget] = useState("");
  const [expires, setExpires] = useState("");
  const [cohort, setCohort] = useState("");
  const [items, setItems] = useState<Item[]>([]);
  const [scanned, setScanned] = useState(0);
  const [skipped, setSkipped] = useState(0);
  const [busy, setBusy] = useState(false);
  const [complete, setComplete] = useState(false);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [reason, setReason] = useState("");
  const [offset, setOffset] = useState(0);
  const [cut, setCut] = useState("");
  const cursor = useRef<string | null>(null);
  const stopped = useRef(false);
  const alive = useRef(true);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      stopped.current = true;
    };
  }, []);
  useDraftGuard(busy);
  async function scan() {
    setBusy(true);
    setError("");
    stopped.current = false;
    try {
      do {
        const page = await call<Page>(
          `workspace/followup-assignments/audit?target=${encodeURIComponent(target)}&expires=${encodeURIComponent(new Date(`${expires}:00-05:00`).toISOString())}${cohort ? `&cohort=${encodeURIComponent(cohort)}` : ""}${cursor.current ? `&cursor=${encodeURIComponent(cursor.current)}` : ""}`,
        );
        if (!alive.current) return;
        if (
          !page.read_only ||
          (page.next_cursor && page.next_cursor === cursor.current)
        )
          throw new Error(
            "La auditoría no avanzó. Se conservan los lotes anteriores.",
          );
        setItems((old) => [
          ...new Map(
            [...old, ...page.items].map((i) => [i.identity_id, i]),
          ).values(),
        ]);
        setScanned((v) => v + page.scanned);
        setSkipped((v) => v + page.skipped_registered);
        setCut(page.observed_at);
        cursor.current = page.next_cursor;
        setComplete(!page.next_cursor);
      } while (cursor.current && !stopped.current);
    } catch (e) {
      setError(
        e instanceof Error ? e.message : "No se pudo completar la auditoría.",
      );
    } finally {
      setBusy(false);
    }
  }
  function download() {
    const blob = new Blob(
      [
        JSON.stringify(
          {
            version: "rinovaplus-followup-audit-v1",
            target,
            cohort,
            expires,
            next_cursor: cursor.current,
            observed_at: cut,
            complete,
            scanned,
            skipped_registered: skipped,
            items,
          },
          null,
          2,
        ),
      ],
      { type: "application/json" },
    );
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "revision-retenciones-seguimiento.json";
    a.click();
    URL.revokeObjectURL(url);
  }
  const counts = items.reduce<Record<string, number>>(
    (a, i) => ({ ...a, [i.reason]: (a[i.reason] || 0) + 1 }),
    {},
  );
  const existing = [
    ...new Map(
      items
        .filter((i) => i.reason === "followup_assignment_existing_journey")
        .map((i) => [i.contact_id, i]),
    ).values(),
  ];
  const phases: Record<string, number> = {};
  existing.forEach((i) => {
    const run = i.journeys.find((j) => j.phase) || i.journeys[0];
    const key =
      run?.phase ||
      (run ? states[run.state] || "Otro estado" : "Historial por revisar");
    phases[key] = (phases[key] || 0) + 1;
  });
  const types: Record<string, number> = {};
  items
    .filter((i) => i.reason === "followup_assignment_reply_pending")
    .forEach((i) => {
      types[i.message_type] = (types[i.message_type] || 0) + 1;
    });
  const shown = items.filter(
    (i) =>
      (!reason || i.reason === reason) &&
      `${i.name} ${i.phone} ${i.interests}`
        .toLocaleLowerCase()
        .includes(search.toLocaleLowerCase()),
  );
  return (
    <details>
      <summary>Auditar casos retenidos de seguimiento</summary>
      <p>
        Consulta el paso real, los últimos mensajes y el rechazo concreto de
        cada flujo. Esta auditoría no modifica fichas ni envía mensajes.
      </p>
      <SelectField
        id="held-audit-target"
        label="Remitente para revisar los casos"
        value={target}
        disabled={busy || scanned > 0}
        onChange={(e) => setTarget(e.target.value)}
        options={[
          { value: "", label: "Selecciona una cuenta" },
          ...(options.value?.accounts || [])
            .filter((a) => a.channel === "whatsapp")
            .map((a) => ({ value: a.id, label: a.name })),
        ]}
      />
      <Field
        id="held-audit-expiry"
        label="Vigencia a comprobar en la auditoría"
        type="datetime-local"
        value={expires}
        disabled={busy || scanned > 0}
        onChange={(e) => setExpires(e.target.value)}
      />
      <Field
        id="held-audit-cohort"
        label="Lote ya registrado que se excluye de esta auditoría"
        value={cohort}
        disabled={busy || scanned > 0}
        onChange={(e) => setCohort(e.target.value)}
      />
      <Button
        disabled={busy || complete || !target || !expires}
        onClick={() => void scan()}
      >
        {scanned
          ? "Continuar auditoría de retenidos"
          : "Revisar casos retenidos"}
      </Button>
      {busy && (
        <Button
          variant="secondary"
          onClick={() => {
            stopped.current = true;
          }}
        >
          Pausar auditoría después del lote actual
        </Button>
      )}
      {!!scanned && (
        <p role="status">
          Rutas revisadas: {scanned} · Rutas de fichas ya registradas omitidas:{" "}
          {skipped} · Casos detallados: {items.length} ·{" "}
          {complete ? "Auditoría completa" : "Auditoría parcial"}
        </p>
      )}
      {!!items.length && (
        <>
          <Button variant="secondary" onClick={download}>
            Descargar detalle de los casos revisados
          </Button>
          <section aria-label="Resumen de casos auditados">
            {Object.entries(counts).map(([k, n]) => (
              <p key={k}>
                {label(k)}: {n}
              </p>
            ))}
          </section>
          {!!existing.length && (
            <section aria-label="Etapas de seguimientos existentes">
              <h3>Recorridos existentes por ficha</h3>
              {Object.entries(phases).map(([k, n]) => (
                <p key={k}>
                  {k === "specific" ? "Seguimiento específico" : k}: {n}
                </p>
              ))}
              <p>
                Finalizado y cancelado se muestran aparte de las listas activas
                de 8, 36 y 60 horas.
              </p>
            </section>
          )}
          {!!Object.keys(types).length && (
            <section aria-label="Tipos de mensajes por responder">
              <h3>Últimos mensajes que requieren atención</h3>
              {Object.entries(types).map(([k, n]) => (
                <p key={k}>
                  {kinds[k] || "Otra consulta"}: {n}
                </p>
              ))}
            </section>
          )}
          <SelectField
            id="held-audit-filter"
            label="Motivo para consultar"
            value={reason}
            onChange={(e) => {
              setReason(e.target.value);
              setOffset(0);
            }}
            options={[
              { value: "", label: "Todos los casos revisados" },
              ...Object.keys(counts).map((k) => ({
                value: k,
                label: label(k),
              })),
            ]}
          />
          <Field
            id="held-audit-search"
            label="Buscar caso por nombre, teléfono o programa"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setOffset(0);
            }}
          />
          <section
            aria-label="Detalle legible de los casos auditados"
            style={{ maxHeight: "32rem", overflow: "auto" }}
          >
            {shown.slice(offset, offset + 50).map((i) => (
              <details key={i.identity_id}>
                <summary>
                  {i.name || "Sin nombre"} · {i.phone} · {label(i.reason)}
                </summary>
                <p>
                  {i.account} · Etapa CRM: {i.stage} · Intereses:{" "}
                  {i.interests || "Sin programa registrado"}
                </p>
                {(i.no_contact ||
                  i.control_mode === "human" ||
                  i.conversation_state === "closed") && (
                  <p>
                    Protecciones:{" "}
                    {[
                      i.no_contact ? "Pidió no recibir mensajes" : "",
                      i.control_mode === "human" ? "Atención humana" : "",
                      i.conversation_state === "closed"
                        ? "Conversación cerrada"
                        : "",
                    ]
                      .filter(Boolean)
                      .join(" · ")}
                  </p>
                )}
                {!!i.progress.label && (
                  <p>
                    Avance: {i.progress.label}. {i.progress.next_action}
                  </p>
                )}
                <h4>Último mensaje recibido</h4>
                <p>
                  {i.incoming
                    ? date(i.incoming.at)
                    : "Sin mensaje entrante verificable"}
                </p>
                <blockquote style={{ whiteSpace: "pre-wrap" }}>
                  {i.incoming?.text ||
                    "Sin texto; revisa el adjunto en Inbox si existe."}
                </blockquote>
                <h4>Último mensaje enviado</h4>
                <p>
                  {i.outgoing ? date(i.outgoing.at) : "Sin salida verificable"}
                </p>
                <blockquote style={{ whiteSpace: "pre-wrap" }}>
                  {i.outgoing?.text || "Sin texto disponible"}
                </blockquote>
                {i.journeys.map((j) => (
                  <p key={j.id}>
                    {j.name} · {states[j.state] || "Otro estado"}
                    {j.phase
                      ? ` · ${j.phase === "specific" ? "Seguimiento específico" : j.phase}`
                      : ""}{" "}
                    · Paso {j.step + 1} · v{j.version}
                    {j.next_due_at
                      ? ` · Próxima fecha ${date(j.next_due_at)}`
                      : ""}
                    {j.reason ? ` · ${label(j.reason)}` : ""}
                  </p>
                ))}
                {i.journeys_truncated && (
                  <p>
                    El historial supera los 25 recorridos mostrados; revisar
                    antes de tomar una decisión.
                  </p>
                )}
                {!!i.flows.length && (
                  <details>
                    <summary>Por qué coincide o no cada flujo</summary>
                    {i.flows.map((f, n) => (
                      <p key={`${f.name}-${n}`}>
                        {f.name}: {label(f.reason)}
                        {f.exclusions?.length
                          ? ` · ${f.exclusions.map(label).join("; ")}`
                          : ""}
                        {f.status
                          ? ` · Estado Meta: ${f.status}${f.paused ? " · Pausada" : ""}`
                          : ""}
                      </p>
                    ))}
                    {i.eligible_flows !== null &&
                      i.eligible_flows !== undefined && (
                        <p>
                          Flujos aptos tras aplicar las condiciones:{" "}
                          {i.eligible_flows}
                        </p>
                      )}
                  </details>
                )}
              </details>
            ))}
          </section>
          <Button
            variant="quiet"
            disabled={offset === 0}
            onClick={() => setOffset((n) => Math.max(0, n - 50))}
          >
            Casos anteriores
          </Button>
          <span>
            {shown.length
              ? `${offset + 1}–${Math.min(offset + 50, shown.length)} de ${shown.length}`
              : "Sin coincidencias"}
          </span>
          <Button
            variant="quiet"
            disabled={offset + 50 >= shown.length}
            onClick={() => setOffset((n) => n + 50)}
          >
            Casos siguientes
          </Button>
        </>
      )}
      {error && <Notice error>{error}</Notice>}
      {options.error && (
        <Notice error>No se pudieron cargar las cuentas.</Notice>
      )}
    </details>
  );
}
