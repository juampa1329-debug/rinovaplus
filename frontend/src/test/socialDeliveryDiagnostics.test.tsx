import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { DiagnosticsWorkspace } from "../institution/DiagnosticsWorkspace";
import { useResource } from "../institution/Settings";

vi.mock("../institution/Settings", () => ({
  useResource: vi.fn(() => ({ value: { limit_per_section: 50, items: [{
    id: "fixture", section: "ai", action: "comment_auto_gemini", state: "failed",
    at: "2026-11-30T21:00:00Z", channel: "instagram", account: "Prueba",
    code: "instagram_business_agent_owns_thread",
    provider_error: { http_status: 400, provider_code: 100, provider_subcode: 2534037 },
    social_intent: "information", social_delivery: "private",
  }] }, reload: vi.fn() })),
  ResourceState: () => null,
}));
vi.mock("../institution/MissingReplies", () => ({ MissingReplies: () => <span>Recuperación de conversaciones</span> }));
vi.mock("../institution/ContinuityPilot", () => ({ ContinuityPilot: () => <span>Piloto WhatsApp</span> }));
afterEach(() => { window.location.hash = ""; vi.clearAllMocks(); });

it("loads exactly the selected comment and shows routing and fixed Meta codes without conversation actions", () => {
  window.location.hash = "#/settings/diagnostics?comment=chosen";
  render(<DiagnosticsWorkspace />);
  expect(useResource).toHaveBeenCalledWith("diagnostics?comment_id=chosen");
  expect(screen.getByRole("link", { name: "Volver al comentario" })).toHaveAttribute("href", "#/comments/chosen");
  expect(screen.queryByText("Recuperación de conversaciones")).not.toBeInTheDocument();
  expect(screen.queryByText("Piloto WhatsApp")).not.toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Meta mantiene el control de esta conversación" })).toBeInTheDocument();
  fireEvent.click(screen.getByText("Ver detalle técnico", { selector: "summary" }));
  expect(screen.getByText(/HTTP 400; código 100; subcódigo 2534037/)).toBeInTheDocument();
  expect(screen.getByText(/information · destino privado/)).toBeInTheDocument();
});

it("preserves conversation filtering if a pasted URL also contains a comment", () => {
  window.location.hash = "#/settings/diagnostics?conversation=chat&comment=other";
  render(<DiagnosticsWorkspace />);
  expect(useResource).toHaveBeenCalledWith("diagnostics?conversation_id=chat");
  expect(screen.queryByRole("link", { name: "Volver al comentario" })).not.toBeInTheDocument();
  expect(screen.getByText("Piloto WhatsApp")).toBeInTheDocument();
});
