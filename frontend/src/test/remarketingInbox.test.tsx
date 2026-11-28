import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import {
  ConversationRow,
  InboxListControls,
  initialInboxFilters,
} from "../institution/InboxPresentation";

it("opens remarketing as a filtered view without resetting channel or search", () => {
  const set = vi.fn();
  const filters = { ...initialInboxFilters, channel: "whatsapp", q: "Fixture" };
  const props = {
    filters,
    set,
    stages: [],
    queues: [],
    comments: true,
    remarketing: true,
    refresh: vi.fn(),
  };
  const view = render(<InboxListControls {...props} />);
  fireEvent.click(screen.getByRole("button", { name: "Remarketing" }));
  expect(set).toHaveBeenCalledWith({
    ...filters,
    queue: "remarketing_pending",
  });
  view.rerender(
    <InboxListControls
      {...props}
      filters={{ ...filters, queue: "remarketing_pending" }}
    />,
  );
  expect(
    screen.getByText(/Al responder, el chat aparece en el Inbox principal/),
  ).toBeInTheDocument();
});

it("waits for backend capability before offering new views during a rolling deployment", () => {
  render(
    <InboxListControls
      filters={initialInboxFilters}
      set={vi.fn()}
      stages={[]}
      queues={[
        { value: "all", label: "Todas" },
        { value: "remarketing_pending", label: "Remarketing · sin respuesta" },
      ]}
      comments={true}
      refresh={vi.fn()}
    />,
  );
  expect(
    screen.queryByRole("button", { name: "Remarketing" }),
  ).not.toBeInTheDocument();
  expect(
    screen.queryByRole("option", { name: "Remarketing · sin respuesta" }),
  ).not.toBeInTheDocument();
});

it("keeps the original message preview while labeling outreach", () => {
  const onSelect = vi.fn();
  render(
    <ConversationRow
      row={{
        name: "Fixture",
        phone: "",
        stage: "Seguimiento",
        state: "open",
        unread: false,
        assignee: null,
        channel: "whatsapp",
        remarketingOrigin: true,
        preview: "Consulta el grupo que prefieres",
        risk: {
          status: "unknown",
          level: "unknown",
          score: null,
          source: "not_evaluated",
          asOf: null,
          fresh: false,
          reasons: [],
          nextAction: "",
          trainedPrediction: false,
        },
      }}
      selected={false}
      onSelect={onSelect}
    />,
  );
  expect(
    screen.getByText("Consulta el grupo que prefieres"),
  ).toBeInTheDocument();
  expect(screen.getByText("Remarketing")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button"));
  expect(onSelect).toHaveBeenCalledTimes(1);
});
