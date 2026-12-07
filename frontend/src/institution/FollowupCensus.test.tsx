import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { FollowupCensus } from "./FollowupCensus";

const mock = vi.hoisted(() => ({ call: vi.fn() }));
vi.mock("./api", () => ({
  useInstitution: () => ({
    call: mock.call,
    session: { actions: ["crm.read", "campaigns.manage"] },
  }),
}));
vi.mock("./Settings", () => ({
  useResource: () => ({
    value: {
      accounts: [{ id: "target", name: "CBN 311", channel: "whatsapp" }],
    },
  }),
}));
vi.mock("./FollowupRoutes", () => ({ FollowupRoutes: () => null }));
vi.mock("./FollowupRecovery", () => ({ FollowupRecovery: () => null }));
const person = {
  identity_id: "route-1",
  contact_id: "person-1",
  name: "Caso sintético",
  account: "Origen",
  stage: "Seguimiento",
  interests: "Programa de ejemplo",
  label: "Esperando respuesta del contacto",
  group: "awaiting_reply",
  incoming_at: "2026-12-07T01:00:00Z",
  outgoing_at: "2026-12-07T02:00:00Z",
  incoming_quote: "Consulta",
  outgoing_quote: "Información de ejemplo",
  receipt_state: "read",
  outgoing_origin: "gemini_whatsapp",
  progress: {},
  milestone: { hours: 8, due_at: "2026-12-07T10:00:00Z" },
  target_reasons: ["target_route_missing", "target_consent_required"],
  target_ready: false,
  active_followups: [],
};
const page = (next: string | null) => ({
  items: [person],
  next_cursor: next,
  observed_at: "2026-12-07T18:00:00Z",
  read_only: true,
});
beforeEach(() => mock.call.mockReset());

it("scans every page without writes and does not count the same route twice", async () => {
  mock.call
    .mockResolvedValueOnce(page("next-route"))
    .mockResolvedValueOnce(page(null));
  render(<FollowupCensus />);
  fireEvent.click(
    screen.getByText("Revisión de todos los seguimientos WhatsApp"),
  );
  fireEvent.change(
    screen.getByLabelText("Cuenta de destino para revisar seguimientos"),
    { target: { value: "target" } },
  );
  fireEvent.click(screen.getByText("Revisar todas las conversaciones"));
  await screen.findByText(/Censo terminado para esta consulta/);
  expect(screen.getByRole("status")).toHaveTextContent(
    "1 rutas · 1 fichas distintas",
  );
  expect(mock.call).toHaveBeenCalledTimes(2);
  expect(
    mock.call.mock.calls.every(
      ([path, method]) =>
        path.startsWith("workspace/followup-census?") && method === undefined,
    ),
  ).toBe(true);
  expect(mock.call.mock.calls[1][0]).toContain("cursor=next-route");
  expect(screen.getByText("Sin ejecución abierta registrada.")).toBeVisible();
  expect(
    screen.getByText("Falta habilitación vigente en la cuenta de destino"),
  ).toBeVisible();
});

it("resumes at the last confirmed page after a failed read", async () => {
  mock.call
    .mockResolvedValueOnce(page("next-route"))
    .mockRejectedValueOnce(new Error("Lectura interrumpida"))
    .mockResolvedValueOnce(page(null));
  render(<FollowupCensus />);
  fireEvent.click(
    screen.getByText("Revisión de todos los seguimientos WhatsApp"),
  );
  fireEvent.change(
    screen.getByLabelText("Cuenta de destino para revisar seguimientos"),
    { target: { value: "target" } },
  );
  fireEvent.click(screen.getByText("Revisar todas las conversaciones"));
  await screen.findByText("Lectura interrumpida");
  expect(screen.getByRole("status")).toHaveTextContent("Revisión parcial");
  fireEvent.click(screen.getByText("Continuar revisión completa"));
  await screen.findByText(/Censo terminado para esta consulta/);
  expect(mock.call.mock.calls[2][0]).toContain("cursor=next-route");
});

it("stops a nonadvancing cursor without claiming a complete census", async () => {
  mock.call.mockResolvedValue(page("same-route"));
  render(<FollowupCensus />);
  fireEvent.click(
    screen.getByText("Revisión de todos los seguimientos WhatsApp"),
  );
  fireEvent.change(
    screen.getByLabelText("Cuenta de destino para revisar seguimientos"),
    { target: { value: "target" } },
  );
  fireEvent.click(screen.getByText("Revisar todas las conversaciones"));
  await screen.findByText(/El listado no avanzó/);
  await waitFor(() => expect(mock.call).toHaveBeenCalledTimes(2));
  expect(screen.getByRole("status")).toHaveTextContent("Revisión parcial");
});
