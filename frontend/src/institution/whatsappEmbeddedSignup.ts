export type EmbeddedSettings = {
  state: string;
  app_id: string;
  config_id: string;
  api_version: string;
};
type LoginResponse = { authResponse?: { code?: string } };
type FacebookSdk = {
  init: (options: Record<string, unknown>) => void;
  login: (
    callback: (result: LoginResponse) => void,
    options: Record<string, unknown>,
  ) => void;
};
declare global {
  interface Window {
    FB?: FacebookSdk;
  }
}
let loading: Promise<FacebookSdk> | undefined;
let initialized = "";
let active = false;
const sdkUrl = "https://connect.facebook.net/es_LA/sdk.js";

export async function prepareEmbeddedSignup(settings: EmbeddedSettings) {
  if (
    !/^\d{1,32}$/.test(settings.app_id) ||
    !/^\d{1,32}$/.test(settings.config_id) ||
    !/^v\d{1,2}\.\d{1,2}$/.test(settings.api_version)
  )
    throw new Error("whatsapp_embedded_configuration_required");
  if (
    initialized &&
    initialized !== `${settings.app_id}:${settings.api_version}`
  )
    throw new Error("whatsapp_embedded_reload_required");
  if (!loading)
    loading = new Promise<FacebookSdk>((resolve, reject) => {
      if (window.FB) {
        resolve(window.FB);
        return;
      }
      const script = document.createElement("script");
      script.src = sdkUrl;
      script.async = true;
      script.crossOrigin = "anonymous";
      const timer = window.setTimeout(() => fail(), 20000);
      const fail = () => {
        window.clearTimeout(timer);
        script.remove();
        loading = undefined;
        reject(new Error("whatsapp_embedded_sdk_unavailable"));
      };
      script.onerror = fail;
      script.onload = () => {
        window.clearTimeout(timer);
        if (window.FB) resolve(window.FB);
        else fail();
      };
      document.head.appendChild(script);
    });
  const sdk = await loading;
  if (!initialized) {
    sdk.init({
      appId: settings.app_id,
      version: settings.api_version,
      autoLogAppEvents: false,
      xfbml: false,
      cookie: false,
    });
    initialized = `${settings.app_id}:${settings.api_version}`;
  }
}

export function launchEmbeddedSignup(
  settings: EmbeddedSettings,
  complete: (code: string) => void,
  fail: (reason: string) => void,
) {
  if (
    active ||
    !window.FB ||
    initialized !== `${settings.app_id}:${settings.api_version}`
  )
    throw new Error("whatsapp_embedded_reload_required");
  active = true;
  let codeTimer: number | undefined;
  let code = "",
    finished = false,
    closed = false;
  const cleanup = () => {
    if (closed) return;
    closed = true;
    active = false;
    code = "";
    window.clearTimeout(timer);
    window.clearTimeout(codeTimer);
    window.removeEventListener("message", receive);
  };
  const reject = (reason: string) => {
    cleanup();
    fail(reason);
  };
  const accept = () => {
    if (closed || !code || !finished) return;
    const singleUseCode = code;
    cleanup();
    complete(singleUseCode);
  };
  const receive = (event: MessageEvent) => {
    if (
      closed ||
      ![
        "https://www.facebook.com",
        "https://web.facebook.com",
        "https://business.facebook.com",
      ].includes(event.origin)
    )
      return;
    let value: { type?: string; event?: string };
    try {
      if (typeof event.data !== "string" || event.data.length > 16384) return;
      value = JSON.parse(event.data);
    } catch {
      return;
    }
    if (!value || value.type !== "WA_EMBEDDED_SIGNUP") return;
    if (value.event === "FINISH_WHATSAPP_BUSINESS_APP_ONBOARDING") {
      finished = true;
      accept();
    } else if (value.event === "CANCEL" || value.event === "ERROR") {
      reject("whatsapp_embedded_cancelled");
    }
  };
  const timer = window.setTimeout(
    () => reject("whatsapp_embedded_expired"),
    10 * 60 * 1000,
  );
  window.addEventListener("message", receive);
  try {
    window.FB.login(
      (response) => {
        if (closed) return;
        const next = response.authResponse?.code;
        if (typeof next !== "string" || !next || next.length > 4096) {
          reject("whatsapp_embedded_cancelled");
          return;
        }
        code = next;
        codeTimer = window.setTimeout(
          () => reject("whatsapp_embedded_expired"),
          25000,
        );
        // Exchange immediately after the two SDK signals, never log the code.
        accept();
      },
      {
        config_id: settings.config_id,
        response_type: "code",
        override_default_response_type: true,
        extras: {
          setup: {},
          featureType: "whatsapp_business_app_onboarding",
          sessionInfoVersion: "3",
        },
      },
    );
  } catch {
    reject("whatsapp_embedded_sdk_unavailable");
  }
  return cleanup;
}
