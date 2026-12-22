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
 * @typedef {Object} RightsCardItem
 * @property {string} id Stable card identifier.
 * @property {string} topic Topic slug (tenant, consumer, arrest, women_safety).
 * @property {string} title Card heading.
 * @property {string} summary Short summary sentence.
 * @property {string[]} points Bullet list of key rights.
 * @property {string} language en | te.
 * @property {boolean} [needs_human_review] Review notice flag.
 */

/**
 * @typedef {Object} ChecklistItem
 * @property {string} doc_type Document type slug.
 * @property {string} title Checklist title.
 * @property {string} lawyer_warning Urgent guidance text.
 * @property {string[]} steps Ordered checklist steps.
 * @property {boolean} urgent True when urgent lawyer escalation warning applies.
 * @property {string} language en | te.
 * @property {boolean} [needs_human_review] Review notice flag.
 */

/**
 * @typedef {Object} LegalAidItem
 * @property {string} id Stable contact identifier.
 * @property {string} category legal_aid | emergency | helpline.
 * @property {string} name Organisation or helpline name.
 * @property {string} description Short description of service.
 * @property {string} region Coverage area label.
 * @property {string} phone Phone number for tap-to-call.
 * @property {string} [website] Optional official website URL.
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

/**
 * Fetch searchable Know Your Rights cards in English or Telugu (FR23).
 *
 * @param {"en" | "te"} lang Language code.
 * @param {string} [query] Optional search keyword.
 * @param {string} [topic] Optional topic slug filter.
 * @returns {Promise<RightsCardItem[]>}
 */
export async function fetchRightsCards(lang, query = "", topic = "") {
  const params = new URLSearchParams({ lang });
  if (query.trim()) {
    params.set("q", query.trim());
  }
  if (topic.trim()) {
    params.set("topic", topic.trim());
  }
  return apiRequest(`/content/rights?${params.toString()}`, {
    method: "GET",
    auth: false,
  });
}

/**
 * Fetch next-steps checklists by document type with urgent lawyer warnings (FR18).
 *
 * @param {"en" | "te"} lang Language code.
 * @param {string} [docType] Optional document type slug.
 * @returns {Promise<ChecklistItem[]>}
 */
export async function fetchChecklists(lang, docType = "") {
  const params = new URLSearchParams({ lang });
  if (docType.trim()) {
    params.set("doc_type", docType.trim());
  }
  return apiRequest(`/content/checklists?${params.toString()}`, {
    method: "GET",
    auth: false,
  });
}

/**
 * Fetch searchable free legal aid contacts and helplines including DLSA and 15100 (FR21).
 *
 * @param {"en" | "te"} lang Language code.
 * @param {string} [query] Optional search keyword.
 * @returns {Promise<LegalAidItem[]>}
 */
export async function fetchLegalAid(lang, query = "") {
  const params = new URLSearchParams({ lang });
  if (query.trim()) {
    params.set("q", query.trim());
  }
  return apiRequest(`/content/aid?${params.toString()}`, {
    method: "GET",
    auth: false,
  });
}
