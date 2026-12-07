import { useState } from "react";
import { Button, Field, Notice } from "../shared/ui";
import { useInstitution, useTask } from "./api";
import { useResource } from "./Settings";

type Item = {
  id: string;
  account_id: string;
  account: string;
  created_at: string;
  message: string;
  row_version: string;
  review: {
    provider_name: string;
    same_thread: boolean;
    reviewed_person: boolean;
    candidates: { name: string; conversation_id: string }[];
  };
};

export function IdentityReview() {
  const { call, session } = useInstitution();
  const [query, setQuery] = useState("");
  const [offset, setOffset] = useState(0);
  const [confirmed, setConfirmed] = useState("");
  const task = useTask();
  const data = useResource<{ items: Item[]; has_more: boolean }>(
    `workspace/identity-review?q=${encodeURIComponent(query)}&offset=${offset}`,
  );
  return (
    <section className="panel" aria-label="Revisión de identidades">
      <h2>Revisión de identidades</h2>
      <p>
        Mensajes retenidos porque los identificadores de WhatsApp apuntan a
        fichas distintas. Revisa las conversaciones y vincula las fichas desde
        «Identidad y unificación reversible». Se conservan los historiales, los
        intereses originales y las exclusiones.
      </p>
      <Field
        id="identity-review-search"
        label="Buscar por nombre recibido o cuenta"
        value={query}
        onChange={(e) => {
          setQuery(e.target.value);
          setOffset(0);
          setConfirmed("");
        }}
      />
      <Button
        variant="quiet"
        onClick={() => {
          setConfirmed("");
          void data.reload();
        }}
      >
        Actualizar revisión
      </Button>
      {task.notices}
      {data.error && <Notice error>{data.error}</Notice>}
      {!data.value && !data.error && <p>Consultando casos…</p>}
      {data.value?.items.length === 0 && (
        <p>No hay conflictos pendientes para esta búsqueda.</p>
      )}
      <div
        className="campaign-table"
        style={{ maxHeight: "65vh", overflowY: "auto" }}
      >
        {data.value?.items.map((item) => {
          const ready = item.review.same_thread || item.review.reviewed_person;
          return (
            <article
              className="panel"
              key={item.id}
              aria-label={`Revisión de ${item.review.provider_name || "contacto"}`}
            >
              <h3>
                {item.review.provider_name || "Contacto sin nombre recibido"}
              </h3>
              <p>
                {item.account} ·{" "}
                <time dateTime={item.created_at}>
                  {new Date(item.created_at).toLocaleString("es-CO", {
                    timeZone: "America/Bogota",
                  })}
                </time>
              </p>
              <p>
                <strong>Mensaje recibido:</strong>{" "}
                {item.message || "Contenido sin texto"}
              </p>
              <p>
                {ready
                  ? "Identidad vinculada y disponible para recuperar la entrada."
                  : "Las fichas aún requieren revisión de identidad o de su modo de atención."}
              </p>
              <ul>
                {item.review.candidates.map((candidate) => (
                  <li key={candidate.conversation_id}>
                    <a href={`#/inbox/${candidate.conversation_id}`}>
                      {candidate.name || "Abrir ficha y conversación"}
                    </a>
                  </li>
                ))}
              </ul>
              {session.actions.includes("settings.channels.write") && ready && (
                <>
                  <label>
                    <input
                      type="checkbox"
                      checked={confirmed === item.id}
                      onChange={(e) =>
                        setConfirmed(e.target.checked ? item.id : "")
                      }
                    />
                    Revisé estas fichas y quiero recuperar únicamente este
                    mensaje recibido.
                  </label>
                  <Button
                    disabled={task.busy || confirmed !== item.id}
                    onClick={() =>
                      void task.run(async () => {
                        await call(
                          `channels/${item.account_id}/recover`,
                          "POST",
                          {
                            operation_id: crypto.randomUUID(),
                            resource_id: item.id,
                            row_version: item.row_version,
                            action: "reprocess_event",
                          },
                        );
                        setConfirmed("");
                        await data.reload();
                      }, "Entrada puesta en cola. La respuesta se comprueba en su conversación.")
                    }
                  >
                    Recuperar este mensaje
                  </Button>
                </>
              )}
            </article>
          );
        })}
      </div>
      <div className="institution-actions">
        <Button
          variant="quiet"
          disabled={!offset || task.busy}
          onClick={() => {
            setOffset(Math.max(0, offset - 25));
            setConfirmed("");
          }}
        >
          Anterior
        </Button>
        <span>Página {offset / 25 + 1}</span>
        <Button
          variant="quiet"
          disabled={!data.value?.has_more || task.busy}
          onClick={() => {
            setOffset(offset + 25);
            setConfirmed("");
          }}
        >
          Siguiente
        </Button>
      </div>
    </section>
  );
}
