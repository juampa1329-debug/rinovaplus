import { useRef, useState } from "react";
import { Button, Field, Notice } from "../shared/ui";
import { institutionHeaders } from "../shared/institutionSession";
import { siieHeaders, type SiieEnvironment } from "../shared/siieEnvironment";
import { useInstitution, useTask } from "./api";
import { SiieAutomation } from "./SiieAutomation";

type Installment = {
  installmentId: number;
  concept: string;
  dueDate: string;
  amountCop: number;
};
type Option = {
  planId: number;
  mode: string;
  quoteRevisionId: string;
  amountCop: number;
  expiresAtUtc: string;
  installments: Omit<Installment, "installmentId">[];
};
type Flow = {
  id: string;
  revision: number;
  state: string;
  environment: SiieEnvironment;
  environment_current: boolean;
  binding_expired?: boolean;
  writes_enabled: boolean;
  agent_enabled?: boolean;
  pending?: string;
  registration?: {
    studentName: string;
    programName: string;
    periodLabel: string;
  };
  binding?: {
    bindingId: string;
    expiresAtUtc: string;
    conversationId?: string;
  };
  plans?: { options: Option[] };
  plan_readiness?: {
    state: "ready" | "configuration_required";
    can_assign: boolean | null;
    requires_configuration: boolean | null;
    reported_options: number | null;
    financed_options: number | null;
    cash_options: number | null;
  };
  assignment?: { plan: { installments: Installment[] } };
  order?: { orderId: string };
  payment?: { state: string };
};
const prefix = "siie-registration/preicfes";
type ChoiceMessage = {
  id: string;
  body: string;
  direction: string;
  createdAt: string;
};
type SavedOperation = {
  operation_id: string;
  kind: "binding" | "assign" | "order";
  state: "confirmed" | "rejected" | "uncertain";
  http_status: number | null;
  code: string | null;
  reviewable?: boolean;
};
type ExistingOrder = {
  order: {
    orderId: string;
    idVolante: number;
    amountCop: number;
    pdf: { version: string };
  };
  revision: number;
  pending_unchanged: boolean;
};
const money = (value: number) =>
  new Intl.NumberFormat("es-CO").format(value) + " pesos";

export function SiiePreicfes({
  environment,
  editable,
}: {
  environment?: SiieEnvironment | null;
  editable: boolean;
}) {
  const { call } = useInstitution();
  const task = useTask();
  const [event, setEvent] = useState("");
  const [conversation, setConversation] = useState("");
  const [resume, setResume] = useState("");
  const [work, setWork] = useState<Flow | null>(null);
  const [saved, setSaved] = useState<
    { id: string; state: string; base_url?: string }[]
  >([]);
  const [reviewed, setReviewed] = useState(false);
  const [option, setOption] = useState("");
  const [choice, setChoice] = useState("");
  const [choiceMessages, setChoiceMessages] = useState<ChoiceMessage[]>([]);
  const [operations, setOperations] = useState<SavedOperation[]>([]);
  const [operationPage, setOperationPage] = useState(0);
  const [moreOperations, setMoreOperations] = useState(false);
  const [orderLookup, setOrderLookup] = useState("");
  const [installment, setInstallment] = useState("");
  const [existingId, setExistingId] = useState("");
  const [existingVoucher, setExistingVoucher] = useState("");
  const [existingOrder, setExistingOrder] = useState<
    (ExistingOrder & { path: string }) | null
  >(null);
  const retained = useRef<{ signature: string; id: string } | null>(null);
  const load = async (id: string) => {
    const value = await call<Flow>(`${prefix}/${id}`);
    if (value.id !== work?.id) {
      setChoice("");
      setChoiceMessages([]);
      setOperations([]);
      setOperationPage(0);
      setMoreOperations(false);
      setOrderLookup("");
      setExistingId("");
      setExistingVoucher("");
      setExistingOrder(null);
    }
    setWork(value);
    return value;
  };
  const mutation = async (kind: "binding" | "assign" | "order") => {
    if (!work || !reviewed) return;
    setOrderLookup("");
    const chosen = work.plans?.options.find(
      (v) => `${v.planId}:${v.mode}:${v.quoteRevisionId}` === option,
    );
    const fields = {
      revision: work.revision,
      reviewed: true,
      ...(kind === "assign" && chosen
        ? {
            plan_id: chosen.planId,
            mode: chosen.mode,
            quote_revision_id: chosen.quoteRevisionId,
            choice_message_id: choice,
          }
        : {}),
      ...(kind === "order" ? { installment_id: Number(installment) } : {}),
    };
    const signature = JSON.stringify([work.id, kind, fields]);
    if (retained.current?.signature !== signature)
      retained.current = { signature, id: crypto.randomUUID() };
    await call(`${prefix}/${work.id}/${kind}`, "POST", {
      ...fields,
      operation_id: retained.current.id,
    });
    setReviewed(false);
    await load(work.id);
  };
  const download = async () => {
    if (!work) return;
    const response = await fetch(`/api/institution/${prefix}/${work.id}/pdf`, {
      headers: {
        "X-CRM-Local": "1",
        ...institutionHeaders(),
        ...siieHeaders(prefix),
      },
      credentials: "same-origin",
      cache: "no-store",
      signal: AbortSignal.timeout(45000),
      redirect: "error",
    });
    if (
      !response.ok ||
      !response.headers.get("Content-Type")?.startsWith("application/pdf")
    )
      throw new Error(
        "SIIE no confirmó un PDF válido para este vínculo y orden. Conserva el trabajo para revisión.",
      );
    const url = URL.createObjectURL(await response.blob());
    const link = document.createElement("a");
    link.href = url;
    link.download = "volante-preicfes.pdf";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  const cannotWrite =
    task.busy ||
    !editable ||
    !reviewed ||
    !work?.environment_current ||
    !work?.writes_enabled;
  const blocked = cannotWrite || !!work?.pending;
  const renewExpired = work?.binding_expired === true;
  return (
    <section
      className="institution-card"
      aria-label="Plan y volante de PRE-ICFES"
    >
      <h3>PRE-ICFES · Plan y volante</h3>
      <p>
        Pasarela desactivada. Cada escritura requiere revisión; emitir un
        volante no acredita pago ni matrícula.
      </p>
      {task.notices}
      <p>
        Entorno:{" "}
        {environment?.base_url ?? "Consulta primero la conexión de SIIE"}
      </p>
      <div className="form-grid">
        <Field
          label="Evento recibido de SIIE"
          id="siie-finance-event"
          value={event}
          onChange={(e) => setEvent(e.target.value)}
        />
        <Field
          label="Conversación WhatsApp verificada"
          id="siie-finance-conversation"
          value={conversation}
          onChange={(e) => setConversation(e.target.value)}
        />
        <Field
          label="Trabajo guardado para consultar"
          id="siie-finance-resume"
          value={resume}
          onChange={(e) => setResume(e.target.value)}
        />
      </div>
      <SiieAutomation
        environment={environment}
        event={event}
        conversation={conversation}
      />
      <label>
        <input
          type="checkbox"
          checked={reviewed}
          onChange={(e) => setReviewed(e.target.checked)}
        />{" "}
        He revisado el contexto y la acción. Para asignar un plan, confirmo la
        elección expresa del aspirante y su mensaje de origen.
      </label>
      <div className="button-row">
        <Button
          disabled={
            task.busy ||
            !editable ||
            !environment ||
            !reviewed ||
            !event ||
            !conversation
          }
          onClick={() =>
            void task.run(async () => {
              setWork(
                await call<Flow>(`${prefix}/prepare`, "POST", {
                  event_id: event,
                  conversation_id: conversation,
                  environment,
                  reviewed: true,
                }),
              );
              setReviewed(false);
            })
          }
        >
          Corroborar inscripción
        </Button>
        <Button
          variant="secondary"
          disabled={task.busy || !editable || !resume}
          onClick={() =>
            void task.run(async () => {
              await load(resume);
            })
          }
        >
          Consultar trabajo
        </Button>
      </div>
      <Button
        variant="quiet"
        disabled={task.busy || !editable}
        onClick={() =>
          void task.run(async () =>
            setSaved((await call<{ items: typeof saved }>(prefix)).items),
          )
        }
      >
        Ver trabajos guardados
      </Button>
      {saved.map((item) => (
        <p key={item.id}>
          <Button
            variant="quiet"
            disabled={task.busy}
            onClick={() =>
              void task.run(async () => {
                await load(item.id);
              })
            }
          >
            {item.id} · {item.state}
          </Button>{" "}
          {item.base_url}
        </p>
      ))}
      {work && (
        <>
          <p>
            Trabajo: <code>{work.id}</code> · {work.state}
          </p>
          <p>
            {work.registration?.studentName} · {work.registration?.programName}{" "}
            · {work.registration?.periodLabel}
          </p>
          <p>Origen del trabajo: {work.environment.base_url}</p>
          <p>
            Gestión automática por IA:{" "}
            {work.agent_enabled
              ? "Habilitada para este trámite y chat"
              : "Desactivada"}
          </p>
          <Button
            variant="secondary"
            disabled={
              task.busy ||
              !editable ||
              !reviewed ||
              !work.environment_current ||
              !work.binding
            }
            onClick={() =>
              void task.run(async () => {
                setWork(
                  await call<Flow>(`${prefix}/${work.id}/automation`, "POST", {
                    revision: work.revision,
                    enabled: !work.agent_enabled,
                    reviewed: true,
                  }),
                );
                setReviewed(false);
              })
            }
          >
            {work.agent_enabled
              ? "Desactivar gestión del trámite por IA"
              : "Habilitar gestión del trámite por IA"}
          </Button>
          <p>
            La IA usa únicamente esta inscripción corroborada y su vínculo
            WhatsApp. Solicita una elección expresa del plan y envía el PDF
            validado por la cola del Inbox. Humano y No contactar detienen la
            automatización. Las escrituras en SIIE conservan su interruptor
            independiente.
          </p>
          <Button
            variant="quiet"
            disabled={task.busy || !editable}
            onClick={() =>
              void task.run(async () => {
                const page = await call<{
                  items: SavedOperation[];
                  has_more: boolean;
                }>(`${prefix}/${work.id}/operations`);
                setOperations(page.items);
                setOperationPage(0);
                setMoreOperations(page.has_more);
              })
            }
          >
            Ver operaciones guardadas del trámite
          </Button>
          {operations.map((item) => (
            <p key={item.operation_id}>
              {
                {
                  binding: "Vínculo WhatsApp",
                  assign: "Asignación del plan",
                  order: "Emisión del volante",
                }[item.kind]
              }{" "}
              ·{" "}
              {
                {
                  confirmed: "Confirmada",
                  rejected: "Rechazada",
                  uncertain: "Resultado por conciliar",
                }[item.state]
              }{" "}
              ·{" "}
              {item.http_status === null
                ? "Sin respuesta HTTP confirmada"
                : `HTTP ${item.http_status}`}
              . Referencia: <code>{item.operation_id}</code>
              {item.code && <> · {item.code}</>}
              {item.kind === "order" && item.state === "rejected" && (
                <Button
                  variant="quiet"
                  disabled={
                    task.busy ||
                    !editable ||
                    !work.environment_current ||
                    !work.binding ||
                    work.binding_expired ||
                    !!work.pending ||
                    item.reviewable === false ||
                    (!!work.order && item.reviewable !== true)
                  }
                  onClick={() =>
                    void task.run(async () => {
                      const result = await call<{
                        work: Flow;
                        lookup: { state: string };
                      }>(
                        `${prefix}/${work.id}/operations/${item.operation_id}/review`,
                        "POST",
                      );
                      setWork(result.work);
                      setOrderLookup(
                        result.lookup.state === "confirmed"
                          ? "SIIE confirmó la orden original. Ya puedes descargar su PDF sin emitir otra."
                          : "SIIE no encontró la operación original. Esto no acredita un volante ni autoriza una emisión automática; revisa el resultado antes de otra solicitud.",
                      );
                    })
                  }
                >
                  Consultar resultado original en SIIE
                </Button>
              )}
            </p>
          ))}
          {orderLookup && <Notice>{orderLookup}</Notice>}
          {moreOperations && (
            <Button
              variant="quiet"
              disabled={task.busy}
              onClick={() =>
                void task.run(async () => {
                  const offset = operationPage + 25;
                  const page = await call<{
                    items: SavedOperation[];
                    has_more: boolean;
                  }>(`${prefix}/${work.id}/operations?offset=${offset}`);
                  setOperations((old) => [...old, ...page.items]);
                  setOperationPage(offset);
                  setMoreOperations(page.has_more);
                })
              }
            >
              Buscar operaciones anteriores de este trámite
            </Button>
          )}
          {work.plan_readiness?.state === "configuration_required" && (
            <Notice>
              SIIE requiere revisar su configuración de planes. No se ha
              seleccionado ninguna modalidad.
              <dl>
                <dt>Autoriza asignar</dt>
                <dd>
                  {work.plan_readiness.can_assign === null
                    ? "No informado como booleano"
                    : work.plan_readiness.can_assign
                      ? "Sí"
                      : "No"}
                </dd>
                <dt>Requiere configuración</dt>
                <dd>
                  {work.plan_readiness.requires_configuration === null
                    ? "No informado como booleano"
                    : work.plan_readiness.requires_configuration
                      ? "Sí"
                      : "No"}
                </dd>
                <dt>
                  Opciones mencionadas por SIIE, aún sin validar para asignación
                </dt>
                <dd>
                  Financiadas:{" "}
                  {work.plan_readiness.financed_options ?? "sin dato válido"}.{" "}
                  De contado:{" "}
                  {work.plan_readiness.cash_options ?? "sin dato válido"}.
                </dd>
              </dl>
            </Notice>
          )}
          {!work.environment_current && (
            <Notice>
              Este trabajo pertenece a otro entorno. Se conserva sin reenviar;
              no reutilices sus identificadores en el entorno actual.
            </Notice>
          )}
          {!work.writes_enabled && (
            <Notice>
              Escrituras desactivadas. Habilítalas sólo durante la prueba
              revisada y vuelve a desactivarlas al terminar.
            </Notice>
          )}
          {work.pending && (
            <Notice>
              Operación pendiente: {work.pending}. Consulta su resultado antes
              de realizar otra escritura.
            </Notice>
          )}
          <div className="button-row">
            <Button
              disabled={cannotWrite || (!!work.pending && !renewExpired)}
              onClick={() => void task.run(() => mutation("binding"))}
            >
              Crear o renovar vínculo
            </Button>
            <Button
              variant="secondary"
              disabled={task.busy || !work.environment_current || !work.binding}
              onClick={() =>
                void task.run(async () => {
                  try {
                    setWork(await call<Flow>(`${prefix}/${work.id}/plans`));
                  } catch (error) {
                    await load(work.id);
                    throw error;
                  } finally {
                    setOption("");
                    setReviewed(false);
                  }
                })
              }
            >
              Consultar planes
            </Button>
            <Button
              variant="secondary"
              disabled={task.busy || !work.environment_current || !work.pending}
              onClick={() =>
                void task.run(async () => {
                  setWork(
                    await call<Flow>(`${prefix}/${work.id}/reconcile`, "POST"),
                  );
                })
              }
            >
              Consultar operación pendiente
            </Button>
          </div>
          {work.plans && (
            <>
              <div className="field">
                <label htmlFor="siie-finance-option">
                  Plan elegido por el aspirante
                </label>
                <select
                  id="siie-finance-option"
                  value={option}
                  onChange={(e) => {
                    setOption(e.target.value);
                    setReviewed(false);
                  }}
                >
                  <option value="">Selecciona una opción</option>
                  {work.plans.options.map((v) => (
                    <option
                      key={`${v.planId}:${v.mode}:${v.quoteRevisionId}`}
                      value={`${v.planId}:${v.mode}:${v.quoteRevisionId}`}
                    >
                      {v.mode} · Plan {v.planId} · {money(v.amountCop)}
                    </option>
                  ))}
                </select>
              </div>
              {work.plans.options
                .filter(
                  (v) =>
                    `${v.planId}:${v.mode}:${v.quoteRevisionId}` === option,
                )
                .map((v) => (
                  <div key={option}>
                    <p>
                      Cotización vigente hasta{" "}
                      {new Date(v.expiresAtUtc).toLocaleString("es-CO")}
                    </p>
                    <ul>
                      {v.installments.map((item, i) => (
                        <li key={i}>
                          {item.concept}: {money(item.amountCop)} ·{" "}
                          {item.dueDate}
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              <Button
                variant="secondary"
                disabled={
                  task.busy ||
                  !editable ||
                  !work.environment_current ||
                  !work.binding?.conversationId
                }
                onClick={() =>
                  void task.run(async () => {
                    const page = await call<{ items: ChoiceMessage[] }>(
                      `workspace/conversations/${work.binding!.conversationId}/messages`,
                    );
                    setChoiceMessages(
                      page.items
                        .filter(
                          (v) => v.direction === "incoming" && v.body.trim(),
                        )
                        .sort((a, b) => b.createdAt.localeCompare(a.createdAt))
                        .slice(0, 25),
                    );
                  })
                }
              >
                Ver mensajes de elección del chat
              </Button>
              {choiceMessages.length > 0 && (
                <div className="field">
                  <label htmlFor="siie-finance-choice-message">
                    Mensaje recibido que confirma el plan
                  </label>
                  <select
                    id="siie-finance-choice-message"
                    value={
                      choiceMessages.some((v) => v.id === choice) ? choice : ""
                    }
                    onChange={(e) => {
                      setChoice(e.target.value);
                      setReviewed(false);
                    }}
                  >
                    <option value="">
                      Selecciona después de revisar el mensaje
                    </option>
                    {choiceMessages.map((v) => (
                      <option key={v.id} value={v.id}>
                        {new Date(v.createdAt).toLocaleString("es-CO")} ·{" "}
                        {v.body.slice(0, 180)}
                      </option>
                    ))}
                  </select>
                  {choiceMessages.find((v) => v.id === choice) && (
                    <blockquote>
                      {choiceMessages.find((v) => v.id === choice)!.body}
                    </blockquote>
                  )}
                </div>
              )}
              <Field
                label="ID del mensaje de elección expresa"
                id="siie-finance-choice"
                value={choice}
                onChange={(e) => setChoice(e.target.value)}
              />
              <Button
                disabled={blocked || !option || !choice}
                onClick={() => void task.run(() => mutation("assign"))}
              >
                Asignar plan confirmado
              </Button>
            </>
          )}
          {work.assignment && (
            <>
              <div className="field">
                <label htmlFor="siie-finance-installment">
                  Cuota para el volante
                </label>
                <select
                  id="siie-finance-installment"
                  value={installment}
                  onChange={(e) => {
                    setInstallment(e.target.value);
                    setReviewed(false);
                    setExistingOrder(null);
                  }}
                >
                  <option value="">Selecciona una cuota asignada</option>
                  {work.assignment.plan.installments.map((v) => (
                    <option key={v.installmentId} value={v.installmentId}>
                      {v.concept} · {money(v.amountCop)} · {v.dueDate}
                    </option>
                  ))}
                </select>
              </div>
              <Button
                disabled={blocked || !installment}
                onClick={() => void task.run(() => mutation("order"))}
              >
                Generar volante de esa cuota
              </Button>
              <details>
                <summary>Consultar un volante ya emitido por SIIE</summary>
                {work.binding_expired && (
                  <Notice>
                    El vínculo de WhatsApp venció. Renuévalo antes de consultar
                    o descargar el volante existente.
                  </Notice>
                )}
                <p>
                  Esta consulta no genera otro volante ni resuelve por sí sola
                  una emisión pendiente. Usa la misma inscripción, vínculo y
                  cuota seleccionada.
                </p>
                <Field
                  label="OrderId del volante existente"
                  id="siie-existing-order"
                  value={existingId}
                  onChange={(e) => {
                    setExistingId(e.target.value);
                    setExistingOrder(null);
                  }}
                />
                <Field
                  label="Número del volante esperado"
                  id="siie-existing-voucher"
                  type="number"
                  value={existingVoucher}
                  onChange={(e) => {
                    setExistingVoucher(e.target.value);
                    setExistingOrder(null);
                  }}
                />
                <Button
                  variant="secondary"
                  disabled={
                    task.busy ||
                    !editable ||
                    !reviewed ||
                    !work.environment_current ||
                    !work.binding ||
                    work.binding_expired ||
                    !installment ||
                    !existingId ||
                    !existingVoucher
                  }
                  onClick={() =>
                    void task.run(async () => {
                      setExistingOrder(null);
                      const query = new URLSearchParams({
                        revision: String(work.revision),
                        installment_id: installment,
                        voucher_id: existingVoucher,
                      });
                      const path = `${prefix}/${work.id}/existing-orders/${encodeURIComponent(existingId)}?${query}`;
                      const result = await call<ExistingOrder>(path);
                      setExistingOrder({ ...result, path });
                    })
                  }
                >
                  Consultar orden existente en SIIE
                </Button>
                {existingOrder && (
                  <>
                    <p>
                      Volante {existingOrder.order.idVolante} ·{" "}
                      {money(existingOrder.order.amountCop)} · validado para
                      esta cuota.
                    </p>
                    {existingOrder.pending_unchanged && (
                      <Notice>
                        La emisión original sigue pendiente de conciliación.
                        Esta consulta no la reintenta.
                      </Notice>
                    )}
                    <Button
                      variant="secondary"
                      disabled={
                        task.busy ||
                        !editable ||
                        !reviewed ||
                        !work.environment_current ||
                        work.binding_expired ||
                        existingOrder.pending_unchanged
                      }
                      onClick={() =>
                        void task.run(async () => {
                          setWork(
                            await call<Flow>(
                              `${prefix}/${work.id}/existing-orders/${existingOrder.order.orderId}/review`,
                              "POST",
                              {
                                revision: existingOrder.revision,
                                reviewed: true,
                                installment_id: Number(installment),
                                voucher_id: existingOrder.order.idVolante,
                              },
                            ),
                          );
                          setExistingOrder(null);
                          setReviewed(false);
                        })
                      }
                    >
                      Usar este volante existente como cuota actual
                    </Button>
                    <p>
                      Requiere revisión administrativa y pago confirmado de la
                      cuota anterior. No emite otro volante ni cambia la
                      asignación; conserva el diario original.
                    </p>
                    <Button
                      disabled={
                        task.busy ||
                        !editable ||
                        !work.environment_current ||
                        work.binding_expired
                      }
                      onClick={() =>
                        void task.run(async () => {
                          const response = await fetch(
                            `/api/institution/${existingOrder.path}&pdf_version=${encodeURIComponent(existingOrder.order.pdf.version)}`,
                            {
                              headers: {
                                "X-CRM-Local": "1",
                                ...institutionHeaders(),
                                ...siieHeaders(prefix),
                              },
                              credentials: "same-origin",
                              cache: "no-store",
                              signal: AbortSignal.timeout(45000),
                              redirect: "error",
                            },
                          );
                          if (
                            !response.ok ||
                            !response.headers
                              .get("Content-Type")
                              ?.startsWith("application/pdf")
                          )
                            throw new Error(
                              "SIIE no confirmó el PDF de esa orden con el vínculo vigente. Conserva la referencia para revisión.",
                            );
                          const url = URL.createObjectURL(
                            await response.blob(),
                          );
                          const link = document.createElement("a");
                          link.href = url;
                          link.download = "volante-preicfes-test.pdf";
                          link.click();
                          setTimeout(() => URL.revokeObjectURL(url), 1000);
                        })
                      }
                    >
                      Descargar PDF del volante existente
                    </Button>
                  </>
                )}
              </details>
            </>
          )}
          {work.order && (
            <div className="button-row">
              <Button
                disabled={task.busy || !work.environment_current}
                onClick={() => void task.run(download)}
              >
                Descargar PDF validado
              </Button>
              <Button
                variant="secondary"
                disabled={task.busy || !work.environment_current}
                onClick={() =>
                  void task.run(async () =>
                    setWork(await call<Flow>(`${prefix}/${work.id}/payment`)),
                  )
                }
              >
                Consultar estado de pago
              </Button>
              {work.payment && (
                <p>Estado informado por SIIE: {work.payment.state}</p>
              )}
            </div>
          )}
        </>
      )}
    </section>
  );
}
