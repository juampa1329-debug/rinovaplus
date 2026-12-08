import { useRef, useState } from "react";
import { Button, Field, TextArea, Notice } from "../shared/ui";
import { ApiError, useInstitution, useTask } from "./api";
import { useDraftGuard } from "./drafts";

type Route = {
  identity_id: string;
  group: string;
  progress: { state?: string };
  followup_history?: { reason: string | null } | null;
};
type Item = {
  identity_id: string;
  signature: string;
  name: string;
  flow: string;
  message: string;
  step?: number;
  due_at?: string;
};
type Scope = {
  target: string;
  cohort: string;
  cutoff: string;
  expires: string;
};
type Registration = Scope & {
  operation_id: string;
  evidence: string;
  items: { identity_id: string; signature: string }[];
  confirmed: true;
};
type Status = {
  scheduled: number;
  pending: number;
  resumed_closure: number;
  resumed_36h?: number;
  held: number;
  reasons: Record<string, number>;
};
type DeliveryReport = {
  read_only: boolean;
  observed_at: string;
  registered: number;
  revalidation_pending: number;
  held: number;
  accepted: number;
  delivered: number;
  read: number;
  replied: number;
  accepted_contacts: number;
  failed: number;
  uncertain: number;
  queued_jobs: number;
  without_acceptance: Record<string, number>;
  execution_states: Record<string, number>;
  errors: Record<string, number>;
  next_due_at: string | null;
};
const waitingLabels: Record<string, string> = {
  scheduled_future: "Esperando su fecha u horario permitido",
  dispatch_queue: "En cola de despacho",
  excluded_after_recovery: "Excluidas después de recuperar",
  failed: "Fallaron sin aceptación de Meta",
  uncertain: "Envío incierto: requiere revisión",
  missing_execution: "Ejecución no encontrada: requiere revisión",
};
const reasons: Record<string, string> = {
  recovery_original_version_changed: "La secuencia original cambió de versión",
  recovery_unique_execution_required:
    "El último envío no corresponde a una única ejecución verificable",
  recovery_original_context_changed:
    "La ficha cambió desde el inicio del seguimiento",
  recovery_closure_not_due: "Aún no cumple el plazo original del cierre",
  recovery_progress_excluded:
    "Tiene un avance o una respuesta positiva por revisar",
  recovery_student_excluded: "Corresponde a un trámite de estudiante",
  recovery_deleted_profile_excluded: "La ficha está retirada",
  recovery_scope_changed:
    "La ejecución cambió o queda fuera del corte revisado",
  recovery_existing_execution: "Ya tiene otra ejecución abierta",
  recovery_already_scheduled: "La recuperación ya está registrada en otro lote",
  recovery_delivery_review_required:
    "Hay un envío pendiente, incierto o sin recibo verificable",
  recovery_closure_already_prepared:
    "El cierre ya tiene una preparación o envío registrado",
  recovery_pending_step_already_prepared:
    "El siguiente paso ya tiene una preparación o envío registrado",
  recovery_expired_grant_required:
    "No tiene una habilitación vencida recuperable o tiene una baja",
  recovery_sibling_activity_review_required:
    "Hay actividad posterior o atención en otra conversación vinculada",
  recovery_unique_approved_flow_required:
    "El programa requiere revisar su flujo Meta correspondiente",
  recovery_original_schedule_required:
    "No se pudo comprobar la fecha original del siguiente paso",
  recovery_preview_changed: "La ficha cambió después de revisarla",
  campaign_response_received: "La persona ya respondió",
  human_control: "La conversación está en atención humana",
  no_contact: "La persona pidió no recibir mensajes",
  broadcast_cadence_wait: "Espera de la cadencia de envío configurada",
  provider_delivery_failed: "Meta informó un fallo de entrega",
  whatsapp_recipient_unreachable: "El destinatario no está disponible en WhatsApp",
};
const reasonLabel = (reason: string) =>
  reasons[reason] || "Requiere revisión individual";

export function FollowupRecovery({
  target,
  routes,
  cutoff,
  complete,
}: {
  target: string;
  routes: Route[];
  cutoff: string;
  complete: boolean;
}) {
  const { call, session } = useInstitution();
  const task = useTask();
  const scope = useRef<Scope | null>(null);
  const pending = useRef<Registration | null>(null);
  const [expires, setExpires] = useState("");
  const [evidence, setEvidence] = useState("");
  const [items, setItems] = useState<Item[]>([]);
  const [held, setHeld] = useState<Record<string, number>>({});
  const [checked, setChecked] = useState<string[]>([]);
  const [registered, setRegistered] = useState<string[]>([]);
  const [confirmed, setConfirmed] = useState(false);
  const [uncertain, setUncertain] = useState(false);
  const [status, setStatus] = useState<Status | null>(null);
  const [loaded, setLoaded] = useState<Route[] | null>(null);
  const [cohortCutoff, setCohortCutoff] = useState(cutoff);
  const [history, setHistory] = useState<
    (Status & { cohort: string; created_at: string; expires_at: string })[]
  >([]);
  const [historyTarget, setHistoryTarget] = useState("");
  const [delivery, setDelivery] = useState<DeliveryReport | null>(null);
  useDraftGuard(task.busy || uncertain);
  const candidates = (loaded || routes).filter(
    (r) =>
      r.group === "followup_blocked" &&
      r.followup_history?.reason === "marketing_consent_required" &&
      (!r.progress.state ||
        [
          "information_requested",
          "information_sent",
          "awaiting_reply",
        ].includes(r.progress.state)),
  );
  if (
    !target ||
    !["crm.write", "campaigns.manage", "inbox.write"].every((p) =>
      session.actions.includes(p),
    )
  )
    return null;
  const refresh = async () => {
    if (scope.current)
      setStatus(
        await call<Status>(
          `workspace/followup-recovery/status?cohort=${scope.current.cohort}`,
        ),
      );
  };
  return (
    <details className="panel">
      <summary>
        Recuperar seguimientos detenidos por habilitación vencida
      </summary>
      <Button
        disabled={task.busy || uncertain}
        onClick={() =>
          void task.run(async () => {
            const result = await call<{
              read_only: boolean;
              items: typeof history;
            }>(
              `workspace/followup-recovery/history?target=${encodeURIComponent(target)}`,
            );
            if (!result.read_only)
              throw new Error("La consulta no devolvió el contrato esperado.");
            setHistory(result.items);
            setHistoryTarget(target);
            setDelivery(null);
          }, "Recuperaciones guardadas consultadas, sin modificar la cola.")
        }
      >
        Consultar recuperaciones registradas
      </Button>
      {historyTarget === target && history.length > 0 && (
        <Button
          disabled={task.busy || history.length > 20}
          onClick={() =>
            void task.run(async () => {
              const result = await call<DeliveryReport>(
                `workspace/followup-recovery/delivery?target=${encodeURIComponent(target)}&cohorts=${encodeURIComponent(history.map((h) => h.cohort).join(","))}`,
              );
              if (!result.read_only)
                throw new Error(
                  "La consulta no devolvió el contrato esperado.",
                );
              setDelivery(result);
            }, "Entregas consultadas sin modificar seguimientos ni reenviar mensajes.")
          }
        >
          Consultar entregas de estos lotes
        </Button>
      )}
      {historyTarget === target && delivery && (
        <section className="panel" aria-label="Entregas de las recuperaciones">
          <h4>Mensajes nuevos de estas recuperaciones</h4>
          <p>
            Corte:{" "}
            {new Date(delivery.observed_at).toLocaleString("es-CO", {
              timeZone: "America/Bogota",
            })}{" "}
            · {delivery.registered} recuperaciones.
          </p>
          <table>
            <thead>
              <tr>
                <th>Resultado</th>
                <th>Cantidad</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Enviados y aceptados por Meta</td>
                <td>{delivery.accepted}</td>
              </tr>
              <tr>
                <td>Entregados (incluye leídos)</td>
                <td>{delivery.delivered}</td>
              </tr>
              <tr>
                <td>Leídos</td>
                <td>{delivery.read}</td>
              </tr>
              <tr>
                <td>Personas que respondieron al mensaje</td>
                <td>{delivery.replied}</td>
              </tr>
              <tr>
                <td>Conversaciones detenidas por una respuesta posterior</td>
                <td>{delivery.errors.campaign_response_received || 0}</td>
              </tr>
              <tr>
                <td>Personas con un nuevo envío aceptado</td>
                <td>{delivery.accepted_contacts}</td>
              </tr>
              <tr>
                <td>Fallos de envío o entrega</td>
                <td>{delivery.failed}</td>
              </tr>
              <tr>
                <td>Envíos inciertos</td>
                <td>{delivery.uncertain}</td>
              </tr>
              <tr>
                <td>Trabajos en cola de envío</td>
                <td>{delivery.queued_jobs}</td>
              </tr>
              <tr>
                <td>Pendientes de revalidación</td>
                <td>{delivery.revalidation_pending}</td>
              </tr>
              <tr>
                <td>Retenidas al recuperar</td>
                <td>{delivery.held}</td>
              </tr>
              {Object.entries(delivery.without_acceptance).map(
                ([key, count]) => (
                  <tr key={key}>
                    <td>
                      {waitingLabels[key] || key} · sin nuevo envío aceptado
                    </td>
                    <td>{count}</td>
                  </tr>
                ),
              )}
            </tbody>
          </table>
          <p>
            Excluye los mensajes anteriores a la recuperación. Las respuestas
            requieren una referencia comprobada al mensaje; no se infieren de
            cualquier conversación posterior.
          </p>
          {delivery.next_due_at && (
            <p>
              Próxima fecha registrada:{" "}
              {new Date(delivery.next_due_at).toLocaleString("es-CO", {
                timeZone: "America/Bogota",
              })}
              . Una fecha vencida indica cola pendiente, sujeta a las
              exclusiones y cadencia.
            </p>
          )}
          <h5>Alertas actuales por ejecución</h5>
          {Object.keys(delivery.errors).length ? (
            Object.entries(delivery.errors).map(([code, count]) => (
              <p key={code}>
                {reasonLabel(code)}: {count} · Código: {code}
              </p>
            ))
          ) : (
            <p>Sin errores registrados en estas recuperaciones al corte.</p>
          )}
        </section>
      )}
      {(historyTarget === target ? history : []).map((h) => (
        <section className="panel" key={h.cohort}>
          <h4>
            Recuperación del{" "}
            {new Date(h.created_at).toLocaleString("es-CO", {
              timeZone: "America/Bogota",
            })}
          </h4>
          <p>
            Registradas: {h.scheduled} · En cola: {h.pending} · Cierres
            reanudados: {h.resumed_closure} · Seguimientos de 36 horas
            reanudados: {h.resumed_36h || 0} · Retenidas: {h.held}
          </p>
          <p>
            Habilitación hasta{" "}
            {new Date(h.expires_at).toLocaleString("es-CO", {
              timeZone: "America/Bogota",
            })}
            . Reanudado no significa enviado ni entregado.
          </p>
          {Object.entries(h.reasons).map(([reason, count]) => (
            <p key={reason}>
              {reasonLabel(reason)}: {count}
            </p>
          ))}
        </section>
      ))}
      <p>
        Revisa las {candidates.length} rutas candidatas de este censo. Recupera
        el siguiente paso pendiente con su fecha original; si ya pasaron 60
        horas, continúa en el cierre. No repite el mensaje de 8 horas ni pasos
        ya preparados. Respuestas, bajas, avances, atención humana e identidades
        dudosas se retienen.
      </p>
      {!complete && (
        <>
          <Field
            id="recovery-cutoff"
            label="Fecha límite del censo (UTC)"
            value={cohortCutoff}
            disabled={task.busy || loaded !== null}
            onChange={(e) => setCohortCutoff(e.target.value)}
            placeholder="2026-12-07T19:44:02Z"
          />
          <Button
            disabled={task.busy || !cohortCutoff || loaded !== null}
            onClick={() =>
              void task.run(async () => {
                const result = await call<{
                  identities: string[];
                  read_only: boolean;
                }>(
                  `workspace/followup-recovery/candidates?target=${encodeURIComponent(target)}&cutoff=${encodeURIComponent(cohortCutoff)}`,
                );
                if (!result.read_only)
                  throw new Error(
                    "La consulta no devolvió el contrato esperado.",
                  );
                setLoaded(
                  result.identities.map((identity_id) => ({
                    identity_id,
                    group: "followup_blocked",
                    progress: {},
                    followup_history: { reason: "marketing_consent_required" },
                  })),
                );
              })
            }
          >
            Consultar sólo ejecuciones detenidas
          </Button>
        </>
      )}
      <Field
        label="Habilitar hasta (hora de Bogotá)"
        id="recovery-expiry"
        type="datetime-local"
        value={expires}
        disabled={task.busy || checked.length > 0 || uncertain}
        onChange={(e) => setExpires(e.target.value)}
      />
      <TextArea
        label="Evidencia y autorización del titular"
        id="recovery-evidence"
        value={evidence}
        disabled={task.busy || uncertain || registered.length > 0}
        onChange={(e) => setEvidence(e.target.value)}
        maxLength={1000}
      />
      <Button
        disabled={
          task.busy ||
          uncertain ||
          !expires ||
          candidates.every((r) => checked.includes(r.identity_id))
        }
        onClick={() =>
          void task.run(async () => {
            if (!scope.current)
              scope.current = {
                target,
                cohort: crypto.randomUUID(),
                cutoff: cutoff || cohortCutoff,
                expires: new Date(`${expires}:00-05:00`).toISOString(),
              };
            const reviewed = [...items],
              inspected = new Set(checked),
              retained = { ...held };
            const remaining = candidates.filter(
              (r) => !inspected.has(r.identity_id),
            );
            for (let n = 0; n < remaining.length; n += 4) {
              const batch = remaining.slice(n, n + 4);
              const result = await call<{
                items: Item[];
                held: Record<string, number>;
                read_only: boolean;
              }>("workspace/followup-recovery/preview", "POST", {
                ...scope.current,
                identities: batch.map((r) => r.identity_id),
              });
              if (!result.read_only)
                throw new Error(
                  "La revisión no devolvió el contrato esperado.",
                );
              reviewed.push(...result.items);
              Object.entries(result.held).forEach(
                ([reason, count]) =>
                  (retained[reason] = (retained[reason] || 0) + count),
              );
              batch.forEach((r) => inspected.add(r.identity_id));
              setItems([...reviewed]);
              setHeld({ ...retained });
              setChecked([...inspected]);
            }
          }, "Revisión terminada, sin renovar ni enviar todavía.")
        }
      >
        Revisar recuperación pendiente
      </Button>
      <p role="status">
        Revisadas: {checked.length} · Aptas: {items.length} · Retenidas:{" "}
        {Object.values(held).reduce((a, b) => a + b, 0)} · Procesadas para
        registro: {registered.length}
      </p>
      {!!items.length && (
        <>
          <div style={{ maxHeight: "20rem", overflow: "auto" }}>
            {items.map((i) => (
              <details key={i.identity_id}>
                <summary>
                  {i.name} · {i.flow}
                </summary>
                {i.due_at && (
                  <p>
                    {i.step === 2
                      ? "Seguimiento de 36 horas"
                      : "Cierre de 60 horas"}{" "}
                    ·{" "}
                    {new Date(i.due_at).toLocaleString("es-CO", {
                      timeZone: "America/Bogota",
                    })}
                  </p>
                )}
                <p style={{ whiteSpace: "pre-wrap" }}>{i.message}</p>
              </details>
            ))}
          </div>
          <label>
            <input
              type="checkbox"
              checked={confirmed}
              disabled={task.busy}
              onChange={(e) => setConfirmed(e.target.checked)}
            />
            Renovar únicamente los aptos revisados y recuperar su seguimiento
            pendiente, sin repetir mensajes.
          </label>
          <Button
            disabled={
              task.busy ||
              !confirmed ||
              evidence.trim().length < 10 ||
              candidates.some((r) => !checked.includes(r.identity_id)) ||
              items.every((i) => registered.includes(i.identity_id))
            }
            onClick={() =>
              void task.run(async () => {
                const done = new Set(registered);
                const remaining = items.filter((i) => !done.has(i.identity_id));
                for (let n = 0; n < remaining.length; n += 4) {
                  if (!pending.current)
                    pending.current = {
                      ...scope.current!,
                      operation_id: crypto.randomUUID(),
                      evidence,
                      confirmed: true,
                      items: remaining
                        .slice(n, n + 4)
                        .map(({ identity_id, signature }) => ({
                          identity_id,
                          signature,
                        })),
                    };
                  const batch = pending.current;
                  setUncertain(true);
                  try {
                    await call(
                      "workspace/followup-recovery/register",
                      "POST",
                      batch,
                    );
                  } catch (error) {
                    if (error instanceof ApiError && error.status === 409) {
                      pending.current = null;
                      setUncertain(false);
                      setItems((previous) =>
                        previous.filter((i) => done.has(i.identity_id)),
                      );
                      setChecked([...done]);
                      setHeld({});
                      setConfirmed(false);
                      throw new Error(
                        "Cambió una ficha del lote. Su recuperación no se registró; los lotes anteriores se conservan.",
                        { cause: error },
                      );
                    }
                    throw error;
                  }
                  batch.items.forEach((i) => done.add(i.identity_id));
                  pending.current = null;
                  setUncertain(false);
                  setRegistered([...done]);
                }
                await refresh();
              }, "Recuperaciones registradas. El servidor revalida cada ficha antes de renovar y reanudar.")
            }
          >
            {uncertain
              ? "Consultar y continuar el mismo registro"
              : "Registrar recuperaciones revisadas"}
          </Button>
        </>
      )}
      {!!Object.keys(held).length && (
        <details>
          <summary>Motivos retenidos en la revisión</summary>
          {Object.entries(held).map(([reason, count]) => (
            <p key={reason}>
              {reasonLabel(reason)}: {count}
            </p>
          ))}
        </details>
      )}
      {!!registered.length && (
        <Button disabled={task.busy} onClick={() => void task.run(refresh)}>
          Actualizar recuperación del servidor
        </Button>
      )}
      {status && (
        <Notice>
          Registradas: {status.scheduled} · En cola: {status.pending} · Cierres
          reanudados: {status.resumed_closure} ·{" "}
          {status.resumed_36h
            ? `Seguimientos de 36 horas reanudados: ${status.resumed_36h} · `
            : ""}
          Retenidas al revalidar: {status.held}. Reanudado no significa enviado
          ni entregado.
          {Object.entries(status.reasons).map(([reason, count]) => (
            <p key={reason}>
              {reasonLabel(reason)}: {count}
            </p>
          ))}
        </Notice>
      )}
      {task.error && <Notice error>{task.error}</Notice>}
      {task.success && <Notice>{task.success}</Notice>}
    </details>
  );
}
