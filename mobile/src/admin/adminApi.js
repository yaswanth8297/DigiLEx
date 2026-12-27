import { getApiBaseUrl, getExtraApiHeaders } from "../api/config.js";
import { useAdminStore } from "./adminStore.js";

/**
 * Perform an authenticated HTTP request using the in-memory admin token only.
 *
 * @param {string} path Route relative to /api/v1 (e.g. "/admin/metrics").
 * @param {{ method?: string, body?: any, tokenOverride?: string | null, expectCsv?: boolean }} [options]
 * @returns {Promise<any>}
 */
export async function adminRequest(path, options = {}) {
  const { method = "GET", body, tokenOverride = null, expectCsv = false } = options;
  const resolved = getApiBaseUrl();
  if (!resolved.url) {
    throw new Error(resolved.errorCode || "MISSING_API_URL");
  }
  const baseUrl = resolved.url;
  const token = tokenOverride ?? useAdminStore.getState().accessToken;

  const headers = { ...getExtraApiHeaders(baseUrl) };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  const isForm = typeof FormData !== "undefined" && body instanceof FormData;
  if (body !== undefined && !isForm) {
    headers["Content-Type"] = "application/json";
  }

  const response = await fetch(`${baseUrl}/api/v1${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : isForm ? body : JSON.stringify(body),
  });

  if (response.status === 401 && !tokenOverride) {
    useAdminStore.getState().clearAdminSession();
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    let code = `HTTP_${response.status}`;
    try {
      const errData = await response.json();
      if (errData?.error?.message) message = errData.error.message;
      if (errData?.error?.code) code = errData.error.code;
    } catch {
      // Non-JSON error body.
    }
    const err = new Error(message);
    err.status = response.status;
    err.code = code;
    throw err;
  }

  if (response.status === 204) return null;
  if (expectCsv) return response.text();
  return response.json();
}

/**
 * Trigger a browser download for a CSV export fetched from an admin log endpoint.
 * @param {string} path API path with query params (format=csv appended automatically).
 * @param {string} filename Download filename.
 */
export async function downloadAdminCsv(path, filename) {
  const sep = path.includes("?") ? "&" : "?";
  const csvText = await adminRequest(`${path}${sep}format=csv`, { expectCsv: true });
  const blob = new Blob([csvText], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}
