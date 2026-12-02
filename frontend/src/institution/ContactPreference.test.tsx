import { render, screen } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { ContactPreference } from "./ContactPreference";

const mock = vi.hoisted(() => ({
  value: { no_contact: true, service_resumed: false },
  call: vi.fn(),
}));
vi.mock("./Settings", () => ({
  useResource: () => ({ value: mock.value }),
}));
vi.mock("./api", async (original) => ({
  ...(await original<typeof import("./api")>()),
  useInstitution: () => ({ session: { actions: [] }, call: mock.call }),
}));
beforeEach(() => {
  mock.value = { no_contact: true, service_resumed: false };
  mock.call.mockReset();
});

it("shows service resumption while preserving exclusion from campaigns and followups", () => {
  mock.value.service_resumed = true;
  render(<ContactPreference id="person" />);
  expect(
    screen.getByText(/Atención reabierta por una nueva consulta/),
  ).toBeInTheDocument();
  expect(screen.getByText("Sin campañas ni seguimientos")).toBeInTheDocument();
  expect(screen.queryByText("Registrar No contactar")).not.toBeInTheDocument();
  expect(mock.call).not.toHaveBeenCalled();
});

it("does not claim that service resumed just because the person is suppressed", () => {
  render(<ContactPreference id="person" />);
  expect(screen.queryByText(/Atención reabierta/)).not.toBeInTheDocument();
  expect(screen.getByText(/autorización independiente/)).toBeInTheDocument();
});

it("does not grant promotional consent when displaying an ordinary contact", () => {
  mock.value.no_contact = false;
  render(<ContactPreference id="person" />);
  expect(
    screen.getByText(/Cada campaña verifica por separado/),
  ).toBeInTheDocument();
  expect(mock.call).not.toHaveBeenCalled();
});
