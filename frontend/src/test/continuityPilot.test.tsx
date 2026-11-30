import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { ContinuityPilot } from "../institution/ContinuityPilot";

const mock = vi.hoisted(() => ({ call: vi.fn(), reload: vi.fn(), value: { name: "Prueba", control_mode: "human", fixture: null as null | { id: string; state: string; code: string } } }));
vi.mock("../institution/Settings", () => ({ useResource: () => ({ value: mock.value, reload: mock.reload, error: "" }), ResourceState: () => null }));
vi.mock("../institution/api", () => ({ useInstitution: () => ({ call: mock.call }), useTask: () => ({ busy: false, notices: null, run: (fn: () => Promise<void>) => fn() }) }));
beforeEach(() => { mock.call.mockReset().mockResolvedValue({ saved: true }); mock.reload.mockReset().mockResolvedValue(mock.value); mock.value.control_mode = "human"; mock.value.fixture = null; });

it("creates nothing on mount and requires the phone, explicit review and a human-controlled target", async () => {
  render(<ContinuityPilot conversation="selected-only" />);
  expect(mock.call).not.toHaveBeenCalled();
  fireEvent.click(screen.getByText("Preparar ensayo de continuidad"));
  const button = screen.getByText("Crear fallo simulado en este chat");
  expect(button).toBeDisabled();
  fireEvent.change(screen.getByLabelText("Teléfono completo autorizado"), { target: { value: "3000000044" } });
  expect(button).toBeDisabled();
  fireEvent.click(screen.getByLabelText("Confirmo que usaré sólo este chat de prueba"));
  fireEvent.click(button);
  await waitFor(() => expect(mock.call).toHaveBeenCalledTimes(1));
  expect(mock.call).toHaveBeenCalledWith("continuity-pilot/selected-only", "POST", expect.objectContaining({ action: "create", confirmed: true, phone: "3000000044", fixture_id: null }));
  expect(await screen.findByText(/Cero llamadas a WhatsApp/)).toBeInTheDocument();
});

it("cannot prepare a fixture while AI controls the conversation", () => {
  mock.value.control_mode = "ai";
  render(<ContinuityPilot conversation="selected-only" />);
  fireEvent.click(screen.getByText("Preparar ensayo de continuidad"));
  expect(screen.getByText("Crear fallo simulado en este chat")).toBeDisabled();
  expect(screen.getByText(/Activa Humano en el Inbox/)).toBeInTheDocument();
  expect(mock.call).not.toHaveBeenCalled();
});

it("finishes only the displayed simulated fixture with a new explicit action", async () => {
  mock.value.fixture = { id: "fixture-only", state: "uncertain", code: "continuity_pilot_simulated_uncertain" };
  render(<ContinuityPilot conversation="selected-only" />);
  fireEvent.click(screen.getByText("Preparar ensayo de continuidad"));
  expect(screen.queryByText("Crear fallo simulado en este chat")).not.toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Teléfono completo autorizado"), { target: { value: "3000000044" } });
  fireEvent.click(screen.getByLabelText("Confirmo que usaré sólo este chat de prueba"));
  fireEvent.click(screen.getByText("Finalizar simulación y conservar registro"));
  await waitFor(() => expect(mock.call).toHaveBeenCalledWith("continuity-pilot/selected-only", "POST", expect.objectContaining({ action: "finish", fixture_id: "fixture-only" })));
});
