import { useEffect, useRef, useState } from "react";
import { Button, Notice } from "../shared/ui";
import type { Channel } from "./Channels";
import { ApiError, useInstitution, useTask } from "./api";
import {
  launchEmbeddedSignup,
  prepareEmbeddedSignup,
  type EmbeddedSettings,
} from "./whatsappEmbeddedSignup";

type Proof = { is_on_biz_app: boolean; platform_type: string; active: boolean };
type HistoryStatus = {
  requested: boolean;
  eligible: boolean;
  declined?: boolean;
  observed_progress?: number | null;
  counts: { kind: string; status: string; total: number }[];
};
type Prepared = { oauth_session_id: string; embedded_signup: EmbeddedSettings };

export function WhatsAppCoexistence({
  account,
  writable,
  onInspection,
  onAuthorized,
}: {
  account: Channel;
  writable: boolean;
  onInspection: (proof: Proof) => void;
  onAuthorized: (sessionId: string) => Promise<void>;
}) {
  const { call } = useInstitution(),
    task = useTask();
  const [proof, setProof] = useState<Proof | null>(null);
  const [prepared, setPrepared] = useState<Prepared | null>(null);
  const [launched, setLaunched] = useState(false);
  const [receipt, setReceipt] = useState("");
  const [history, setHistory] = useState<HistoryStatus | null>(null);
  const generation = useRef(0),
    cancel = useRef<(() => void) | undefined>(undefined);
  const phone = account.fields["meta:whatsapp_phone_number_id"];
  const waba = account.fields["meta:whatsapp_business_account_id"];
  useEffect(() => {
    const epoch = ++generation.current;
    return () => {
      generation.current = epoch + 1;
      cancel.current?.();
    };
  }, [account.id, phone, waba]);
  const inspect = () =>
    void task.run(async () => {
      const current = generation.current;
      const result = await call<{
        status: string;
        code?: string;
        result: { coexistence?: Proof };
      }>(`channels/${account.id}/actions/coexistence`, "POST", {
        operation_id: crypto.randomUUID(),
        row_version: account.row_version,
      });
      if (current !== generation.current) return;
      if (result.status !== "confirmed" || !result.result.coexistence)
        throw new ApiError(
          409,
          result.code || "whatsapp_coexistence_status_unknown",
        );
      setProof(result.result.coexistence);
      onInspection(result.result.coexistence);
    }, "");
  const sync = (kind: "contacts" | "history") =>
    void task.run(async () => {
      const current = generation.current;
      const result = await call<{
        status: string;
        code?: string;
        result: { request_id?: string };
      }>(`channels/${account.id}/actions/coexistence_${kind}`, "POST", {
        operation_id: crypto.randomUUID(),
        row_version: account.row_version,
      });
      if (current !== generation.current) return;
      if (result.status !== "confirmed")
        throw new ApiError(
          409,
          result.status === "uncertain"
            ? "provider_outcome_unknown"
            : result.code || "provider_operation_failed",
        );
      setReceipt(
        `Meta aceptó la solicitud de ${kind === "history" ? "historial" : "contactos"}. El procesamiento continúa por webhooks; esta aceptación no confirma que haya terminado.`,
      );
    }, "");
  return (
    <section aria-label="Coexistencia con WhatsApp Business">
      <h4>Conservar WhatsApp Business en el teléfono</h4>
      <p>
        Conecta este número a RinovaPlus mediante coexistencia y sigue usando la
        app. Cada número se autoriza por separado en Meta.
      </p>
      {task.notices}
      <Button
        variant="secondary"
        disabled={!writable || task.busy || launched || !phone}
        onClick={inspect}
      >
        Comprobar coexistencia
      </Button>
      {proof && (
        <Notice>
          {proof.active
            ? "Meta confirma coexistencia activa: WhatsApp Business y Cloud API funcionan con este número. No necesitas repetir el alta."
            : proof.is_on_biz_app
              ? "Meta reconoce el número en WhatsApp Business. Falta completar el alta de coexistencia para habilitar Cloud API."
              : "Meta no identifica este número como usuario de WhatsApp Business. Revisa el número antes de iniciar el alta."}
        </Notice>
      )}
      {!proof?.active && (
        <>
          <p>
            Necesitas una configuración de Facebook Login para empresas con
            WhatsApp Embedded Signup y acceso de proveedor autorizado por Meta.
            Guarda su ID en esta cuenta. Tener un token válido por sí solo no
            completa el alta.
          </p>
          <p>
            Meta pedirá confirmar la conexión en WhatsApp Business. Elige allí
            si compartes historial. Durante el alta se desvinculan los
            dispositivos vinculados y cambian funciones como las listas de
            difusión; revisa los avisos de Meta antes de confirmar.
          </p>
          <Button
            disabled={!writable || task.busy || launched || !phone || !waba}
            onClick={() =>
              void task.run(async () => {
                const current = generation.current;
                const result = await call<Prepared>(
                  `channels/${account.id}/oauth`,
                  "POST",
                  {
                    operation_id: crypto.randomUUID(),
                    flow: "whatsapp_coexistence",
                    scopes: [
                      "whatsapp_business_management",
                      "whatsapp_business_messaging",
                    ],
                  },
                );
                try {
                  await prepareEmbeddedSignup(result.embedded_signup);
                } catch (error) {
                  throw new ApiError(
                    409,
                    error instanceof Error
                      ? error.message
                      : "whatsapp_embedded_sdk_unavailable",
                  );
                }
                if (current === generation.current) setPrepared(result);
              }, "")
            }
          >
            Preparar coexistencia
          </Button>
          {prepared && (
            <Button
              disabled={!writable || task.busy || launched}
              onClick={() => {
                const current = generation.current;
                setLaunched(true);
                try {
                  cancel.current = launchEmbeddedSignup(
                    prepared.embedded_signup,
                    (code) => {
                      void task.run(async () => {
                        if (current !== generation.current) return;
                        try {
                          const result = await call<{ status: string }>(
                            `channels/oauth/${prepared.oauth_session_id}/embedded-complete`,
                            "POST",
                            {
                              state: prepared.embedded_signup.state,
                              code,
                            },
                          );
                          if (current !== generation.current) return;
                          if (result.status !== "assets_ready")
                            throw new ApiError(
                              409,
                              "whatsapp_coexistence_not_ready",
                            );
                          await onAuthorized(prepared.oauth_session_id);
                        } finally {
                          if (current === generation.current) {
                            setLaunched(false);
                            setPrepared(null);
                          }
                        }
                      }, "");
                    },
                    (reason) => {
                      if (current !== generation.current) return;
                      setLaunched(false);
                      setPrepared(null);
                      void task.run(async () => {
                        throw new ApiError(409, reason);
                      }, "");
                    },
                  );
                } catch {
                  setLaunched(false);
                  setPrepared(null);
                  void task.run(async () => {
                    throw new ApiError(
                      409,
                      "whatsapp_embedded_sdk_unavailable",
                    );
                  }, "");
                }
              }}
            >
              Conectar conservando la app
            </Button>
          )}
          {launched && (
            <Notice>
              Completa la autorización en Meta y la confirmación en WhatsApp
              Business. No registres ni elimines el número desde el flujo
              convencional.
            </Notice>
          )}
        </>
      )}
      {proof?.active && (
        <details>
          <summary>Sincronización inicial autorizada</summary>
          <p>
            Tras un alta nueva, solicita contactos e historial dentro de las
            primeras 24 horas y mantén abierta la app. Meta permite una
            solicitud de cada tipo por alta. RinovaPlus conserva las solicitudes
            inciertas y no las repite automáticamente.
          </p>
          <p>
            El historial depende de tu autorización en WhatsApp Business. Sus
            mensajes no activan la IA ni una ventana de respuesta. Los contactos
            recibidos quedan pendientes de revisión en Actividad y recuperación;
            no se borran personas del CRM.
          </p>
          <Button
            variant="secondary"
            disabled={!writable || task.busy}
            onClick={() => sync("contacts")}
          >
            Solicitar contactos autorizados
          </Button>
          <Button
            variant="secondary"
            disabled={!writable || task.busy}
            onClick={() => sync("history")}
          >
            Solicitar historial autorizado
          </Button>
        </details>
      )}
      <details>
        <summary>Progreso del historial de WhatsApp Business</summary>
        <p>
          Meta puede compartir hasta seis meses de conversaciones individuales.
          Los adjuntos dependen de las referencias que entregue Meta y de los
          límites de almacenamiento de RinovaPlus. Los grupos no se importan.
        </p>
        <Button
          variant="secondary"
          disabled={task.busy}
          onClick={() =>
            void task.run(async () => {
              const current = generation.current;
              const value = await call<HistoryStatus>(
                `channels/${account.id}/coexistence`,
              );
              if (current === generation.current) setHistory(value);
            }, "")
          }
        >
          Actualizar importación
        </Button>
        {history && (
          <Notice>
            {!history.requested
              ? "RinovaPlus todavía no ha solicitado el historial de este número."
              : history.declined
                ? "El propietario decidió no compartir el historial en WhatsApp Business. No se importarán mensajes sin esa autorización."
                : `Avance comunicado por Meta: ${history.observed_progress === null || history.observed_progress === undefined ? "todavía sin reporte" : `${history.observed_progress}%`}. ` +
                  `Mensajes incorporados: ${history.counts.filter((v) => ["wa_history_in", "wa_history_out"].includes(v.kind) && v.status === "processed").reduce((total, v) => total + v.total, 0)}. ` +
                  `Eventos pendientes: ${history.counts.filter((v) => v.status === "queued").reduce((total, v) => total + v.total, 0)}. ` +
                  `Eventos por revisar: ${history.counts.filter((v) => v.status === "quarantined").reduce((total, v) => total + v.total, 0)}.`}
            {!history.eligible &&
              " La sincronización inicial requiere un alta de coexistencia completada en RinovaPlus durante las últimas 24 horas."}
          </Notice>
        )}
      </details>
      {receipt && <Notice>{receipt}</Notice>}
    </section>
  );
}
