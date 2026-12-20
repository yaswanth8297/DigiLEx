import { getApiBaseUrl } from "./config.js";

/** Delay before switching the UI to the cold-start "waking up the server" state. */
export const WAKING_THRESHOLD_MS = 5000;

/** Total time allowed for a cold-start backend health check before timing out. */
export const REQUEST_TIMEOUT_MS = 60000;

/**
 * @typedef {Object} HealthPayload
 * @property {"ok"} status Service liveness status.
 * @property {string} version Backend application version.
 * @property {string} time Current server timestamp in ISO-8601 format.
 */

/**
 * @typedef {Object} HealthCheckOptions
 * @property {() => void} [onWaking] Called once if the request takes longer than 5 seconds.
 * @property {AbortSignal} [signal] Optional external AbortSignal to cancel the check.
 */

/**
 * Call GET /api/v1/health on the configured DigiLEx backend.
 *
 * Triggers `onWaking` after {@link WAKING_THRESHOLD_MS} so the UI can communicate
 * free-tier cold starts instead of failing prematurely.
 *
 * @param {HealthCheckOptions} [options] Optional callbacks and cancellation signal.
 * @returns {Promise<{ state: "healthy" | "offline" | "error", data?: HealthPayload, baseUrl: string | null, errorCode?: string, errorMessage?: string, errorKey?: string }>} Normalized health result.
 */
export async function checkBackendHealth(options = {}) {
  const { onWaking, signal } = options;
  const { url: baseUrl, errorKey } = getApiBaseUrl();

  if (!baseUrl) {
    return {
      state: "error",
      baseUrl: null,
      errorKey: errorKey ?? "health.missingUrl",
    };
  }

  if (typeof navigator !== "undefined" && navigator.onLine === false) {
    return {
      state: "offline",
      baseUrl,
    };
  }

  const controller = new AbortController();
  let timedOut = false;

  const wakingTimer =
    typeof onWaking === "function"
      ? window.setTimeout(() => {
          onWaking();
        }, WAKING_THRESHOLD_MS)
      : null;

  const timeoutTimer = window.setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, REQUEST_TIMEOUT_MS);

  const handleExternalAbort = () => {
    controller.abort();
  };

  if (signal) {
    if (signal.aborted) {
      controller.abort();
    } else {
      signal.addEventListener("abort", handleExternalAbort, { once: true });
    }
  }

  try {
    const response = await fetch(`${baseUrl}/api/v1/health`, {
      method: "GET",
      headers: {
        Accept: "application/json",
      },
      signal: controller.signal,
    });

    if (!response.ok) {
      let errorCode = `HTTP_${response.status}`;
      let errorMessage = "";
      try {
        const body = await response.json();
        if (body && body.error) {
          errorCode = body.error.code ?? errorCode;
          errorMessage = body.error.message ?? "";
        }
      } catch {
        // Ignore non-JSON error bodies and keep HTTP status code.
      }
      return {
        state: "error",
        baseUrl,
        errorCode,
        errorMessage,
      };
    }

    /** @type {HealthPayload} */
    const data = await response.json();
    return {
      state: "healthy",
      baseUrl,
      data,
    };
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError" && !timedOut) {
      throw error;
    }

    if (typeof navigator !== "undefined" && navigator.onLine === false) {
      return {
        state: "offline",
        baseUrl,
      };
    }

    return {
      state: "error",
      baseUrl,
      errorCode: timedOut ? "TIMEOUT" : "NETWORK_ERROR",
      errorMessage: error instanceof Error ? error.message : "",
    };
  } finally {
    if (wakingTimer !== null) {
      window.clearTimeout(wakingTimer);
    }
    window.clearTimeout(timeoutTimer);
    if (signal) {
      signal.removeEventListener("abort", handleExternalAbort);
    }
  }
}
