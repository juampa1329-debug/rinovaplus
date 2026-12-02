import { useState } from "react";
import { Button } from "../shared/ui";
import { useInstitution, useTask } from "./api";

type Identification = {
  type: string;
  number: string;
  type_status: "declared";
  number_status: "matched_siie";
};

export function SiieIdentification({ id }: { id: string }) {
  const { call } = useInstitution();
  const task = useTask();
  const [value, setValue] = useState<Identification | null | undefined>(
    undefined,
  );
  return (
    <section aria-label="Identificación vinculada con SIIE">
      <Button
        variant="secondary"
        disabled={task.busy}
        onClick={() =>
          void task.run(async () => {
            const result = await call<{
              identification: Identification | null;
            }>(
              `siie-registration/preicfes/automation/identification/${encodeURIComponent(id)}`,
            );
            setValue(result.identification);
          })
        }
      >
        Consultar identificación de SIIE
      </Button>
      {task.notices}
      {value && (
        <p>
          {value.type} {value.number} · Número cotejado con SIIE; tipo declarado
          por el contacto.
        </p>
      )}
      {value === null && (
        <p>Sin identificación corroborada vinculada a esta ficha.</p>
      )}
    </section>
  );
}
