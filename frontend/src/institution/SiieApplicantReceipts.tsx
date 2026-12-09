import { useEffect, useEffectEvent, useState } from "react";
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
type Detail = {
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

export function SiieApplicantReceipts({
  autoLoad = false,
}: {
  autoLoad?: boolean;
}) {
  const { call, session } = useInstitution();
  const task = useTask();
  const [page, setPage] = useState<Page | null>(null);
  const [offset, setOffset] = useState(0);
  const [detail, setDetail] = useState<Detail | null>(null);
  const [searchId, setSearchId] = useState("");
  const [filtered, setFiltered] = useState(false);
  const [identityReviewed, setIdentityReviewed] = useState(false);
  const canReadDetails = session.actions.includes("crm.write");
  const read = (next: number, id = "") =>
    void task.run(async () => {
      setDetail(null);
      setPage(
        await call<Page>(
          `${base}?offset=${next}${id ? `&applicant_id=${id}` : ""}`,
        ),
      );
      setFiltered(Boolean(id));
      setOffset(next);
    }, "");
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
                      ? "Creada o vinculada"
                      : row.crm_state}
                  </small>
                )}
                {row.intake_state && (
                  <small>
                    Respuesta:{" "}
                    {row.intake_state === "completed"
                      ? "Preparada en campañas"
                      : row.intake_state === "review_required"
                        ? "Requiere revisión"
                        : "Pendiente"}
                  </small>
                )}
                {row.code && <small>{row.code}</small>}
              </Button>
            ))}
            {!page.items.length && (
              <p>
                {filtered
                  ? "Sin recepción para ese ID."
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
                Vincula solo si confirmaste que es la misma persona. Se conserva
                su nombre y su historial; no se vuelve a crear en SIIE.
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
                    aria-label={`Vincular ficha coincidente ${index + 1}`}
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
                              "Identidad confirmada por el titular: reutilizar ficha coincidente",
                            reviewed: true,
                            contact_id: candidate.contact_id,
                          },
                        );
                        setIdentityReviewed(false);
                        setDetail(
                          await call<Detail>(`${base}/${detail.applicant_id}`),
                        );
                      }, "Ficha existente vinculada")
                    }
                  >
                    Vincular a esta ficha
                  </Button>
                </div>
              ))}
            </fieldset>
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
