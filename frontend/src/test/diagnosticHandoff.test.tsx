import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { DiagnosticsWorkspace } from "../institution/DiagnosticsWorkspace";

vi.mock("../institution/Settings", () => ({
  useResource: () => ({
    value: {
      limit_per_section: 50,
      items: [
        { id: "handoff", section: "ai", action: "whatsapp_gemini_intro", state: "confirmed", code: "gemini_handoff", at: "2026-11-28T14:00:00Z", channel: "whatsapp", account: "Cuenta de prueba", handoff_task_created: true },
        { id: "completed", section: "ai", action: "whatsapp_gemini_intro", state: "confirmed", at: "2026-11-28T13:00:00Z", channel: "whatsapp", account: "Generación completada" },
      ],
    },
    reload: vi.fn(),
  }),
  ResourceState: () => null,
}));
vi.mock("../institution/MissingReplies", () => ({ MissingReplies: () => null }));

it("shows a confirmed handoff as unanswered human attention and retains it in incident filters", () => {
  render(<DiagnosticsWorkspace />);
  expect(screen.getByText("Derivado a Humano")).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "La IA derivó la consulta a atención humana" })).toBeInTheDocument();
  expect(screen.getByText(/Este turno no envió una respuesta al contacto/)).toBeInTheDocument();
  fireEvent.click(screen.getAllByText("Ver detalle técnico", { selector: "summary" })[0]);
  expect(screen.getByText(/Se creó una tarea prioritaria en CRM/)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("checkbox", { name: "Sólo incidencias" }));
  expect(screen.getByText("Cuenta de prueba")).toBeInTheDocument();
  expect(screen.queryByText("Generación completada")).not.toBeInTheDocument();
  fireEvent.change(screen.getByRole("combobox", { name: "Canal" }), { target: { value: "messenger" } });
  expect(screen.queryByText("Cuenta de prueba")).not.toBeInTheDocument();
});
