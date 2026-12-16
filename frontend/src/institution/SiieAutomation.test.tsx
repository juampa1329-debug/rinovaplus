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

it("queues only a reviewed verification for the selected receipt and chat", async () => {
  mock.call.mockImplementation(async (path) =>
    path.endsWith("/policy")
      ? { environment, revision: 2, enabled: true }
      : { items: [] },
  );
  render(
    <SiieAutomation
      environment={environment}
      event="fixture-event"
      conversation="fixture-chat"
    />,
  );
  fireEvent.click(
    screen.getByRole("button", {
      name: "Consultar automatización y pendientes",
    }),
  );
  fireEvent.click(
    await screen.findByText("Retomar verificación desde este chat"),
  );
  const queue = screen.getByRole("button", {
    name: "Poner verificación en cola",
  });
  expect(queue).toBeDisabled();
  fireEvent.click(
    screen.getByLabelText(
      "Revisé el recibo y la conversación para retomar la verificación.",
    ),
  );
  fireEvent.click(queue);
  await screen.findByText(/Verificación en preparación/);
  expect(
    mock.call.mock.calls.filter(([, method]) => method === "POST"),
  ).toEqual([
    [
      `${prefix}/resume-verification`,
      "POST",
      {
        event_id: "fixture-event",
        conversation_id: "fixture-chat",
        environment,
        reviewed: true,
      },
    ],
  ]);
});

it("reviews one exact production case without saving a general policy", async () => {
  const production = {
    base_url: "https://siie.example.test/SIIEWEBPLUS/",
    fingerprint: "b".repeat(64),
  };
  mock.call.mockImplementation(async (path) =>
    path.endsWith("/policy")
      ? { environment: production, revision: 0, enabled: false }
      : { items: [] },
  );
  const { rerender } = render(
    <SiieAutomation
      environment={production}
      event="original-event"
      conversation="fixture-chat"
    />,
  );
  fireEvent.click(screen.getByText("Autorizar sólo un abono financiado"));
  const prepare = screen.getByRole("button", {
    name: "Preparar sólo esta inscripción",
  });
  fireEvent.change(screen.getByLabelText("Inscripción en SIIE"), {
    target: { value: "400" },
  });
  fireEvent.change(screen.getByLabelText("Abono exacto en pesos"), {
    target: { value: "220000" },
  });
  expect(prepare).toBeDisabled();
  const approval = screen.getByLabelText(
    "Confirmo la revisión de identidad y autorizo este único trámite.",
  );
  fireEvent.click(approval);
  rerender(
    <SiieAutomation
      environment={production}
      event="reviewed-event"
      conversation="fixture-chat"
    />,
  );
  expect(prepare).toBeDisabled();
  fireEvent.click(approval);
  fireEvent.click(prepare);
  await screen.findByText(/Política guardada: Desactivada/);
  expect(mock.call.mock.calls.filter((args) => args[1] === "POST")).toEqual([
    [
      `${prefix}/case-review`,
      "POST",
      {
        event_id: "reviewed-event",
        conversation_id: "fixture-chat",
        environment: production,
        registration_id: 400,
        amount_cop: 220000,
        reviewed: true,
      },
    ],
  ]);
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

it("requires a second explicit choice to authorize production initial vouchers", async () => {
  const production = {
    base_url: "https://siie.example.test/SIIEWEBPLUS/",
    fingerprint: "b".repeat(64),
  };
  let policy = {
    environment: production,
    revision: 0,
    enabled: false,
    initial_vouchers: false,
  };
  mock.call.mockImplementation(async (path, method, body) => {
    if (method === "POST") policy = { ...policy, ...body, revision: 1 };
    return path.endsWith("/policy") ? policy : { items: [] };
  });
  render(<SiieAutomation environment={production} event="" />);
  fireEvent.click(
    screen.getByRole("button", {
      name: "Consultar automatización y pendientes",
    }),
  );
  const save = await screen.findByRole("button", {
    name: "Guardar política de automatización",
  });
  const issue = screen.getByLabelText(/Emitir el primer volante de PRE-ICFES/);
  expect(issue).toBeDisabled();
  fireEvent.click(
    screen.getByLabelText(/Preparar automáticamente las inscripciones nuevas/),
  );
  fireEvent.click(issue);
  expect(save).toBeDisabled();
  fireEvent.click(
    screen.getByLabelText(/He revisado el entorno y autorizo este alcance/),
  );
  fireEvent.click(save);
  await screen.findByText(/Emisión automática del primer volante: Habilitada/);
  expect(mock.call.mock.calls.filter((args) => args[1] === "POST")).toEqual([
    [
      `${prefix}/policy`,
      "POST",
      {
        revision: 0,
        environment: production,
        enabled: true,
        reviewed: true,
        initial_vouchers: true,
      },
    ],
  ]);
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
