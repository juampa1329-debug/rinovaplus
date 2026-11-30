import { useRef, useState } from "react";
import { Button, Notice } from "../shared/ui";
import { useInstitution, useTask } from "./api";
import { ResourceState, useResource } from "./Settings";

type State = { name: string; control_mode: string; fixture: null | { id: string; state: string; code: string } };

export function ContinuityPilot({ conversation }: { conversation: string }) {
  const [opened, setOpened] = useState(false);
  return opened ? <Pilot conversation={conversation} /> : (
    <Button variant="secondary" onClick={() => setOpened(true)}>Preparar ensayo de continuidad</Button>
  );
}

function Pilot({ conversation }: { conversation: string }) {
  const data = useResource<State>(`continuity-pilot/${conversation}`);
  const { call } = useInstitution();
  const task = useTask();
  const operation = useRef(crypto.randomUUID());
  const [phone, setPhone] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [feedback, setFeedback] = useState("");
  if (!data.value) return <ResourceState error={data.error} />;
  const active = data.value.fixture?.code === "continuity_pilot_simulated_uncertain";
  const human = data.value.control_mode === "human";

  async function run(action: "create" | "finish") {
    await task.run(async () => {
      await call(`continuity-pilot/${conversation}`, "POST", {
        operation_id: operation.current, action, confirmed,
        phone, fixture_id: action === "finish" ? data.value!.fixture!.id : null,
      });
      operation.current = crypto.randomUUID();
      setFeedback(action === "create"
        ? "Fallo simulado preparado sólo en este chat. Cero llamadas a WhatsApp. Espera al menos 60 segundos, activa IA en el Inbox y envía un mensaje nuevo desde el teléfono."
        : "Simulación finalizada. Su registro se conserva y no se reenviará. Los mensajes reales permanecen intactos.");
      await data.reload();
    });
  }

  return <section className="panel" aria-label="Ensayo de continuidad de un solo chat">
    <h3>Ensayo de continuidad · {data.value.name}</h3>
    <p>Se crea un registro nuevo, claramente simulado, sin enviarlo a WhatsApp ni modificar mensajes anteriores. Su contador de un intento es sintético: permite probar la misma guarda que un envío incierto. Las entradas, la IA y sus respuestas posteriores sí serán reales.</p>
    <p>Requiere Humano y el teléfono completo de este contacto. Ninguna otra conversación participa. Al terminar, vuelve a Humano y finaliza la simulación.</p>
    <label>Teléfono completo autorizado<input type="tel" value={phone} onChange={e => setPhone(e.target.value)} autoComplete="off" /></label>
    <label><input type="checkbox" checked={confirmed} onChange={e => setConfirmed(e.target.checked)} />Confirmo que usaré sólo este chat de prueba</label>
    {!human && <Notice>Activa Humano en el Inbox antes de preparar o finalizar el ensayo.</Notice>}
    {data.error && <Notice error>{data.error}</Notice>}
    {task.notices}
    {feedback && <Notice>{feedback}</Notice>}
    {active ? <>
      <p>Registro simulado sin confirmar preparado. No lo reenvíes.</p>
      <Button disabled={!human || !confirmed || !phone.trim() || task.busy} onClick={() => void run("finish")}>Finalizar simulación y conservar registro</Button>
    </> : <Button disabled={!human || !confirmed || !phone.trim() || task.busy} onClick={() => void run("create")}>Crear fallo simulado en este chat</Button>}
    <Button variant="quiet" disabled={task.busy} onClick={() => void data.reload()}>Actualizar estado del ensayo</Button>
  </section>;
}
