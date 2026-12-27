import { ApiError, REQUEST_TIMEOUT_MS, apiRequest, mapErrorCodeToI18nKey } from "./client.js";
import { getApiBaseUrl, getExtraApiHeaders } from "./config.js";
import { loadTokens } from "./tokenStorage.js";

/**
 * @typedef {Object} DeadlineItem
 * @property {string} id Deadline UUID.
 * @property {string} document_id Owning document UUID.
 * @property {string | null} [document_title] Parent document title.
 * @property {string} title Short deadline description.
 * @property {string | null} due_date ISO date (YYYY-MM-DD) or null if awaiting base_date.
 * @property {string} base_text Original document sentence/phrase.
 * @property {boolean} confirmed True when user confirmed the deadline.
 * @property {boolean} reminder_sent Reminder sent indicator.
 * @property {boolean} needs_base_date True when relative deadline needs a user base date.
 * @property {number | null} [relative_days] Offset in days for relative deadlines.
 */

/**
 * List deadlines belonging to the authenticated user (FR12, FR13).
 *
 * @param {string} [documentId] Optional filter by document UUID.
 * @returns {Promise<DeadlineItem[]>}
 */
export async function listDeadlines(documentId) {
  const qs = documentId ? `?document_id=${encodeURIComponent(documentId)}` : "";
  return apiRequest(`/deadlines${qs}`, { method: "GET", auth: true });
}

/**
 * Confirm, edit, or resolve a relative deadline by providing base_date (FR13).
 *
 * @param {string} deadlineId Deadline UUID.
 * @param {{ title?: string, due_date?: string, base_date?: string, confirmed?: boolean, clear_due_date?: boolean }} patch Fields to update.
 * @returns {Promise<DeadlineItem>}
 */
export async function updateDeadline(deadlineId, patch) {
  return apiRequest(`/deadlines/${deadlineId}`, {
    method: "PATCH",
    body: patch,
    auth: true,
  });
}

/**
 * Permanently delete a deadline owned by the authenticated user.
 *
 * @param {string} deadlineId Deadline UUID.
 * @returns {Promise<void>}
 */
export async function deleteDeadline(deadlineId) {
  await apiRequest(`/deadlines/${deadlineId}`, {
    method: "DELETE",
    auth: true,
  });
}

/**
 * Download an RFC 5545 .ics calendar file for a dated deadline (FR13).
 *
 * @param {string} deadlineId Deadline UUID.
 * @returns {Promise<string>} Raw iCalendar (.ics) text.
 */
export async function exportDeadlineIcs(deadlineId) {
  const { url: baseUrl, errorCode, errorKey } = getApiBaseUrl();
  if (!baseUrl) {
    throw new ApiError({
      code: errorCode ?? "MISSING_API_URL",
      message: "API base URL missing.",
      i18nKey: errorKey ?? "errors.MISSING_API_URL",
    });
  }
  const { accessToken } = await loadTokens();
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

  try {
    const response = await fetch(`${baseUrl}/api/v1/deadlines/${deadlineId}/ics`, {
      method: "GET",
      headers: {
        Accept: "text/calendar",
        ...getExtraApiHeaders(baseUrl),
        ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
      },
      signal: controller.signal,
    });
    if (!response.ok) {
      let code = `HTTP_${response.status}`;
      let message = "Failed to export calendar file.";
      try {
        const body = await response.json();
        if (body?.error) {
          code = body.error.code ?? code;
          message = body.error.message ?? message;
        }
      } catch {
        // Keep HTTP fallback code.
      }
      throw new ApiError({
        code,
        message,
        i18nKey: mapErrorCodeToI18nKey(code),
        status: response.status,
      });
    }
    return await response.text();
  } finally {
    window.clearTimeout(timer);
  }
}
