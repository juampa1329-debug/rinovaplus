import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { IdentityReview } from "./IdentityReview";

const mock = vi.hoisted(() => ({
  call: vi.fn(),
  reload: vi.fn(),
  ready: false,
}));
vi.mock("./api", () => ({
  useInstitution: () => ({
    call: mock.call,
    session: { actions: ["crm.read", "inbox.read", "settings.channels.write"] },
  }),
  useTask: () => ({
    busy: false,
    notices: null,
    run: (work: () => Promise<void>) => work(),
  }),
}));
vi.mock("./Settings", () => ({
  useResource: () => ({
    error: "",
    reload: mock.reload,
    value: {
      has_more: true,
      items: [
        {
          id: "event",
          account_id: "account",
          account: "CBN",
          created_at: "2026-12-07T16:50:53Z",
          message: "Conocer el programa",
          row_version: "0000000000000001",
          review: {
            provider_name: "Persona Ejemplo",
            same_thread: false,
            reviewed_person: mock.ready,
            candidates: [{ name: "Ficha original", conversation_id: "thread" }],
          },
        },
      ],
    },
  }),
}));
beforeEach(() => {
  mock.call.mockReset();
  mock.reload.mockReset();
  mock.ready = false;
});

it("shows readable conflicts and a direct thread without offering recovery before review", () => {
  render(<IdentityReview />);
  expect(screen.getByText(/identificadores de WhatsApp/)).toBeVisible();
  expect(screen.getByText("Conocer el programa")).toBeVisible();
  expect(screen.getByRole("link", { name: "Ficha original" })).toHaveAttribute(
    "href",
    "#/inbox/thread",
  );
  expect(
    screen.queryByRole("button", { name: "Recuperar este mensaje" }),
  ).toBeNull();
  expect(mock.call).not.toHaveBeenCalled();
});

it("recovers only the checked exact event after identity review", async () => {
  mock.ready = true;
  mock.call.mockResolvedValue({});
  mock.reload.mockResolvedValue({});
  render(<IdentityReview />);
  expect(
    screen.getByRole("button", { name: "Recuperar este mensaje" }),
  ).toBeDisabled();
  fireEvent.click(screen.getByRole("checkbox"));
  fireEvent.click(
    screen.getByRole("button", { name: "Recuperar este mensaje" }),
  );
  expect(mock.call).toHaveBeenCalledWith(
    "channels/account/recover",
    "POST",
    expect.objectContaining({
      resource_id: "event",
      row_version: "0000000000000001",
      action: "reprocess_event",
    }),
  );
  expect(mock.call).toHaveBeenCalledTimes(1);
});
