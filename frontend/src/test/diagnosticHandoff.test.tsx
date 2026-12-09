import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { DiagnosticsWorkspace } from "../institution/DiagnosticsWorkspace";

vi.mock("../institution/Settings", () => ({
  useResource: () => ({
    value: {
      limit_per_section: 50,
      items: [
        { id: "handoff", section: "ai", action: "whatsapp_gemini_intro", state: "confirmed", code: "gemini_handoff", at: "2026-11-28T14:00:00Z", channel: "whatsapp", account: "Cuenta de prueba", handoff_task_created: true, handoff_notice_queued: true },
        { id: "completed", section: "ai", action: "whatsapp_gemini_intro", state: "confirmed", at: "2026-11-28T13:00:00Z", channel: "whatsapp", account: "Generación completada" },
        { id: "review", section: "ai", action: "comment_auto_gemini", state: "confirmed", code: "comment_auto_review_required", at: "2026-11-28T12:00:00Z", channel: "facebook", account: "Comentario para revisión" },
      ],
    },
    reload: vi.fn(),
  }),
  ResourceState: () => null,
}));
vi.mock("../institution/MissingReplies", () => ({ MissingReplies: () => null }));

it("shows confirmed handoffs and comment reviews as unanswered attention and retains them in incident filters", () => {
  render(<DiagnosticsWorkspace />);
  expect(screen.getByText("Derivado a Humano")).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "La IA derivó la consulta a atención humana" })).toBeInTheDocument();
  expect(screen.getByText(/La conversación pasó a Humano/)).toBeInTheDocument();
  fireEvent.click(screen.getAllByText("Ver detalle técnico", { selector: "summary" })[0]);
  expect(screen.getByText(/Se creó una tarea prioritaria en CRM/)).toBeInTheDocument();
  expect(screen.getByText(/Se puso un aviso de derivación en cola/)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("checkbox", { name: "Sólo incidencias" }));
  expect(screen.getByText("Cuenta de prueba")).toBeInTheDocument();
  expect(screen.queryByText("Generación completada")).not.toBeInTheDocument();
  expect(screen.getByText("Comentario para revisión")).toBeInTheDocument();
  expect(screen.getByText("Requiere revisión")).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "La IA dejó el comentario para revisión" })).toBeInTheDocument();
  fireEvent.change(screen.getByRole("combobox", { name: "Canal" }), { target: { value: "messenger" } });
  expect(screen.queryByText("Cuenta de prueba")).not.toBeInTheDocument();
});
