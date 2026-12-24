import { apiRequest } from "./client.js";

/**
 * Fetch operational counts for the verified lawyer dashboard.
 * @returns {Promise<{ open_cases: number, hearings_this_week: number, overdue_tasks: number, documents_processing: number }>}
 */
export async function fetchLawyerDashboard() {
  return apiRequest("/lawyer/dashboard", { method: "GET", auth: true });
}

/**
 * Fetch upcoming hearings across all owned cases for the next N days.
 * @param {number} [days=30] Window size in days.
 * @returns {Promise<Array<Record<string, any>>>}
 */
export async function fetchUpcomingHearings(days = 30) {
  return apiRequest(`/lawyer/hearings/upcoming?days=${encodeURIComponent(String(days))}`, {
    method: "GET",
    auth: true,
  });
}

/**
 * Search the shared Indian law corpus by keyword and optional section.
 * @param {{ q: string, section?: string, limit?: number }} params Search query.
 * @returns {Promise<Array<Record<string, any>>>}
 */
export async function searchLawyerLaw({ q, section = "", limit = 15 }) {
  const sp = new URLSearchParams({ q: q.trim(), limit: String(limit) });
  if (section.trim()) sp.set("section", section.trim());
  return apiRequest(`/lawyer/search/law?${sp.toString()}`, { method: "GET", auth: true });
}

/**
 * List owned cases with search, filters, and pagination.
 * @param {{ q?: string, status?: string, stage?: string, tag?: string, page?: number, page_size?: number }} [params]
 * @returns {Promise<{ items: Array<Record<string, any>>, total: number, page: number, page_size: number }>}
 */
export async function listLawyerCases(params = {}) {
  const sp = new URLSearchParams();
  if (params.q?.trim()) sp.set("q", params.q.trim());
  if (params.status) sp.set("status", params.status);
  if (params.stage?.trim()) sp.set("stage", params.stage.trim());
  if (params.tag?.trim()) sp.set("tag", params.tag.trim());
  sp.set("page", String(params.page || 1));
  sp.set("page_size", String(params.page_size || 20));
  return apiRequest(`/lawyer/cases?${sp.toString()}`, { method: "GET", auth: true });
}

/**
 * Create a new lawyer case workspace.
 * @param {Record<string, any>} payload Case metadata.
 * @returns {Promise<Record<string, any>>}
 */
export async function createLawyerCase(payload) {
  return apiRequest("/lawyer/cases", { method: "POST", body: payload, auth: true });
}

/**
 * Get a single owned case by ID.
 * @param {string} caseId Case UUID.
 * @returns {Promise<Record<string, any>>}
 */
export async function getLawyerCase(caseId) {
  return apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}`, { method: "GET", auth: true });
}

/**
 * List documents linked to an owned case.
 * @param {string} caseId Case UUID.
 * @returns {Promise<Array<Record<string, any>>>}
 */
export async function listCaseDocuments(caseId) {
  return apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/documents`, {
    method: "GET",
    auth: true,
  });
}

/**
 * Upload a document file directly into a case workspace.
 * @param {string} caseId Case UUID.
 * @param {File} file Document file.
 * @param {{ title?: string, doc_type?: string, language?: string }} [meta] Optional metadata.
 * @returns {Promise<Record<string, any>>}
 */
export async function uploadCaseDocument(caseId, file, meta = {}) {
  const form = new FormData();
  form.append("file", file);
  if (meta.title) form.append("title", meta.title);
  if (meta.doc_type) form.append("doc_type", meta.doc_type);
  if (meta.language) form.append("language", meta.language);
  return apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/documents`, {
    method: "POST",
    body: form,
    auth: true,
  });
}

/**
 * Fetch document clauses in professional or plain citizen mode.
 * @param {string} documentId Document UUID.
 * @param {"professional" | "plain"} [mode="professional"] View mode.
 * @returns {Promise<Record<string, any>>}
 */
export async function fetchLawyerDocumentClauses(documentId, mode = "professional") {
  return apiRequest(
    `/lawyer/documents/${encodeURIComponent(documentId)}/clauses?mode=${encodeURIComponent(mode)}`,
    { method: "GET", auth: true }
  );
}

/**
 * Compare two documents inside the same owned case.
 * @param {string} caseId Case UUID.
 * @param {{ document_a_id: string, document_b_id: string, lang?: "en" | "te" }} payload Document pair.
 * @returns {Promise<Record<string, any>>}
 */
export async function compareCaseDocuments(caseId, payload) {
  return apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/compare`, {
    method: "POST",
    body: payload,
    auth: true,
  });
}

/**
 * Fetch the latest generated case brief.
 * @param {string} caseId Case UUID.
 * @returns {Promise<Record<string, any>>}
 */
export async function getCaseBrief(caseId) {
  return apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/brief`, {
    method: "GET",
    auth: true,
  });
}

/**
 * Generate or regenerate a new versioned case brief.
 * @param {string} caseId Case UUID.
 * @param {"en" | "te"} [lang] Output language.
 * @returns {Promise<Record<string, any>>}
 */
export async function generateCaseBrief(caseId, lang) {
  return apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/brief`, {
    method: "POST",
    body: lang ? { lang } : {},
    auth: true,
    timeoutMs: 90_000,
  });
}

/**
 * Save lawyer edits to sections on the latest stored brief.
 * @param {string} caseId Case UUID.
 * @param {Record<string, any>} sections Edited brief sections.
 * @returns {Promise<Record<string, any>>}
 */
export async function patchCaseBrief(caseId, sections) {
  return apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/brief`, {
    method: "PATCH",
    body: sections,
    auth: true,
  });
}

/**
 * Export complete case package (brief, timeline, notes, hearings, tasks, evidence, authorities).
 * @param {string} caseId Case UUID.
 * @returns {Promise<Record<string, any>>}
 */
export async function exportCaseJson(caseId) {
  return apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/export`, {
    method: "GET",
    auth: true,
  });
}

/**
 * Fetch extended timeline for a case (documents, filings, deadlines, hearings, notes).
 * @param {string} caseId Case UUID.
 * @returns {Promise<Record<string, any>>}
 */
export async function getCaseTimeline(caseId) {
  return apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/timeline`, {
    method: "GET",
    auth: true,
  });
}

export const listCaseNotes = (caseId) =>
  apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/notes`, { method: "GET", auth: true });
export const createCaseNote = (caseId, body) =>
  apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/notes`, {
    method: "POST",
    body,
    auth: true,
  });
export const deleteCaseNote = (caseId, noteId) =>
  apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/notes/${encodeURIComponent(noteId)}`, {
    method: "DELETE",
    auth: true,
  });

export const listCaseHearings = (caseId) =>
  apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/hearings`, { method: "GET", auth: true });
export const createCaseHearing = (caseId, body) =>
  apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/hearings`, {
    method: "POST",
    body,
    auth: true,
  });
export const deleteCaseHearing = (caseId, hearingId) =>
  apiRequest(
    `/lawyer/cases/${encodeURIComponent(caseId)}/hearings/${encodeURIComponent(hearingId)}`,
    { method: "DELETE", auth: true }
  );

export const listCaseTasks = (caseId) =>
  apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/tasks`, { method: "GET", auth: true });
export const createCaseTask = (caseId, body) =>
  apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/tasks`, {
    method: "POST",
    body,
    auth: true,
  });
export const updateCaseTask = (caseId, taskId, body) =>
  apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/tasks/${encodeURIComponent(taskId)}`, {
    method: "PATCH",
    body,
    auth: true,
  });
export const deleteCaseTask = (caseId, taskId) =>
  apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/tasks/${encodeURIComponent(taskId)}`, {
    method: "DELETE",
    auth: true,
  });

export const listCaseEvidence = (caseId) =>
  apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/evidence`, { method: "GET", auth: true });
export const createCaseEvidence = (caseId, body) =>
  apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/evidence`, {
    method: "POST",
    body,
    auth: true,
  });
export const updateCaseEvidence = (caseId, evidenceId, body) =>
  apiRequest(
    `/lawyer/cases/${encodeURIComponent(caseId)}/evidence/${encodeURIComponent(evidenceId)}`,
    { method: "PATCH", body, auth: true }
  );
export const deleteCaseEvidence = (caseId, evidenceId) =>
  apiRequest(
    `/lawyer/cases/${encodeURIComponent(caseId)}/evidence/${encodeURIComponent(evidenceId)}`,
    { method: "DELETE", auth: true }
  );

export const listCaseAuthorities = (caseId) =>
  apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/authorities`, {
    method: "GET",
    auth: true,
  });
export const addCaseAuthority = (caseId, body) =>
  apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/authorities`, {
    method: "POST",
    body,
    auth: true,
  });
export const deleteCaseAuthority = (caseId, authorityId) =>
  apiRequest(
    `/lawyer/cases/${encodeURIComponent(caseId)}/authorities/${encodeURIComponent(authorityId)}`,
    { method: "DELETE", auth: true }
  );

export const getCaseChatHistory = (caseId) =>
  apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/chat`, { method: "GET", auth: true });
export const askCaseChat = (caseId, payload) =>
  apiRequest(`/lawyer/cases/${encodeURIComponent(caseId)}/chat`, {
    method: "POST",
    body: payload,
    auth: true,
    timeoutMs: 90_000,
  });
