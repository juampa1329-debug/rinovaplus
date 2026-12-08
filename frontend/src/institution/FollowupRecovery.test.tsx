import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { FollowupRecovery } from "./FollowupRecovery";
const mock = vi.hoisted(() => ({ call: vi.fn() }));
vi.mock("./api", () => ({
  ApiError: class ApiError extends Error {},
  useInstitution: () => ({
    call: mock.call,
    session: { actions: ["crm.write", "inbox.write", "campaigns.manage"] },
  }),
  useTask: () => ({
    busy: false,
    error: "",
    success: "",
    run: async (work: () => Promise<void>) => {
      try {
        await work();
      } catch {
        /* A lost receipt must preserve its operation. */
      }
    },
  }),
}));
vi.mock("./drafts", () => ({ useDraftGuard: () => undefined }));
const route = {
  identity_id: "case-1",
  group: "followup_blocked",
  progress: {},
  followup_history: { reason: "marketing_consent_required" },
};
const reviewed = {
  items: [
    {
      identity_id: "case-1",
      signature: "a".repeat(64),
      name: "Persona",
      flow: "Cierre",
      message: "Cierro por ahora tu seguimiento.",
    },
  ],
  held: {},
  read_only: true,
};
const status = {
  scheduled: 1,
  pending: 1,
  resumed_closure: 0,
  held: 0,
  reasons: {},
};
beforeEach(() => mock.call.mockReset());

it("queries delivery for only the displayed saved cohorts without registering anything", async () => {
  mock.call
    .mockResolvedValueOnce({
      read_only: true,
      items: [
        {
          ...status,
          cohort: "cohort-a",
          created_at: "2026-12-07T21:32:07Z",
          expires_at: "2026-12-18T04:59:00Z",
        },
      ],
    })
    .mockResolvedValueOnce({
      read_only: true,
      observed_at: "2026-12-07T23:00:00Z",
      registered: 431,
      revalidation_pending: 0,
      held: 0,
      accepted: 200,
      delivered: 180,
      read: 25,
      replied: 4,
      accepted_contacts: 200,
      failed: 2,
      uncertain: 0,
      queued_jobs: 3,
      without_acceptance: {
        scheduled_future: 16,
        dispatch_queue: 213,
        failed: 2,
      },
      execution_states: {},
      errors: { provider_delivery_failed: 2 },
      next_due_at: null,
    });
  render(
    <FollowupRecovery target="311" cutoff="" complete={false} routes={[]} />,
  );
  fireEvent.click(
    screen.getByText(
      "Recuperar seguimientos detenidos por habilitación vencida",
    ),
  );
  fireEvent.click(screen.getByText("Consultar recuperaciones registradas"));
  fireEvent.click(await screen.findByText("Consultar entregas de estos lotes"));
  await screen.findByRole("region", { name: "Entregas de las recuperaciones" });
  expect(
    screen.getByText(/Excluye los mensajes anteriores/),
  ).toBeInTheDocument();
  expect(mock.call.mock.calls[1]).toEqual([
    "workspace/followup-recovery/delivery?target=311&cohorts=cohort-a",
  ]);
  expect(mock.call.mock.calls.every((args) => args.length === 1)).toBe(true);
});

async function review() {
  fireEvent.click(
    screen.getByText(
      "Recuperar seguimientos detenidos por habilitación vencida",
    ),
  );
  fireEvent.change(screen.getByLabelText("Habilitar hasta (hora de Bogotá)"), {
    target: { value: "2026-12-17T23:59" },
  });
  fireEvent.change(
    screen.getByLabelText("Evidencia y autorización del titular"),
    { target: { value: "Titular autoriza políticas y reanudar aptos" } },
  );
  fireEvent.click(screen.getByText("Revisar recuperación pendiente"));
  await screen.findByText(/Aptas: 1/);
}

it("reviews only expired candidates and requires a separate explicit renewal", async () => {
  mock.call
    .mockResolvedValueOnce(reviewed)
    .mockResolvedValueOnce({ scheduled: 1 })
    .mockResolvedValueOnce(status);
  render(
    <FollowupRecovery
      target="311"
      cutoff="2026-12-07T20:00:00Z"
      complete
      routes={[
        route,
        {
          ...route,
          identity_id: "positive",
          progress: { state: "review_positive" },
        },
      ]}
    />,
  );
  await review();
  expect(mock.call.mock.calls[0][2]).toEqual(
    expect.objectContaining({
      identities: ["case-1"],
      expires: "2026-12-18T04:59:00.000Z",
    }),
  );
  expect(screen.getByText("Registrar recuperaciones revisadas")).toBeDisabled();
  fireEvent.click(screen.getByLabelText(/Renovar únicamente los aptos/));
  fireEvent.click(screen.getByText("Registrar recuperaciones revisadas"));
  await screen.findByText(/En cola: 1/);
  expect(mock.call.mock.calls[1][2]).toEqual(
    expect.objectContaining({
      confirmed: true,
      items: [{ identity_id: "case-1", signature: "a".repeat(64) }],
    }),
  );
});

it("consults the same registration after an uncertain receipt", async () => {
  mock.call
    .mockResolvedValueOnce(reviewed)
    .mockRejectedValueOnce(new Error("receipt lost"))
    .mockResolvedValueOnce({ scheduled: 1 })
    .mockResolvedValueOnce(status);
  render(
    <FollowupRecovery
      target="311"
      cutoff="2026-12-07T20:00:00Z"
      complete
      routes={[route]}
    />,
  );
  await review();
  fireEvent.click(screen.getByLabelText(/Renovar únicamente los aptos/));
  fireEvent.click(screen.getByText("Registrar recuperaciones revisadas"));
  await waitFor(() => expect(mock.call).toHaveBeenCalledTimes(2));
  fireEvent.click(
    await screen.findByText("Consultar y continuar el mismo registro"),
  );
  await screen.findByText(/En cola: 1/);
  expect(mock.call.mock.calls[2][2]).toEqual(mock.call.mock.calls[1][2]);
});
