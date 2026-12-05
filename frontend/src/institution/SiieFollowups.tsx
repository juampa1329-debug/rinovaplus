import { useEffect, useState } from "react";
import { api } from "../modules/agents/api";
import { Button, Notice } from "../shared/ui";
import { ApiError, useInstitutionContext, useTask } from "./api";

type Row = Record<string, unknown>;
type Result = {
  state: "pending" | "confirmed" | "rejected" | "retryable" | "uncertain";
  operation_id: string;
  http_status?: number;
  code?: string;
  correlation_id?: string;
  available_at?: number | null;
  data?: { idSeguimiento: number; revision: number };
};
type Status = { enabled: boolean; latest: Result | null };
const pending = (result?: Result | null) =>
  !!result && ["pending", "retryable", "uncertain"].includes(result.state);
const messages: Record<string, string> = {
  revision_changed:
    "SIIE tiene una revisión más reciente. Consulta el historial antes de volver a editar.",
  native_followup_changed:
    "El seguimiento cambió directamente en SIIE. Revisa el historial y concilia el cambio.",
  invalid_followup_state:
    "El estado seleccionado ya no está disponible. Actualiza el catálogo.",
  unsupported_note_characters:
    "SIIE no admite algunos caracteres de esta observación. Revisa el texto antes de guardar.",
  siie_followup_reconcile_first:
    "Hay un envío sin confirmar. Consulta su comprobante antes de guardar otro.",
  siie_followup_wait:
    "SIIE aún está procesando el intento. Espera el plazo indicado antes de reintentar.",
  applicant_not_in_period: "El aspirante no pertenece al período seleccionado.",
  followup_binding_changed:
    "El seguimiento ya no corresponde a esta ficha. Consulta el historial.",
  crm_followup_not_found:
    "SIIE no reconoce este seguimiento como editable desde RinovaPlus.",
  followup_exists:
    "Ese seguimiento ya existe. Consulta el historial antes de registrar otro.",
  operation_changed:
    "SIIE recibió esta referencia con otros datos. Revisa el comprobante original.",
  siie_followup_author_invalid:
    "Completa el nombre visible de tu perfil antes de guardar en SIIE.",
  siie_followup_writes_disabled:
    "Los envíos revisados de SIIE Test están desactivados.",
};
const identity = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;
const editable = (row: Row) =>
  identity.test(String(row.idSeguimientoCrm ?? "")) &&
  Number(row.idSeguimiento) > 0 &&
  Number(row.revision) > 0;

export function SiieFollowups({
  person,
  history,
  states,
  onConfirmed,
}: {
  person: Row;
  history: Row[];
  states: Row[];
  onConfirmed: () => void;
}) {
  const institution = useInstitutionContext();
  const task = useTask();
  const [opened, setOpened] = useState(false);
  const [status, setStatus] = useState<Status | null>(null);
  const [catalog, setCatalog] = useState<Row[]>([]);
  const [target, setTarget] = useState("");
  const [editRevision, setEditRevision] = useState(0);
  const [state, setState] = useState("");
  const [note, setNote] = useState("");
  const [nextContact, setNextContact] = useState("");
  const [reviewed, setReviewed] = useState(false);
  const [operation, setOperation] = useState<{
    id: string;
    crm: string;
  } | null>(null);
  const [unknown, setUnknown] = useState(false);
  const [error, setError] = useState("");
  const [clock, setClock] = useState(0);
  const applicantId = Number(person.idAspirante);
  const periodId = Number(person.idPeriodo);
  const base = "siie-registration/followups";
  const query = `?applicant_id=${applicantId}&period_id=${periodId}`;
  const selected = history.find(
    (row) => String(row.idSeguimiento) === target && editable(row),
  );
  const latest = status?.latest;
  const waiting = pending(latest);
  const availableAt = (latest?.available_at ?? 0) * 1000;
  useEffect(() => {
    if (!waiting || availableAt <= Date.now()) return;
    const timer = setTimeout(
      () => setClock(Date.now()),
      Math.min(availableAt - Date.now() + 50, 2_147_483_647),
    );
    return () => clearTimeout(timer);
  }, [waiting, availableAt]);

  if (
    !institution?.session.actions.includes("crm.write") ||
    !applicantId ||
    !periodId
  )
    return null;
  const { call } = institution;
  const refresh = () =>
    void task.run(async () => {
      const value = await call<Status>(base + query);
      setStatus(value);
      setClock(Date.now());
      setUnknown(false);
      setError("");
      if (!states.length && value.enabled) {
        const result = await api<{ data: { items: Row[] } }>("/siie/states");
        setCatalog(result.data.items);
      }
    }, "");
  const choose = (id: string) => {
    const row = history.find(
      (item) => String(item.idSeguimiento) === id && editable(item),
    );
    setTarget(id);
    setEditRevision(Number(row?.revision ?? 0));
    setState(String(row?.idEstadoSeguimiento ?? ""));
    setNote(String(row?.observacion ?? ""));
    setNextContact(String(row?.proximoContacto ?? "").slice(0, 10));
    setReviewed(false);
    setOperation(null);
  };
  const save = (retry?: string) =>
    void task.run(async () => {
      setError("");
      const intent = operation ?? {
        id: crypto.randomUUID(),
        crm: crypto.randomUUID(),
      };
      setOperation(intent);
      try {
        const result = retry
          ? await call<Result>(`${base}/${retry}/retry${query}`, "POST")
          : await call<Result>(base, "POST", {
              reviewed: true,
              operation_id: intent.id,
              crm_id: selected?.idSeguimientoCrm ?? intent.crm,
              applicant_id: applicantId,
              period_id: periodId,
              state_id: Number(state),
              native_id: selected ? Number(selected.idSeguimiento) : null,
              revision: editRevision,
              observation: note.trim(),
              next_contact: nextContact || null,
            });
        setStatus({ enabled: true, latest: result });
        setClock(Date.now());
        setUnknown(false);
        if (result.state === "confirmed") {
          choose("");
          onConfirmed();
        } else if (result.state === "rejected") {
          setReviewed(false);
          setOperation(null);
        }
      } catch (failure) {
        const code = failure instanceof ApiError ? failure.detail : "";
        setUnknown(true);
        setError(
          messages[code] ||
            "Consulta el comprobante de este guardado antes de enviar otra operación.",
        );
      }
    }, "");

  if (!opened)
    return (
      <Button
        type="button"
        variant="secondary"
        onClick={() => {
          setOpened(true);
          refresh();
        }}
      >
        Gestionar seguimientos
      </Button>
    );
  const options = states.length ? states : catalog;
  const changed =
    !!target && (!selected || Number(selected.revision) !== editRevision);
  return (
    <section
      className="siie-registration-section"
      aria-label="Guardar seguimiento en SIIE"
    >
      <h4>Seguimiento del aspirante</h4>
      {task.notices}
      {error && <Notice error>{error}</Notice>}
      {status && !status.enabled && (
        <Notice>
          El guardado requiere SIIE Test y los envíos revisados activos en
          Inscripción y webhook.
        </Notice>
      )}
      <Button
        type="button"
        variant="secondary"
        disabled={task.busy}
        onClick={refresh}
      >
        Consultar estado del guardado
      </Button>
      {latest?.state === "confirmed" && latest.data && (
        <Notice>
          Guardado en SIIE. Seguimiento {latest.data.idSeguimiento} · revisión{" "}
          {latest.data.revision}.
        </Notice>
      )}
      {latest?.http_status && (
        <small>Respuesta de SIIE HTTP {latest.http_status}</small>
      )}
      {latest?.state === "rejected" && (
        <Notice error>
          {messages[latest.code ?? ""] ||
            "SIIE rechazó el guardado. Revisa la observación y el estado seleccionados."}
          {latest.code && ` · ${latest.code}`}
        </Notice>
      )}
      {latest?.correlation_id && (
        <small>Referencia de SIIE {latest.correlation_id}</small>
      )}
      {waiting && latest && (
        <>
          <Notice>
            El envío sigue sin confirmación. Reintentar conserva la misma
            referencia y los mismos datos.
          </Notice>
          <Button
            type="button"
            disabled={!status?.enabled || task.busy || clock < availableAt}
            onClick={() => save(latest.operation_id)}
          >
            Reintentar el mismo guardado
          </Button>
        </>
      )}
      {status?.enabled && !waiting && !unknown && (
        <fieldset disabled={task.busy}>
          <label>
            Seguimiento
            <select
              value={target}
              onChange={(event) => choose(event.target.value)}
            >
              <option value="">Nuevo seguimiento</option>
              {history.filter(editable).map((row) => (
                <option
                  key={String(row.idSeguimiento)}
                  value={String(row.idSeguimiento)}
                >
                  Editar {String(row.idSeguimiento)} ·{" "}
                  {String(row.estado ?? "")} · revisión {String(row.revision)}
                </option>
              ))}
            </select>
          </label>
          <label>
            Estado en SIIE
            <select
              value={state}
              onChange={(event) => {
                setState(event.target.value);
                setReviewed(false);
                setOperation(null);
              }}
            >
              <option value="">Selecciona un estado</option>
              {options.map((row) => (
                <option key={String(row.id)} value={String(row.id)}>
                  {String(row.nombre)}
                </option>
              ))}
            </select>
          </label>
          <label>
            Observación
            <textarea
              value={note}
              maxLength={2000}
              onChange={(event) => {
                setNote(event.target.value);
                setReviewed(false);
                setOperation(null);
              }}
            />
          </label>
          <label>
            Próximo contacto
            <input
              type="date"
              value={nextContact}
              onChange={(event) => {
                setNextContact(event.target.value);
                setReviewed(false);
                setOperation(null);
              }}
            />
          </label>
          <label>
            <input
              type="checkbox"
              checked={reviewed}
              onChange={(event) => setReviewed(event.target.checked)}
            />
            Revisé el aspirante, el estado y la observación.
          </label>
          {changed && (
            <Notice error>
              La revisión seleccionada cambió. Vuelve a elegir el seguimiento
              antes de editar.
            </Notice>
          )}
          <Button
            type="button"
            disabled={!reviewed || !note.trim() || !state || changed}
            onClick={() => save()}
          >
            {selected
              ? "Actualizar seguimiento en Test"
              : "Guardar seguimiento en Test"}
          </Button>
        </fieldset>
      )}
    </section>
  );
}
