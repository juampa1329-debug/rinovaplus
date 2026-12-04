import { afterEach, expect, test, vi } from "vitest";
import {
  installP24Measurement,
  measureRequest,
  resourceFamily,
  serverDurations,
} from "./p24Measurement";

let stop = () => {};
afterEach(() => {
  stop();
  window.history.replaceState({}, "", "/");
  document.body.innerHTML = "";
  vi.restoreAllMocks();
});

test("diagnostics are disabled by default and discard unknown paths and header names", () => {
  document.body.innerHTML = '<div id="root"></div>';
  stop = installP24Measurement();
  expect(document.querySelector("details")).toBeNull();
  expect(measureRequest("workspace/inbox?q=private", "GET")).toBeNull();
  expect(
    resourceFamily("workspace/conversations/private-id/messages?q=private"),
  ).toBe("messages");
  expect(resourceFamily("secrets/private")).toBeNull();
  expect(
    serverDurations(
      'db_sql;dur=12, app;dur=34, secret;desc="private", db_queries;desc="6"',
    ),
  ).toEqual({ db_sql: 12, app: 34, db_queries: 6 });
});

test("the optional panel records only safe timing families and can stop without changing app data", () => {
  window.history.replaceState({}, "", "/?p24=1#/inbox");
  document.body.innerHTML =
    '<div id="root"><main><h1>Inbox</h1><aside aria-label="Conversaciones"><strong>PRIVATE NAME</strong></aside></main></div>';
  vi.spyOn(performance, "getEntriesByType").mockReturnValue([]);
  stop = installP24Measurement();
  expect(measureRequest("workspace/inbox", "POST")).toBeNull();
  const sample = measureRequest(
    "workspace/inbox?q=PRIVATE QUERY&conversation=PRIVATE ID",
    "GET",
  )!;
  sample.received(200, "db_sql;dur=12.2");
  sample.complete();
  const output = document.querySelector("pre")!.textContent!;
  expect(output).toContain('"resource": "inbox"');
  expect(output).toContain('"kind": "document_new"');
  expect(output).not.toMatch(/PRIVATE|QUERY|NAME|conversation=/);
  (document.querySelector("details button") as HTMLButtonElement).click();
  expect(measureRequest("workspace/inbox", "GET")).toBeNull();
  expect(document.getElementById("root")!.textContent).toContain(
    "PRIVATE NAME",
  );
});

test("collection is bounded even while requests are pending", () => {
  window.history.replaceState({}, "", "/?p24=1#/inbox");
  document.body.innerHTML = '<div id="root"></div>';
  vi.spyOn(performance, "getEntriesByType").mockReturnValue([]);
  stop = installP24Measurement();
  for (let i = 0; i < 80; i++)
    expect(measureRequest("workspace/inbox", "GET")).not.toBeNull();
  expect(measureRequest("workspace/inbox", "GET")).toBeNull();
});

test("unavailable browser metrics cannot fail a completed request", () => {
  window.history.replaceState({}, "", "/?p24=1#/inbox");
  document.body.innerHTML = '<div id="root"></div>';
  vi.spyOn(performance, "getEntriesByType").mockImplementation(() => {
    throw Error("unavailable");
  });
  stop = installP24Measurement();
  expect(() =>
    measureRequest("workspace/inbox", "GET")!.complete(),
  ).not.toThrow();
  expect(document.querySelector("pre")!.textContent).toContain(
    "measurement_unavailable",
  );
});
