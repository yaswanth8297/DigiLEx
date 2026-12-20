const LOCAL_DEV_HOSTS = new Set(["localhost", "127.0.0.1", "10.0.2.2"]);

/**
 * Resolve and validate the configured backend API base URL from Vite env.
 *
 * Production builds require HTTPS. Loopback hosts are permitted only during
 * local development so the browser and Android emulator can talk to localhost.
 *
 * @returns {{ url: string | null, errorKey: string | null }} Validated base URL without a trailing slash, or an i18n error key.
 */
export function getApiBaseUrl() {
  const raw = (import.meta.env.VITE_API_BASE_URL ?? "").trim().replace(/\/+$/, "");

  if (!raw) {
    return { url: null, errorKey: "health.missingUrl" };
  }

  let parsed;
  try {
    parsed = new URL(raw);
  } catch {
    return { url: null, errorKey: "health.statusMessages.error" };
  }

  const isLocalDevHost = import.meta.env.DEV && LOCAL_DEV_HOSTS.has(parsed.hostname);
  if (parsed.protocol !== "https:" && !isLocalDevHost) {
    return { url: null, errorKey: "health.insecureUrl" };
  }

  return { url: raw, errorKey: null };
}
