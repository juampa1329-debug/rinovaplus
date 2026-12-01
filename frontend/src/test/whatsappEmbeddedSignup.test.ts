import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const settings = {
  state: "synthetic-state",
  app_id: "999",
  config_id: "777",
  api_version: "v27.0",
};
const finish = JSON.stringify({
  type: "WA_EMBEDDED_SIGNUP",
  event: "FINISH_WHATSAPP_BUSINESS_APP_ONBOARDING",
});

beforeEach(() => {
  vi.resetModules();
  vi.useFakeTimers();
});
afterEach(() => {
  delete window.FB;
  vi.useRealTimers();
});

async function prepare() {
  const fb = {
    init: vi.fn(),
    login:
      vi.fn<
        (
          cb: (response: { authResponse?: { code?: string } }) => void,
          options: Record<string, unknown>,
        ) => void
      >(),
  };
  window.FB = fb;
  const api = await import("../institution/whatsappEmbeddedSignup");
  await api.prepareEmbeddedSignup(settings);
  expect(fb.init).toHaveBeenCalledWith(
    expect.objectContaining({
      autoLogAppEvents: false,
      xfbml: false,
      cookie: false,
    }),
  );
  return { fb, ...api };
}

describe("WhatsApp Embedded Signup", () => {
  it.each([
    "https://evilfacebook.com",
    "https://www.facebook.com.evil.example",
    "http://www.facebook.com",
  ])("ignores a finish event from %s", async (origin) => {
    const api = await prepare(),
      complete = vi.fn(),
      fail = vi.fn();
    const cancel = api.launchEmbeddedSignup(settings, complete, fail);
    api.fb.login.mock.calls[0][0]({ authResponse: { code: "synthetic-code" } });
    window.dispatchEvent(new MessageEvent("message", { origin, data: finish }));
    expect(complete).not.toHaveBeenCalled();
    cancel();
    vi.runAllTimers();
    expect(fail).not.toHaveBeenCalled();
  });

  it.each([true, false])(
    "exchanges only once after both SDK signals (code first: %s)",
    async (codeFirst) => {
      const api = await prepare(),
        complete = vi.fn(),
        fail = vi.fn();
      api.launchEmbeddedSignup(settings, complete, fail);
      expect(api.fb.login.mock.calls[0][1]).toEqual({
        config_id: "777",
        response_type: "code",
        override_default_response_type: true,
        extras: {
          setup: {},
          featureType: "whatsapp_business_app_onboarding",
          sessionInfoVersion: "3",
        },
      });
      const code = () =>
        api.fb.login.mock.calls[0][0]({
          authResponse: { code: "synthetic-code" },
        });
      const signal = () =>
        window.dispatchEvent(
          new MessageEvent("message", {
            origin: "https://www.facebook.com",
            data: finish,
          }),
        );
      if (codeFirst) code();
      else signal();
      expect(complete).not.toHaveBeenCalled();
      if (codeFirst) signal();
      else code();
      signal();
      code();
      expect(complete).toHaveBeenCalledExactlyOnceWith("synthetic-code");
      vi.runAllTimers();
      expect(fail).not.toHaveBeenCalled();
    },
  );

  it("discards cancelled and stale callbacks instead of granting access", async () => {
    const api = await prepare(),
      complete = vi.fn(),
      fail = vi.fn();
    api.launchEmbeddedSignup(settings, complete, fail);
    window.dispatchEvent(
      new MessageEvent("message", {
        origin: "https://www.facebook.com",
        data: JSON.stringify({ type: "WA_EMBEDDED_SIGNUP", event: "CANCEL" }),
      }),
    );
    api.fb.login.mock.calls[0][0]({ authResponse: { code: "synthetic-code" } });
    window.dispatchEvent(
      new MessageEvent("message", {
        origin: "https://www.facebook.com",
        data: finish,
      }),
    );
    expect(complete).not.toHaveBeenCalled();
    expect(fail).toHaveBeenCalledExactlyOnceWith("whatsapp_embedded_cancelled");
  });

  it("expires an exchangeable code when its session logging signal is missing", async () => {
    const api = await prepare(),
      complete = vi.fn(),
      fail = vi.fn();
    api.launchEmbeddedSignup(settings, complete, fail);
    api.fb.login.mock.calls[0][0]({ authResponse: { code: "synthetic-code" } });
    vi.advanceTimersByTime(25000);
    expect(complete).not.toHaveBeenCalled();
    expect(fail).toHaveBeenCalledExactlyOnceWith("whatsapp_embedded_expired");
  });

  it("requires a reload when the Meta application changes", async () => {
    const api = await prepare();
    await expect(
      api.prepareEmbeddedSignup({ ...settings, app_id: "888" }),
    ).rejects.toThrow("whatsapp_embedded_reload_required");
    expect(api.fb.init).toHaveBeenCalledTimes(1);
  });
});
