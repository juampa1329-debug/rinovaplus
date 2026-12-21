import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { FollowupAssignments } from "./FollowupAssignments";

const mock = vi.hoisted(() => ({ call: vi.fn() }));
vi.mock("./api", () => ({
  useInstitution: () => ({
    call: mock.call,
    session: {
      actions: ["crm.read", "crm.write", "inbox.write", "campaigns.manage"],
    },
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
const item = {
  source_identity: "source",
  contact_id: "contact",
  name: "Ejemplo sintético",
  flow: "Flujo Cocina",
  step: 4,
  due_at: "2026-12-20T10:00:00Z",
  message: "Mensaje de cierre revisado.",
  signature: "a".repeat(64),
};
const page = {
  items: [item],
  held: {},
  scanned: 1,
  next_cursor: null,
  read_only: true,
};
const status = {
  registered: 1,
  pending: 1,
  enrolled: 0,
  duplicates: 0,
  held: {},
  read_only: true,
};
beforeEach(() => mock.call.mockReset());

it("reviews only an explicitly uploaded identity selection with the existing cohort", async () => {
  open();
  const identities = Array.from(
    { length: 13 },
    (_, n) => `00000000-0000-4000-8000-${String(n).padStart(12, "0")}`,
  );
  const file = new File([], "selection.json", { type: "application/json" });
  Object.defineProperty(file, "text", {
    value: async () =>
      JSON.stringify({
        version: "rinovaplus-followup-selection-v1",
        identity_ids: identities,
      }),
  });
  fireEvent.change(
    screen.getByLabelText("Identidades de WhatsApp revisadas (opcional)"),
    { target: { files: [file] } },
  );
  await screen.findByText(/13 rutas seleccionadas/);
  mock.call
    .mockResolvedValueOnce({ ...page, items: [], scanned: 12 })
    .mockResolvedValueOnce({ ...page, items: [], scanned: 1 });
  fireEvent.click(screen.getByText("Revisar asignación de seguimientos"));
  await screen.findByText(/Revisión completa/);
  expect(mock.call.mock.calls.map((c) => c[0])).toEqual([
    "workspace/followup-assignments/preview-selected",
    "workspace/followup-assignments/preview-selected",
  ]);
  expect(mock.call.mock.calls[0][2].identities).toEqual(
    identities.slice(0, 12),
  );
  expect(mock.call.mock.calls[1][2].identities).toEqual(identities.slice(12));
  expect(mock.call.mock.calls[0][2].cohort).toBe(
    mock.call.mock.calls[1][2].cohort,
  );
  expect(
    screen.getByLabelText("Identidades de WhatsApp revisadas (opcional)"),
  ).toBeDisabled();
});

it.each([499, 500])(
  "explains queued capacity at %i without enabling sends",
  async (active) => {
    mock.call.mockResolvedValueOnce({
      ...status,
      capacity: { active, maximum: 500 },
    });
    open();
    fireEvent.click(
      screen.getByText("Consultar estado del lote de seguimientos"),
    );
    await screen.findByText(/Seguimientos activos en la institución/);
    expect(
      screen.getByText(/Asignado no significa enviado ni entregado/),
    ).toBeInTheDocument();
    const notice = screen.queryByText(
      /Las asignaciones guardadas esperan espacio/,
    );
    if (active === 500) expect(notice).toBeInTheDocument();
    else expect(notice).not.toBeInTheDocument();
  },
);

it("registers only paused reviewed pages and resumes the untouched cursor", async () => {
  let finishPage: (value: unknown) => void = () => undefined;
  mock.call
    .mockResolvedValueOnce({ ...page, next_cursor: "page-two" })
    .mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          finishPage = resolve;
        }),
    );
  open();
  fireEvent.click(screen.getByText("Revisar asignación de seguimientos"));
  await waitFor(() => expect(mock.call).toHaveBeenCalledTimes(2));
  fireEvent.click(screen.getByText("Pausar después del lote actual"));
  finishPage({ ...page, items: [], next_cursor: "page-three" });
  await waitFor(() =>
    expect(
      screen.getByText("Continuar revisión de asignaciones"),
    ).toBeEnabled(),
  );
  expect(screen.getByText(/Revisión parcial/)).toBeInTheDocument();
  expect(screen.getByText("Registrar asignaciones revisadas")).toBeDisabled();
  mock.call
    .mockResolvedValueOnce({ registered: 1, held: {}, duplicates: 0 })
    .mockResolvedValueOnce(status);
  fireEvent.click(
    screen.getByLabelText(/Renovar sólo las fichas aptas revisadas/),
  );
  fireEvent.click(screen.getByText("Registrar asignaciones revisadas"));
  await screen.findByText(/Registradas: 1 · En cola de revalidación: 1/);
  expect(mock.call.mock.calls[2][2].items).toEqual([
    { source_identity: item.source_identity, signature: item.signature },
  ]);
  mock.call.mockResolvedValueOnce({ ...page, items: [] });
  fireEvent.click(screen.getByText("Continuar revisión de asignaciones"));
  await waitFor(() => expect(mock.call).toHaveBeenCalledTimes(5));
  expect(mock.call.mock.calls[4][0]).toContain("cursor=page-three");
});

function open() {
  render(<FollowupAssignments />);
  fireEvent.click(
    screen.getByText("Asignar seguimientos revisados a sus campañas"),
  );
  fireEvent.change(
    screen.getByLabelText("Remitente de los seguimientos revisados"),
    { target: { value: "sender" } },
  );
  fireEvent.change(
    screen.getByLabelText("Vigencia de los seguimientos revisados (Bogotá)"),
    { target: { value: "2026-12-30T23:59" } },
  );
  fireEvent.change(
    screen.getByLabelText("Evidencia y autorización para estos seguimientos"),
    { target: { value: "Autorización sintética del titular para este grupo" } },
  );
}

it("reviews without writing and requires separate confirmation before registering", async () => {
  mock.call
    .mockResolvedValueOnce(page)
    .mockResolvedValueOnce({ registered: 1, held: {}, duplicates: 0 })
    .mockResolvedValueOnce(status);
  open();
  fireEvent.click(screen.getByText("Revisar asignación de seguimientos"));
  await screen.findByText(/Fichas aptas: 1/);
  expect(mock.call).toHaveBeenCalledTimes(1);
  expect(mock.call.mock.calls[0][0]).toContain("followup-assignments/preview?");
  expect(screen.getByText("Registrar asignaciones revisadas")).toBeDisabled();
  fireEvent.click(screen.getByText("Ejemplo sintético · Flujo Cocina"));
  expect(screen.getByText("Mensaje de cierre revisado.")).toBeInTheDocument();
  fireEvent.click(
    screen.getByLabelText(/Renovar sólo las fichas aptas revisadas/),
  );
  fireEvent.click(screen.getByText("Registrar asignaciones revisadas"));
  await screen.findByText(/Registradas: 1 · En cola de revalidación: 1/);
  const batch = mock.call.mock.calls[1][2];
  expect(batch.target).toBe("sender");
  expect(batch.expires).toBe("2026-12-31T04:59:00.000Z");
  expect(batch.items).toEqual([
    { source_identity: "source", signature: item.signature },
  ]);
  expect(
    screen.getByText(/Asignado no significa enviado ni entregado/),
  ).toBeInTheDocument();
});

it("continues the identical operation after an uncertain response", async () => {
  mock.call
    .mockResolvedValueOnce(page)
    .mockRejectedValueOnce(new Error("Servidor ocupado"));
  open();
  fireEvent.click(screen.getByText("Revisar asignación de seguimientos"));
  await screen.findByText(/Fichas aptas: 1/);
  fireEvent.click(
    screen.getByLabelText(/Renovar sólo las fichas aptas revisadas/),
  );
  fireEvent.click(screen.getByText("Registrar asignaciones revisadas"));
  await screen.findByText("Servidor ocupado");
  const pending = structuredClone(mock.call.mock.calls[1][2]);
  mock.call
    .mockResolvedValueOnce({ registered: 1, held: {}, duplicates: 0 })
    .mockResolvedValueOnce(status);
  fireEvent.click(screen.getByText("Continuar la misma asignación pendiente"));
  await waitFor(() => expect(mock.call).toHaveBeenCalledTimes(4));
  expect(mock.call.mock.calls[2][2]).toEqual(pending);
});

it("never includes already processed sources when registering a later block", async () => {
  let finishPage: (value: unknown) => void = () => undefined;
  mock.call
    .mockResolvedValueOnce({ ...page, next_cursor: "second" })
    .mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          finishPage = resolve;
        }),
    );
  open();
  fireEvent.click(screen.getByText("Revisar asignación de seguimientos"));
  await waitFor(() => expect(mock.call).toHaveBeenCalledTimes(2));
  fireEvent.click(screen.getByText("Pausar después del lote actual"));
  finishPage({ ...page, items: [], next_cursor: "third" });
  await waitFor(() =>
    expect(
      screen.getByText("Continuar revisión de asignaciones"),
    ).toBeEnabled(),
  );
  mock.call
    .mockResolvedValueOnce({ registered: 1, held: {}, duplicates: 0 })
    .mockResolvedValueOnce(status);
  fireEvent.click(
    screen.getByLabelText(/Renovar sólo las fichas aptas revisadas/),
  );
  fireEvent.click(screen.getByText("Registrar asignaciones revisadas"));
  await screen.findByText(/Registradas: 1 · En cola de revalidación: 1/);
  const other = {
    ...item,
    contact_id: "other-contact",
    source_identity: "other-source",
  };
  mock.call.mockResolvedValueOnce({
    ...page,
    items: [item, other],
    scanned: 2,
  });
  fireEvent.click(screen.getByText("Continuar revisión de asignaciones"));
  await screen.findByText(/Fichas aptas: 2/);
  mock.call
    .mockResolvedValueOnce({ registered: 1, held: {}, duplicates: 0 })
    .mockResolvedValueOnce({ ...status, registered: 2 });
  fireEvent.click(screen.getByText("Registrar asignaciones revisadas"));
  await screen.findByText(/Registradas: 2/);
  const batches = mock.call.mock.calls.filter((x) =>
    x[0].endsWith("/register"),
  );
  expect(batches).toHaveLength(2);
  expect(
    batches[0][2].items.map(
      (x: { source_identity: string }) => x.source_identity,
    ),
  ).toEqual(["source"]);
  expect(
    batches[1][2].items.map(
      (x: { source_identity: string }) => x.source_identity,
    ),
  ).toEqual(["other-source"]);
});

it("deduplicates the same CRM person across source routes before registration", async () => {
  mock.call.mockResolvedValueOnce({
    ...page,
    items: [item, { ...item, source_identity: "other-source" }],
    scanned: 2,
  });
  open();
  fireEvent.click(screen.getByText("Revisar asignación de seguimientos"));
  await screen.findByText(/Rutas revisadas: 2 · Fichas aptas: 1/);
  expect(mock.call).toHaveBeenCalledTimes(1);
});
