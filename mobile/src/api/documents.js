import { ApiError, REQUEST_TIMEOUT_MS, apiRequest, mapErrorCodeToI18nKey } from "./client.js";
import { getApiBaseUrl, getExtraApiHeaders } from "./config.js";
import { loadTokens } from "./tokenStorage.js";

/**
 * @typedef {Object} JobSummary
 * @property {string} id Job UUID.
 * @property {string} step Current processing pipeline step.
 * @property {string} status queued | running | completed | failed.
 * @property {string | null} [error] Optional error message.
 * @property {string} updated_at ISO-8601 timestamp.
 */

/**
 * @typedef {Object} DocumentItem
 * @property {string} id Document UUID.
 * @property {string} title Display title.
 * @property {string | null} [doc_type] Document category.
 * @property {string} language Detected or user-corrected language code.
 * @property {string | null} [case_id] Optional case group name.
 * @property {string} status uploaded | processing | ready | failed.
 * @property {number | null} [ocr_confidence] OCR confidence score (0-100).
 * @property {boolean} [ocr_warning] True when OCR confidence is below 70%.
 * @property {string} created_at ISO-8601 timestamp.
 * @property {JobSummary | null} [latest_job] Latest processing job state.
 * @property {string} [download_url] Signed file URL (detail endpoint only).
 */

/**
 * Upload a document file via XMLHttpRequest so the UI can display real progress (0-100%).
 *
 * @param {Object} params Upload arguments.
 * @param {File} params.file Validated PDF, DOCX, JPG, or PNG file (<= 15 MB).
 * @param {string} [params.title] Optional document title.
 * @param {string} [params.docType] Optional document type slug.
 * @param {string} [params.caseId] Optional case grouping name.
 * @param {string} [params.language] Optional language hint.
 * @param {(percent: number) => void} [params.onProgress] Progress callback receiving 0..100.
 * @returns {Promise<{ id: string, document_id: string, job_id: string, title: string, status: string }>}
 */
export async function uploadDocument({
  file,
  title,
  docType,
  caseId,
  language,
  onProgress,
}) {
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

  const { accessToken } = await loadTokens();
  const formData = new FormData();
  formData.append("file", file);
  if (title?.trim()) formData.append("title", title.trim());
  if (docType?.trim()) formData.append("doc_type", docType.trim());
  if (caseId?.trim()) formData.append("case_id", caseId.trim());
  if (language?.trim()) formData.append("language", language.trim());

  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${baseUrl}/api/v1/documents`, true);
    xhr.timeout = REQUEST_TIMEOUT_MS;
    xhr.setRequestHeader("Accept", "application/json");
    for (const [k, v] of Object.entries(getExtraApiHeaders(baseUrl))) {
      xhr.setRequestHeader(k, v);
    }
    if (accessToken) {
      xhr.setRequestHeader("Authorization", `Bearer ${accessToken}`);
    }

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable && typeof onProgress === "function") {
        onProgress(Math.min(100, Math.round((event.loaded / event.total) * 100)));
      }
    };

    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          resolve(JSON.parse(xhr.responseText));
        } catch {
          reject(
            new ApiError({
              code: "INTERNAL_ERROR",
              message: "Invalid upload response.",
              i18nKey: "errors.INTERNAL_ERROR",
              status: xhr.status,
            })
          );
        }
        return;
      }
      let code = xhr.status === 413 ? "FILE_TOO_LARGE" : `HTTP_${xhr.status}`;
      let message = "Upload failed.";
      try {
        const body = JSON.parse(xhr.responseText);
        if (body?.error) {
          code = body.error.code ?? code;
          message = body.error.message ?? message;
        }
      } catch {
        // Keep HTTP fallback code.
      }
      reject(
        new ApiError({
          code,
          message,
          i18nKey: mapErrorCodeToI18nKey(code),
          status: xhr.status,
        })
      );
    };

    xhr.onerror = () => {
      reject(
        new ApiError({
          code: "NETWORK_ERROR",
          message: "Upload network error.",
          i18nKey: "errors.NETWORK_ERROR",
        })
      );
    };

    xhr.ontimeout = () => {
      reject(
        new ApiError({
          code: "TIMEOUT",
          message: "Upload timed out.",
          i18nKey: "errors.TIMEOUT",
        })
      );
    };

    xhr.send(formData);
  });
}

/**
 * List documents owned by the authenticated user.
 *
 * @returns {Promise<DocumentItem[]>}
 */
export async function listDocuments() {
  return apiRequest("/documents", { method: "GET", auth: true });
}

/**
 * Fetch metadata, latest job status, and signed download URL for one document.
 *
 * @param {string} documentId Document UUID.
 * @param {AbortSignal} [signal] Optional AbortSignal.
 * @returns {Promise<DocumentItem>}
 */
export async function getDocument(documentId, signal) {
  return apiRequest(`/documents/${documentId}`, {
    method: "GET",
    auth: true,
    signal,
  });
}

/**
 * Update document metadata (such as corrected detected language per FR5).
 *
 * @param {string} documentId Document UUID.
 * @param {{ title?: string, language?: "en" | "te" | "hi" | "sa", doc_type?: string }} patch Fields to update.
 * @returns {Promise<DocumentItem>}
 */
export async function updateDocument(documentId, patch) {
  return apiRequest(`/documents/${documentId}`, {
    method: "PATCH",
    body: patch,
    auth: true,
  });
}

/**
 * Permanently delete a document and its stored file.
 *
 * @param {string} documentId Document UUID.
 * @returns {Promise<void>}
 */
export async function deleteDocument(documentId) {
  await apiRequest(`/documents/${documentId}`, { method: "DELETE", auth: true });
}

/**
 * Fetch plain-language summary, structured fields, and clause risks in English or Telugu.
 *
 * @param {string} documentId Document UUID.
 * @param {"en" | "te"} lang Output language.
 * @param {"simple" | "detailed"} [readingLevel="simple"] Preferred reading level (FR22).
 * @returns {Promise<any>} AnalysisResponse payload from docs/API.md.
 */
export async function getDocumentAnalysis(documentId, lang, readingLevel = "simple") {
  const qs = `lang=${encodeURIComponent(lang)}&reading_level=${encodeURIComponent(readingLevel)}`;
  return apiRequest(`/documents/${documentId}/analysis?${qs}`, {
    method: "GET",
    auth: true,
  });
}

/**
 * Fetch segmented clauses with risk levels and localized explanations.
 *
 * @param {string} documentId Document UUID.
 * @param {"en" | "te"} lang Output language.
 * @param {"risk" | "order"} [sort="risk"] Sort mode (red first or reading order).
 * @returns {Promise<any[]>}
 */
export async function getDocumentClauses(documentId, lang, sort = "risk") {
  const qs = `lang=${encodeURIComponent(lang)}&sort=${encodeURIComponent(sort)}`;
  return apiRequest(`/documents/${documentId}/clauses?${qs}`, {
    method: "GET",
    auth: true,
  });
}
