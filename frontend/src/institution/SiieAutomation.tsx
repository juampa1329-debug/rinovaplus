import { useState } from "react";
import { Button } from "../shared/ui";
import type { SiieEnvironment } from "../shared/siieEnvironment";
import { useInstitution, useTask } from "./api";

type Policy = {
  environment: SiieEnvironment;
  revision: number;
  enabled: boolean;
  initial_vouchers?: boolean;
  document_identity_enabled?: boolean;
  application_vouchers_enabled?: boolean;
};
type Job = { id: string; state: string; event_id?: string; code?: string };
type DocumentLookup = {
  items: {
    type: string;
    state: "found" | "not_found" | "review";
    idInscripcion?: number;
    event_id?: string | null;
  }[];
  requires_review: boolean;
};
const prefix = "siie-registration/preicfes/automation";
const labels: Record<string, string> = {
  pending: "Pendiente de preparar",
  running: "Verificando en SIIE",
  waiting_chat: "Esperando el primer mensaje de WhatsApp",
  waiting_message: "Esperando un mensaje nuevo para continuar por WhatsApp",
  identity_requested: "Esperando documento en WhatsApp",
  identity_mismatch: "Documento por verificar",
  retry: "Reintentando consulta segura",
  ready: "Opciones de pago en cola",
  completed: "Opciones de pago entregadas",
  review_required: "Requiere revisión de Admisiones",
};

export function SiieAutomation({
  environment,
  event,
  conversation = "",
}: {
  environment?: SiieEnvironment | null;
  event: string;
  conversation?: string;
}) {
  const { call, session } = useInstitution();
  const task = useTask();
  const [policy, setPolicy] = useState<Policy | null>(null);
  const [enabled, setEnabled] = useState(false);
  const [initialVouchers, setInitialVouchers] = useState(false);
  const [reviewed, setReviewed] = useState(false);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [registration, setRegistration] = useState("");
  const [amount, setAmount] = useState("");
  const [reviewedCase, setReviewedCase] = useState<string | null>(null);
  const [reviewedResume, setReviewedResume] = useState<string | null>(null);
  const [offer, setOffer] = useState("");
  const [period, setPeriod] = useState("");
  const lookupKey = JSON.stringify([environment?.fingerprint, conversation, offer, period]);
  const [lookup, setLookup] = useState<{ key: string; result: DocumentLookup } | null>(null);
  const lookupResult = lookup?.key === lookupKey ? lookup.result : null;
  const resumeKey = JSON.stringify([
    environment?.fingerprint,
    event,
    conversation,
  ]);
  const caseKey = JSON.stringify([
    environment?.fingerprint,
    event,
    conversation,
    registration,
    amount,
  ]);
  const production =
    environment &&
    new URL(environment.base_url).pathname.toLowerCase() === "/siiewebplus/";
  const permitted = session.actions.includes("settings.webhooks.write");
  const current =
    !!environment &&
    policy?.environment.fingerprint === environment.fingerprint;
  const refresh = async () => {
    const [value, list] = await Promise.all([
      call<Policy>(`${prefix}/policy`),
      call<{ items: Job[] }>(`${prefix}/events`),
    ]);
    setPolicy(value);
    setEnabled(value.enabled);
    setInitialVouchers(value.initial_vouchers === true);
    setReviewed(false);
    setJobs(list.items);
  };
  return (
    <fieldset aria-label="Preparación automática de PRE-ICFES">
      <legend>Preparación automática de PRE-ICFES</legend>
      <p>
        La política se guarda sólo para el entorno mostrado. Test y Producción
        tienen autorizaciones independientes.
      </p>
      <p>
        Desde un evento nuevo, verifica la inscripción, solicita el documento al
        remitente de WhatsApp y prepara el vínculo. La elección financiada
        entrega el volante del abono; contado entrega la cuota única. La
        pasarela permanece apagada.
      </p>
      {task.notices}
      <Button
        variant="secondary"
        disabled={task.busy || !environment}
        onClick={() => void task.run(refresh)}
      >
        Consultar automatización y pendientes
      </Button>
      {current && permitted && policy?.document_identity_enabled && (
        <details>
          <summary>Buscar inscripción por documento del chat</summary>
          <p>Consulta los documentos declarados en el chat para la oferta y el período indicados.</p>
          <label>
            ID de oferta en SIIE
            <input type="number" min="1" step="1" value={offer} onChange={(e) => setOffer(e.target.value)} />
          </label>
          <label>
            ID de período en SIIE
            <input type="number" min="1" step="1" value={period} onChange={(e) => setPeriod(e.target.value)} />
          </label>
          <Button
            variant="secondary"
            disabled={task.busy || !conversation.trim() || !/^[1-9]\d*$/.test(offer) || !/^[1-9]\d*$/.test(period)}
            onClick={() => void task.run(async () => {
              setLookup(null);
              const result = await call<DocumentLookup>(`${prefix}/document-lookup`, "POST", {
                environment,
                conversation_id: conversation.trim(),
                id_oferta: Number(offer),
                id_periodo: Number(period),
              });
              setLookup({ key: lookupKey, result });
            })}
          >
            Consultar documentos en SIIE
          </Button>
          {lookupResult && (
            <div aria-live="polite">
              {lookupResult.requires_review && <p>Hay varias coincidencias. Revisa la inscripción antes de continuar.</p>}
              <ul>
                {lookupResult.items.map((item, index) => (
                  <li key={`${item.type}-${index}`}>
                    {item.type} · {item.state === "found"
                      ? `Inscripción ${item.idInscripcion} · ${policy.application_vouchers_enabled ? "Verificada por documento" : item.event_id ? "Evento " + item.event_id : "La ruta de vínculo requiere el evento original"}`
                      : item.state === "review" ? "Requiere revisión" : "Sin coincidencia"}
                  </li>
                ))}
              </ul>
              {policy.application_vouchers_enabled &&
                !lookupResult.requires_review &&
                lookupResult.items.filter((item) => item.state === "found").length === 1 && (
                  <Button
                    variant="secondary"
                    disabled={task.busy}
                    onClick={() => void task.run(async () => {
                      await call(`${prefix}/resume-document`, "POST", {
                        environment,
                        conversation_id: conversation.trim(),
                        id_oferta: Number(offer),
                        id_periodo: Number(period),
                      });
                      setLookup(null);
                      await refresh();
                    })}
                  >
                    Continuar por documento desde este chat
                  </Button>
                )}
              {policy.application_vouchers_enabled &&
                !lookupResult.requires_review &&
                lookupResult.items.filter((item) => item.state === "found").length === 1 && (
                  <Button
                    variant="secondary"
                    disabled={task.busy}
                    onClick={() => void task.run(async () => {
                      await call(`${prefix}/resume-plan-choice`, "POST", {
                        environment,
                        conversation_id: conversation.trim(),
                      });
                    }, "Elección puesta en cola. Comprueba en el Inbox si la IA envió el volante.")}
                  >
                    Retomar la elección de plan enviada en este chat
                  </Button>
                )}
            </div>
          )}
        </details>
      )}
      {production && permitted && (
        <details>
          <summary>Autorizar sólo un abono financiado</summary>
          <p>
            Usa el recibo y el chat indicados arriba. RinovaPlus cotejará la
            declaración reciente del documento, el remitente y la inscripción de
            Producción. Si la ficha conserva un documento verificado de Test,
            registrará su sustitución en auditoría. El permiso dura dos horas y
            cubre el vínculo, el plan financiado elegido por WhatsApp y un
            volante por el importe aprobado.
          </p>
          <label>
            Inscripción en SIIE
            <input
              type="number"
              min="1"
              step="1"
              value={registration}
              onChange={(e) => setRegistration(e.target.value)}
            />
          </label>
          <label>
            Abono exacto en pesos
            <input
              type="number"
              min="1"
              step="1"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
            />
          </label>
          <label>
            <input
              type="checkbox"
              checked={reviewedCase === caseKey}
              onChange={(e) =>
                setReviewedCase(e.target.checked ? caseKey : null)
              }
            />{" "}
            Confirmo la revisión de identidad y autorizo este único trámite.
          </label>
          <Button
            disabled={
              task.busy ||
              reviewedCase !== caseKey ||
              !event.trim() ||
              !conversation.trim() ||
              !/^[1-9]\d*$/.test(registration) ||
              !/^[1-9]\d*$/.test(amount)
            }
            onClick={() =>
              void task.run(async () => {
                await call(`${prefix}/case-review`, "POST", {
                  event_id: event.trim(),
                  conversation_id: conversation.trim(),
                  environment,
                  registration_id: Number(registration),
                  amount_cop: Number(amount),
                  reviewed: true,
                });
                setReviewedCase(null);
                await refresh();
              })
            }
          >
            Preparar sólo esta inscripción
          </Button>
        </details>
      )}
      {policy && (
        <>
          <p>
            Origen: {policy.environment.base_url} · Política guardada:{" "}
            {policy.enabled ? "Habilitada" : "Desactivada"}
          </p>
          {production && (
            <p>
              Emisión automática del primer volante:{" "}
              {policy.initial_vouchers ? "Habilitada" : "Desactivada"}
            </p>
          )}
          <label>
            <input
              type="checkbox"
              checked={enabled}
              disabled={!permitted || !current || task.busy}
              onChange={(e) => {
                setEnabled(e.target.checked);
                if (!e.target.checked) setInitialVouchers(false);
                setReviewed(false);
              }}
            />{" "}
            Preparar automáticamente las inscripciones nuevas de PRE-ICFES
          </label>
          {production && (
            <label>
              <input
                type="checkbox"
                checked={enabled && initialVouchers}
                disabled={!permitted || !current || !enabled || task.busy}
                onChange={(e) => {
                  setInitialVouchers(e.target.checked);
                  setReviewed(false);
                }}
              />{" "}
              Emitir el primer volante de PRE-ICFES en Producción según la
              elección verificada por WhatsApp
            </label>
          )}
          <label>
            <input
              type="checkbox"
              checked={reviewed}
              disabled={!permitted || !current || task.busy}
              onChange={(e) => setReviewed(e.target.checked)}
            />{" "}
            He revisado el entorno y autorizo este alcance. Se respetan la
            verificación de identidad, el modo Humano y No contactar.
          </label>
          <Button
            disabled={
              !permitted ||
              !current ||
              !reviewed ||
              task.busy ||
              (enabled === policy.enabled &&
                initialVouchers === (policy.initial_vouchers === true))
            }
            onClick={() =>
              void task.run(async () => {
                await call(`${prefix}/policy`, "POST", {
                  revision: policy.revision,
                  environment,
                  enabled,
                  reviewed: true,
                  ...(production
                    ? { initial_vouchers: enabled && initialVouchers }
                    : {}),
                });
                await refresh();
              })
            }
          >
            Guardar política de automatización
          </Button>
          <p>
            Para continuar un recibo anterior, coloca su referencia en «Evento
            recibido de SIIE». Esta acción incorpora sólo ese recibo; conserva
            los trabajos y las operaciones que ya existan.
          </p>
          <Button
            variant="secondary"
            disabled={
              !permitted ||
              !current ||
              !policy.enabled ||
              !reviewed ||
              !event ||
              task.busy
            }
            onClick={() =>
              void task.run(async () => {
                await call(`${prefix}/events`, "POST", {
                  event_id: event,
                  environment,
                  reviewed: true,
                });
                await refresh();
              })
            }
          >
            Continuar automáticamente el recibo seleccionado
          </Button>
          {permitted &&
            current &&
            policy.enabled &&
            event.trim() &&
            conversation.trim() && (
              <details>
                <summary>Retomar verificación desde este chat</summary>
                <p>
                  Usa el recibo de SIIE y la conversación de WhatsApp indicados
                  arriba. Si el documento ya enviado coincide, la IA pedirá
                  confirmar el tipo en ese chat.
                </p>
                <label>
                  <input
                    type="checkbox"
                    checked={reviewedResume === resumeKey}
                    onChange={(e) =>
                      setReviewedResume(e.target.checked ? resumeKey : null)
                    }
                  />{" "}
                  Revisé el recibo y la conversación para retomar la
                  verificación.
                </label>
                <Button
                  variant="secondary"
                  disabled={task.busy || reviewedResume !== resumeKey}
                  onClick={() =>
                    void task.run(async () => {
                      await call(`${prefix}/resume-verification`, "POST", {
                        event_id: event.trim(),
                        conversation_id: conversation.trim(),
                        environment,
                        reviewed: true,
                      });
                      setReviewedResume(null);
                      await refresh();
                    }, "Verificación en preparación. Comprueba el mensaje de la IA en el Inbox.")
                  }
                >
                  Poner verificación en cola
                </Button>
              </details>
            )}
          <ul aria-label="Trámites de preparación automática">
            {jobs.map((job) => (
              <li key={job.id}>
                {labels[job.state] ?? "Estado por revisar"} ·{" "}
                {job.event_id ?? job.id}
                {job.code && " · Revisar el diagnóstico del trámite"}
              </li>
            ))}
          </ul>
        </>
      )}
    </fieldset>
  );
}
