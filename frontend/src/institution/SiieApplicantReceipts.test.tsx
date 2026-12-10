import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { SiieApplicantReceipts } from "./SiieApplicantReceipts";

const mock = vi.hoisted(() => ({ call: vi.fn() }));
vi.mock("./api", async (original) => ({
  ...(await original<typeof import("./api")>()),
  useInstitution: () => ({
    call: mock.call,
    session: { actions: ["crm.write"] },
  }),
}));

beforeEach(() => {
  mock.call.mockReset();
});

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
    name: "Fusionar con ficha existente 1",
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
        prepare_followup: true,
      }),
    ),
  );
  await waitFor(() =>
    expect(
      screen.queryByRole("button", { name: "Fusionar con ficha existente 1" }),
    ).not.toBeInTheDocument(),
  );
  expect(
    mock.call.mock.calls.filter(([, method]) => method === "POST"),
  ).toHaveLength(1);
});

it("loads the separate review queue from the server instead of filtering the first page", async () => {
  mock.call.mockImplementation(async (path: string) => ({
    active: true,
    environment: "production",
    token_configured: true,
    has_more: false,
    items: [
      {
        applicant_id: path.includes("review_only=true") ? 321 : 123,
        period_id: 9,
        offer_id: 21,
        event_id: "synthetic",
        intake_state: path.includes("review_only=true")
          ? "review_required"
          : "completed",
        code: path.includes("review_only=true")
          ? "siie_applicant_existing_contact_review"
          : undefined,
      },
    ],
  }));
  render(<SiieApplicantReceipts autoLoad />);
  await screen.findByRole("button", { name: /Aspirante 123/ });
  fireEvent.click(
    screen.getByRole("tab", {
      name: "Coincidencias y seguimiento por revisar",
    }),
  );
  await screen.findByRole("button", { name: /Aspirante 321/ });
  expect(
    screen.queryByRole("button", { name: /Aspirante 123/ }),
  ).not.toBeInTheDocument();
  expect(mock.call).toHaveBeenCalledWith(
    "siie-registration/applicant-webhook?offset=0&review_only=true",
  );
  expect(
    screen.getByRole("tab", {
      name: "Coincidencias y seguimiento por revisar",
    }),
  ).toHaveAttribute("aria-selected", "true");
  expect(
    mock.call.mock.calls.filter(([, method]) => method === "POST"),
  ).toHaveLength(0);
});

it("reviews an already linked inquiry and shows that its active campaign was kept", async () => {
  let reviewed = false;
  const row = {
    applicant_id: 123,
    period_id: 9,
    offer_id: 21,
    event_id: "synthetic",
    crm_state: "linked",
    intake_state: "review_required",
    code: "commercial_progress_requires_case_followup",
  };
  mock.call.mockImplementation(async (path: string, method: string) => {
    if (method === "POST") {
      reviewed = true;
      return { saved: true, followup_state: "existing_campaign" };
    }
    if (path.includes("?"))
      return {
        active: true,
        environment: "production",
        token_configured: true,
        has_more: false,
        items: [row],
      };
    return {
      ...row,
      revision: 5,
      contact_id: "existing-synthetic",
      candidates: [],
      data: { NombreAspirante: "PERSONA SINTETICA" },
      ...(reviewed
        ? { intake_state: "completed", reply_state: "existing_campaign" }
        : {}),
    };
  });
  render(<SiieApplicantReceipts autoLoad />);
  fireEvent.click(await screen.findByRole("button", { name: /Aspirante 123/ }));
  const action = await screen.findByRole("button", {
    name: "Comprobar y preparar seguimiento",
  });
  expect(action).toBeDisabled();
  fireEvent.click(
    screen.getByRole("checkbox", {
      name: "Confirmo la solicitud de información y revisar el seguimiento",
    }),
  );
  fireEvent.click(action);
  await screen.findByText(
    "La persona conserva su campaña activa; no se ha creado otra.",
  );
  expect(mock.call).toHaveBeenCalledWith(
    "siie-registration/applicant-webhook/123/followup",
    "POST",
    expect.objectContaining({ revision: 5, reviewed: true }),
  );
  expect(
    mock.call.mock.calls.filter(([, method]) => method === "POST"),
  ).toHaveLength(1);
});

it("does not present an old review reason as an active error after a response is prepared", async () => {
  mock.call.mockResolvedValue({
    active: true,
    environment: "production",
    token_configured: true,
    has_more: false,
    items: [
      {
        applicant_id: 123,
        period_id: 9,
        offer_id: 21,
        event_id: "synthetic",
        intake_state: "completed",
        reply_state: "enrolled",
        code: "commercial_progress_requires_case_followup",
      },
    ],
  });
  render(<SiieApplicantReceipts autoLoad />);
  await screen.findByRole("button", { name: /Aspirante 123/ });
  expect(screen.getByText(/Preparada en campañas/)).toBeInTheDocument();
  expect(
    screen.queryByText(
      "La persona tiene una consulta pendiente; revisa la respuesta y su campaña.",
    ),
  ).not.toBeInTheDocument();
});
