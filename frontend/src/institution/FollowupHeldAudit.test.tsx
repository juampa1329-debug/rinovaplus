import {
  fireEvent,
  render,
  screen,
  within,
  waitFor,
} from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { FollowupHeldAudit } from "./FollowupHeldAudit";

const mock = vi.hoisted(() => ({ call: vi.fn() }));
vi.mock("./api", () => ({
  useInstitution: () => ({
    call: mock.call,
    session: { actions: ["crm.read", "inbox.read", "campaigns.manage"] },
  }),
}));
vi.mock("./drafts", () => ({ useDraftGuard: () => undefined }));
vi.mock("./Settings", () => ({
  useResource: () => ({
    value: {
      accounts: [{ id: "sender", name: "CBN 311", channel: "whatsapp" }],
    },
    error: "",
  }),
}));
const record = {
  identity_id: "source",
  contact_id: "profile",
  name: "Ejemplo sintético",
  phone: "573001234567",
  account: "CBN 311",
  stage: "Seguimiento",
  control_mode: "ai",
  conversation_state: "open",
  no_contact: false,
  interests: "Cocina",
  reason: "followup_assignment_existing_journey",
  progress: {},
  incoming: { text: "¿Qué horario tienen?", at: "2026-12-21T10:00:00Z" },
  outgoing: { text: "Información compartida.", at: "2026-12-21T11:00:00Z" },
  message_type: "programa_horarios",
  journeys: [
    {
      id: "run",
      name: "Flujo de Cocina",
      state: "waiting",
      phase: "36h",
      step: 1,
      version: 4,
      next_due_at: "2026-12-22T11:00:00Z",
      reason: null,
    },
  ],
  journeys_truncated: false,
  flows: [],
  eligible_flows: null,
};
const page = {
  items: [record],
  scanned: 12,
  skipped_registered: 11,
  next_cursor: null,
  observed_at: "2026-12-21T13:00:00Z",
  read_only: true,
};
beforeEach(() => {
  mock.call.mockReset();
});
function open() {
  render(<FollowupHeldAudit />);
  fireEvent.click(screen.getByText("Auditar casos retenidos de seguimiento"));
  fireEvent.change(screen.getByLabelText("Remitente para revisar los casos"), {
    target: { value: "sender" },
  });
  fireEvent.change(
    screen.getByLabelText("Vigencia a comprobar en la auditoría"),
    { target: { value: "2026-12-30T23:59" } },
  );
  fireEvent.change(
    screen.getByLabelText(
      "Lote ya registrado que se excluye de esta auditoría",
    ),
    { target: { value: "cohort" } },
  );
}

it("shows next real phase, messages and rejected flow reason without any mutation", async () => {
  mock.call.mockResolvedValueOnce({
    ...page,
    items: [
      record,
      {
        ...record,
        identity_id: "other",
        contact_id: "other-profile",
        name: "Otra ficha",
        reason: "followup_assignment_unique_approved_flow_required",
        journeys: [],
        flows: [
          {
            name: "Flujo de origen",
            reason: "campaign_source_account_not_reviewed",
          },
        ],
        eligible_flows: 0,
      },
    ],
  });
  open();
  fireEvent.click(screen.getByText("Revisar casos retenidos"));
  await screen.findByText(/Auditoría completa/);
  expect(
    within(
      screen.getByRole("region", { name: "Etapas de seguimientos existentes" }),
    ).getByText("36h: 1"),
  ).toBeInTheDocument();
  expect(screen.getAllByText("¿Qué horario tienen?").length).toBe(2);
  expect(
    screen.getByText(/El flujo no incluye esta cuenta u origen en su alcance/),
  ).toBeInTheDocument();
  expect(mock.call).toHaveBeenCalledTimes(1);
  expect(mock.call.mock.calls[0]).toHaveLength(1);
  expect(mock.call.mock.calls[0][0]).toContain(
    "workspace/followup-assignments/audit?",
  );
  expect(
    screen.queryByText("Registrar asignaciones revisadas"),
  ).not.toBeInTheDocument();
});

it("pauses at a page boundary and resumes its cursor, while keeping completed journeys separate", async () => {
  let resolve!: (v: unknown) => void;
  mock.call.mockReturnValueOnce(
    new Promise((done) => {
      resolve = done;
    }),
  );
  mock.call.mockResolvedValueOnce({
    ...page,
    items: [
      {
        ...record,
        identity_id: "second",
        contact_id: "second-profile",
        journeys: [
          {
            ...record.journeys[0],
            id: "old-run",
            state: "completed",
            phase: null,
            next_due_at: null,
          },
        ],
      },
    ],
    next_cursor: null,
  });
  open();
  fireEvent.click(screen.getByText("Revisar casos retenidos"));
  fireEvent.click(screen.getByText("Pausar auditoría después del lote actual"));
  resolve({ ...page, next_cursor: "cursor-12" });
  await screen.findByText(/Auditoría parcial/);
  expect(mock.call).toHaveBeenCalledTimes(1);
  fireEvent.click(screen.getByText("Continuar auditoría de retenidos"));
  await screen.findByText(/Auditoría completa/);
  await waitFor(() => expect(mock.call).toHaveBeenCalledTimes(2));
  expect(mock.call.mock.calls[1][0]).toContain("cursor=cursor-12");
  const phases = within(
    screen.getByRole("region", { name: "Etapas de seguimientos existentes" }),
  );
  expect(phases.getByText("36h: 1")).toBeInTheDocument();
  expect(phases.getByText("Finalizado: 1")).toBeInTheDocument();
  expect(
    screen.getByText("Descargar detalle de los casos revisados"),
  ).toBeEnabled();
});
