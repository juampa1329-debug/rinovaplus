import { useState } from "react";
import { Button, Field, Notice } from "../shared/ui";
import { useInstitution, useTask } from "./api";

type Review = {
  items: {
    conversation_id: string;
    name: string;
    channel: string;
    account: string;
    mode: string;
    state: string;
    questions: { id: string; body: string; at: string }[];
    answers: { body: string; at: string; state: string; actor: string }[];
    history_truncated: boolean;
  }[];
  scanned: number;
  offset: number;
  has_more: boolean;
  since: string;
  until: string;
};
const local = (value: Date) =>
  new Date(value.getTime() - value.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 16);

export function PriceAudit() {
  const [opened, setOpened] = useState(false);
  return opened ? (
    <OpenPriceAudit />
  ) : (
    <Button variant="secondary" onClick={() => setOpened(true)}>
      Auditar consultas de precios
    </Button>
  );
}

function OpenPriceAudit() {
  const { call } = useInstitution();
  const task = useTask();
  const [since, setSince] = useState(() =>
    local(new Date(Date.now() - 24 * 60 * 60 * 1000)),
  );
  const [until, setUntil] = useState(() => local(new Date()));
  const [result, setResult] = useState<Review | null>(null);
  async function load(offset = 0) {
    const query = new URLSearchParams({
      since: new Date(since).toISOString(),
      until: new Date(until).toISOString(),
      offset: String(offset),
    });
    setResult(await call<Review>(`diagnostics/price-audit?${query}`));
  }
  return (
    <section aria-label="Auditoría de consultas de precios">
      <h3>Consultas de precios por período</h3>
      <p>
        Lectura administrativa, sin modelos ni envíos. Examina 25 conversaciones
        por página y hasta 40 mensajes por hilo. Las respuestas conservan su
        estado de envío; revisa los importes contra la ficha vigente.
      </p>
      <Field
        label="Precios desde"
        id="price-audit-since"
        type="datetime-local"
        value={since}
        onChange={(e) => {
          setSince(e.target.value);
          setResult(null);
        }}
      />
      <Field
        label="Precios hasta"
        id="price-audit-until"
        type="datetime-local"
        value={until}
        onChange={(e) => {
          setUntil(e.target.value);
          setResult(null);
        }}
      />
      <Button
        disabled={task.busy || !since || !until}
        onClick={() => void task.run(() => load())}
      >
        Revisar consultas del período
      </Button>
      {task.notices}
      {result && (
        <>
          <p>
            {result.scanned} conversaciones examinadas · {result.items.length}{" "}
            para revisar · página {result.offset / 25 + 1}
          </p>
          <ol>
            {result.items.map((v) => (
              <li key={v.conversation_id}>
                <h4>
                  {v.name} · {v.channel} · {v.account}
                </h4>
                <p>
                  {v.mode === "human" ? "Humano" : "IA"} · {v.state} ·{" "}
                  <a href={`#/inbox/${v.conversation_id}`}>
                    Abrir conversación
                  </a>
                </p>
                {v.history_truncated && (
                  <Notice>
                    El historial supera los 40 mensajes examinados. Abre el chat
                    para revisar el tramo anterior.
                  </Notice>
                )}
                <h5>Consultas recibidas</h5>
                {!v.questions.length && <p>Sin consulta financiera reconocida en este tramo; revisa el historial anterior.</p>}
                {v.questions.map((q) => (
                  <p key={q.id}>
                    <time>{new Date(q.at).toLocaleString("es-CO")}</time> ·{" "}
                    {q.body}
                  </p>
                ))}
                <h5>Respuestas posteriores</h5>
                {!v.answers.length && (
                  <p>No hay respuesta posterior en el tramo examinado.</p>
                )}
                {v.answers.map((a, i) => (
                  <p key={i}>
                    <time>{new Date(a.at).toLocaleString("es-CO")}</time> ·{" "}
                    {a.state} · {a.actor}: {a.body}
                  </p>
                ))}
              </li>
            ))}
          </ol>
          <Button
            variant="secondary"
            disabled={task.busy || result.offset === 0}
            onClick={() => void task.run(() => load(result.offset - 25))}
          >
            Página anterior de auditoría
          </Button>
          <Button
            variant="secondary"
            disabled={task.busy || !result.has_more}
            onClick={() => void task.run(() => load(result.offset + 25))}
          >
            Página siguiente de auditoría
          </Button>
        </>
      )}
    </section>
  );
}
