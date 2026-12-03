import { useCallback, useEffect, useState } from "react";
import { Button, Field, Notice, SelectField } from "../shared/ui";
import { operationFailure, useInstitution, useTask } from "./api";

type Identification = {
  type: string;
  number: string;
  type_status: "declared";
  number_status: "matched_siie" | "declared";
};
type Response = { identification: Identification | null; revision: number };

export function SiieIdentification({
  id,
  canWrite = false,
}: {
  id: string;
  canWrite?: boolean;
}) {
  const { call } = useInstitution();
  const task = useTask();
  const [value, setValue] = useState<Response | null>(null);
  const [draft, setDraft] = useState({ type: "", number: "" });
  const [loadError, setLoadError] = useState("");
  const path = `siie-registration/preicfes/automation/identification/${encodeURIComponent(id)}`;
  const apply = useCallback((result: Response) => {
    setValue(result);
    setDraft({
      type: result.identification?.type ?? "",
      number: result.identification?.number ?? "",
    });
    setLoadError("");
  }, []);
  useEffect(() => {
    let active = true;
    void call<Response>(path)
      .then((result) => {
        if (active) apply(result);
      })
      .catch((error) => {
        if (active)
          setLoadError(
            operationFailure(error, "No se pudo consultar la identificación.")
              .message,
          );
      });
    return () => {
      active = false;
    };
  }, [call, path, apply]);
  const original = {
    type: value?.identification?.type ?? "",
    number: value?.identification?.number ?? "",
  };
  const dirty =
    draft.type !== original.type || draft.number !== original.number;
  return (
    <section aria-label="Identificación del contacto">
      <h3>Identificación</h3>
      <fieldset
        disabled={
          !canWrite || !value || !Number.isInteger(value.revision) || task.busy
        }
      >
        <SelectField
          id={`identification-type-${id}`}
          label="Tipo de identificación"
          value={draft.type}
          options={[
            { value: "", label: "Selecciona un tipo" },
            { value: "CC", label: "Cédula de ciudadanía" },
            { value: "TI", label: "Tarjeta de identidad" },
            { value: "CE", label: "Cédula de extranjería" },
            { value: "PASAPORTE", label: "Pasaporte" },
            { value: "PPT", label: "Permiso por protección temporal" },
            { value: "RC", label: "Registro civil" },
          ]}
          onChange={(event) => setDraft({ ...draft, type: event.target.value })}
        />
        <Field
          id={`identification-number-${id}`}
          label="Número de identificación"
          value={draft.number}
          maxLength={24}
          autoComplete="off"
          onChange={(event) =>
            setDraft({ ...draft, number: event.target.value })
          }
          onKeyDown={(event) => {
            if (event.key === "Enter") event.preventDefault();
          }}
        />
        <Button
          disabled={!dirty || task.busy || !draft.type || !draft.number.trim()}
          onClick={() =>
            void task.run(async () => {
              apply(
                await call<Response>(path, "PUT", {
                  revision: value?.revision,
                  ...draft,
                }),
              );
            }, "Identificación guardada.")
          }
        >
          Guardar identificación
        </Button>
      </fieldset>
      <Button
        variant="secondary"
        disabled={task.busy}
        onClick={() =>
          void task.run(async () => {
            apply(await call<Response>(path));
          }, "Identificación actualizada.")
        }
      >
        Actualizar identificación
      </Button>
      {loadError && <Notice error>{loadError}</Notice>}
      {task.notices}
      {value?.identification && (
        <p>
          {value.identification.number_status === "matched_siie"
            ? "Número cotejado con SIIE; tipo declarado por el contacto."
            : "Identificación declarada en CRM, pendiente de cotejar con SIIE."}
        </p>
      )}
      {value && !value.identification && <p>Sin identificación guardada.</p>}
      {!value && !loadError && <p>Consultando identificación…</p>}
    </section>
  );
}
