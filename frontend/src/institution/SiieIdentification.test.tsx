import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { SiieIdentification } from "./SiieIdentification";
const mock = vi.hoisted(() => ({ call: vi.fn() }));
vi.mock("./api", async (original) => ({
  ...(await original<typeof import("./api")>()),
  useInstitution: () => ({ call: mock.call }),
}));

it("reads identification only on demand without submitting the CRM form", async () => {
  const submit = vi.fn((e) => e.preventDefault());
  mock.call.mockResolvedValue({
    identification: {
      type: "TI",
      number: "FIXTURE123",
      type_status: "declared",
      number_status: "matched_siie",
    },
  });
  render(
    <form onSubmit={submit}>
      <SiieIdentification id="synthetic-contact" />
    </form>,
  );
  expect(mock.call).not.toHaveBeenCalled();
  fireEvent.click(
    screen.getByRole("button", { name: "Consultar identificación de SIIE" }),
  );
  await screen.findByText(/TI FIXTURE123/);
  expect(submit).not.toHaveBeenCalled();
  expect(mock.call).toHaveBeenCalledExactlyOnceWith(
    "siie-registration/preicfes/automation/identification/synthetic-contact",
  );
  expect(
    screen.getByText(/tipo declarado por el contacto/),
  ).toBeInTheDocument();
});
