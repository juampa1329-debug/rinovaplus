import { useEffect, useRef, useState } from "react";
import { Button, Field, Notice, SelectField } from "../shared/ui";
import { useInstitution } from "./api";
import { useResource } from "./Settings";
import { FollowupRoutes } from "./FollowupRoutes";
import { FollowupRecovery } from "./FollowupRecovery";

type Item = {
  identity_id: string;
  contact_id: string;
  name: string;
  account: string;
  stage: string;
  interests: string;
  label: string;
  group: string;
  incoming_at: string | null;
  incoming_quote: string;
  outgoing_at: string | null;
  outgoing_quote: string;
  receipt_state: string | null;
  outgoing_origin: string | null;
  followup_history?: {
    state: string;
    step: number;
    reason: string | null;
    due_at: string;
  } | null;
  progress: { state?: string; label?: string; next_action?: string };
  milestone: { hours: number; due_at: string } | null;
  target_reasons: string[];
  target_ready: boolean;
  active_followups: {
    name: string;
    state: string;
    step: number;
    due_at: string;
  }[];
};
type Page = {
  items: Item[];
  next_cursor: string | null;
  observed_at: string;
  read_only: true;
};
const reasons: Record<string, string> = {
  target_route_missing: "Falta preparar la ruta del 311 sin duplicar la ficha",
  verified_phone_required_for_cross_account:
    "Falta un número verificado para cambiar de cuenta",
  target_contact_review_required:
    "El número coincide con otra ficha: revisar identidad",
  target_consent_required: "Falta habilitación vigente en la cuenta de destino",
  target_account_not_ready:
    "La cuenta de destino no está conectada y verificada",
  marketing_consent_required: "Venció o falta la habilitación de mensajería",
  campaign_response_received: "La persona respondió",
  human_control: "La conversación está en atención humana",
};
const stamp = (value: string | null) =>
  value
    ? new Date(value).toLocaleString("es-CO", { timeZone: "America/Bogota" })
    : "Sin evidencia";
function cell(value: string) {
  const safe = /^[=+\-@\t\r]/.test(value) ? `'${value}` : value;
  return `"${safe.replaceAll('"', '""')}"`;
}

export function FollowupCensus() {
  const { session } = useInstitution();
  return session.actions.includes("crm.read") &&
    session.actions.includes("campaigns.manage") ? (
    <FollowupCensusContent />
  ) : null;
}

function FollowupCensusContent() {
  const { call } = useInstitution();
  const options = useResource<{
    accounts: { id: string; name: string; channel: string }[];
  }>("campaigns/options");
  const [target, setTarget] = useState("");
  const [items, setItems] = useState<Item[]>([]);
  const [busy, setBusy] = useState(false);
  const [complete, setComplete] = useState(false);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [group, setGroup] = useState("");
  const [cut, setCut] = useState("");
  const cursor = useRef<string | null>(null);
  const cancelled = useRef(false);
  const alive = useRef(true);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      cancelled.current = true;
    };
  }, []);

  async function scan() {
    if (!target || busy) return;
    setBusy(true);
    setError("");
    cancelled.current = false;
    try {
      do {
        const suffix = cursor.current
          ? `&cursor=${encodeURIComponent(cursor.current)}`
          : "";
        const page = await call<Page>(
          `workspace/followup-census?target=${encodeURIComponent(target)}${suffix}`,
        );
        if (!alive.current) return;
        if (!page.read_only)
          throw new Error("La revisión no devolvió el contrato esperado.");
        if (page.next_cursor && page.next_cursor === cursor.current)
          throw new Error(
            "El listado no avanzó. Se conserva la revisión parcial para comprobar el servidor.",
          );
        setItems((previous) => {
          const found = new Map(
            previous.map((item) => [item.identity_id, item]),
          );
          page.items.forEach((item) => found.set(item.identity_id, item));
          return [...found.values()];
        });
        cursor.current = page.next_cursor;
        setCut(page.observed_at);
        setComplete(!page.next_cursor);
      } while (cursor.current && !cancelled.current);
    } catch (e) {
      if (alive.current)
        setError(
          e instanceof Error
            ? e.message
            : "No se pudo completar el censo. Puedes continuar desde el último lote confirmado.",
        );
    } finally {
      if (alive.current) setBusy(false);
    }
  }
  function exportCsv() {
    const header = [
      "Persona",
      "Cuenta de origen",
      "Etapa",
      "Intereses",
      "Clasificación",
      "Última entrada Bogotá",
      "Última salida Bogotá",
      "Recibo",
      "Umbral propuesto",
      "Programación real",
      "Pendientes de ruta",
      "Última entrada",
      "Última salida",
    ];
    const lines = items.map((i) => [
      i.name,
      i.account,
      i.stage,
      i.interests,
      i.label,
      stamp(i.incoming_at),
      stamp(i.outgoing_at),
      i.receipt_state || "",
      i.milestone
        ? `${i.milestone.hours} h · ${stamp(i.milestone.due_at)}`
        : "",
      i.active_followups
        .map((r) => `${r.name} · ${r.state} · ${stamp(r.due_at)}`)
        .join(" | "),
      i.target_reasons
        .map((r) => reasons[r] || "Requiere revisión")
        .join(" | "),
      i.incoming_quote,
      i.outgoing_quote,
    ]);
    const url = URL.createObjectURL(
      new Blob(
        [
          "\uFEFF",
          [header, ...lines].map((row) => row.map(cell).join(",")).join("\r\n"),
        ],
        { type: "text/csv;charset=utf-8" },
      ),
    );
    const link = document.createElement("a");
    link.href = url;
    link.download = "revision-seguimientos-whatsapp.csv";
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  const counts = items.reduce<Record<string, number>>((acc, item) => {
    acc[item.label] = (acc[item.label] || 0) + 1;
    return acc;
  }, {});
  const visible = items.filter(
    (i) =>
      (!group || i.label === group) &&
      `${i.name} ${i.account} ${i.interests}`
        .toLocaleLowerCase()
        .includes(search.toLocaleLowerCase()),
  );
  return (
    <details className="panel" style={{ marginBlock: "1rem", padding: "1rem" }}>
      <summary>Revisión de todos los seguimientos WhatsApp</summary>
      <p>
        Consulta el último intercambio confirmado de cada ruta y sus
        seguimientos reales. Separa las consultas que debemos responder de las
        personas que no respondieron. Una ausencia de respuesta no demuestra
        lectura.
      </p>
      <SelectField
        id="followup-census-target"
        label="Cuenta de destino para revisar seguimientos"
        value={target}
        disabled={busy || items.length > 0}
        onChange={(e) => setTarget(e.target.value)}
        options={[
          { value: "", label: "Selecciona la cuenta, por ejemplo CBN 311" },
          ...(options.value?.accounts || [])
            .filter((a) => a.channel === "whatsapp")
            .map((a) => ({ value: a.id, label: a.name })),
        ]}
      />
      <Button
        disabled={!target || busy || complete}
        onClick={() => void scan()}
      >
        {items.length > 0
          ? "Continuar revisión completa"
          : "Revisar todas las conversaciones"}
      </Button>
      {!busy && items.length > 0 && (
        <Button
          variant="secondary"
          onClick={() => {
            setItems([]);
            setComplete(false);
            setError("");
            setCut("");
            cursor.current = null;
          }}
        >
          Reiniciar revisión
        </Button>
      )}
      {busy && (
        <Button
          variant="secondary"
          onClick={() => {
            cancelled.current = true;
          }}
        >
          Pausar después de este lote
        </Button>
      )}
      <p role="status">
        {busy
          ? "Revisando por lotes…"
          : complete
            ? "Censo terminado para esta consulta."
            : "Revisión parcial."}{" "}
        {items.length} rutas · {new Set(items.map((i) => i.contact_id)).size}{" "}
        fichas distintas. {cut && `Último lote: ${stamp(cut)}`}
      </p>
      <p>
        Esta revisión no habilita envíos, no registra consentimientos ni crea
        campañas. Los umbrales son propuestas según la última salida; sólo las
        ejecuciones existentes muestran una programación real. Las cifras de
        rutas y fichas no equivalen a personas únicas por teléfono.
      </p>
      {Object.entries(counts).map(([label, count]) => (
        <p key={label}>
          {label}: <strong>{count}</strong>
        </p>
      ))}
      <FollowupRecovery
        target={target}
        routes={items}
        cutoff={cut}
        complete={complete}
      />
      <FollowupRoutes target={target} routes={items} scanning={busy} />
      {items.length > 0 && (
        <>
          <Field
            id="followup-census-search"
            label="Buscar en la revisión de seguimientos"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <SelectField
            id="followup-census-group"
            label="Filtrar clasificación de seguimiento"
            value={group}
            onChange={(e) => setGroup(e.target.value)}
            options={[
              { value: "", label: "Todas" },
              ...Object.keys(counts).map((label) => ({ value: label, label })),
            ]}
          />
          <Button variant="secondary" onClick={exportCsv}>
            Exportar revisión de seguimientos
          </Button>
          <div
            className="table-wrap"
            style={{ maxHeight: "30rem", overflow: "auto" }}
          >
            <table>
              <thead>
                <tr>
                  <th>Persona y cuenta</th>
                  <th>Último intercambio</th>
                  <th>Estado y programación</th>
                  <th>Ruta de destino</th>
                </tr>
              </thead>
              <tbody>
                {visible.map((i) => (
                  <tr key={i.identity_id}>
                    <td>
                      {i.name}
                      <small>
                        {i.account} · {i.stage}
                      </small>
                      <p>{i.interests}</p>
                    </td>
                    <td>
                      <details>
                        <summary>Ver últimos mensajes</summary>
                        <p>Recibido: {stamp(i.incoming_at)}</p>
                        <p>{i.incoming_quote}</p>
                        <p>
                          Salida confirmada: {stamp(i.outgoing_at)} ·{" "}
                          {i.receipt_state || "sin recibo"}
                        </p>
                        <p>{i.outgoing_quote}</p>
                      </details>
                    </td>
                    <td>
                      {i.label}
                      {i.progress.label && <p>{i.progress.label}</p>}
                      {i.milestone && (
                        <p>
                          Umbral {i.milestone.hours} h:{" "}
                          {stamp(i.milestone.due_at)}
                        </p>
                      )}
                      {i.active_followups.length ? (
                        i.active_followups.map((r, n) => (
                          <p key={`${r.name}-${n}`}>
                            {r.name} · {r.state} · {stamp(r.due_at)}
                          </p>
                        ))
                      ) : (
                        <p>Sin ejecución abierta registrada.</p>
                      )}
                      {i.followup_history?.reason && (
                        <p>
                          {reasons[i.followup_history.reason] ||
                            "Consulta la ejecución anterior antes de reiniciar el seguimiento."}
                        </p>
                      )}
                    </td>
                    <td>
                      {i.target_ready
                        ? "Ruta y habilitación vigentes; falta revalidar antes del envío"
                        : i.target_reasons.map((r) => (
                            <p key={r}>{reasons[r] || "Requiere revisión"}</p>
                          ))}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
      {options.error && (
        <Notice error>No se pudo consultar el catálogo de cuentas.</Notice>
      )}
      {error && <Notice error>{error}</Notice>}
    </details>
  );
}
