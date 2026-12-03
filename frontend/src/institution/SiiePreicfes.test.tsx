import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { SiiePreicfes } from "./SiiePreicfes";
const mock = vi.hoisted(() => ({ call: vi.fn() }));
vi.mock("./api", async (original) => ({
  ...(await original<typeof import("./api")>()),
  useInstitution: () => ({ call: mock.call, session: { actions: [] } }),
}));
const environment = {
  base_url: "https://siie.example.test/Test/",
  fingerprint: "a".repeat(64),
};
beforeEach(() => mock.call.mockReset());

it.each([true, false])(
  "uses the backend review decision for a successor while preserving the current voucher (%s)",
  async (reviewable) => {
    const work = {
      id: "fixture",
      revision: 9,
      state: "rejected",
      environment,
      environment_current: true,
      writes_enabled: false,
      binding: { bindingId: "bound", expiresAtUtc: "2099-01-01T00:00:00Z" },
      order: {
        orderId: "paid-initial-voucher",
        idVolante: 501,
        amountCop: 220000,
      },
    };
    mock.call
      .mockResolvedValueOnce(work)
      .mockResolvedValueOnce({
        items: [
          {
            operation_id: "successor-request",
            kind: "order",
            state: "rejected",
            http_status: 409,
            code: "siie_finance_rejected",
            reviewable,
          },
        ],
        has_more: false,
      })
      .mockResolvedValueOnce({ work, lookup: { state: "not_found" } });
    render(<SiiePreicfes environment={environment} editable />);
    fireEvent.change(screen.getByLabelText("Trabajo guardado para consultar"), {
      target: { value: "fixture" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Consultar trabajo" }));
    fireEvent.click(
      await screen.findByRole("button", {
        name: "Ver operaciones guardadas del trámite",
      }),
    );
    const query = await screen.findByRole("button", {
      name: "Consultar resultado original en SIIE",
    });
    if (!reviewable) {
      expect(query).toBeDisabled();
      return;
    }
    expect(query).toBeEnabled();
    fireEvent.click(query);
    await screen.findByText(/SIIE no encontró la operación original/);
    expect(mock.call.mock.calls[2]).toEqual([
      "siie-registration/preicfes/fixture/operations/successor-request/review",
      "POST",
    ]);
    expect(mock.call).toHaveBeenCalledTimes(3);
  },
);

it("enables the agent only for the reviewed existing workflow without issuing or sending a document", async () => {
  const work = {
    id: "fixture",
    revision: 9,
    state: "confirmed",
    environment,
    environment_current: true,
    writes_enabled: false,
    agent_enabled: false,
    binding: { bindingId: "bound", expiresAtUtc: "2099-01-01T00:00:00Z" },
  };
  mock.call
    .mockResolvedValueOnce(work)
    .mockResolvedValueOnce({ ...work, revision: 10, agent_enabled: true });
  render(<SiiePreicfes environment={environment} editable />);
  fireEvent.change(screen.getByLabelText("Trabajo guardado para consultar"), {
    target: { value: "fixture" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Consultar trabajo" }));
  const enable = await screen.findByRole("button", {
    name: "Habilitar gestión del trámite por IA",
  });
  expect(enable).toBeDisabled();
  fireEvent.click(screen.getByRole("checkbox"));
  fireEvent.click(enable);
  await screen.findByRole("button", {
    name: "Desactivar gestión del trámite por IA",
  });
  expect(mock.call.mock.calls[1]).toEqual([
    "siie-registration/preicfes/fixture/automation",
    "POST",
    { revision: 9, enabled: true, reviewed: true },
  ]);
  expect(mock.call).toHaveBeenCalledTimes(2);
});

it("queries an externally issued order with writes off without settling or repeating the pending POST", async () => {
  const work = {
    id: "fixture",
    revision: 9,
    state: "uncertain",
    environment,
    environment_current: true,
    writes_enabled: false,
    pending: "original-uncertain-request",
    binding: { bindingId: "bound", expiresAtUtc: "2099-01-01T00:00:00Z" },
    assignment: {
      plan: {
        installments: [
          {
            installmentId: 401,
            amountCop: 220000,
            concept: "ABONO INICIAL",
            dueDate: "2026-12-15",
          },
        ],
      },
    },
  };
  mock.call.mockResolvedValueOnce(work).mockResolvedValueOnce({
    revision: 9,
    pending_unchanged: true,
    order: {
      orderId: "existing-order",
      idVolante: 501,
      amountCop: 220000,
      pdf: { version: "a".repeat(64) },
    },
  });
  render(<SiiePreicfes environment={environment} editable />);
  fireEvent.change(screen.getByLabelText("Trabajo guardado para consultar"), {
    target: { value: "fixture" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Consultar trabajo" }));
  fireEvent.click(
    await screen.findByText("Consultar un volante ya emitido por SIIE"),
  );
  fireEvent.change(screen.getByLabelText("Cuota para el volante"), {
    target: { value: "401" },
  });
  fireEvent.change(screen.getByLabelText("OrderId del volante existente"), {
    target: { value: "existing-order" },
  });
  fireEvent.change(screen.getByLabelText("Número del volante esperado"), {
    target: { value: "501" },
  });
  const query = screen.getByRole("button", {
    name: "Consultar orden existente en SIIE",
  });
  expect(query).toBeDisabled();
  fireEvent.click(screen.getByRole("checkbox"));
  expect(query).toBeEnabled();
  expect(
    screen.getByRole("button", { name: "Generar volante de esa cuota" }),
  ).toBeDisabled();
  fireEvent.click(query);
  await screen.findByText(/Volante 501/);
  expect(mock.call.mock.calls[1]).toEqual([
    "siie-registration/preicfes/fixture/existing-orders/existing-order?revision=9&installment_id=401&voucher_id=501",
  ]);
  expect(
    screen.getByText(/La emisión original sigue pendiente/),
  ).toBeInTheDocument();
  expect(
    screen.getByRole("button", {
      name: "Usar este volante existente como cuota actual",
    }),
  ).toBeDisabled();
  expect(
    screen.getByRole("button", { name: "Descargar PDF del volante existente" }),
  ).toBeEnabled();
  fireEvent.change(screen.getByLabelText("Número del volante esperado"), {
    target: { value: "502" },
  });
  expect(
    screen.queryByRole("button", {
      name: "Descargar PDF del volante existente",
    }),
  ).not.toBeInTheDocument();
  expect(mock.call).toHaveBeenCalledTimes(2);
});

it("reviews an exact existing voucher with writes off instead of emitting it again", async () => {
  const work = {
    id: "fixture",
    revision: 9,
    state: "confirmed",
    environment,
    environment_current: true,
    writes_enabled: false,
    binding: { bindingId: "bound", expiresAtUtc: "2099-01-01T00:00:00Z" },
    assignment: {
      plan: {
        installments: [
          {
            installmentId: 402,
            concept: "1/3 CUOTA",
            amountCop: 220000,
            dueDate: "2027-02-10",
          },
        ],
      },
    },
  };
  mock.call
    .mockResolvedValueOnce(work)
    .mockResolvedValueOnce({
      revision: 9,
      pending_unchanged: false,
      order: {
        orderId: "existing-order",
        idVolante: 502,
        amountCop: 220000,
        pdf: { version: "a".repeat(64) },
      },
    })
    .mockResolvedValueOnce({
      ...work,
      revision: 10,
      order: { orderId: "existing-order" },
    });
  render(<SiiePreicfes environment={environment} editable />);
  fireEvent.change(screen.getByLabelText("Trabajo guardado para consultar"), {
    target: { value: "fixture" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Consultar trabajo" }));
  fireEvent.click(
    await screen.findByText("Consultar un volante ya emitido por SIIE"),
  );
  fireEvent.change(screen.getByLabelText("Cuota para el volante"), {
    target: { value: "402" },
  });
  fireEvent.change(screen.getByLabelText("OrderId del volante existente"), {
    target: { value: "existing-order" },
  });
  fireEvent.change(screen.getByLabelText("Número del volante esperado"), {
    target: { value: "502" },
  });
  fireEvent.click(screen.getByRole("checkbox"));
  fireEvent.click(
    screen.getByRole("button", { name: "Consultar orden existente en SIIE" }),
  );
  const adopt = await screen.findByRole("button", {
    name: "Usar este volante existente como cuota actual",
  });
  fireEvent.click(screen.getByRole("checkbox"));
  expect(adopt).toBeDisabled();
  fireEvent.click(screen.getByRole("checkbox"));
  fireEvent.click(adopt);
  await screen.findByRole("button", { name: "Consultar estado de pago" });
  expect(mock.call.mock.calls[2]).toEqual([
    "siie-registration/preicfes/fixture/existing-orders/existing-order/review",
    "POST",
    { revision: 9, reviewed: true, installment_id: 402, voucher_id: 502 },
  ]);
  expect(mock.call).toHaveBeenCalledTimes(3);
});

it("queries an original rejected order only on request without emitting or assigning again", async () => {
  const work = {
    id: "fixture",
    revision: 4,
    state: "rejected",
    environment,
    environment_current: true,
    writes_enabled: false,
    binding_expired: false,
    binding: { bindingId: "bound", expiresAtUtc: "2099-01-01T00:00:00Z" },
  };
  mock.call
    .mockResolvedValueOnce(work)
    .mockResolvedValueOnce({
      items: [
        {
          operation_id: "original-request",
          kind: "order",
          state: "rejected",
          http_status: 422,
          code: "siie_finance_rejected",
        },
      ],
      has_more: false,
    })
    .mockResolvedValueOnce({
      work: {
        ...work,
        revision: 5,
        state: "confirmed",
        order: { orderId: "recovered" },
      },
      lookup: { state: "confirmed" },
    });
  render(<SiiePreicfes environment={environment} editable />);
  fireEvent.change(screen.getByLabelText("Trabajo guardado para consultar"), {
    target: { value: "fixture" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Consultar trabajo" }));
  fireEvent.click(
    await screen.findByRole("button", {
      name: "Ver operaciones guardadas del trámite",
    }),
  );
  const query = await screen.findByRole("button", {
    name: "Consultar resultado original en SIIE",
  });
  expect(mock.call).toHaveBeenCalledTimes(2);
  fireEvent.click(query);
  await screen.findByText(/SIIE confirmó la orden original/);
  expect(mock.call.mock.calls[2]).toEqual([
    "siie-registration/preicfes/fixture/operations/original-request/review",
    "POST",
  ]);
  expect(mock.call).toHaveBeenCalledTimes(3);
});
it("does not write on mount and keeps another environment's work read-only", async () => {
  mock.call.mockResolvedValue({
    id: "fixture",
    revision: 1,
    state: "pending_review",
    environment,
    environment_current: false,
    writes_enabled: true,
    pending: "pending-fixture",
  });
  render(<SiiePreicfes environment={environment} editable />);
  expect(mock.call).not.toHaveBeenCalled();
  fireEvent.change(screen.getByLabelText("Trabajo guardado para consultar"), {
    target: { value: "fixture" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Consultar trabajo" }));
  await screen.findByText(/Este trabajo pertenece a otro entorno/);
  fireEvent.click(screen.getByRole("checkbox"));
  expect(
    screen.getByRole("button", { name: "Crear o renovar vínculo" }),
  ).toBeDisabled();
  expect(
    screen.getByRole("button", { name: "Consultar operación pendiente" }),
  ).toBeDisabled();
  expect(mock.call.mock.calls).toEqual([
    ["siie-registration/preicfes/fixture"],
  ]);
});
it("requires explicit plan and message selection instead of automatically choosing a plan", async () => {
  mock.call.mockResolvedValue({
    id: "fixture",
    revision: 2,
    state: "confirmed",
    environment,
    environment_current: true,
    writes_enabled: true,
    plans: {
      options: [
        {
          planId: 1,
          mode: "CONTADO",
          quoteRevisionId: "a".repeat(64),
          amountCop: 800000,
          expiresAtUtc: "2099-01-01T00:00:00Z",
          installments: [],
        },
      ],
    },
  });
  render(<SiiePreicfes environment={environment} editable />);
  fireEvent.change(screen.getByLabelText("Trabajo guardado para consultar"), {
    target: { value: "fixture" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Consultar trabajo" }));
  await screen.findByRole("button", { name: "Asignar plan confirmado" });
  fireEvent.click(screen.getByRole("checkbox"));
  expect(screen.getByLabelText("Plan elegido por el aspirante")).toHaveValue(
    "",
  );
  expect(
    screen.getByRole("button", { name: "Asignar plan confirmado" }),
  ).toBeDisabled();
  expect(mock.call).toHaveBeenCalledTimes(1);
});

it("reloads bounded readiness after a rejected quote and removes stale selectable plans", async () => {
  const work = {
    id: "fixture",
    revision: 2,
    state: "confirmed",
    environment,
    environment_current: true,
    writes_enabled: false,
    binding: { bindingId: "binding", expiresAtUtc: "2099-01-01T00:00:00Z" },
    plans: {
      options: [
        {
          planId: 1,
          mode: "FINANCIADO",
          quoteRevisionId: "a".repeat(64),
          amountCop: 880000,
          expiresAtUtc: "2099-01-01T00:00:00Z",
          installments: [],
        },
      ],
    },
  };
  mock.call
    .mockResolvedValueOnce(work)
    .mockRejectedValueOnce(new Error("Cotización no asignable"))
    .mockResolvedValueOnce({
      ...work,
      plans: undefined,
      revision: 3,
      plan_readiness: {
        state: "configuration_required",
        can_assign: false,
        requires_configuration: true,
        reported_options: 1,
        financed_options: 1,
        cash_options: 0,
      },
    });
  render(<SiiePreicfes environment={environment} editable />);
  fireEvent.change(screen.getByLabelText("Trabajo guardado para consultar"), {
    target: { value: "fixture" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Consultar trabajo" }));
  await screen.findByLabelText("Plan elegido por el aspirante");
  fireEvent.click(screen.getByRole("button", { name: "Consultar planes" }));
  await screen.findByText(/SIIE requiere revisar su configuración de planes/);
  expect(screen.getByText(/Financiadas: 1/)).toHaveTextContent(/De contado: 0/);
  expect(
    screen.queryByLabelText("Plan elegido por el aspirante"),
  ).not.toBeInTheDocument();
  expect(mock.call.mock.calls.map((v) => v[0])).toEqual([
    "siie-registration/preicfes/fixture",
    "siie-registration/preicfes/fixture/plans",
    "siie-registration/preicfes/fixture",
  ]);
});

it("lets an operator review a real incoming choice from the bound chat without writing", async () => {
  mock.call
    .mockResolvedValueOnce({
      id: "fixture",
      revision: 1,
      state: "confirmed",
      environment,
      environment_current: true,
      writes_enabled: false,
      binding: {
        bindingId: "binding",
        expiresAtUtc: "2099-01-01T00:00:00Z",
        conversationId: "bound-chat",
      },
      plans: { options: [] },
    })
    .mockResolvedValueOnce({
      items: [
        {
          id: "incoming-choice",
          direction: "incoming",
          body: "Elijo financiado",
          createdAt: "2026-11-28T13:00:00Z",
        },
        {
          id: "outgoing",
          direction: "outgoing",
          body: "Elige un plan",
          createdAt: "2026-11-28T12:59:00Z",
        },
      ],
    });
  render(<SiiePreicfes environment={environment} editable />);
  fireEvent.change(screen.getByLabelText("Trabajo guardado para consultar"), {
    target: { value: "fixture" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Consultar trabajo" }));
  await screen.findByRole("button", {
    name: "Ver mensajes de elección del chat",
  });
  fireEvent.click(
    screen.getByRole("button", { name: "Ver mensajes de elección del chat" }),
  );
  const messages = await screen.findByLabelText(
    "Mensaje recibido que confirma el plan",
  );
  expect(
    screen.queryByRole("option", { name: /Elige un plan/ }),
  ).not.toBeInTheDocument();
  fireEvent.change(messages, { target: { value: "incoming-choice" } });
  expect(
    screen.getByLabelText("ID del mensaje de elección expresa"),
  ).toHaveValue("incoming-choice");
  expect(
    screen.getByRole("button", { name: "Asignar plan confirmado" }),
  ).toBeDisabled();
  expect(mock.call.mock.calls.map((v) => v[0])).toEqual([
    "siie-registration/preicfes/fixture",
    "workspace/conversations/bound-chat/messages",
  ]);
  expect(mock.call.mock.calls.every((v) => v.length === 1)).toBe(true);
});

it("shows a saved rejection and request reference without retrying the financial operation", async () => {
  mock.call
    .mockResolvedValueOnce({
      id: "fixture",
      revision: 4,
      state: "rejected",
      environment,
      environment_current: true,
      writes_enabled: false,
    })
    .mockResolvedValueOnce({
      items: [
        {
          operation_id: "original-request",
          kind: "order",
          state: "rejected",
          http_status: 409,
          code: "siie_finance_rejected",
        },
      ],
      has_more: false,
    });
  render(<SiiePreicfes environment={environment} editable />);
  fireEvent.change(screen.getByLabelText("Trabajo guardado para consultar"), {
    target: { value: "fixture" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Consultar trabajo" }));
  const history = await screen.findByRole("button", {
    name: "Ver operaciones guardadas del trámite",
  });
  fireEvent.click(history);
  await screen.findByText("original-request");
  expect(screen.getByText(/Emisión del volante/)).toHaveTextContent(
    /Rechazada.*HTTP 409/,
  );
  expect(mock.call.mock.calls.map((v) => v[0])).toEqual([
    "siie-registration/preicfes/fixture",
    "siie-registration/preicfes/fixture/operations",
  ]);
  expect(mock.call.mock.calls.every((v) => v.length === 1)).toBe(true);
});
