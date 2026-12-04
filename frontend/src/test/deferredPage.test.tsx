import { lazy } from "react";
import { render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { DeferredPage } from "../institution/DeferredPage";

it("keeps a loading status while a route loads", () => {
  const Pending = lazy(() => new Promise<never>(() => {}));
  render(<DeferredPage><Pending /></DeferredPage>);
  expect(screen.getByRole("status")).toHaveTextContent("Cargando apartado");
});

it("contains a failed route without removing the surrounding navigation", async () => {
  vi.spyOn(console, "error").mockImplementation(() => {});
  const Failed = lazy(() => Promise.reject(new Error("synthetic chunk failure")));
  render(<><nav>Inbox</nav><DeferredPage><Failed /></DeferredPage></>);
  expect(await screen.findByRole("button", { name: "Recargar RinovaPlus" })).toBeVisible();
  expect(screen.getByRole("navigation")).toHaveTextContent("Inbox");
});
