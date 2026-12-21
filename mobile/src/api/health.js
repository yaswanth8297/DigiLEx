import { ApiError, apiRequest } from "./client.js";
import { getApiBaseUrl } from "./config.js";

/**
 * @typedef {Object} HealthPayload
 * @property {"ok"} status Service liveness status.
 * @property {string} version Backend application version.
 * @property {string} time Current server timestamp in ISO-8601 format.
 */

/**
 * Call GET /api/v1/health using the shared API client.
 *
 * @param {{ onWaking?: () => void, signal?: AbortSignal }} [options] Optional waking callback and AbortSignal.
 * @returns {Promise<{ state: "healthy" | "offline" | "error", data?: HealthPayload, baseUrl: string | null, errorCode?: string, errorKey?: string }>}
 */
export async function checkBackendHealth(options = {}) {
  const { url: baseUrl, errorCode, errorKey } = getApiBaseUrl();
  if (!baseUrl) {
    return {
      state: "error",
      baseUrl: null,
      errorCode: errorCode ?? "MISSING_API_URL",
      errorKey: errorKey ?? "errors.MISSING_API_URL",
    };
  }

  try {
    /** @type {HealthPayload} */
    const data = await apiRequest("/health", {
      method: "GET",
      auth: false,
      onWaking: options.onWaking,
      signal: options.signal,
    });
    return { state: "healthy", baseUrl, data };
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw error;
    }
    if (error instanceof ApiError && error.code === "OFFLINE") {
      return { state: "offline", baseUrl };
    }
    if (error instanceof ApiError) {
      return {
        state: "error",
        baseUrl,
        errorCode: error.code,
        errorKey: error.i18nKey,
      };
    }
    return {
      state: "error",
      baseUrl,
      errorCode: "NETWORK_ERROR",
      errorKey: "errors.NETWORK_ERROR",
    };
  }
}
