import { useState } from "react";
import { Button, Notice } from "../shared/ui";
import { useInstitution, useTask } from "./api";

type Preset = {
  id: string;
  revision: number;
  integration_id: string;
  name: string;
};
type Program = {
  program_id: number;
  name: string;
  suggested_campaign_id: string;
};
type Policy = {
  enabled: boolean;
  revision: number;
  environment: Record<string, string>;
  accounts: { id: string; name: string }[];
  programs: Program[];
  presets: Preset[];
  bindings: { program_id: number; campaign_id: string }[];
};
const path = "siie-registration/applicant-webhook/automation";

export function SiieApplicantAutomation() {
  const { call, session } = useInstitution();
  const task = useTask();
  const [policy, setPolicy] = useState<Policy | null>(null);
  const [selected, setSelected] = useState<Record<number, string>>({});
  const [account, setAccount] = useState("");
  const [reviewed, setReviewed] = useState(false);
  const [evidence, setEvidence] = useState("");
  const allowed = [
    "settings.webhooks.write",
    "campaigns.manage",
    "crm.write",
    "inbox.write",
  ].every((permission) => session.actions.includes(permission));
  const load = async () => {
    const value = await call<Policy>(path);
    setPolicy(value);
    setSelected(
      Object.fromEntries(
        value.programs.map((p) => [
          p.program_id,
          value.bindings.find((b) => b.program_id === p.program_id)
            ?.campaign_id || p.suggested_campaign_id,
        ]),
      ),
    );
    const savedAccount = value.presets.find(
      (preset) => preset.id === value.bindings[0]?.campaign_id,
    )?.integration_id;
    setAccount(savedAccount || value.accounts[0]?.id || "");
    setReviewed(false);
  };
  const save = async (enabled: boolean) => {
    if (!policy) return;
    const bindings = policy.programs.flatMap((p) => {
      const preset = policy.presets.find(
        (v) => v.id === selected[p.program_id] && v.integration_id === account,
      );
      return preset
        ? [
            {
              program_id: p.program_id,
              campaign_id: preset.id,
              campaign_revision: preset.revision,
            },
          ]
        : [];
    });
    await call(path, "POST", {
      operation_id: crypto.randomUUID(),
      revision: policy.revision,
      reason: enabled
        ? "Activación de fichas y respuesta por programa desde formularios SIIE"
        : "Pausa de recepción automática CRM",
      enabled,
      reviewed,
      form_permission_confirmed: reviewed,
      evidence,
      environment: policy.environment,
      bindings,
    });
    await load();
  };
  if (!allowed) return null;
  return (
    <fieldset aria-label="Fichas y respuesta desde formularios SIIE">
      <legend>Fichas y respuesta desde formularios SIIE</legend>
      <p>
        Crea la ficha y prepara una respuesta por programa. Revisa pendientes
        cada 30 segundos y conserva la cola, los límites y los horarios
        actuales.
      </p>
      {task.notices}
      <Button
        variant="secondary"
        disabled={task.busy}
        onClick={() => void task.run(load)}
      >
        Configurar fichas y respuesta automática
      </Button>
      {policy && (
        <>
          <Notice>
            {policy.enabled
              ? "Proceso automático activo."
              : "Proceso automático pausado."}
          </Notice>
          <p>
            Los recibos existentes también se procesan. Las coincidencias
            dudosas y los programas sin plantilla quedan para revisión.
          </p>
          <label>
            Cuenta para responder
            <select
              value={account}
              onChange={(e) => {
                setAccount(e.target.value);
                setReviewed(false);
              }}
            >
              {policy.accounts.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.name}
                </option>
              ))}
            </select>
          </label>
          <table>
            <thead>
              <tr>
                <th>Programa</th>
                <th>Plantilla y variables guardadas</th>
              </tr>
            </thead>
            <tbody>
              {policy.programs.map((p) => (
                <tr key={p.program_id}>
                  <td>{p.name}</td>
                  <td>
                    <select
                      aria-label={`Plantilla para ${p.name}`}
                      value={selected[p.program_id] || ""}
                      onChange={(e) => {
                        setSelected({
                          ...selected,
                          [p.program_id]: e.target.value,
                        });
                        setReviewed(false);
                      }}
                    >
                      <option value="">Pendiente de vincular plantilla</option>
                      {policy.presets
                        .filter((v) => v.integration_id === account)
                        .map((v) => (
                          <option key={v.id} value={v.id}>
                            {v.name}
                          </option>
                        ))}
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <label>
            Evidencia del permiso del formulario
            <textarea
              value={evidence}
              maxLength={800}
              onChange={(e) => {
                setEvidence(e.target.value);
                setReviewed(false);
              }}
            />
          </label>
          <label>
            <input
              type="checkbox"
              checked={reviewed}
              onChange={(e) => setReviewed(e.target.checked)}
            />
            Confirmo el permiso de contacto en los formularios, la revisión de
            campañas existentes y las plantillas por programa. Conservar las
            bajas y el control humano.
          </label>
          <Button
            disabled={task.busy || !reviewed || !evidence.trim() || !account}
            onClick={() =>
              void task.run(() => save(true), "Proceso automático activado")
            }
          >
            Activar fichas y respuestas
          </Button>
          {policy.enabled && (
            <Button
              variant="secondary"
              disabled={task.busy || !reviewed || !evidence.trim()}
              onClick={() =>
                void task.run(() => save(false), "Proceso automático pausado")
              }
            >
              Pausar fichas y respuestas
            </Button>
          )}
        </>
      )}
    </fieldset>
  );
}
