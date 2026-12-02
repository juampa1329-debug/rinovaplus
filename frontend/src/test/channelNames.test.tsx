import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { Channels } from "../institution/Channels";
import type { Channel } from "../institution/Channels";
import { SessionBoundary } from "../institution/api";
import type { Session } from "../institution/api";

const session: Session = {
  session_id: "session",
  csrf_token: "csrf",
  actions: ["settings.channels.read", "settings.channels.write"],
  user: {
    id: "owner",
    email: "owner@example.test",
    full_name: "Owner",
    active: true,
    role: "owner",
    revision: 1,
    profile: {},
    mfa_state: "disabled",
  },
};

beforeEach(() => {
  if (!HTMLDialogElement.prototype.showModal) {
    HTMLDialogElement.prototype.showModal = function () {
      this.open = true;
    };
    HTMLDialogElement.prototype.close = function () {
      this.open = false;
    };
  }
});

function openChannels({
  channel = "whatsapp",
  writable = true,
  conflict = false,
} = {}) {
  let account: Channel = {
    id: "channel",
    application_id: "application",
    display_name: "CBN 0202",
    channel,
    verified_status: "verified",
    requested_status: "connected",
    revision: 7,
    row_version: "0000000000000007",
    application_version: "0000000000000001",
    fields: { "meta:whatsapp_graph_api_version": "v26.0" },
  };
  const fetch = vi.fn(async (url: string, options?: RequestInit) => {
    const path = url.replace("/api/institution/", "");
    if (path === "channels" && options?.method === "GET")
      return Response.json({ items: [account] });
    if (path === "channels/catalog")
      return Response.json({
        groups: [
          {
            id: "meta",
            label: "Configuración",
            applies_to_channels: [channel],
          },
        ],
        fields: [
          {
            id: "meta:whatsapp_graph_api_version",
            group: "meta",
            label: "Graph API",
            input_type: "text",
            field_kind: "input",
            editable_in_p2: true,
            value_type: "string",
          },
        ],
      });
    if (path === "channels/channel" && options?.method === "PUT") {
      if (conflict)
        return Response.json({ detail: "revision_conflict" }, { status: 409 });
      const body = JSON.parse(String(options.body));
      account = {
        ...account,
        display_name: body.display_name,
        revision: 8,
        row_version: "0000000000000008",
      };
      return Response.json(account);
    }
    return Response.json({ items: [], stages: [] });
  });
  vi.stubGlobal("fetch", fetch);
  render(
    <SessionBoundary
      initial={{
        ...session,
        actions: writable ? session.actions : ["settings.channels.read"],
      }}
      expire={() => {}}
    >
      <Channels openWebhooks={() => {}} />
    </SessionBoundary>,
  );
  return fetch;
}

async function editName() {
  const user = userEvent.setup();
  await user.click(await screen.findByRole("button", { name: /CBN 0202/ }));
  await user.click(screen.getByRole("button", { name: "Editar nombre" }));
  const input = screen.getByRole("textbox", { name: "Nombre del canal" });
  await user.clear(input);
  await user.type(input, "  CBN Admisiones  ");
  return { user, input };
}

it.each(["whatsapp", "instagram", "facebook", "messenger", "tiktok"])(
  "renames a %s channel with a cosmetic request and refreshes its label",
  async (channel) => {
    const fetch = openChannels({ channel });
    const { user } = await editName();
    expect(
      screen.getByRole("button", { name: "Guardar cuenta" }),
    ).toBeDisabled();
    await user.click(screen.getByRole("button", { name: "Guardar nombre" }));
    expect(
      await screen.findByRole("heading", { name: "CBN Admisiones" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /CBN Admisiones/ }),
    ).toBeInTheDocument();
    const writes = fetch.mock.calls.filter(
      ([, options]) => options?.method !== "GET",
    );
    expect(writes).toHaveLength(1);
    expect(writes[0][0]).toBe("/api/institution/channels/channel");
    expect(JSON.parse(String(writes[0][1]?.body))).toEqual({
      revision: 7,
      row_version: "0000000000000007",
      application_version: "0000000000000001",
      display_name: "CBN Admisiones",
      values: {},
      operation_id: expect.any(String),
    });
    await waitFor(() =>
      expect(
        screen.getByRole("button", { name: "Editar nombre" }),
      ).toHaveFocus(),
    );
  },
);

it("rejects a blank name and cancels without saving", async () => {
  const fetch = openChannels();
  const { user, input } = await editName();
  await user.clear(input);
  await user.type(input, "   ");
  expect(screen.getByRole("button", { name: "Guardar nombre" })).toBeDisabled();
  await user.click(screen.getByRole("button", { name: "Cancelar" }));
  expect(
    screen.queryByRole("textbox", { name: "Nombre del canal" }),
  ).not.toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "CBN 0202" })).toBeInTheDocument();
  expect(
    fetch.mock.calls.filter(([, options]) => options?.method !== "GET"),
  ).toHaveLength(0);
  expect(screen.getByRole("button", { name: "Editar nombre" })).toHaveFocus();
});

it("preserves a name draft after a concurrent update is rejected", async () => {
  openChannels({ conflict: true });
  const { user, input } = await editName();
  await user.click(screen.getByRole("button", { name: "Guardar nombre" }));
  const dialog = await screen.findByRole("alertdialog");
  fireEvent.click(within(dialog).getByRole("button", { name: "Cerrar aviso" }));
  expect(input).toHaveValue("  CBN Admisiones  ");
  expect(screen.getByRole("heading", { name: "CBN 0202" })).toBeInTheDocument();
});

it("requires finishing a configuration draft before renaming", async () => {
  openChannels();
  const user = userEvent.setup();
  await user.click(await screen.findByRole("button", { name: /CBN 0202/ }));
  fireEvent.change(screen.getByLabelText("Graph API"), {
    target: { value: "v27.0" },
  });
  expect(screen.getByRole("button", { name: "Editar nombre" })).toBeDisabled();
  expect(screen.getByLabelText("Graph API")).toHaveValue("v27.0");
});

it("does not offer renaming to a reader", async () => {
  openChannels({ writable: false });
  const user = userEvent.setup();
  await user.click(await screen.findByRole("button", { name: /CBN 0202/ }));
  expect(
    screen.queryByRole("button", { name: "Editar nombre" }),
  ).not.toBeInTheDocument();
});
