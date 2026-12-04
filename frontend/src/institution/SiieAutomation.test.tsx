import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { SiieAutomation } from "./SiieAutomation";
const mock = vi.hoisted(() => ({
  call: vi.fn(),
  actions: ["settings.webhooks.write"],
}));
vi.mock("./api", async (original) => ({
  ...(await original<typeof import("./api")>()),
  useInstitution: () => ({
    call: mock.call,
    session: { actions: mock.actions },
  }),
}));
const environment = {
  base_url: "https://siie.example.test/SIIEWebPlusTest/",
  fingerprint: "a".repeat(64),
};
const prefix = "siie-registration/preicfes/automation";
beforeEach(() => {
  mock.call.mockReset();
  mock.actions = ["settings.webhooks.write"];
});

it("does not enable, adopt, issue or even query on mounting", () => {
  render(<SiieAutomation environment={environment} event="fixture-event" />);
  expect(mock.call).not.toHaveBeenCalled();
  expect(
    screen.queryByRole("button", {
      name: "Guardar política de automatización",
    }),
  ).not.toBeInTheDocument();
});

it("shows a normal waiting state before the new WhatsApp chat, without enabling or adopting anything", async () => {
  mock.call.mockImplementation(async (path) =>
    path.endsWith("/policy")
      ? { environment, revision: 2, enabled: true }
      : {
          items: [
            { id: "fixture-one", state: "waiting_chat" },
            { id: "fixture-two", state: "waiting_message" },
          ],
        },
  );
  render(<SiieAutomation environment={environment} event="" />);
  fireEvent.click(
    screen.getByRole("button", {
      name: "Consultar automatización y pendientes",
    }),
  );
  expect(
    await screen.findByText(/Esperando el primer mensaje de WhatsApp/),
  ).toBeInTheDocument();
  expect(
    screen.getByText(/Esperando un mensaje nuevo para continuar por WhatsApp/),
  ).toBeInTheDocument();
  expect(
    screen.queryByText(/Requiere revisión de Admisiones/),
  ).not.toBeInTheDocument();
  expect(mock.call.mock.calls.every((call) => !call[1])).toBe(true);
});

it("requires environment-bound reviewed policy and leaves old events untouched", async () => {
  let enabled = false;
  mock.call.mockImplementation(async (path, method, body) => {
    if (method === "POST") enabled = body.enabled;
    return path.endsWith("/policy")
      ? { environment, revision: 2, enabled }
      : { items: [] };
  });
  render(<SiieAutomation environment={environment} event="fixture-event" />);
  fireEvent.click(
    screen.getByRole("button", {
      name: "Consultar automatización y pendientes",
    }),
  );
  const save = await screen.findByRole("button", {
    name: "Guardar política de automatización",
  });
  fireEvent.click(
    screen.getByLabelText(
      "Preparar automáticamente las inscripciones nuevas de PRE-ICFES",
    ),
  );
  expect(save).toBeDisabled();
  fireEvent.click(
    screen.getByLabelText(/He revisado el entorno y autorizo este alcance/),
  );
  fireEvent.click(save);
  await screen.findByText(/Política guardada: Habilitada/);
  expect(mock.call.mock.calls.find((c) => c[1] === "POST")).toEqual([
    `${prefix}/policy`,
    "POST",
    { revision: 2, environment, enabled: true, reviewed: true },
  ]);
  expect(
    mock.call.mock.calls.filter(
      (c) => c[0] === `${prefix}/events` && c[1] === "POST",
    ),
  ).toHaveLength(0);
});

it("cannot save or adopt when the loaded policy belongs to a different environment", async () => {
  mock.call.mockImplementation(async (path) =>
    path.endsWith("/policy")
      ? {
          environment: { ...environment, fingerprint: "b".repeat(64) },
          revision: 1,
          enabled: true,
        }
      : { items: [] },
  );
  render(<SiieAutomation environment={environment} event="fixture-event" />);
  fireEvent.click(
    screen.getByRole("button", {
      name: "Consultar automatización y pendientes",
    }),
  );
  expect(
    await screen.findByRole("button", {
      name: "Continuar automáticamente el recibo seleccionado",
    }),
  ).toBeDisabled();
  expect(
    screen.getByRole("button", { name: "Guardar política de automatización" }),
  ).toBeDisabled();
});
