import { apiRequest } from "./client.js";

/**
 * @typedef {Object} PublicStats
 * @property {number | null} documents_processed Count over last 30 days (>=50) or null.
 * @property {number | null} questions_answered Count over last 30 days (>=50) or null.
 * @property {number | null} clauses_flagged Count over last 30 days (>=50) or null.
 * @property {number | null} median_processing_seconds Median seconds or null.
 * @property {number} languages_supported Supported language count.
 * @property {number} document_types_supported Supported document type count.
 * @property {number} window_days Aggregation window in days.
 */

/**
 * Fetch anonymous aggregate metrics for the public home page (H3).
 *
 * @returns {Promise<PublicStats>}
 */
export async function fetchPublicStats() {
  return apiRequest("/public/stats", { method: "GET", auth: false });
}

/**
 * Fetch searchable public legal aid directory entries.
 *
 * @param {"en" | "te"} [lang="en"] Output language.
 * @param {string} [q=""] Optional search query.
 * @returns {Promise<Array<Record<string, unknown>>>}
 */
export async function fetchPublicLegalAid(lang = "en", q = "") {
  const params = new URLSearchParams({ lang });
  if (q.trim()) {
    params.set("q", q.trim());
  }
  return apiRequest(`/public/legal-aid?${params.toString()}`, { method: "GET", auth: false });
}

/**
 * Fetch searchable public legal glossary entries.
 *
 * @param {"en" | "te"} [lang="en"] Output language.
 * @param {string} [q=""] Optional search query.
 * @returns {Promise<Array<Record<string, unknown>>>}
 */
export async function fetchPublicGlossary(lang = "en", q = "") {
  const params = new URLSearchParams({ lang });
  if (q.trim()) {
    params.set("q", q.trim());
  }
  return apiRequest(`/public/glossary?${params.toString()}`, { method: "GET", auth: false });
}

/**
 * Fetch active bilingual announcements for the public/app banner.
 *
 * @returns {Promise<Array<{ id: string, text_en: string, text_te: string, starts_at: string, ends_at: string }>>}
 */
export async function fetchActiveAnnouncements() {
  return apiRequest("/public/announcements/active", { method: "GET", auth: false });
}
