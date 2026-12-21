const LOCAL_DEV_HOSTS = new Set(["localhost", "127.0.0.1", "10.0.2.2"]);

/**
 * Resolve and validate the configured backend API base URL from Vite env.
 *
 * Production builds require HTTPS. Loopback hosts are permitted only during
 * local development so the browser and Android emulator can reach localhost.
 *
 * @returns {{ url: string | null, errorCode: string | null, errorKey: string | null }}
 */
export function getApiBaseUrl() {
  const raw = (import.meta.env.VITE_API_BASE_URL ?? "").trim().replace(/\/+$/, "");

  if (!raw) {
    return { url: null, errorCode: "MISSING_API_URL", errorKey: "errors.MISSING_API_URL" };
  }

  let parsed;
  try {
    parsed = new URL(raw);
  } catch {
    return { url: null, errorCode: "INVALID_API_URL", errorKey: "errors.INVALID_API_URL" };
  }

  const isLocalDevHost = import.meta.env.DEV && LOCAL_DEV_HOSTS.has(parsed.hostname);
  if (parsed.protocol !== "https:" && !isLocalDevHost) {
    return { url: null, errorCode: "INSECURE_API_URL", errorKey: "errors.INSECURE_API_URL" };
  }

  return { url: raw, errorCode: null, errorKey: null };
}
