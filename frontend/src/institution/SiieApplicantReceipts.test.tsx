import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { SiieApplicantReceipts } from "./SiieApplicantReceipts";

const mock = vi.hoisted(() => ({ call: vi.fn() }));
vi.mock("./api", async (original) => ({
  ...(await original<typeof import("./api")>()),
  useInstitution: () => ({
    call: mock.call,
    session: { actions: ["crm.write"] },
  }),
}));

it("links a received applicant only after explicit identity review and sends no new SIIE create", async () => {
  let linked = false;
  mock.call.mockImplementation(async (path: string, method: string) => {
    if (method === "POST") {
      linked = true;
      return { linked: true };
    }
    if (path.includes("?"))
      return {
        active: true,
        environment: "production",
        token_configured: true,
        items: [
          {
            applicant_id: 123,
            period_id: 9,
            offer_id: 21,
            event_id: "synthetic",
          },
        ],
        has_more: false,
      };
    return {
      applicant_id: 123,
      revision: 3,
      data: { NombreAspirante: "PERSONA SINTETICA" },
      candidates: linked
        ? []
        : [{ contact_id: "contact-synthetic", name: "NOMBRE CRM REVISADO" }],
    };
  });
  render(<SiieApplicantReceipts autoLoad />);
  fireEvent.click(await screen.findByRole("button", { name: /Aspirante 123/ }));
  const link = await screen.findByRole("button", {
    name: "Vincular ficha coincidente 1",
  });
  expect(link).toBeDisabled();
  fireEvent.click(
    screen.getByRole("checkbox", {
      name: "Confirmo que corresponde a la misma persona",
    }),
  );
  fireEvent.click(link);
  await waitFor(() =>
    expect(mock.call).toHaveBeenCalledWith(
      "siie-registration/applicant-webhook/123/link",
      "POST",
      expect.objectContaining({
        revision: 3,
        contact_id: "contact-synthetic",
        reviewed: true,
      }),
    ),
  );
  await waitFor(() =>
    expect(
      screen.queryByRole("button", { name: "Vincular ficha coincidente 1" }),
    ).not.toBeInTheDocument(),
  );
  expect(
    mock.call.mock.calls.filter(([, method]) => method === "POST"),
  ).toHaveLength(1);
});
