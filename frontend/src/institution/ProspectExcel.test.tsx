import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ProspectExcel } from "./ProspectExcel";

const mock = vi.hoisted(() => ({ call: vi.fn() }));
vi.mock("./api", () => ({ useInstitution: () => ({ call: mock.call }) }));
const header = ["NOMBRE", "TELEFONO", "PROGRAMA", "OBSERVACIONES"];
const inspection = {
  targets: {
    name: "Nombre",
    phone: "Teléfono",
    program: "Programa de interés",
    notes: "Observaciones",
  },
  stages: ["Pendiente de calificación"],
  sheets: [
    {
      name: "SEGUIMIENTO WP",
      nonempty_rows: 500,
      last_row: 502,
      red_rows: [202],
      preview_rows: [{ number: 2, values: header }],
      red_row_previews: [{ number: 202, values: header }],
    },
  ],
};
describe("Excel to reviewed prospects", () => {
  beforeEach(() => mock.call.mockReset());
  it("maps from the red repeated header, resetting prior review without committing or sending", async () => {
    mock.call.mockResolvedValueOnce(inspection).mockResolvedValueOnce({
      version: "rinovaplus-prospects-v1",
      batch_id: "x",
      entries: [],
    });
    const reset = vi.fn(),
      loaded = vi.fn();
    render(<ProspectExcel busy={false} reset={reset} loaded={loaded} />);
    fireEvent.change(screen.getByLabelText("Archivo Excel (.xlsx o .xls)"), {
      target: { files: [new File(["sample"], "solicitudes.xlsx")] },
    });
    fireEvent.click(
      await screen.findByText("Usar desde la franja roja de la fila 202"),
    );
    expect(screen.getByLabelText("Primera fila de contactos")).toHaveValue(203);
    expect(screen.getByLabelText("Última fila de contactos")).toHaveValue(502);
    fireEvent.click(screen.getByText("Revisar filas seleccionadas"));
    await waitFor(() => expect(loaded).toHaveBeenCalledOnce());
    const mapped = mock.call.mock.calls.find(([path]) => path.endsWith("/map"));
    expect(mapped?.[2]).toMatchObject({
      sheet: "SEGUIMIENTO WP",
      first_row: 203,
      last_row: 502,
      columns: { name: 0, phone: 1, program: 2, notes: 3 },
    });
    expect(
      mock.call.mock.calls.some(([path]) =>
        /commit|consent|broadcast/.test(path),
      ),
    ).toBe(false);
    expect(reset).toHaveBeenCalled();
  });
  it("does not retain a mapped import after an invalid replacement file", async () => {
    const reset = vi.fn();
    render(<ProspectExcel busy={false} reset={reset} loaded={vi.fn()} />);
    fireEvent.change(screen.getByLabelText("Archivo Excel (.xlsx o .xls)"), {
      target: { files: [new File(["x"], "wrong.txt")] },
    });
    await screen.findByText("Selecciona un archivo .xlsx o .xls.");
    expect(reset).toHaveBeenCalledOnce();
    expect(mock.call).not.toHaveBeenCalled();
  });
});
