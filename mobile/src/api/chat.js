import { apiRequest } from "./client.js";

/**
 * @typedef {Object} CitationSource
 * @property {string} source_id Source label (e.g. "S1").
 * @property {"document_clause" | "law_chunk"} kind Source origin type.
 * @property {string | null} [document_id] Document UUID for clause citations.
 * @property {number | null} [page_no] Source page number.
 * @property {string | null} [clause_no] Source clause identifier.
 * @property {string | null} [law_name] Indian law name for corpus citations.
 * @property {string | null} [section] Section identifier.
 * @property {string | null} [source_url] External official source URL.
 * @property {string} excerpt Supporting passage snippet.
 */

/**
 * Ask a grounded question about an owned document (FR9, FR10).
 *
 * @param {string} documentId Document UUID.
 * @param {string} question User question text.
 * @param {"en" | "te"} lang Preferred answer language.
 * @returns {Promise<any>} ChatAnswerResponse from docs/API.md.
 */
export async function sendChatQuestion(documentId, question, lang) {
  return apiRequest(`/documents/${documentId}/chat`, {
    method: "POST",
    body: { question, lang },
    auth: true,
  });
}

/**
 * Load saved chat history and citation sources for one document (FR10).
 *
 * @param {string} documentId Document UUID.
 * @returns {Promise<{ chat_id: string | null, document_id: string, created_at: string | null, messages: any[] }>}
 */
export async function getChatHistory(documentId) {
  return apiRequest(`/documents/${documentId}/chat`, {
    method: "GET",
    auth: true,
  });
}

/**
 * Submit thumbs up, thumbs down, or report feedback on an assistant answer (FR10).
 *
 * @param {string} messageId Assistant message UUID.
 * @param {"up" | "down" | "report"} rating Feedback value.
 * @param {string} [reason] Optional short reason when reporting.
 * @returns {Promise<{ message_id: string, feedback: string }>}
 */
export async function submitMessageFeedback(messageId, rating, reason) {
  return apiRequest(`/messages/${messageId}/feedback`, {
    method: "POST",
    body: reason ? { rating, reason } : { rating },
    auth: true,
  });
}
