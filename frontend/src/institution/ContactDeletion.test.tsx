import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ContactDeletion, DeletedContacts } from "./ContactDeletion";

const mock = vi.hoisted(() => ({ call: vi.fn(), role: "admin" }));
vi.mock("./api", async (original) => ({
  ...(await original<typeof import("./api")>()),
  useInstitution: () => ({
    call: mock.call,
    session: { user: { role: mock.role } },
  }),
}));
beforeEach(() => {
  mock.call.mockReset();
  mock.role = "admin";
});
afterEach(() => vi.restoreAllMocks());
const review = {
  review: "signed-review-fixture",
  name: "PRUEBA",
  conversations: 1,
  channels: 1,
  number_reusable: true,
  no_contact: false,
};

it("does not grant deletion to an ordinary advisor", () => {
  mock.role = "agent";
  render(<ContactDeletion id="fixture" disabled={false} deleted={vi.fn()} />);
  expect(screen.queryByText("Eliminar contacto")).not.toBeInTheDocument();
  expect(mock.call).not.toHaveBeenCalled();
});

it("requires reviewing one contact and explicit acknowledgement without submitting its CRM form", async () => {
  const submit = vi.fn((e) => e.preventDefault()),
    deleted = vi.fn();
  mock.call
    .mockResolvedValueOnce(review)
    .mockResolvedValueOnce({ deleted: true });
  render(
    <form onSubmit={submit}>
      <ContactDeletion id="fixture" disabled={false} deleted={deleted} />
    </form>,
  );
  fireEvent.click(screen.getByText("Eliminar contacto"));
  fireEvent.click(screen.getByRole("button", { name: "Revisar eliminación" }));
  const remove = await screen.findByRole("button", {
    name: "Eliminar con confirmación del administrador",
  });
  expect(remove).toBeDisabled();
  expect(deleted).not.toHaveBeenCalled();
  fireEvent.click(screen.getByLabelText(/Confirmo que quiero eliminar/));
  fireEvent.click(remove);
  await waitFor(() => expect(deleted).toHaveBeenCalledOnce());
  expect(submit).not.toHaveBeenCalled();
  expect(mock.call).toHaveBeenNthCalledWith(
    1,
    "workspace/clients/fixture/deletion-review",
    "POST",
    {},
  );
  expect(mock.call.mock.calls[1]).toEqual([
    "workspace/clients/fixture/delete",
    "POST",
    { review: review.review, confirmed: true, operationId: expect.any(String) },
  ]);
});

it("does not discard unsaved edits or claim release of a suppressed number", async () => {
  mock.call.mockResolvedValue({
    ...review,
    no_contact: true,
    number_reusable: false,
  });
  const { rerender } = render(
    <ContactDeletion id="fixture" disabled={true} deleted={vi.fn()} />,
  );
  fireEvent.click(screen.getByText("Eliminar contacto"));
  expect(
    screen.getByRole("button", { name: "Revisar eliminación" }),
  ).toBeDisabled();
  rerender(<ContactDeletion id="fixture" disabled={false} deleted={vi.fn()} />);
  fireEvent.click(screen.getByRole("button", { name: "Revisar eliminación" }));
  expect(
    await screen.findByText(/Su número seguirá bloqueado/),
  ).toBeInTheDocument();
});

it("does not report success or remove the selection when the server refuses deletion", async () => {
  const deleted = vi.fn();
  mock.call
    .mockResolvedValueOnce(review)
    .mockRejectedValueOnce(new Error("Envío en curso"));
  render(<ContactDeletion id="fixture" disabled={false} deleted={deleted} />);
  fireEvent.click(screen.getByText("Eliminar contacto"));
  fireEvent.click(screen.getByRole("button", { name: "Revisar eliminación" }));
  await screen.findByRole("button", {
    name: "Eliminar con confirmación del administrador",
  });
  fireEvent.click(screen.getByLabelText(/Confirmo que quiero eliminar/));
  fireEvent.click(
    screen.getByRole("button", {
      name: "Eliminar con confirmación del administrador",
    }),
  );
  expect(await screen.findByText("Envío en curso")).toBeInTheDocument();
  expect(deleted).not.toHaveBeenCalled();
});

it("queries the recycle bin only when opened", async () => {
  const fetcher = vi
    .spyOn(globalThis, "fetch")
    .mockResolvedValue(
      new Response(JSON.stringify({ items: [], has_more: false }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
  render(<DeletedContacts changed={vi.fn()} />);
  expect(fetcher).not.toHaveBeenCalled();
  fireEvent.click(screen.getByText("Papelera de contactos"));
  await screen.findByText("No hay contactos eliminados en esta página.");
  expect(String(fetcher.mock.calls[0][0])).toContain(
    "workspace/deleted-contacts?offset=0",
  );
});
