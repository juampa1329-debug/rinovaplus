import { useRef, useState } from "react";
import { Button, Notice } from "../shared/ui";
import { ApiError, useInstitution, useTask } from "./api";
import { useDraftGuard } from "./drafts";

type Route = {
  identity_id: string;
  name: string;
  account: string;
  group: string;
  progress?: { state?: string };
  target_reasons: string[];
  active_followups: unknown[];
};
type Chosen = { identity_id: string; signature: string };
type Batch = {
  operation_id: string;
  target: string;
  items: Chosen[];
  confirmed: true;
};

export function FollowupRoutes({
  target,
  routes,
  scanning,
}: {
  target: string;
  routes: Route[];
  scanning: boolean;
}) {
  const { call, session } = useInstitution();
  const task = useTask();
  const [accounts, setAccounts] = useState<string[]>([]);
  const [reviewed, setReviewed] = useState<Chosen[]>([]);
  const [held, setHeld] = useState(0);
  const [confirmed, setConfirmed] = useState(false);
  const [done, setDone] = useState<string[]>([]);
  const [createdCount, setCreatedCount] = useState(0);
  const [checked, setChecked] = useState<string[]>([]);
  const pending = useRef<Batch | null>(null);
  const [uncertain, setUncertain] = useState(false);
  useDraftGuard(task.busy || uncertain);
  const candidates = routes.filter(
    (r) =>
      (r.group === "awaiting_reply" ||
        (r.group === "progress_followup" &&
          [
            "interest_confirmed",
            "form_sent",
            "form_reported_complete",
          ].includes(r.progress?.state || ""))) &&
      !r.active_followups.length &&
      r.target_reasons.includes("target_route_missing"),
  );
  const available = [...new Set(candidates.map((r) => r.account))];
  const canWrite = ["crm.write", "inbox.write", "campaigns.manage"].every((p) =>
    session.actions.includes(p),
  );
  if (!canWrite || !candidates.length) return null;
  return (
    <details className="panel">
      <summary>Preparar rutas del remitente sobre fichas existentes</summary>
      <p>
        Selecciona las cuentas de origen que pasarán a la cuenta de destino del
        censo. Se preparan conversaciones sin respuesta o con seguimiento
        específico de interés y formularios, con teléfono verificable y la misma
        ficha. Los avances quedan fuera de la campaña general. No crea
        contactos, mensajes ni consentimientos.
      </p>
      {available.map((account) => (
        <label key={account}>
          <input
            type="checkbox"
            checked={accounts.includes(account)}
            disabled={task.busy || uncertain || checked.length > 0}
            onChange={(e) =>
              setAccounts(
                e.target.checked
                  ? [...accounts, account]
                  : accounts.filter((a) => a !== account),
              )
            }
          />
          {account}
        </label>
      ))}
      <Button
        disabled={
          scanning ||
          task.busy ||
          uncertain ||
          !accounts.length ||
          !candidates.some(
            (r) =>
              accounts.includes(r.account) && !checked.includes(r.identity_id),
          )
        }
        onClick={() =>
          void task.run(async () => {
            const selected = candidates.filter(
              (r) =>
                accounts.includes(r.account) &&
                !checked.includes(r.identity_id),
            );
            const found: Chosen[] = [...reviewed];
            let retained = held;
            const inspected = new Set(checked);
            for (let n = 0; n < selected.length; n += 4) {
              const result = await call<{
                items: Chosen[];
                held: number;
                read_only: boolean;
              }>("workspace/followup-routes/review", "POST", {
                target,
                identities: selected.slice(n, n + 4).map((r) => r.identity_id),
              });
              if (!result.read_only)
                throw new Error(
                  "La revisión de rutas no devolvió el contrato esperado.",
                );
              found.push(...result.items);
              retained += result.held;
              selected
                .slice(n, n + 4)
                .forEach((r) => inspected.add(r.identity_id));
              setReviewed([...found]);
              setHeld(retained);
              setChecked([...inspected]);
            }
          }, "Rutas revisadas; aún no se han creado.")
        }
      >
        Revisar rutas faltantes del remitente
      </Button>
      {!!reviewed.length && (
        <>
          <p role="status">
            Rutas claras: {reviewed.length} · Retenidas: {held} · Preparadas:{" "}
            {createdCount} · Procesadas: {done.length}
          </p>
          <div style={{ maxHeight: "16rem", overflow: "auto" }}>
            <ul>
              {reviewed.map((i) => (
                <li key={i.identity_id}>
                  {routes.find((r) => r.identity_id === i.identity_id)?.name} ·{" "}
                  {routes.find((r) => r.identity_id === i.identity_id)?.account}
                </li>
              ))}
            </ul>
          </div>
          <label>
            <input
              type="checkbox"
              checked={confirmed}
              disabled={task.busy}
              onChange={(e) => setConfirmed(e.target.checked)}
            />
            Preparar únicamente estas rutas en las mismas fichas, sin registrar
            autorizaciones ni enviar mensajes.
          </label>
          <Button
            disabled={
              task.busy ||
              !confirmed ||
              reviewed.every((i) => done.includes(i.identity_id))
            }
            onClick={() =>
              void task.run(async () => {
                const completed = new Set(done);
                const remaining = reviewed.filter(
                  (i) => !completed.has(i.identity_id),
                );
                for (let n = 0; n < remaining.length; n += 4) {
                  if (!pending.current)
                    pending.current = {
                      operation_id: crypto.randomUUID(),
                      target,
                      items: remaining.slice(n, n + 4),
                      confirmed: true,
                    };
                  const batch = pending.current;
                  setUncertain(true);
                  try {
                    const result = await call<{ routes_created: number; held?: number }>(
                      "workspace/followup-routes/prepare",
                      "POST",
                      batch,
                    );
                    setCreatedCount(count => count + result.routes_created);
                    setHeld(count => count + (result.held || 0));
                  } catch (error) {
                    if (error instanceof ApiError && error.status === 409) {
                      pending.current = null;
                      setUncertain(false);
                      setReviewed([]);
                      setChecked([]);
                      setHeld(0);
                      setConfirmed(false);
                    }
                    throw error;
                  }
                  batch.items.forEach((i) => completed.add(i.identity_id));
                  pending.current = null;
                  setUncertain(false);
                  setDone([...completed]);
                }
              }, "Rutas preparadas. Cada envío aún requiere su habilitación vigente y las guardas del seguimiento.")
            }
          >
            {done.length || uncertain
              ? "Continuar preparación de rutas"
              : "Preparar rutas revisadas"}
          </Button>
        </>
      )}
      {task.error && <Notice error>{task.error}</Notice>}
      {task.success && <Notice>{task.success}</Notice>}
    </details>
  );
}
