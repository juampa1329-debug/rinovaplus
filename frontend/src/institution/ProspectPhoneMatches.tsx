import { useEffect, useRef, useState } from "react";
import { Button, Notice } from "../shared/ui";
import { useInstitution } from "./api";

type Entry = {
  ref: string;
  name: string;
  review: string[];
  [key: string]: unknown;
};
type Bundle = { batch_id: string; entries: Entry[] };
type Result = {
  ref: string;
  state: "match" | "integrated" | "review";
  reason: string;
  contact_id?: string;
  contact_name?: string;
  signature?: string;
  candidates?: string[];
};
type Request = {
  operation_id: string;
  batch_id: string;
  confirmed: true;
  unify_exact_phone: boolean;
  items: { entry: Entry; signature: string }[];
};

export function ProspectPhoneMatches({
  bundle,
  disabled,
  onBusy,
  changed,
}: {
  bundle: Bundle;
  disabled: boolean;
  onBusy: (value: boolean) => void;
  changed: () => void;
}) {
  const { call } = useInstitution();
  const [results, setResults] = useState<Result[]>([]);
  const [confirmed, setConfirmed] = useState(false);
  const [unify, setUnify] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const alive = useRef(true);
  const pending = useRef<Request | null>(null);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  async function run(commit: boolean) {
    if (disabled) return;
    onBusy(true);
    setError("");
    setNotice("");
    try {
      const entries = commit
        ? bundle.entries.filter((e) =>
            results.some((r) => r.ref === e.ref && r.state === "match"),
          )
        : bundle.entries;
      const found: Result[] = [];
      if (!commit) setResults([]);
      for (let offset = 0; offset < entries.length; offset += 10) {
        if (offset > 0)
          await new Promise((resolve) => setTimeout(resolve, 1200));
        if (!alive.current) return;
        const slice = entries.slice(offset, offset + 10);
        let response: { items: Result[] };
        if (commit) {
          const items = slice.map((entry) => ({
            entry,
            signature: results.find((r) => r.ref === entry.ref)!.signature!,
          }));
          if (
            !pending.current ||
            pending.current.unify_exact_phone !== unify ||
            JSON.stringify(pending.current.items) !== JSON.stringify(items)
          )
            pending.current = {
              operation_id: crypto.randomUUID(),
              batch_id: bundle.batch_id,
              confirmed: true,
              unify_exact_phone: unify,
              items,
            };
          response = await call(
            "workspace/prospect-import/phone-commit",
            "POST",
            pending.current,
          );
          pending.current = null;
        } else {
          response = await call(
            "workspace/prospect-import/phone-preview",
            "POST",
            {
              operation_id: crypto.randomUUID(),
              batch_id: bundle.batch_id,
              entries: slice,
              unify_exact_phone: unify,
            },
          );
        }
        found.push(...response.items);
        if (!alive.current) return;
        if (commit)
          setResults((current) =>
            current.map((r) => found.find((f) => f.ref === r.ref) ?? r),
          );
        else setResults([...found]);
        setNotice(
          `${offset + slice.length} de ${entries.length} entradas revisadas.`,
        );
      }
      setNotice(
        commit
          ? "Integración terminada en las fichas existentes. Se conservan sus conversaciones y restricciones."
          : "Coincidencias revisadas por teléfono. Nombre o correo solos no permiten integrar.",
      );
      if (commit) changed();
    } catch (failure) {
      if (alive.current)
        setError(
          failure instanceof Error
            ? failure.message
            : "La operación se detuvo; los recibos confirmados se conservan.",
        );
    } finally {
      if (alive.current) onBusy(false);
    }
  }
  const ready = results.filter((r) => r.state === "match").length;
  const integrated = results.filter((r) => r.state === "integrated").length;
  const held = results.filter((r) => r.state === "review").length;
  return (
    <details className="panel">
      <summary>Integrar coincidencias por teléfono</summary>
      <p>
        Acumula intereses y procedencias en la ficha que ya tiene el mismo
        teléfono. Conserva su nombre, etapa, asesor, historial y restricciones.
        No crea otra ficha ni habilita o envía mensajes.
      </p>
      <label>
        <input
          type="checkbox"
          checked={unify}
          disabled={disabled}
          onChange={(e) => {
            setUnify(e.target.checked);
            setResults([]);
            setConfirmed(false);
          }}
        />
        Unificar de forma reversible las fichas que comparten exactamente el
        teléfono.
      </label>
      <Button disabled={disabled} onClick={() => void run(false)}>
        Revisar coincidencias exactas de teléfono
      </Button>
      {results.length > 0 && (
        <>
          <p role="status">
            Coincidencias exactas: {ready} · Integradas: {integrated} · Para
            revisión: {held}
          </p>
          <label>
            <input
              type="checkbox"
              checked={confirmed}
              disabled={disabled}
              onChange={(e) => setConfirmed(e.target.checked)}
            />
            Confirmo integrar los datos del Excel en las fichas con teléfono
            coincidente, conservando sus restricciones.
          </label>
          <Button
            disabled={disabled || !confirmed || !ready}
            onClick={() => void run(true)}
          >
            Integrar en fichas existentes
          </Button>
          <Button
            disabled={disabled}
            variant="quiet"
            onClick={() => {
              const url = URL.createObjectURL(
                new Blob(
                  [
                    JSON.stringify(
                      { batch_id: bundle.batch_id, results },
                      null,
                      2,
                    ),
                  ],
                  { type: "application/json" },
                ),
              );
              const a = document.createElement("a");
              a.href = url;
              a.download = "revision-coincidencias-telefono.json";
              a.click();
              setTimeout(() => URL.revokeObjectURL(url), 1000);
            }}
          >
            Descargar integración por teléfono
          </Button>
          <div className="broadcast-table">
            <table>
              <thead>
                <tr>
                  <th>Dato del Excel</th>
                  <th>Ficha existente</th>
                  <th>Resultado</th>
                  <th>Motivo</th>
                </tr>
              </thead>
              <tbody>
                {results.slice(0, 100).map((r) => (
                  <tr key={r.ref}>
                    <td>{bundle.entries.find((e) => e.ref === r.ref)?.name}</td>
                    <td>
                      {r.contact_name || r.contact_id || "Sin ficha única"}
                    </td>
                    <td>
                      {
                        {
                          match: "Coincide teléfono",
                          integrated: "Integrado",
                          review: "Para revisión",
                        }[r.state]
                      }
                    </td>
                    <td>{r.reason}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p>
            Se muestran los primeros 100 resultados. La descarga incluye todos
            los recibos.
          </p>
        </>
      )}
      {notice && <Notice>{notice}</Notice>}
      {error && <Notice error>{error}</Notice>}
    </details>
  );
}
