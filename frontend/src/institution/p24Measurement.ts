/** Opt-in, tab-local measurements. No payloads, IDs, queries or persistence. */
export function resourceFamily(path: string): string | null {
  const clean = path.split("?")[0];
  if (/^workspace\/conversations\/[^/]+\/messages$/.test(clean))
    return "messages";
  return (
    (
      {
        "auth/status": "auth_status",
        "auth/me": "auth_me",
        runtime: "runtime",
        contracts: "contracts",
        "settings/crm": "crm_configuration",
        "workspace/inbox": "inbox",
        "workspace/clients": "clients",
      } as Record<string, string>
    )[clean] ?? null
  );
}

const timingNames = new Set([
  "app",
  "db_connect",
  "db_setup",
  "db_lock",
  "db_authority",
  "db_body",
  "db_finish",
  "db_sql",
  "db_compile",
]);
export function serverDurations(header: string | null): Record<string, number> {
  const result: Record<string, number> = {};
  for (const part of (header ?? "").split(",")) {
    const match = /^\s*([a-z_]+);(?:dur=([\d.]+)|desc="(\d+)")\s*$/.exec(part);
    if (match && (timingNames.has(match[1]) || match[1] === "db_queries")) {
      const value = Number(match[2] ?? match[3]);
      if (Number.isFinite(value) && value >= 0 && value <= 60000)
        result[match[1]] = value;
    }
  }
  return result;
}

type RequestSample = {
  resource: string;
  run: number;
  ms: number;
  status: number;
  failed: boolean;
  server: Record<string, number>;
};
type ViewSample = {
  run: number;
  route: string;
  kind: string;
  commit_ms: number;
  next_frames_ms: number | null;
  visibility: string;
};
type Probe = {
  requests: RequestSample[];
  run: number;
  publish: () => void;
  stop: () => void;
};
let active: Probe | null = null;

export type RequestMeasurement = {
  received: (status: number, header: string | null) => void;
  failed: () => void;
  complete: () => void;
};
export function measureRequest(
  path: string,
  method: string,
): RequestMeasurement | null {
  const resource = resourceFamily(path),
    owner = active;
  if (!owner || !resource || method !== "GET" || owner.requests.length >= 80)
    return null;
  const started = performance.now();
  const sample: RequestSample = {
    resource,
    run: owner.run,
    ms: 0,
    status: 0,
    failed: false,
    server: {},
  };
  owner.requests.push(sample);
  return {
    received: (status, header) => {
      sample.status = status;
      sample.server = serverDurations(header);
    },
    failed: () => {
      sample.failed = true;
    },
    complete: () => {
      sample.ms = Math.round((performance.now() - started) * 10) / 10;
      owner.publish();
    },
  };
}

export function installP24Measurement(): () => void {
  if (new URLSearchParams(window.location.search).get("p24") !== "1")
    return () => {};
  active?.stop();
  const root = document.getElementById("root");
  if (!root) return () => {};
  const panel = document.createElement("details");
  panel.setAttribute("aria-label", "Medición P24 local");
  Object.assign(panel.style, {
    position: "fixed",
    bottom: "8px",
    right: "8px",
    zIndex: "10000",
    maxWidth: "min(540px,90vw)",
    maxHeight: "35vh",
    overflow: "auto",
    background: "#fff",
    color: "#111",
    border: "1px solid #777",
    padding: "8px",
    fontSize: "12px",
  });
  const summary = document.createElement("summary");
  summary.textContent = "Medición P24 · sólo esta pestaña";
  const explanation = document.createElement("p");
  explanation.textContent =
    "Documento nuevo y navegación SPA. No es RUM ni mide la pintura física. No guarda ni transmite estas muestras.";
  const output = document.createElement("pre");
  output.setAttribute("aria-label", "Muestras de rendimiento");
  const close = document.createElement("button");
  close.textContent = "Terminar medición";
  panel.append(summary, explanation, close, output);
  document.body.append(panel);
  const views: ViewSample[] = [];
  const frames = new Set<number>();
  let stopped = false;
  const route = () => window.location.hash.split(/[/?]/)[1] ?? "";
  let pending = {
    route: route(),
    started: 0,
    done: false,
    run: 0,
    kind: "document_new",
  };
  const round = (n: number) => Math.round(n * 10) / 10;
  const publish = () => {
    if (stopped) return;
    try {
      const navigation = performance.getEntriesByType?.("navigation")[0] as
        PerformanceNavigationTiming | undefined;
      const assets = (performance.getEntriesByType?.("resource") ?? []).filter(
        (v) =>
          new URL(v.name, window.location.href).pathname.startsWith("/assets/"),
      ) as PerformanceResourceTiming[];
      output.textContent = JSON.stringify(
        {
          version: 1,
          scope: "single_tab_lab",
          browser:
            navigator.userAgent.match(/(?:Chrome|Chromium|Edg)\/[\d.]+/)?.[0] ??
            "unknown",
          build:
            document
              .querySelector('meta[name="rinova-build"]')
              ?.getAttribute("content") ?? "unknown",
          throttling: "none_applied_by_probe",
          viewport: [window.innerWidth, window.innerHeight],
          navigation: navigation
            ? {
                type: navigation.type,
                ttfb_ms: round(navigation.responseStart),
                response_ms: round(
                  navigation.responseEnd - navigation.responseStart,
                ),
                dom_content_ms: round(navigation.domContentLoadedEventEnd),
              }
            : null,
          assets: {
            count: assets.length,
            transfer_bytes: assets.reduce((n, v) => n + v.transferSize, 0),
            zero_transfer_count: assets.filter((v) => v.transferSize === 0)
              .length,
          },
          views,
          requests: owner.requests,
        },
        null,
        2,
      );
    } catch {
      output.textContent =
        '{"scope":"single_tab_lab","status":"measurement_unavailable"}';
    }
  };
  const schedule = (work: () => void) => {
    const id = requestAnimationFrame(() => {
      frames.delete(id);
      if (!stopped) work();
    });
    frames.add(id);
  };
  const ready = () => {
    if (stopped || pending.done || views.length >= 12) return;
    const title = document.querySelector("main h1")?.textContent;
    const inbox = pending.route === "inbox" && title === "Inbox";
    const clients = pending.route === "clients" && title === "CRM";
    if (!inbox && !clients) return;
    const list = root.querySelector(
      inbox ? '[aria-label="Conversaciones"]' : '[aria-label="Contactos CRM"]',
    );
    if (
      !list ||
      (!list.querySelector("strong") &&
        !Array.from(list.querySelectorAll('p,[role="status"]')).some((v) =>
          /^0\s+(?:resultados|conversaciones)/.test(
            v.textContent?.trim() ?? "",
          ),
        ))
    )
      return;
    const current = pending;
    current.done = true;
    const sample: ViewSample = {
      run: current.run,
      route: current.route,
      kind: current.kind,
      commit_ms: round(performance.now() - current.started),
      next_frames_ms: null,
      visibility: document.visibilityState,
    };
    views.push(sample);
    publish();
    if (document.visibilityState === "visible")
      schedule(() =>
        schedule(() => {
          if (pending === current) {
            sample.next_frames_ms = round(performance.now() - current.started);
            publish();
          }
        }),
      );
  };
  const change = () => {
    owner.run += 1;
    pending = {
      route: route(),
      started: performance.now(),
      done: false,
      run: owner.run,
      kind: "spa",
    };
    ready();
  };
  const observer = new MutationObserver(ready);
  const stop = () => {
    stopped = true;
    observer.disconnect();
    window.removeEventListener("hashchange", change);
    for (const id of frames) cancelAnimationFrame(id);
    panel.remove();
    if (active === owner) active = null;
  };
  const owner: Probe = { requests: [], run: 0, publish, stop };
  active = owner;
  observer.observe(root, { childList: true, subtree: true });
  window.addEventListener("hashchange", change);
  close.addEventListener("click", stop);
  publish();
  ready();
  return stop;
}
