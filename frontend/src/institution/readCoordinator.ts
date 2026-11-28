// Never persist API results or credentials. Coalesce only concurrent reads.
const pending = new Map<string, Promise<unknown>>();
let retryAt = 0;
const channel =
  typeof BroadcastChannel === "function"
    ? new BroadcastChannel("rinovaplus-read-backoff-v1")
    : undefined;
channel?.addEventListener("message", (event: MessageEvent<unknown>) => {
  if (
    typeof event.data === "number" &&
    Number.isFinite(event.data) &&
    event.data > Date.now() &&
    event.data <= Date.now() + 86_400_000
  )
    retryAt = Math.max(retryAt, event.data);
});

export function readRetrySeconds() {
  return Math.max(0, Math.ceil((retryAt - Date.now()) / 1000));
}
export function observeReadLimit(header: string | null) {
  const seconds =
    header && /^\d+(\.\d+)?$/.test(header)
      ? Number(header)
      : header
        ? (Date.parse(header) - Date.now()) / 1000
        : 60;
  retryAt = Math.max(
    retryAt,
    Date.now() +
      Math.min(86_400, Math.max(1, Number.isFinite(seconds) ? seconds : 60)) *
        1000,
  );
  channel?.postMessage(retryAt);
}
export function coordinatedRead<T>(
  key: string,
  load: () => Promise<T>,
  recoverInboxStorage = false,
): Promise<T> {
  const existing = pending.get(key);
  if (existing) return existing as Promise<T>;
  const promise = recoverBusyRead(load, recoverInboxStorage).finally(() => {
    if (pending.get(key) === promise) pending.delete(key);
  });
  pending.set(key, promise);
  return promise;
}
async function recoverBusyRead<T>(
  load: () => Promise<T>,
  recoverInboxStorage: boolean,
): Promise<T> {
  for (let attempt = 0; ; attempt++) {
    try {
      return await load();
    } catch (error) {
      if (
        attempt >= 2 ||
        !(error instanceof Error) ||
        !("status" in error) ||
        !("detail" in error) ||
        !(
          (error.status === 503 && error.detail === "storage_busy") ||
          (recoverInboxStorage &&
            ((error.status === 503 &&
              error.detail === "general_storage_unavailable") ||
              ([502, 503, 504].includes(Number(error.status)) &&
                error.detail === "server_temporarily_unavailable")))
        )
      )
        throw error;
      // One coalesced GET, at most two additional reads across a short burst.
      // Storage/gateway recovery is explicitly limited to the Inbox list GET.
      // Mutations, authorization failures and provider effects never enter.
      await new Promise((resolve) =>
        setTimeout(resolve, attempt === 0 ? 1000 : 3000),
      );
      if (readRetrySeconds()) throw error;
    }
  }
}
export function foregroundPolling() {
  return !document.hidden && document.hasFocus();
}
