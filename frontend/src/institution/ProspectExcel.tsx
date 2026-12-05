import { useState } from "react";
import { Button, Field, Notice, SelectField } from "../shared/ui";
import { useInstitution } from "./api";

export type ProspectEntry = {
  ref: string;
  name: string;
  review: string[];
  [key: string]: unknown;
};
export type ProspectBundle = {
  version: string;
  batch_id: string;
  entries: ProspectEntry[];
};
type Row = { number: number; values: string[] };
type Sheet = {
  name: string;
  nonempty_rows: number;
  last_row: number;
  red_rows: number[];
  preview_rows: Row[];
  red_row_previews: Row[];
};
type Inspection = {
  sheets: Sheet[];
  targets: Record<string, string>;
  stages: string[];
};
const normalize = (s: string) =>
  s
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim()
    .toLowerCase();
const aliases: Record<string, string[]> = {
  name: ["nombre", "nombres", "nombre completo"],
  phone: ["telefono", "celular", "movil", "whatsapp"],
  email: ["correo", "email", "correo electronico"],
  program: ["programa", "programa de interes", "carrera"],
  stage: ["estado", "estado de origen"],
  notes: ["observaciones", "notas"],
  advisor: ["asesor"],
  channel: ["canal"],
};
function suggestedColumns(row?: Row) {
  const found: Record<string, number> = {};
  row?.values.forEach((s, i) => {
    const key = Object.keys(aliases).find((k) =>
      aliases[k].includes(normalize(s)),
    );
    if (key && !(key in found)) found[key] = i;
  });
  return found;
}
export function ProspectExcel({
  busy,
  reset,
  loaded,
  reading,
}: {
  busy: boolean;
  reset: () => void;
  loaded: (bundle: ProspectBundle) => void;
  reading?: (value: boolean) => void;
}) {
  const { call } = useInstitution();
  const [file, setFile] = useState<{
    filename: string;
    content_base64: string;
  } | null>(null);
  const [inspection, setInspection] = useState<Inspection | null>(null);
  const [sheetName, setSheetName] = useState("");
  const [header, setHeader] = useState(1);
  const [first, setFirst] = useState(2);
  const [last, setLast] = useState(2);
  const [columns, setColumns] = useState<Record<string, number>>({});
  const [program, setProgram] = useState("");
  const [stage, setStage] = useState("Pendiente de calificación");
  const [working, setWorking] = useState(false);
  const [error, setError] = useState("");
  const sheet = inspection?.sheets.find((s) => s.name === sheetName);
  const rows = [
    ...(sheet?.preview_rows || []),
    ...(sheet?.red_row_previews || []),
  ];
  const heading = rows.find((r) => r.number === header);
  const disabled = busy || working;
  const selectHeader = (s: Sheet, number: number) => {
    reset();
    const row = [...s.preview_rows, ...s.red_row_previews].find(
      (r) => r.number === number,
    );
    setHeader(number);
    setFirst(number + 1);
    setLast(s.last_row);
    setColumns(suggestedColumns(row));
  };
  const selectSheet = (s: Sheet) => {
    setSheetName(s.name);
    const row = s.preview_rows.find((r) => {
      const c = suggestedColumns(r);
      return c.name !== undefined && c.phone !== undefined;
    });
    selectHeader(s, row?.number || s.preview_rows[0]?.number || 1);
  };
  const upload = async (source?: File) => {
    reset();
    setFile(null);
    setInspection(null);
    setError("");
    if (!source) return;
    setWorking(true);
    reading?.(true);
    try {
      if (!/\.(xlsx|xls)$/i.test(source.name))
        throw Error("Selecciona un archivo .xlsx o .xls.");
      if (source.size > 5_000_000) throw Error("El Excel supera 5 MB.");
      const content_base64 = await new Promise<string>((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result).split(",")[1]);
        reader.onerror = () => reject(Error("No se pudo leer el archivo."));
        reader.readAsDataURL(source);
      });
      const value = { filename: source.name, content_base64 };
      const inspected = await call<Inspection>(
        "workspace/prospect-import/excel/inspect",
        "POST",
        value,
      );
      setFile(value);
      setInspection(inspected);
      const s = inspected.sheets.find((x) => x.nonempty_rows > 0);
      if (s) selectSheet(s);
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudo leer el Excel.");
    } finally {
      setWorking(false);
      reading?.(false);
    }
  };
  const map = async () => {
    if (!file || !sheet) return;
    setWorking(true);
    reading?.(true);
    setError("");
    reset();
    try {
      const bundle = await call<ProspectBundle>(
        "workspace/prospect-import/excel/map",
        "POST",
        {
          ...file,
          sheet: sheetName,
          first_row: first,
          last_row: last,
          columns,
          default_program: program,
          default_stage: stage,
        },
      );
      loaded(bundle);
    } catch (e) {
      setError(
        e instanceof Error ? e.message : "Revisa las columnas y el rango.",
      );
    } finally {
      setWorking(false);
      reading?.(false);
    }
  };
  return (
    <section aria-label="Importar desde Excel">
      <h3>1. Sube tu Excel</h3>
      <label htmlFor="prospect-excel-file">Archivo Excel (.xlsx o .xls)</label>
      <input
        id="prospect-excel-file"
        type="file"
        accept=".xlsx,.xls"
        disabled={disabled}
        onChange={(e) => void upload(e.target.files?.[0])}
      />
      {inspection && sheet && (
        <>
          <h3>2. Elige la hoja y las filas</h3>
          <SelectField
            id="prospect-excel-sheet"
            label="Hoja del Excel"
            value={sheetName}
            disabled={disabled}
            options={inspection.sheets.map((s) => ({
              value: s.name,
              label: `${s.name} · ${s.nonempty_rows} filas con datos`,
            }))}
            onChange={(e) => {
              const s = inspection.sheets.find(
                (x) => x.name === e.target.value,
              );
              if (s) selectSheet(s);
            }}
          />
          <Field
            id="prospect-excel-header"
            label="Fila de encabezados"
            type="number"
            min="1"
            max={sheet.last_row}
            value={header}
            disabled={disabled}
            onChange={(e) => selectHeader(sheet, Number(e.target.value))}
          />
          {sheet.red_rows.map((r) => (
            <Button
              key={r}
              variant="quiet"
              disabled={disabled}
              onClick={() => selectHeader(sheet, r)}
            >
              Usar desde la franja roja de la fila {r}
            </Button>
          ))}
          <p>
            La franja sirve como referencia. Los encabezados repetidos y las
            filas vacías no se crean como contactos.
          </p>
          <Field
            id="prospect-excel-first"
            label="Primera fila de contactos"
            type="number"
            min="1"
            max={sheet.last_row}
            value={first}
            disabled={disabled}
            onChange={(e) => {
              reset();
              setFirst(Number(e.target.value));
            }}
          />
          <Field
            id="prospect-excel-last"
            label="Última fila de contactos"
            type="number"
            min={first}
            max={sheet.last_row}
            value={last}
            disabled={disabled}
            onChange={(e) => {
              reset();
              setLast(Number(e.target.value));
            }}
          />
          <h3>3. Relaciona las columnas con la ficha</h3>
          <p>
            Relaciona las columnas de nombre y teléfono. Si una persona no tiene
            nombre, puede pasar con teléfono válido y recibirá un saludo general.
            El programa puede venir de una columna o indicarse para todo el
            grupo. Sólo se usan las columnas que elijas.
          </p>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))",
              gap: "0.75rem",
            }}
          >
            {Object.entries(inspection.targets).map(([key, label]) => (
              <SelectField
                key={key}
                id={`excel-map-${key}`}
                label={`Columna para ${label.toLowerCase()}`}
                disabled={disabled}
                value={String(columns[key] ?? "")}
                options={[
                  { value: "", label: "No usar columna" },
                  ...Array.from(
                    {
                      length: Math.max(
                        heading?.values.length || 0,
                        ...rows.map((r) => r.values.length),
                      ),
                    },
                    (_, i) => ({
                      value: String(i),
                      label: `${i + 1} · ${heading?.values[i] || "Sin encabezado"}`,
                    }),
                  ),
                ]}
                onChange={(e) => {
                  reset();
                  setColumns((current) => {
                    const value = { ...current };
                    if (e.target.value === "") delete value[key];
                    else value[key] = Number(e.target.value);
                    return value;
                  });
                }}
              />
            ))}
          </div>
          <Field
            id="prospect-excel-program"
            label="Programa cuando la celda esté vacía"
            value={program}
            disabled={disabled}
            onChange={(e) => {
              reset();
              setProgram(e.target.value);
            }}
          />
          <SelectField
            id="prospect-excel-stage"
            label="Estado cuando no venga indicado"
            options={inspection.stages}
            value={stage}
            disabled={disabled}
            onChange={(e) => {
              reset();
              setStage(e.target.value);
            }}
          />
          <Button
            disabled={
              disabled ||
              columns.name === undefined ||
              columns.phone === undefined ||
              (columns.program === undefined && !program.trim()) ||
              first > last
            }
            onClick={() => void map()}
          >
            Revisar filas seleccionadas
          </Button>
        </>
      )}
      {working && (
        <p role="status">
          Leyendo y preparando las filas. Aún no se crean fichas.
        </p>
      )}
      {error && <Notice error>{error}</Notice>}
    </section>
  );
}
