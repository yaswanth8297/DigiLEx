import { getApiBaseUrl, getExtraApiHeaders } from "./config.js";
import { clearTokens, loadTokens, saveTokens } from "./tokenStorage.js";

/** Delay before showing the "waking up the server" banner during cold starts. */
export const WAKING_THRESHOLD_MS = 5000;

/** Total time allowed for a request before aborting (60 s cold-start window). */
export const REQUEST_TIMEOUT_MS = 60000;

/** @type {((waking: boolean) => void) | null} */
let wakingListener = null;

/** @type {(() => void) | null} */
let unauthorizedListener = null;

/** @type {Promise<string | null> | null} */
let activeRefreshPromise = null;

/**
 * Normalized API error carrying a stable machine code and i18n message key.
 */
export class ApiError extends Error {
  /**
   * @param {Object} params Error properties.
   * @param {string} params.code Stable error code matching docs/API.md.
   * @param {string} params.message Human-readable fallback message.
   * @param {string} params.i18nKey Translation key under errors.*.
   * @param {number} [params.status] HTTP status code when available.
   */
  constructor({ code, message, i18nKey, status = 0 }) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.i18nKey = i18nKey;
    this.status = status;
  }
}

/**
 * Map a backend or transport error code to its react-i18next translation key.
 *
 * @param {string} code Stable error code.
 * @returns {string} i18n translation key.
 */
export function mapErrorCodeToI18nKey(code) {
  const known = new Set([
    "MISSING_API_URL",
    "INSECURE_API_URL",
    "INVALID_API_URL",
    "OFFLINE",
    "TIMEOUT",
    "NETWORK_ERROR",
    "INVALID_CREDENTIALS",
    "EMAIL_ALREADY_EXISTS",
    "EMAIL_UNAVAILABLE",
    "INVALID_RESET_CODE",
    "RATE_LIMITED",
    "VALIDATION_ERROR",
    "UNAUTHORIZED",
    "TOKEN_EXPIRED",
    "INTERNAL_ERROR",
    "FILE_TOO_LARGE",
    "UNSUPPORTED_FILE_TYPE",
    "EMPTY_FILE",
    "DOCUMENT_NOT_FOUND",
    "SAME_DOCUMENT",
    "CASE_NOT_FOUND",
    "DEADLINE_NOT_FOUND",
    "BASE_DATE_REQUIRED",
    "NOT_RELATIVE_DEADLINE",
    "MESSAGE_NOT_FOUND",
    "LLM_UNAVAILABLE",
    "LLM_ERROR",
  ]);
  return known.has(code) ? `errors.${code}` : "errors.UNKNOWN";
}

/**
 * Register a global callback invoked when requests exceed the 5-second cold-start threshold.
 *
 * @param {((waking: boolean) => void) | null} listener Callback receiving waking boolean.
 */
export function setWakingListener(listener) {
  wakingListener = listener;
}

/**
 * Register a global callback invoked when token refresh fails and the user must sign in again.
 *
 * @param {(() => void) | null} listener Callback invoked on unrecoverable 401.
 */
export function setUnauthorizedListener(listener) {
  unauthorizedListener = listener;
}

/**
 * Perform a single-flight POST /api/v1/auth/refresh call using the stored refresh token.
 *
 * @returns {Promise<string | null>} New access token, or null if refresh failed.
 */
async function performTokenRefresh() {
  if (activeRefreshPromise) {
    return activeRefreshPromise;
  }

  activeRefreshPromise = (async () => {
    const { url: baseUrl } = getApiBaseUrl();
    const { refreshToken } = await loadTokens();
    if (!baseUrl || !refreshToken) {
      await clearTokens();
      return null;
    }

    try {
      const response = await fetch(`${baseUrl}/api/v1/auth/refresh`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
          ...getExtraApiHeaders(baseUrl),
        },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });

      if (!response.ok) {
        await clearTokens();
        return null;
      }

      const data = await response.json();
      if (!data?.access_token || !data?.refresh_token) {
        await clearTokens();
        return null;
      }

      await saveTokens({
        accessToken: data.access_token,
        refreshToken: data.refresh_token,
      });
      return data.access_token;
    } catch {
      return null;
    } finally {
      activeRefreshPromise = null;
    }
  })();

  return activeRefreshPromise;
}

/**
 * Execute an HTTP request against the DigiLEx API matching docs/API.md.
 *
 * Handles HTTPS validation, offline detection, 5-second cold-start waking state,
 * 60-second request timeout, Bearer token injection, automatic refresh on 401,
 * and uniform `{ error: { code, message } }` error normalization.
 *
 * @param {string} path API path under /api/v1 (e.g. "/me" or "/auth/login").
 * @param {Object} [options] Request options.
 * @param {string} [options.method="GET"] HTTP method.
 * @param {unknown} [options.body] Optional JSON request payload.
 * @param {boolean} [options.auth=true] Attach Bearer JWT token when true.
 * @param {boolean} [options._retried=false] Internal guard preventing infinite refresh loops.
 * @param {AbortSignal} [options.signal] Optional external AbortSignal.
 * @param {() => void} [options.onWaking] Optional per-request waking callback.
 * @returns {Promise<any>} Parsed JSON response body (or null for 204 responses).
 */
export async function apiRequest(path, options = {}) {
  const {
    method = "GET",
    body,
    auth = true,
    _retried = false,
    signal,
    onWaking,
  } = options;

  const { url: baseUrl, errorCode, errorKey } = getApiBaseUrl();
  if (!baseUrl) {
    throw new ApiError({
      code: errorCode ?? "MISSING_API_URL",
      message: "API base URL is invalid or missing.",
      i18nKey: errorKey ?? "errors.MISSING_API_URL",
    });
  }

  if (typeof navigator !== "undefined" && navigator.onLine === false) {
    throw new ApiError({
      code: "OFFLINE",
      message: "Device is offline.",
      i18nKey: "errors.OFFLINE",
    });
  }

  const isFormData = typeof FormData !== "undefined" && body instanceof FormData;
  const headers = {
    Accept: "application/json",
    ...getExtraApiHeaders(baseUrl),
  };
  if (body !== undefined && !isFormData) {
    headers["Content-Type"] = "application/json";
  }

  if (auth) {
    const { accessToken } = await loadTokens();
    if (accessToken) {
      headers.Authorization = `Bearer ${accessToken}`;
    }
  }

  const controller = new AbortController();
  let timedOut = false;
  let triggeredWaking = false;

  const isAiRoute =
    /\/(?:analysis|chat|drafts|compare)(?:\/|$|\?)/.test(path);
  const wakingTimer = window.setTimeout(() => {
    if (!isAiRoute) {
      triggeredWaking = true;
      wakingListener?.(true);
      onWaking?.();
    }
  }, WAKING_THRESHOLD_MS);

  const timeoutTimer = window.setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, REQUEST_TIMEOUT_MS);

  const handleExternalAbort = () => controller.abort();
  if (signal) {
    if (signal.aborted) {
      controller.abort();
    } else {
      signal.addEventListener("abort", handleExternalAbort, { once: true });
    }
  }

  try {
    const response = await fetch(`${baseUrl}/api/v1${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : isFormData ? body : JSON.stringify(body),
      signal: controller.signal,
    });

    if (response.status === 401 && auth && !_retried) {
      const refreshedToken = await performTokenRefresh();
      if (refreshedToken) {
        return apiRequest(path, { ...options, _retried: true });
      }
      unauthorizedListener?.();
    }

    if (response.status === 204) {
      return null;
    }

    if (!response.ok) {
      let code = response.status === 429 ? "RATE_LIMITED" : `HTTP_${response.status}`;
      let message = "Request failed.";
      try {
        const errorBody = await response.json();
        if (errorBody?.error) {
          code = errorBody.error.code ?? code;
          message = errorBody.error.message ?? message;
        }
      } catch {
        // Keep HTTP fallback code for non-JSON error responses.
      }
      throw new ApiError({
        code,
        message,
        i18nKey: mapErrorCodeToI18nKey(code),
        status: response.status,
      });
    }

    return await response.json();
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }
    if (error instanceof DOMException && error.name === "AbortError" && !timedOut) {
      throw error;
    }
    if (typeof navigator !== "undefined" && navigator.onLine === false) {
      throw new ApiError({
        code: "OFFLINE",
        message: "Device is offline.",
        i18nKey: "errors.OFFLINE",
      });
    }
    throw new ApiError({
      code: timedOut ? "TIMEOUT" : "NETWORK_ERROR",
      message: error instanceof Error ? error.message : "Network error",
      i18nKey: timedOut ? "errors.TIMEOUT" : "errors.NETWORK_ERROR",
    });
  } finally {
    window.clearTimeout(wakingTimer);
    window.clearTimeout(timeoutTimer);
    if (triggeredWaking) {
      wakingListener?.(false);
    }
    if (signal) {
      signal.removeEventListener("abort", handleExternalAbort);
    }
  }
}
