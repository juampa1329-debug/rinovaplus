import { useState } from "react";
import { afterEach, expect, it } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { InboxAgent, schoolKey } from "./InboxAgent";
import { InboxListControls, initialInboxFilters } from "./InboxPresentation";
afterEach(cleanup);

it("names the school and distinguishes historical IA from current human control", () => {
  render(
    <InboxAgent
      agent={{
        id: "one",
        name: "Turismo",
        school: "ESCUELA DE TURISMO",
        source: "last_execution",
      }}
      human
    />,
  );
  const dot = screen.getByRole("img", {
    name: /Atención humana.*Último agente que respondió: Turismo/,
  });
  expect(dot).toHaveAttribute("data-school", "turismo");
  expect(dot).toHaveAttribute(
    "title",
    expect.stringContaining("ESCUELA DE TURISMO"),
  );
  expect(schoolKey("ESCUELA GASTRONOMÍA")).toBe("gastronom");
});

it("combines agent and control filters without replacing the comments queue", () => {
  function Harness() {
    const [filters, set] = useState({
      ...initialInboxFilters,
      queue: "comment_pending",
    });
    return (
      <>
        <InboxListControls
          filters={filters}
          set={set}
          stages={[]}
          queues={[]}
          comments={false}
          refresh={() => {}}
          agents={[
            {
              id: "tourism",
              name: "Turismo",
              school: "Turismo",
              state: "active",
            },
          ]}
        />
        <output>{JSON.stringify(filters)}</output>
      </>
    );
  }
  render(<Harness />);
  fireEvent.change(screen.getByLabelText("Modo de atención"), {
    target: { value: "human" },
  });
  fireEvent.change(screen.getByLabelText("Agente de IA"), {
    target: { value: "tourism" },
  });
  expect(screen.getByRole("status")).toHaveTextContent(
    '"queue":"comment_pending"',
  );
  expect(screen.getByRole("status")).toHaveTextContent('"control":"human"');
  expect(screen.getByRole("status")).toHaveTextContent('"agent":"tourism"');
  fireEvent.click(screen.getByRole("button", { name: "Restablecer filtros" }));
  expect(screen.getByRole("status")).toHaveTextContent(
    JSON.stringify(initialInboxFilters),
  );
});

it("keeps the selected agent removable while a filtered list is loading or fails", () => {
  const props = {
    filters: { ...initialInboxFilters, agent: "tourism" },
    set: () => {}, stages: [], queues: [], comments: false, refresh: () => {},
  };
  const agents = [{ id: "tourism", name: "Turismo", school: "Turismo", state: "active" }];
  const { rerender } = render(<InboxListControls {...props} agents={agents} />);
  expect(screen.getByLabelText("Agente de IA")).toHaveValue("tourism");
  rerender(<InboxListControls {...props} agents={undefined} />);
  expect(screen.getByLabelText("Agente de IA")).toHaveValue("tourism");
  expect(screen.getByRole("option", { name: "Turismo" })).toBeInTheDocument();
  // An explicit empty catalogue from the server still takes effect.
  rerender(<InboxListControls {...props} agents={[]} />);
  expect(screen.queryByRole("option", { name: "Turismo" })).not.toBeInTheDocument();
});
