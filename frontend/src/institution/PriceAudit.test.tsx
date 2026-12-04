import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { PriceAudit } from "./PriceAudit";
const mock = vi.hoisted(() => ({ call: vi.fn() }));
vi.mock("./api", async (original) => ({
  ...(await original<typeof import("./api")>()),
  useInstitution: () => ({ call: mock.call }),
}));

it("reads a fixed interval and preserves delivery evidence without sending messages", async () => {
  mock.call.mockResolvedValue({
    items: [
      {
        conversation_id: "fixture",
        name: "Fixture",
        channel: "whatsapp",
        account: "Account",
        mode: "human",
        state: "open",
        questions: [
          {
            id: "incoming",
            body: "¿Cuánto cuesta turismo?",
            at: "2026-12-03T22:00:00Z",
          },
        ],
        answers: [
          {
            body: "$800.000",
            at: "2026-12-03T22:01:00Z",
            state: "cancelled",
            actor: "bot",
          },
        ],
        history_truncated: true,
      },
    ],
    scanned: 25,
    offset: 0,
    has_more: true,
    since: "",
    until: "",
  });
  render(<PriceAudit />);
  expect(mock.call).not.toHaveBeenCalled();
  fireEvent.click(
    screen.getByRole("button", { name: "Auditar consultas de precios" }),
  );
  fireEvent.change(screen.getByLabelText("Precios desde"), {
    target: { value: "2026-12-03T16:00" },
  });
  fireEvent.change(screen.getByLabelText("Precios hasta"), {
    target: { value: "2026-12-04T09:00" },
  });
  fireEvent.click(
    screen.getByRole("button", { name: "Revisar consultas del período" }),
  );
  await screen.findByText(/cancelled · bot: \$800.000/);
  expect(screen.getByText(/Humano · open/)).toBeInTheDocument();
  expect(screen.getByText(/historial supera los 40/)).toBeInTheDocument();
  expect(
    screen.getByRole("link", { name: "Abrir conversación" }),
  ).toHaveAttribute("href", "#/inbox/fixture");
  const query = new URLSearchParams(mock.call.mock.calls[0][0].split("?")[1]);
  expect(query.get("since")).toBe(new Date("2026-12-03T16:00").toISOString());
  fireEvent.click(
    screen.getByRole("button", { name: "Página siguiente de auditoría" }),
  );
  await vi.waitFor(() => expect(mock.call).toHaveBeenCalledTimes(2));
  expect(
    new URLSearchParams(mock.call.mock.calls[1][0].split("?")[1]).get("offset"),
  ).toBe("25");
  expect(mock.call.mock.calls.every((v) => v.length === 1)).toBe(true);
});
