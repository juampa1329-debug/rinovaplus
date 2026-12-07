import { useEffect, useRef, useState } from "react";
import { Button, Notice } from "../shared/ui";
import { ApiError, useInstitution } from "./api";
import { useDraftGuard } from "./drafts";
import { useResource } from "./Settings";

type Item = {
  contact_id: string;
  name: string;
  stage: string;
  signature: string;
  label: string;
  next_action: string;
  quote: string;
  held: boolean;
  no_contact: boolean;
  suppressed?: boolean;
};
type Review = {
  items: Item[];
  ready: number;
  review: number;
  scanned?: number;
  next_cursor?: string | null;
};
type Batch = {
  operation_id: string;
  items: { contact_id: string; signature: string }[];
};

export function CommercialFollowupReview({ changed }: { changed: () => void }) {
  const { call, session } = useInstitution();
  const [review, setReview] = useState<Review | null>(null);
  const [busy, setBusy] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [done, setDone] = useState<string[]>([]);
  const [error, setError] = useState("");
  const [uncertain, setUncertain] = useState(false);
  const pending = useRef<Batch | null>(null);
  const stop = useRef(false);
  const processed = useRef(new Set<string>());
  const finishedPages = useRef(new Set<string>());
  const [totals, setTotals] = useState({ pages: 0, processed: 0, updated: 0 });
  const [complete, setComplete] = useState(false);
  const alive = useRef(true);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);
  useDraftGuard(busy || uncertain);
  if (!session.actions.includes("crm.write")) return null;
  async function load(cursor?: string) {
    setBusy(true);
    setError("");
    try {
      const result = await call<Review>(
        `workspace/commercial-followup/preview${cursor ? `?cursor=${encodeURIComponent(cursor)}` : ""}`,
      );
      if (alive.current) {
        if (!cursor) {
          processed.current.clear();
          finishedPages.current.clear();
          setTotals({ pages: 0, processed: 0, updated: 0 });
        }
        setComplete(false);
        setReview(result);
        setConfirmed(false);
        setDone([]);
      }
    } catch (e) {
      if (alive.current)
        setError(
          e instanceof Error ? e.message : "No se pudo revisar el seguimiento.",
        );
    } finally {
      if (alive.current) setBusy(false);
    }
  }
  async function apply(allRemaining = false) {
    if (!review || !confirmed || busy) return;
    setBusy(true);
    setError("");
    stop.current = false;
    let page = structuredClone(review);
    let completed = new Set(done);
    try {
      while (page) {
        const items = page.items.filter(
          (i) =>
            !(i.suppressed ?? i.no_contact) && !completed.has(i.contact_id),
        );
        for (let n = 0; n < items.length; n += 10) {
          if (!alive.current) return;
          if (!pending.current)
            pending.current = {
              operation_id: crypto.randomUUID(),
              items: items
                .slice(n, n + 10)
                .map(({ contact_id, signature }) => ({
                  contact_id,
                  signature,
                })),
            };
          setUncertain(true);
          const batch = pending.current;
          const result = await call<{ updated: number }>(
            "workspace/commercial-followup/apply",
            "POST",
            batch,
          );
          batch.items.forEach((i) => completed.add(i.contact_id));
          batch.items.forEach((i) => processed.current.add(i.contact_id));
          pending.current = null;
          setUncertain(false);
          if (alive.current) {
            setDone([...completed]);
            setTotals((previous) => ({
              ...previous,
              processed: processed.current.size,
              updated: previous.updated + result.updated,
            }));
          }
          if (stop.current) return;
        }
        const pageKey = page.next_cursor || "end";
        if (!finishedPages.current.has(pageKey)) {
          finishedPages.current.add(pageKey);
          setTotals((previous) => ({ ...previous, pages: previous.pages + 1 }));
        }
        if (!page.next_cursor) {
          setComplete(true);
          break;
        }
        if (!allRemaining || stop.current || !alive.current) break;
        page = await call<Review>(
          `workspace/commercial-followup/preview?cursor=${encodeURIComponent(page.next_cursor)}`,
        );
        if (!alive.current) return;
        completed = new Set();
        setReview(page);
        setDone([]);
      }
      if (alive.current) changed();
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) {
        pending.current = null;
        setUncertain(false);
      }
      if (alive.current)
        setError(
          e instanceof Error
            ? e.message
            : "Se detuvo el registro. Conserva esta revisión para continuar.",
        );
    } finally {
      if (alive.current) setBusy(false);
    }
  }
  return (
    <details className="panel" style={{ marginBlock: "1rem", padding: "1rem" }}>
      <summary>Seguimiento de interés y formularios</summary>
      <p>
        Separa interés confirmado, formulario enviado y formulario que la
        persona dice haber completado, solicitudes de datos de pago y pagos
        informados por verificar. Incluye consultas recibidas por teléfono e
        información realmente compartida; una consulta sin respuesta se atiende
        antes de enviar recordatorios. Al avanzar a formulario completado o
        pago, deja de corresponder el recordatorio para diligenciar el
        formulario. Quedan fuera de la reactivación general. Registra una tarea
        por caso y conserva etapas avanzadas o cambios posteriores del asesor.
      </p>
      <p>
        No envía mensajes ni acredita inscripción, pago o matrícula. Un sí
        ambiguo queda para revisión, con protección frente a reactivación
        general.
      </p>
      <Button disabled={busy || uncertain} onClick={() => void load()}>
        Revisar interés y formularios
      </Button>
      {review && (
        <>
          <p role="status">
            Lotes terminados: {totals.pages} · Fichas procesadas:{" "}
            {totals.processed} · Cambios nuevos: {totals.updated}
            {complete ? " · Clasificación terminada" : ""}
          </p>
          <p role="status">
            Casos claros: {review.ready} · Para revisión: {review.review} ·
            Registrados: {done.length}
          </p>
          {review.scanned !== undefined && (
            <p>
              Este lote consultó {review.scanned} rutas de conversación. Los
              casos y registros mostrados corresponden a esta revisión, no al
              total del CRM.
            </p>
          )}
          <div
            className="table-wrap"
            style={{ maxHeight: "24rem", overflow: "auto" }}
          >
            <table>
              <thead>
                <tr>
                  <th>Persona y etapa</th>
                  <th>Avance</th>
                  <th>Próxima acción</th>
                  <th>Evidencia</th>
                </tr>
              </thead>
              <tbody>
                {review.items.map((i) => (
                  <tr key={i.contact_id}>
                    <td>
                      {i.name}
                      <small>{i.stage}</small>
                    </td>
                    <td>
                      {i.label}
                      {i.suppressed && (
                        <p>
                          Excluido de seguimiento comercial · sin nueva tarea
                        </p>
                      )}
                    </td>
                    <td>{i.next_action}</td>
                    <td>
                      <details>
                        <summary>Ver mensaje de origen</summary>
                        <p>{i.quote}</p>
                      </details>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <label>
            <input
              type="checkbox"
              checked={confirmed}
              disabled={busy}
              onChange={(e) => setConfirmed(e.target.checked)}
            />{" "}
            Registrar estos avances, sus tareas y la exclusión de reactivación
            general.
          </label>
          <Button
            disabled={
              busy ||
              !confirmed ||
              review.items.filter((i) => !(i.suppressed ?? i.no_contact))
                .length <= done.length
            }
            onClick={() => void apply(false)}
          >
            {done.length || uncertain
              ? "Continuar registro de seguimientos"
              : "Registrar seguimientos revisados"}
          </Button>
          <Button
            variant="secondary"
            disabled={busy || !confirmed || complete}
            onClick={() => void apply(true)}
          >
            {uncertain
              ? "Continuar clasificación conservando la operación pendiente"
              : "Clasificar todos los lotes restantes"}
          </Button>
          {busy && (
            <Button
              variant="quiet"
              onClick={() => {
                stop.current = true;
              }}
            >
              Pausar después del lote confirmado
            </Button>
          )}
          {review.next_cursor && (
            <Button
              variant="secondary"
              disabled={
                busy ||
                uncertain ||
                review.items.filter((i) => !(i.suppressed ?? i.no_contact))
                  .length > done.length
              }
              onClick={() => void load(review.next_cursor!)}
            >
              Revisar siguiente lote
            </Button>
          )}
        </>
      )}
      {busy && <p role="status">Procesando seguimientos…</p>}
      {error && <Notice error>{error}</Notice>}
    </details>
  );
}

export function CommercialFollowupCard({ id }: { id: string }) {
  const data = useResource<{
    progress: {
      state?: string;
      label: string;
      next_action: string;
      receipt_state: string | null;
      observed_at: string;
    } | null;
  }>(`workspace/commercial-followup/${encodeURIComponent(id)}`);
  if (data.error)
    return (
      <Notice error>No se pudo consultar el avance del seguimiento.</Notice>
    );
  if (!data.value?.progress) return null;
  const p = data.value.progress;
  return (
    <aside aria-label="Avance comercial" className="notice">
      <strong>{p.label}</strong>
      <p>{p.next_action}</p>
      <p>
        {["information_sent", "awaiting_reply"].includes(p.state || "")
          ? "Seguimiento de la conversación atendida. "
          : "Excluido de reactivación general. "}
        Consulta su tarea en CRM → Tareas. La inscripción y el pago se verifican
        por separado.
      </p>
      {p.receipt_state && (
        <small>
          Mensaje de origen:{" "}
          {p.receipt_state === "accepted"
            ? "Aceptado por el canal"
            : p.receipt_state === "read"
              ? "Leído"
              : p.receipt_state === "delivered"
                ? "Entregado"
                : "Enviado"}
        </small>
      )}
    </aside>
  );
}
