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
