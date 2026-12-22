import { apiRequest } from "./client.js";

/**
 * @typedef {Object} DraftQuestion
 * @property {string} key Answer field identifier.
 * @property {string} label Localized question prompt.
 * @property {boolean} [required] Whether user must answer this field.
 */

/**
 * @typedef {Object} DraftTemplateInfo
 * @property {string} id Template slug (e.g. reply_to_notice, rti_application, complaint_letter).
 * @property {string} title Localized template title.
 * @property {string} description Localized short description.
 * @property {DraftQuestion[]} questions Guided questions for the template.
 */

/**
 * @typedef {Object} DraftResponse
 * @property {string} template Template slug.
 * @property {string} language Output language code (en | te).
 * @property {string} title Draft heading.
 * @property {string} draft_text Editable generated draft body.
 * @property {string} disclaimer Legal disclaimer string.
 * @property {boolean} [needs_lawyer_review] Whether lawyer review is recommended.
 * @property {string} model Model used to generate the draft.
 */

/**
 * Load available draft templates and guided questions in English or Telugu (FR20).
 *
 * @param {"en" | "te"} lang Language code.
 * @returns {Promise<DraftTemplateInfo[]>}
 */
export async function fetchDraftTemplates(lang) {
  return apiRequest(`/drafts/templates?lang=${encodeURIComponent(lang)}`, {
    method: "GET",
    auth: false,
  });
}

/**
 * Generate an editable draft from a selected template and user answers (FR20).
 *
 * @param {string} template Template identifier.
 * @param {Record<string, string>} answers User responses keyed by DraftQuestion.key.
 * @param {"en" | "te"} lang Output language code.
 * @returns {Promise<DraftResponse>}
 */
export async function createDraft(template, answers, lang) {
  return apiRequest("/drafts", {
    method: "POST",
    body: { template, answers, lang },
    auth: true,
  });
}
