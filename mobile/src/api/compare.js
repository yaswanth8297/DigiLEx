import { apiRequest } from "./client.js";

/**
 * Compare two owned documents and receive added, removed, and changed clauses (FR24).
 *
 * @param {string} documentAId Baseline/older document UUID.
 * @param {string} documentBId Newer/second document UUID.
 * @param {"en" | "te"} lang Output language code.
 * @returns {Promise<any>} CompareResponse matching docs/API.md.
 */
export async function compareDocuments(documentAId, documentBId, lang) {
  return apiRequest("/compare", {
    method: "POST",
    body: {
      document_a_id: documentAId,
      document_b_id: documentBId,
      lang,
    },
    auth: true,
  });
}

/**
 * Load chronological case timeline combining documents and deadlines for one case tag (FR25).
 *
 * @param {string} caseId Case grouping name.
 * @returns {Promise<any>} CaseTimelineResponse matching docs/API.md.
 */
export async function getCaseTimeline(caseId) {
  return apiRequest(`/cases/${encodeURIComponent(caseId)}/timeline`, {
    method: "GET",
    auth: true,
  });
}
