import { apiRequest } from "./client.js";

/**
 * @typedef {Object} GlossaryItem
 * @property {string} id Stable term identifier.
 * @property {string} term Legal term label.
 * @property {string} definition Plain-language explanation.
 * @property {string} example Short everyday example.
 * @property {string} language en | te.
 * @property {boolean} [needs_human_review] Review notice flag.
 */

/**
 * Fetch public glossary entries in English or Telugu (FR17).
 *
 * @param {"en" | "te"} lang Language code.
 * @param {string} [query] Optional search keyword.
 * @returns {Promise<GlossaryItem[]>}
 */
export async function fetchGlossary(lang, query = "") {
  const params = new URLSearchParams({ lang });
  if (query.trim()) {
    params.set("q", query.trim());
  }
  return apiRequest(`/content/glossary?${params.toString()}`, {
    method: "GET",
    auth: false,
  });
}
