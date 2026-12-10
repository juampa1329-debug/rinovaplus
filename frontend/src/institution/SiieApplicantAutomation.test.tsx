import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { SiieApplicantAutomation } from "./SiieApplicantAutomation";

const mock = vi.hoisted(() => ({
  call: vi.fn(),
  actions: [
    "settings.webhooks.write",
    "campaigns.manage",
    "crm.write",
    "inbox.write",
  ],
}));
vi.mock("./api", async (original) => ({
  ...(await original<typeof import("./api")>()),
  useInstitution: () => ({
    call: mock.call,
    session: { actions: mock.actions },
  }),
}));
const path = "siie-registration/applicant-webhook/automation";
const policy = {
  enabled: false,
  revision: 0,
  environment: {
    base_url: "https://siie.test/SIIEWebPlus/",
    fingerprint: "synthetic",
  },
  accounts: [{ id: "account", name: "Cuenta de ensayo" }],
  programs: [
    {
      program_id: 1,
      name: "Programa de ensayo",
      suggested_campaign_id: "preset",
    },
  ],
  presets: [
    {
      id: "preset",
      revision: 7,
      integration_id: "account",
      name: "Información aprobada",
    },
  ],
  bindings: [],
};
beforeEach(() => {
  mock.call.mockReset();
  mock.actions = [
    "settings.webhooks.write",
    "campaigns.manage",
    "crm.write",
    "inbox.write",
  ];
  mock.call.mockResolvedValue(policy);
});

it("requires explicit form permission and preserves the selected source revision", async () => {
  render(<SiieApplicantAutomation />);
  expect(mock.call).not.toHaveBeenCalled();
  fireEvent.click(
    screen.getByRole("button", {
      name: "Configurar fichas y respuesta automática",
    }),
  );
  await screen.findByText("Proceso automático pausado.");
  const activate = screen.getByRole("button", {
    name: "Activar fichas y respuestas",
  });
  expect(activate).toBeDisabled();
  fireEvent.change(
    screen.getByLabelText("Evidencia del permiso del formulario"),
    {
      target: {
        value: "Declaración del titular sobre la política de los formularios",
      },
    },
  );
  fireEvent.click(screen.getByRole("checkbox"));
  fireEvent.click(activate);
  await waitFor(() =>
    expect(mock.call).toHaveBeenCalledWith(
      path,
      "POST",
      expect.objectContaining({
        enabled: true,
        reviewed: true,
        form_permission_confirmed: true,
        revision: 0,
        bindings: [
          { program_id: 1, campaign_id: "preset", campaign_revision: 7 },
        ],
      }),
    ),
  );
});

it("changing a template invalidates the human review", async () => {
  render(<SiieApplicantAutomation />);
  fireEvent.click(
    screen.getByRole("button", {
      name: "Configurar fichas y respuesta automática",
    }),
  );
  await screen.findByText("Proceso automático pausado.");
  fireEvent.change(
    screen.getByLabelText("Evidencia del permiso del formulario"),
    { target: { value: "Permiso declarado" } },
  );
  fireEvent.click(screen.getByRole("checkbox"));
  fireEvent.change(screen.getByLabelText("Plantilla para Programa de ensayo"), {
    target: { value: "" },
  });
  expect(screen.getByRole("checkbox")).not.toBeChecked();
  expect(
    screen.getByRole("button", { name: "Activar fichas y respuestas" }),
  ).toBeDisabled();
});

it("does not expose activation without all four permissions", () => {
  mock.actions = ["crm.read", "crm.write"];
  render(<SiieApplicantAutomation />);
  expect(screen.queryByRole("button")).not.toBeInTheDocument();
  expect(mock.call).not.toHaveBeenCalled();
});

it("shows the saved sending account when another account sorts first", async () => {
  mock.call.mockResolvedValue({
    ...policy,
    enabled: true,
    accounts: [{ id: "other", name: "Otra cuenta" }, ...policy.accounts],
    bindings: [{ program_id: 1, campaign_id: "preset" }],
  });
  render(<SiieApplicantAutomation />);
  fireEvent.click(
    screen.getByRole("button", {
      name: "Configurar fichas y respuesta automática",
    }),
  );
  await screen.findByText("Proceso automático activo.");
  expect(
    screen.getByRole("combobox", { name: /Cuenta para responder/ }),
  ).toHaveValue("account");
});
