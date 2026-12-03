import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import { ChatAdReferral } from "./ChatAdReferral";
import { explainInboxError } from "./InboxDelivery";

afterEach(cleanup);
it("keeps the ad card separate from customer text with a safe image and source", () => {
  render(
    <ChatAdReferral
      value={{
        headline: "Mantenimiento Electrónico",
        body: "Programa presencial",
        source_url: "https://fb.me/ad",
        image_url: "https://scontent.xx.fbcdn.net/preview.jpg",
      }}
    />,
  );
  expect(
    screen.getByRole("complementary", { name: "Anuncio de origen" }),
  ).toHaveTextContent("Mantenimiento Electrónico");
  expect(screen.getByRole("link", { name: "Ver anuncio" })).toHaveAttribute(
    "rel",
    "noopener noreferrer",
  );
  expect(screen.getByRole("img")).toHaveAttribute(
    "referrerpolicy",
    "no-referrer",
  );
});
it("does not load arbitrary image hosts or executable links", () => {
  render(
    <ChatAdReferral
      value={{
        headline: "Texto recibido",
        source_url: "javascript:alert(1)",
        image_url: "https://fbcdn.net.attacker.example/track",
      }}
    />,
  );
  expect(screen.queryByRole("img")).not.toBeInTheDocument();
  expect(screen.queryByRole("link")).not.toBeInTheDocument();
});

it.each([
  "csrf_required",
  "deployment_origin_required",
  "local_access_required",
])("explains %s without blaming the user's role", (code) => {
  const result = explainInboxError({ code, status: 403, message: "" });
  expect(result.title).not.toContain("rol");
  expect(result.nextStep).not.toContain("administrador");
});
