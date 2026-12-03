import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { SiieIdentification } from "./SiieIdentification";
const mock = vi.hoisted(() => ({ call: vi.fn() }));
vi.mock("./api", async (original) => ({
  ...(await original<typeof import("./api")>()),
  useInstitution: () => ({ call: mock.call }),
}));

beforeEach(() => mock.call.mockReset());

it("shows stored type and number when opening the contact without submitting its parent form", async () => {
  const submit = vi.fn((e) => e.preventDefault());
  mock.call.mockResolvedValue({
    revision: 4,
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
  await screen.findByDisplayValue("FIXTURE123");
  expect(screen.getByLabelText("Tipo de identificación")).toHaveValue("TI");
  expect(screen.getByLabelText("Número de identificación")).toBeDisabled();
  expect(submit).not.toHaveBeenCalled();
  expect(mock.call).toHaveBeenCalledExactlyOnceWith(
    "siie-registration/preicfes/automation/identification/synthetic-contact",
  );
  expect(
    screen.getByText(/tipo declarado por el contacto/),
  ).toBeInTheDocument();
});

it("saves both fields with their revision and keeps manual input declared", async () => {
  const submit = vi.fn((e) => e.preventDefault());
  mock.call
    .mockResolvedValueOnce({ revision: 0, identification: null })
    .mockResolvedValueOnce({
      revision: 1,
      identification: {
        type: "CC",
        number: "1234567890",
        type_status: "declared",
        number_status: "declared",
      },
    });
  render(
    <form onSubmit={submit}>
      <SiieIdentification id="synthetic-contact" canWrite />
    </form>,
  );
  await screen.findByText("Sin identificación guardada.");
  fireEvent.change(screen.getByLabelText("Tipo de identificación"), {
    target: { value: "CC" },
  });
  fireEvent.change(screen.getByLabelText("Número de identificación"), {
    target: { value: "1.234.567.890" },
  });
  fireEvent.click(
    screen.getByRole("button", { name: "Guardar identificación" }),
  );
  await screen.findByText("Identificación guardada.");
  expect(mock.call).toHaveBeenLastCalledWith(
    "siie-registration/preicfes/automation/identification/synthetic-contact",
    "PUT",
    {
      revision: 0,
      type: "CC",
      number: "1.234.567.890",
    },
  );
  expect(screen.getByLabelText("Número de identificación")).toHaveValue(
    "1234567890",
  );
  expect(screen.getByText(/pendiente de cotejar con SIIE/)).toBeInTheDocument();
  expect(
    screen.getByRole("button", { name: "Guardar identificación" }),
  ).toBeDisabled();
  expect(submit).not.toHaveBeenCalled();
});

it("preserves the draft when the server rejects replacing a verified identity", async () => {
  mock.call
    .mockResolvedValueOnce({
      revision: 2,
      identification: {
        type: "TI",
        number: "FIXTURE123",
        type_status: "declared",
        number_status: "matched_siie",
      },
    })
    .mockRejectedValueOnce(new Error("crm_identification_verified_conflict"));
  render(<SiieIdentification id="synthetic-contact" canWrite />);
  await screen.findByDisplayValue("FIXTURE123");
  fireEvent.change(screen.getByLabelText("Número de identificación"), {
    target: { value: "OTHER123" },
  });
  fireEvent.click(
    screen.getByRole("button", { name: "Guardar identificación" }),
  );
  await screen.findByRole("alert");
  expect(screen.getByLabelText("Número de identificación")).toHaveValue(
    "OTHER123",
  );
  expect(mock.call).toHaveBeenCalledTimes(2);
});

it("ignores a previous contact response after switching to another contact", async () => {
  let finish: (value: unknown) => void = () => {};
  mock.call
    .mockReturnValueOnce(
      new Promise((resolve) => {
        finish = resolve;
      }),
    )
    .mockResolvedValueOnce({ revision: 0, identification: null });
  const view = render(<SiieIdentification id="first" />);
  view.rerender(<SiieIdentification id="second" />);
  await screen.findByText("Sin identificación guardada.");
  finish({
    revision: 4,
    identification: {
      type: "CC",
      number: "OLD123",
      type_status: "declared",
      number_status: "matched_siie",
    },
  });
  await waitFor(() =>
    expect(screen.getByLabelText("Número de identificación")).toHaveValue(""),
  );
});
