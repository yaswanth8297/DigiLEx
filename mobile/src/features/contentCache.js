const PREFIX = "digilex_content_cache_v1_";

/**
 * Build cache key scoped by content category and language.
 *
 * @param {string} kind glossary | rights | checklists | aid.
 * @param {"en" | "te"} lang Language code.
 * @returns {string} Storage key.
 */
function buildKey(kind, lang) {
  return `${PREFIX}${kind}_${lang === "te" ? "te" : "en"}`;
}

/**
 * Read cached curated content items synchronously for offline viewing (FR23, FR26).
 *
 * @param {string} kind glossary | rights | checklists | aid.
 * @param {"en" | "te"} lang Language code.
 * @returns {any[]} Cached items array (empty if not cached).
 */
export function loadCachedContent(kind, lang) {
  try {
    const raw = window.localStorage.getItem(buildKey(kind, lang));
    if (!raw) {
      return [];
    }
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed?.items) ? parsed.items : [];
  } catch {
    return [];
  }
}

/**
 * Save curated content items to local cache so Learn and Legal Aid work offline.
 *
 * @param {string} kind glossary | rights | checklists | aid.
 * @param {"en" | "te"} lang Language code.
 * @param {any[]} items Content array from the API.
 * @returns {void}
 */
export function saveCachedContent(kind, lang, items) {
  if (!Array.isArray(items)) {
    return;
  }
  try {
    window.localStorage.setItem(
      buildKey(kind, lang),
      JSON.stringify({
        items,
        updatedAt: new Date().toISOString(),
      })
    );
  } catch {
    // Ignore storage quota errors cleanly.
  }
}
