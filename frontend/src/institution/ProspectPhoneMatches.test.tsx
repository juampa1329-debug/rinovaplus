import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ProspectPhoneMatches } from "./ProspectPhoneMatches";

const mock = vi.hoisted(() => ({ call: vi.fn() }));
vi.mock("./api", () => ({ useInstitution: () => ({ call: mock.call }) }));
const entry = {
  ref: "PRE-1234567890abcdef",
  name: "Nombre de origen",
  phone: "+573001234567",
  review: [],
};
const bundle = { batch_id: "batch", entries: [entry] };

function view() {
  render(
    <ProspectPhoneMatches
      bundle={bundle}
      disabled={false}
      onBusy={vi.fn()}
      changed={vi.fn()}
    />,
  );
  fireEvent.click(screen.getByText("Integrar coincidencias por teléfono"));
}

describe("Integración por teléfono", () => {
  beforeEach(() => {
    mock.call.mockReset();
  });
  it("requires a new preview when reversible phone unification is selected", async () => {
    mock.call.mockResolvedValue({
      items: [{ ref: entry.ref, state: "review", reason: "Dos fichas" }],
    });
    view();
    fireEvent.click(
      screen.getByText("Revisar coincidencias exactas de teléfono"),
    );
    await screen.findByText(
      "Coincidencias exactas: 0 · Integradas: 0 · Para revisión: 1",
    );
    fireEvent.click(
      screen.getByRole("checkbox", { name: /Unificar de forma reversible/ }),
    );
    expect(
      screen.queryByText(
        "Coincidencias exactas: 0 · Integradas: 0 · Para revisión: 1",
      ),
    ).toBeNull();
    fireEvent.click(
      screen.getByText("Revisar coincidencias exactas de teléfono"),
    );
    await screen.findByText(
      "Coincidencias exactas: 0 · Integradas: 0 · Para revisión: 1",
    );
    expect(mock.call.mock.calls[0][2].unify_exact_phone).toBe(false);
    expect(mock.call.mock.calls[1][2].unify_exact_phone).toBe(true);
  });
  it("only commits a signed exact match after explicit confirmation, without a contact creation or campaign call", async () => {
    mock.call.mockImplementation(async (path: string) => ({
      items: [
        {
          ref: entry.ref,
          state: path.endsWith("phone-preview") ? "match" : "integrated",
          signature: "a".repeat(64),
          contact_id: "existing",
          contact_name: "Ficha conservada",
          reason: "Teléfono exacto",
        },
      ],
    }));
    view();
    fireEvent.click(
      screen.getByText("Revisar coincidencias exactas de teléfono"),
    );
    await screen.findByText(
      "Coincidencias exactas: 1 · Integradas: 0 · Para revisión: 0",
    );
    const commit = screen.getByText("Integrar en fichas existentes");
    expect(commit).toBeDisabled();
    fireEvent.click(
      screen.getByRole("checkbox", { name: /Confirmo integrar los datos/ }),
    );
    fireEvent.click(commit);
    await screen.findByText(
      "Coincidencias exactas: 0 · Integradas: 1 · Para revisión: 0",
    );
    expect(mock.call.mock.calls.map(([p]) => p)).toEqual([
      "workspace/prospect-import/phone-preview",
      "workspace/prospect-import/phone-commit",
    ]);
    expect(mock.call.mock.calls[1][2]).toMatchObject({
      confirmed: true,
      items: [{ entry, signature: "a".repeat(64) }],
    });
    expect(screen.getByText("Integrar en fichas existentes")).toBeDisabled();
  });
  it("keeps the same operation when a commit response is interrupted", async () => {
    let interrupted = false;
    mock.call.mockImplementation(async (path: string) => {
      if (path.endsWith("phone-preview"))
        return {
          items: [
            {
              ref: entry.ref,
              state: "match",
              signature: "b".repeat(64),
              reason: "Coincide",
            },
          ],
        };
      if (!interrupted) {
        interrupted = true;
        throw Error("Respuesta interrumpida");
      }
      return {
        items: [
          { ref: entry.ref, state: "integrated", reason: "Recibo conservado" },
        ],
      };
    });
    view();
    fireEvent.click(
      screen.getByText("Revisar coincidencias exactas de teléfono"),
    );
    await screen.findByText(
      "Coincidencias exactas: 1 · Integradas: 0 · Para revisión: 0",
    );
    fireEvent.click(
      screen.getByRole("checkbox", { name: /Confirmo integrar los datos/ }),
    );
    fireEvent.click(screen.getByText("Integrar en fichas existentes"));
    await screen.findByText("Respuesta interrumpida");
    fireEvent.click(screen.getByText("Integrar en fichas existentes"));
    await screen.findByText(
      "Coincidencias exactas: 0 · Integradas: 1 · Para revisión: 0",
    );
    const commits = mock.call.mock.calls.filter(([p]) =>
      p.endsWith("phone-commit"),
    );
    expect(commits[0][2]).toEqual(commits[1][2]);
  });
});
