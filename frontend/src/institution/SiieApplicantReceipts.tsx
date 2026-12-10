import { useEffect, useEffectEvent, useRef, useState } from "react";
import { Button, Notice } from "../shared/ui";
import { useInstitution, useTask } from "./api";
import { SiieApplicantAutomation } from "./SiieApplicantAutomation";

type Row = {
  applicant_id: number;
  period_id: number;
  offer_id: number;
  event_id: string;
  crm_state?: string;
  intake_state?: string;
  reply_state?: string;
  code?: string;
};
type Page = {
  active: boolean;
  environment: "test" | "production" | null;
  test_active: boolean;
  token_configured: boolean;
  items: Row[];
  has_more: boolean;
};
type Detail = Row & {
  contact_id?: string;
  applicant_id: number;
  revision?: number;
  candidates?: { contact_id: string; name: string }[];
  data: Record<string, string | number | boolean | null>;
};
const base = "siie-registration/applicant-webhook";
const labels = {
  Id_Aspirante: "ID del aspirante",
  Id_DocAspirante: "Documento",
  TipoId: "Tipo de documento en SIIE",
  NombreAspirante: "Nombres",
  PrimerApellido: "Primer apellido",
  SegundoApellido: "Segundo apellido",
  Telefono: "Teléfono",
  Celular: "Celular",
  Mail: "Correo",
  Id_PrgOfrecido: "ID de la oferta",
  Cnfrmdo: "Confirmación en SIIE",
  Id_Periodo: "ID del período",
  Interna: "Origen interno en SIIE",
};

function reviewReason(code: string) {
  const labels: Record<string, string> = {
    siie_applicant_existing_contact_review:
      "Hay una ficha con el mismo teléfono; confirma si es la misma persona.",
    commercial_progress_requires_case_followup:
      "La persona tiene una consulta pendiente; revisa la respuesta y su campaña.",
    siie_applicant_existing_campaign_review:
      "Existe una campaña pausada o un envío incierto. Revisa esa campaña antes de continuar.",
    prospect_existing_channel_review_required:
      "La ficha ya tiene un canal vinculado. Revisa la cuenta y el teléfono antes de continuar.",
    prospect_existing_history_review_required:
      "La ficha tiene una conversación previa que debe revisarse antes de vincular un canal nuevo.",
    human_control: "La conversación está en atención humana.",
    contact_opted_out: "La persona solicitó no recibir mensajes.",
    siie_applicant_existing_consent_review:
      "El permiso anterior requiere revisión.",
    siie_applicant_program_template_required:
      "Falta aprobar la plantilla de información para este caso.",
  };
  return (
    labels[code] ||
    "Este caso requiere revisión antes de preparar otra respuesta."
  );
}

export function SiieApplicantReceipts({
  autoLoad = false,
}: {
  autoLoad?: boolean;
}) {
  const { call, session } = useInstitution();
  const task = useTask();
  const [view, setView] = useState<"all" | "review">("all");
  const sequence = useRef(0);
  const [page, setPage] = useState<Page | null>(null);
  const [offset, setOffset] = useState(0);
  const [detail, setDetail] = useState<Detail | null>(null);
  const [searchId, setSearchId] = useState("");
  const [filtered, setFiltered] = useState(false);
  const [identityReviewed, setIdentityReviewed] = useState(false);
  const canReadDetails = session.actions.includes("crm.write");
  const listPath = (next: number, id = "", mode = view) =>
    `${base}?offset=${next}${id ? `&applicant_id=${id}` : ""}${mode === "review" ? "&review_only=true" : ""}`;
  const read = (next: number, id = "", mode = view) => {
    const request = ++sequence.current;
    void task.run(async () => {
      setDetail(null);
      setIdentityReviewed(false);
      const result = await call<Page>(listPath(next, id, mode));
      if (request !== sequence.current) return;
      setPage(result);
      setFiltered(Boolean(id));
      setOffset(next);
    }, "");
  };
  const refreshDetail = async (id: number) => {
    setIdentityReviewed(false);
    const selected = await call<Detail>(`${base}/${id}`);
    const result = await call<Page>(listPath(offset, filtered ? searchId : ""));
    setPage(result);
    setDetail(selected);
  };
  const initialRead = useEffectEvent(() => read(0));
  useEffect(() => {
    if (autoLoad) initialRead();
  }, [autoLoad]);
  const open = (id: number) =>
    void task.run(async () => {
      setDetail(null);
      setIdentityReviewed(false);
      setDetail(await call<Detail>(`${base}/${id}`));
    }, "");
  return (
    <section aria-label="Recepción de aspirantes de SIIE">
      <header className="siie-registration-heading">
        <h4>
          Aspirantes recibidos · SIIE
          {page?.environment === "production"
            ? " Producción"
            : page?.test_active
              ? " Test"
              : ""}
        </h4>
        <Button variant="quiet" disabled={task.busy} onClick={() => read(0)}>
          Consultar aspirantes recibidos
        </Button>
      </header>
      {task.notices}
      <nav role="tablist" aria-label="Bandejas de aspirantes SIIE">
        {(["all", "review"] as const).map((mode) => (
          <Button
            key={mode}
            role="tab"
            aria-selected={view === mode}
            disabled={task.busy}
            onClick={() => {
              setView(mode);
              setSearchId("");
              read(0, "", mode);
            }}
          >
            {mode === "all"
              ? "Todos los recibidos"
              : "Coincidencias y seguimiento por revisar"}
          </Button>
        ))}
      </nav>
      {view === "review" && (
        <p>
          Revisa el nombre y el teléfono antes de fusionar. Se conserva la ficha
          existente y se comprueba su campaña antes de preparar otra respuesta.
        </p>
      )}
      <SiieApplicantAutomation />
      {page && !(page.active ?? page.test_active) && (
        <Notice>
          Configura un entorno de SIIE compatible para consultar los recibos.
        </Notice>
      )}
      {page && (page.active ?? page.test_active) && (
        <>
          <Notice>
            {page.token_configured
              ? `Recepción habilitada en ${page?.environment === "production" ? "Producción" : "Test"}.`
              : "Falta configurar el token del webhook de aspirantes."}
          </Notice>
          <form
            onSubmit={(event) => {
              event.preventDefault();
              read(0, searchId);
            }}
          >
            <label>
              ID del aspirante en SIIE
              <input
                value={searchId}
                inputMode="numeric"
                onChange={(event) => setSearchId(event.target.value)}
              />
            </label>
            <Button
              type="submit"
              disabled={
                task.busy ||
                !/^[1-9]\d{0,9}$/.test(searchId) ||
                Number(searchId) > 2147483647
              }
            >
              Buscar aspirante recibido
            </Button>
          </form>
          <div className="siie-registration-list">
            {page.items.map((row) => (
              <Button
                key={row.applicant_id}
                variant="secondary"
                disabled={!canReadDetails || task.busy}
                aria-pressed={detail?.applicant_id === row.applicant_id}
                onClick={() => open(row.applicant_id)}
              >
                <strong>Aspirante {row.applicant_id}</strong>
                <span>
                  Período {row.period_id} · Oferta {row.offer_id}
                </span>
                <small>Evento {row.event_id}</small>
                {row.crm_state && (
                  <small>
                    Ficha:{" "}
                    {row.crm_state === "created"
                      ? "Creada"
                      : row.crm_state === "linked"
                        ? "Ficha existente reutilizada"
                        : row.crm_state}
                  </small>
                )}
                {row.intake_state && (
                  <small>
                    Respuesta:{" "}
                    {row.reply_state === "existing_campaign"
                      ? "Conserva su campaña activa"
                      : row.intake_state === "completed"
                        ? "Preparada en campañas"
                        : row.intake_state === "review_required"
                          ? "Requiere revisión"
                          : "Pendiente"}
                  </small>
                )}
                {row.code && row.intake_state === "review_required" && (
                  <small>{reviewReason(row.code)}</small>
                )}
              </Button>
            ))}
            {!page.items.length && (
              <p>
                {filtered
                  ? "Sin recepción para ese ID."
                  : view === "review"
                    ? "No hay coincidencias ni seguimientos pendientes en esta página."
                    : "Sin aspirantes recibidos en esta página."}
              </p>
            )}
          </div>
          {(offset > 0 || page.has_more) && (
            <nav
              className="siie-registration-actions"
              aria-label="Páginas de aspirantes recibidos"
            >
              <Button
                variant="quiet"
                disabled={task.busy || offset === 0}
                onClick={() => read(offset - 25)}
              >
                Anteriores
              </Button>
              <Button
                variant="quiet"
                disabled={task.busy || !page.has_more}
                onClick={() => read(offset + 25)}
              >
                Más aspirantes
              </Button>
            </nav>
          )}
        </>
      )}
      {detail && (
        <section aria-label={`Detalle del aspirante ${detail.applicant_id}`}>
          <h5>Aspirante {detail.applicant_id}</h5>
          {!!detail.candidates?.length && (
            <fieldset aria-label="Revisión de ficha coincidente">
              <legend>Ficha existente con el mismo teléfono</legend>
              <p>
                Confirma el nombre y el teléfono del formulario. Al fusionar se
                conserva el nombre y el historial de la ficha existente. Si ya
                tiene una campaña activa, se conserva; de lo contrario se
                prepara la información del programa, sujeta al permiso y al
                control humano.
              </p>
              <label>
                <input
                  type="checkbox"
                  checked={identityReviewed}
                  onChange={(e) => setIdentityReviewed(e.target.checked)}
                />
                Confirmo que corresponde a la misma persona
              </label>
              {detail.candidates.map((candidate, index) => (
                <div key={candidate.contact_id}>
                  <span>{candidate.name}</span>
                  <Button
                    aria-label={`Fusionar con ficha existente ${index + 1}`}
                    disabled={task.busy || !identityReviewed}
                    onClick={() =>
                      void task.run(async () => {
                        await call(
                          `${base}/${detail.applicant_id}/link`,
                          "POST",
                          {
                            operation_id: crypto.randomUUID(),
                            revision: detail.revision,
                            reason:
                              "Nombre y teléfono revisados: reutilizar ficha y comprobar seguimiento",
                            reviewed: true,
                            prepare_followup: true,
                            contact_id: candidate.contact_id,
                          },
                        );
                        await refreshDetail(detail.applicant_id);
                      }, "Ficha fusionada; seguimiento comprobado")
                    }
                  >
                    Fusionar con ficha existente
                  </Button>
                </div>
              ))}
            </fieldset>
          )}
          {detail.contact_id && detail.intake_state === "review_required" && (
            <fieldset aria-label="Seguimiento de ficha existente">
              <legend>La ficha ya está vinculada</legend>
              <p>{reviewReason(detail.code || "")}</p>
              <p>
                Se conservará cualquier campaña activa. Una campaña pausada, una
                baja o un envío incierto requieren revisión.
              </p>
              <label>
                <input
                  type="checkbox"
                  checked={identityReviewed}
                  onChange={(e) => setIdentityReviewed(e.target.checked)}
                />
                Confirmo la solicitud de información y revisar el seguimiento
              </label>
              <Button
                disabled={task.busy || !identityReviewed}
                onClick={() =>
                  void task.run(async () => {
                    await call(
                      `${base}/${detail.applicant_id}/followup`,
                      "POST",
                      {
                        operation_id: crypto.randomUUID(),
                        revision: detail.revision,
                        reason:
                          "Solicitud de información revisada: comprobar campaña existente",
                        reviewed: true,
                      },
                    );
                    await refreshDetail(detail.applicant_id);
                  }, "Seguimiento comprobado")
                }
              >
                Comprobar y preparar seguimiento
              </Button>
            </fieldset>
          )}
          {detail.reply_state === "existing_campaign" && (
            <Notice>
              La persona conserva su campaña activa; no se ha creado otra.
            </Notice>
          )}
          <dl className="siie-webhook-checks">
            {Object.entries(labels).map(([key, label]) => (
              <div key={key}>
                <dt>{label}</dt>
                <dd>
                  {detail.data[key] == null || detail.data[key] === ""
                    ? "Sin dato"
                    : String(detail.data[key])}
                </dd>
              </div>
            ))}
          </dl>
        </section>
      )}
    </section>
  );
}
