import { useEffect, useRef, useState } from "react";
import { Button, Field, Notice, SelectField, TextArea } from "../shared/ui";
import { useInstitution } from "./api";
import { useDraftGuard } from "./drafts";
import { useResource } from "./Settings";

type Item = {
  source_identity: string;
  contact_id: string;
  name: string;
  flow: string;
  step: number;
  due_at: string;
  message: string;
  signature: string;
};
type Page = {
  items: Item[];
  held: Record<string, number>;
  scanned: number;
  next_cursor: string | null;
  read_only: boolean;
};
type Batch = {
  operation_id: string;
  cohort: string;
  target: string;
  expires: string;
  evidence: string;
  confirmed: true;
  items: { source_identity: string; signature: string }[];
};
type Result = {
  registered: number;
  pending: number;
  enrolled: number;
  duplicates: number;
  held: Record<string, number>;
  read_only: boolean;
  phases?: Record<string, number>;
  next_due_at?: Record<string, string>;
  capacity?: { active: number; maximum: number };
};

const reasons: Record<string, string> = {
  followup_assignment_identity_review:
    "El mismo destinatario aparece en otra ficha; revisar identidad sin duplicar",
  followup_assignment_existing_journey:
    "Ya tiene un seguimiento registrado; conservarlo sin repetir",
  followup_assignment_already_registered:
    "La ficha ya pertenece a este lote registrado; no se repite",
  followup_assignment_unique_approved_flow_required:
    "No se encontró un único flujo con plantilla Meta aprobada",
  followup_assignment_reply_pending: "Nos corresponde responder primero",
  followup_assignment_progress_followup:
    "El avance necesita otro seguimiento específico",
  followup_assignment_human: "Atención humana pendiente",
  followup_assignment_excluded: "Excluido de seguimiento comercial",
  followup_assignment_student_service:
    "Trámite de estudiante; fuera de campañas comerciales",
  followup_assignment_no_conversation: "No hay intercambio verificable",
  followup_assignment_receipt_required:
    "Falta un recibo verificable del último envío",
  followup_assignment_history_too_old:
    "El intercambio supera los 90 días de esta revisión",
  followup_assignment_sibling_control:
    "Una conversación vinculada está con asesor o cerrada",
  followup_assignment_revoked: "Autorización revocada; conservar la baja",
  followup_assignment_unregistered_correction:
    "Ficha reservada sin autorización; no habilitar automáticamente",
  followup_assignment_deleted_profile: "La ficha está retirada",
  followup_assignment_multiple_interests:
    "Varios intereses; revisar el programa del seguimiento",
  followup_assignment_preview_changed:
    "La ficha o el mensaje cambió después de revisarlo",
  no_contact: "Pidió no recibir mensajes",
  campaign_response_received: "La persona ya respondió",
  campaign_source_output_changed: "Hay una respuesta más reciente del equipo",
  campaign_existing_execution_or_cooldown:
    "Ya tiene seguimiento o está en el periodo de espera",
};
const label = (reason: string) =>
  reasons[reason] || "Caso retenido para revisión individual";
const date = (value: string) =>
  new Date(value).toLocaleString("es-CO", { timeZone: "America/Bogota" });

export function FollowupAssignments() {
  const { session } = useInstitution();
  return ["crm.read", "crm.write", "inbox.write", "campaigns.manage"].every(
    (p) => session.actions.includes(p),
  ) ? (
    <AssignmentReview />
  ) : null;
}

function AssignmentReview() {
  const { call } = useInstitution();
  const options = useResource<{
    accounts: { id: string; name: string; channel: string }[];
  }>("campaigns/options");
  const [target, setTarget] = useState("");
  const [expires, setExpires] = useState("");
  const [evidence, setEvidence] = useState("");
  const [cohort, setCohort] = useState<string>(() => crypto.randomUUID());
  const [selectedIdentities, setSelectedIdentities] = useState<string[]>([]);
  const selectedOffset = useRef(0);
  const [items, setItems] = useState<Item[]>([]);
  const [held, setHeld] = useState<Record<string, number>>({});
  const [scanned, setScanned] = useState(0);
  const [complete, setComplete] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [processed, setProcessed] = useState<string[]>([]);
  const [uncertain, setUncertain] = useState(false);
  const [result, setResult] = useState<Result | null>(null);
  const cursor = useRef<string | null>(null);
  const stopped = useRef(false);
  const pending = useRef<Batch | null>(null);
  const alive = useRef(true);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      stopped.current = true;
    };
  }, []);
  const locked = busy || scanned > 0 || uncertain || processed.length > 0;
  useDraftGuard(busy || uncertain);

  const until = () => new Date(`${expires}:00-05:00`).toISOString();
  async function review() {
    setBusy(true);
    setError("");
    stopped.current = false;
    try {
      const current = new Map(items.map((i) => [i.contact_id, i]));
      const retained = { ...held };
      do {
        const page = selectedIdentities.length
          ? await call<Page>(
              "workspace/followup-assignments/preview-selected",
              "POST",
              {
                target,
                expires: until(),
                cohort,
                identities: selectedIdentities.slice(
                  selectedOffset.current,
                  selectedOffset.current + 12,
                ),
              },
            )
          : await call<Page>(
              `workspace/followup-assignments/preview?target=${encodeURIComponent(target)}&expires=${encodeURIComponent(until())}${cursor.current ? `&cursor=${encodeURIComponent(cursor.current)}` : ""}`,
            );
        if (!alive.current) return;
        if (selectedIdentities.length) {
          selectedOffset.current += page.scanned;
          page.next_cursor =
            selectedOffset.current < selectedIdentities.length
              ? String(selectedOffset.current)
              : null;
        }
        if (
          !page.read_only ||
          (page.next_cursor && page.next_cursor === cursor.current)
        )
          throw new Error(
            "La revisión no avanzó; se conservan los lotes anteriores.",
          );
        page.items.forEach((i) => {
          if (!current.has(i.contact_id)) current.set(i.contact_id, i);
        });
        Object.entries(page.held).forEach(
          ([key, value]) => (retained[key] = (retained[key] || 0) + value),
        );
        setItems([...current.values()]);
        setHeld({ ...retained });
        setScanned((n) => n + page.scanned);
        cursor.current = page.next_cursor;
        setComplete(!page.next_cursor);
      } while (cursor.current && !stopped.current);
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudo revisar el lote.");
    } finally {
      setBusy(false);
    }
  }
  async function refresh() {
    const status = await call<Result>(
      `workspace/followup-assignments/status?target=${encodeURIComponent(target)}&cohort=${encodeURIComponent(cohort)}`,
    );
    if (!status.read_only) throw new Error("No se pudo comprobar el registro.");
    setResult(status);
  }
  async function register() {
    setBusy(true);
    setError("");
    stopped.current = false;
    const done = new Set(processed);
    try {
      const remaining = items.filter((i) => !done.has(i.source_identity));
      for (let n = 0; n < remaining.length; n += 4) {
        if (!alive.current) return;
        if (!pending.current)
          pending.current = {
            operation_id: crypto.randomUUID(),
            cohort,
            target,
            expires: until(),
            evidence,
            confirmed: true,
            items: remaining
              .slice(n, n + 4)
              .map(({ source_identity, signature }) => ({
                source_identity,
                signature,
              })),
          };
        setUncertain(true);
        const batch = pending.current;
        await call("workspace/followup-assignments/register", "POST", batch);
        if (!alive.current) return;
        batch.items.forEach((i) => done.add(i.source_identity));
        pending.current = null;
        setUncertain(false);
        setProcessed([...done]);
        if (stopped.current) break;
      }
      await refresh();
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : "Se conserva la operación pendiente para continuar sin duplicarla.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <details className="panel" style={{ marginBlock: "1rem", padding: "1rem" }}>
      <summary>Asignar seguimientos revisados a sus campañas</summary>
      <p>
        Revisa el último mensaje y selecciona un único flujo existente con
        plantilla aprobada. Conserva las mismas fichas, omite bajas, avances
        incompatibles, atención humana, respuestas y seguimientos anteriores. Si
        ya pasó el plazo, usa el paso pendiente de 8, 36 o cierre de 60 horas.
      </p>
      <p>
        Primero prepara las rutas faltantes del 311. Registrar el lote permite
        renovar únicamente las rutas aptas hasta la fecha indicada y poner su
        seguimiento en cola. El servidor vuelve a comprobar cada caso; no repite
        mensajes ni reinicia secuencias terminadas.
      </p>
      <SelectField
        id="assignment-target"
        label="Remitente de los seguimientos revisados"
        value={target}
        disabled={locked}
        onChange={(e) => setTarget(e.target.value)}
        options={[
          { value: "", label: "Selecciona el remitente" },
          ...(options.value?.accounts || [])
            .filter((a) => a.channel === "whatsapp")
            .map((a) => ({ value: a.id, label: a.name })),
        ]}
      />
      <Field
        id="assignment-expiry"
        type="datetime-local"
        label="Vigencia de los seguimientos revisados (Bogotá)"
        value={expires}
        disabled={locked}
        onChange={(e) => setExpires(e.target.value)}
      />
      <TextArea
        id="assignment-evidence"
        label="Evidencia y autorización para estos seguimientos"
        value={evidence}
        disabled={busy || uncertain || processed.length > 0}
        maxLength={1000}
        onChange={(e) => setEvidence(e.target.value)}
      />
      <label htmlFor="followup-selected-file">
        Identidades de WhatsApp revisadas (opcional)
      </label>
      <input
        id="followup-selected-file"
        type="file"
        accept=".json,application/json"
        disabled={locked}
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (!file) return;
          void (async () => {
            try {
              if (file.size > 1_000_000) throw Error("El archivo supera 1 MB.");
              const value = JSON.parse(await file.text()) as {
                version?: string;
                identity_ids?: unknown;
              };
              const ids = value.identity_ids;
              if (
                value.version !== "rinovaplus-followup-selection-v1" ||
                !Array.isArray(ids) ||
                !ids.length ||
                ids.length > 5000 ||
                ids.some(
                  (v) =>
                    typeof v !== "string" ||
                    !/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(
                      v,
                    ),
                ) ||
                new Set(ids).size !== ids.length
              )
                throw Error(
                  "Usa una selección revisada de identidades WhatsApp únicas.",
                );
              setSelectedIdentities(ids);
              selectedOffset.current = 0;
              setError("");
            } catch (failure) {
              setSelectedIdentities([]);
              setError(
                failure instanceof Error
                  ? failure.message
                  : "No se pudo leer la selección.",
              );
            }
          })();
        }}
      />
      {!!selectedIdentities.length && (
        <p>
          {selectedIdentities.length} rutas seleccionadas. Sólo se revisan estas
          identidades; las fichas ya registradas en el lote se omiten.
        </p>
      )}
      <Button
        disabled={busy || uncertain || !target || !expires || complete}
        onClick={() => void review()}
      >
        {scanned
          ? "Continuar revisión de asignaciones"
          : "Revisar asignación de seguimientos"}
      </Button>
      {busy && (
        <Button
          variant="quiet"
          onClick={() => {
            stopped.current = true;
          }}
        >
          Pausar después del lote actual
        </Button>
      )}
      <p role="status">
        Rutas revisadas: {scanned} · Fichas aptas: {items.length} · Casos
        retenidos: {Object.values(held).reduce((a, b) => a + b, 0)} · Evaluadas
        para registro: {processed.length}
        {complete ? " · Revisión completa" : " · Revisión parcial"}
      </p>
      {!complete && items.length > 0 && !busy && (
        <p>
          Puedes registrar las fichas ya revisadas y continuar después con los
          lotes restantes. Sólo se registran las fichas mostradas como aptas;
          cada una vuelve a comprobarse en el servidor.
        </p>
      )}
      {!!items.length && (
        <div style={{ maxHeight: "24rem", overflow: "auto" }}>
          {items.slice(0, 50).map((i) => (
            <details key={i.contact_id}>
              <summary>
                {i.name} · {i.flow}
              </summary>
              <p>
                {i.step === 4
                  ? "Cierre de 60 horas"
                  : i.step === 2
                    ? "Seguimiento de 36 horas"
                    : "Seguimiento de 8 horas"}{" "}
                · umbral original {date(i.due_at)}
              </p>
              <blockquote style={{ whiteSpace: "pre-wrap" }}>
                {i.message}
              </blockquote>
            </details>
          ))}
          {items.length > 50 && (
            <p>
              Se muestran las primeras 50 fichas de {items.length} revisadas.
            </p>
          )}
        </div>
      )}
      {!!Object.keys(held).length && (
        <details>
          <summary>Motivos de las asignaciones retenidas</summary>
          {Object.entries(held).map(([reason, count]) => (
            <p key={reason}>
              {label(reason)}: {count}
            </p>
          ))}
        </details>
      )}
      {!!items.length && (
        <>
          <label>
            <input
              type="checkbox"
              checked={confirmed}
              disabled={busy}
              onChange={(e) => setConfirmed(e.target.checked)}
            />
            Renovar sólo las fichas aptas revisadas y asignar su seguimiento,
            sin repetir mensajes.
          </label>
          <Button
            disabled={
              busy ||
              !confirmed ||
              evidence.trim().length < 10 ||
              items.every((i) => processed.includes(i.source_identity))
            }
            onClick={() => void register()}
          >
            {uncertain
              ? "Continuar la misma asignación pendiente"
              : "Registrar asignaciones revisadas"}
          </Button>
        </>
      )}
      <Field
        id="assignment-cohort"
        label="Código del lote de seguimientos"
        value={cohort}
        disabled={locked}
        onChange={(e) => setCohort(e.target.value)}
      />
      <Button
        variant="quiet"
        disabled={busy || !target || !cohort}
        onClick={() => {
          setError("");
          void refresh().catch((e) =>
            setError(
              e instanceof Error ? e.message : "No se pudo consultar el lote.",
            ),
          );
        }}
      >
        Consultar estado del lote de seguimientos
      </Button>
      {result && (
        <section aria-label="Resultado de asignaciones de seguimiento">
          <p role="status">
            Registradas: {result.registered} · En cola de revalidación:{" "}
            {result.pending} · Seguimientos asignados: {result.enrolled} · Ya
            registradas previamente: {result.duplicates} · Retenidas al
            registrar o revalidar:{" "}
            {Object.values(result.held).reduce((a, b) => a + b, 0)}
          </p>
          <p>
            Asignado no significa enviado ni entregado. Consulta las ejecuciones
            y recibos en Campañas.
          </p>
          {!!result.pending && result.capacity && (
            <p>
              Seguimientos activos en la institución: {result.capacity.active}{" "}
              de {result.capacity.maximum}.
              {result.capacity.active >= result.capacity.maximum
                ? " Las asignaciones guardadas esperan espacio de ejecución."
                : " La cola conserva la revalidación antes de cada asignación."}
            </p>
          )}
          {Object.entries(result.phases || {}).map(([phase, count]) => (
            <p key={phase}>
              {phase === "60h"
                ? "Cierre de 60 horas"
                : `Seguimiento de ${phase}`}
              : {count}
              {result.next_due_at?.[phase]
                ? ` · próxima fecha registrada ${date(result.next_due_at[phase])}`
                : ""}
            </p>
          ))}
          {!!Object.keys(result.next_due_at || {}).length && (
            <p>
              Una fecha vencida indica cola pendiente, sujeta a la cadencia y al
              horario permitido.
            </p>
          )}
          {Object.entries(result.held).map(([reason, count]) => (
            <p key={reason}>
              {label(reason)}: {count}
            </p>
          ))}
        </section>
      )}
      {error && <Notice error>{error}</Notice>}
      {options.error && (
        <Notice error>No se pudo cargar el catálogo de cuentas.</Notice>
      )}
    </details>
  );
}
