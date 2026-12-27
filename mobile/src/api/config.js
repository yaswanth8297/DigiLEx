const LOCAL_DEV_HOSTS = new Set(["localhost", "127.0.0.1", "10.0.2.2"]);
const OVERRIDE_KEY = "digilex_api_override_v1";

function normalizeBaseUrl(raw) {
  return String(raw ?? "").trim().replace(/\/+$/, "");
}

function validateUrl(raw) {
  const cleaned = normalizeBaseUrl(raw);
  if (!cleaned) {
    return { url: null, errorCode: "MISSING_API_URL", errorKey: "errors.MISSING_API_URL" };
  }
  let parsed;
  try {
    parsed = new URL(cleaned);
  } catch {
    return { url: null, errorCode: "INVALID_API_URL", errorKey: "errors.INVALID_API_URL" };
  }
  const isLocalDevHost = import.meta.env.DEV && LOCAL_DEV_HOSTS.has(parsed.hostname);
  if (parsed.protocol !== "https:" && !isLocalDevHost) {
    return { url: null, errorCode: "INSECURE_API_URL", errorKey: "errors.INSECURE_API_URL" };
  }
  return { url: cleaned, errorCode: null, errorKey: null };
}

/**
 * Read build-time primary and backup backend URLs configured via Vite env.
 *
 * @returns {{ primary: string, backup: string }}
 */
export function getConfiguredBackendUrls() {
  return {
    primary: normalizeBaseUrl(import.meta.env.VITE_API_BASE_URL),
    backup: normalizeBaseUrl(import.meta.env.VITE_BACKUP_API_BASE_URL),
  };
}

/**
 * Read the saved hidden runtime backend override (used for presentation-day failover).
 *
 * @returns {{ mode: "primary" | "backup" | "custom", customUrl: string }}
 */
export function getBackendOverride() {
  try {
    const raw = window.localStorage.getItem(OVERRIDE_KEY);
    if (!raw) return { mode: "primary", customUrl: "" };
    const parsed = JSON.parse(raw);
    const mode =
      parsed?.mode === "backup" || parsed?.mode === "custom" ? parsed.mode : "primary";
    return { mode, customUrl: normalizeBaseUrl(parsed?.customUrl) };
  } catch {
    return { mode: "primary", customUrl: "" };
  }
}

/**
 * Save or clear the runtime backend override (validates HTTPS on production builds).
 *
 * @param {"primary" | "backup" | "custom"} mode Selected backend slot.
 * @param {string} [customUrl] Optional custom HTTPS URL (e.g. Cloudflare Tunnel).
 * @returns {{ ok: true, activeUrl: string | null } | { ok: false, errorKey: string }}
 */
export function setBackendOverride(mode, customUrl = "") {
  const { primary, backup } = getConfiguredBackendUrls();
  if (mode === "primary") {
    try {
      window.localStorage.removeItem(OVERRIDE_KEY);
    } catch {
      // Ignore storage errors.
    }
    return { ok: true, activeUrl: primary || null };
  }

  const candidate = mode === "backup" ? backup : customUrl;
  const check = validateUrl(candidate);
  if (!check.url) {
    return { ok: false, errorKey: check.errorKey };
  }

  try {
    window.localStorage.setItem(
      OVERRIDE_KEY,
      JSON.stringify({ mode, customUrl: mode === "custom" ? check.url : "" })
    );
  } catch {
    // Ignore storage errors.
  }
  return { ok: true, activeUrl: check.url };
}

/**
 * Resolve and validate the active backend API base URL.
 *
 * Production builds require HTTPS. Loopback hosts are permitted only during
 * local development so the browser and Android emulator can reach localhost.
 *
 * @returns {{ url: string | null, errorCode: string | null, errorKey: string | null }}
 */
export function getApiBaseUrl() {
  const { primary, backup } = getConfiguredBackendUrls();
  const override = getBackendOverride();
  let candidate = primary;
  if (override.mode === "backup" && backup) {
    candidate = backup;
  } else if (override.mode === "custom" && override.customUrl) {
    candidate = override.customUrl;
  }
  return validateUrl(candidate);
}

/**
 * Return tunnel-specific headers required when talking to free ngrok endpoints
 * so Android WebView receives JSON instead of ngrok's ERR_NGROK_6024 HTML warning page.
 *
 * @param {string | null | undefined} baseUrl Active API base URL.
 * @returns {Record<string, string>}
 */
export function getExtraApiHeaders(baseUrl) {
  if (!baseUrl) return {};
  try {
    const host = new URL(baseUrl).hostname.toLowerCase();
    if (host.endsWith(".ngrok-free.dev") || host.endsWith(".ngrok-free.app")) {
      return { "ngrok-skip-browser-warning": "true" };
    }
  } catch {
    // Ignore malformed URLs.
  }
  return {};
}
