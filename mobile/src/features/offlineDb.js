import Dexie from "dexie";

const MAX_CACHED_SUMMARIES = 20;

const db = new Dexie("digilex_offline_v1");
db.version(1).stores({
  summaries: "key, document_id, language, updated_at",
  content: "key, kind, language, updated_at",
});
db.version(2).stores({
  summaries: "key, document_id, language, updated_at",
  content: "key, kind, language, updated_at",
  lawyerCases: "case_id, updated_at",
});

/**
 * Save a document analysis summary into IndexedDB and retain only the 20 most recent (FR26).
 *
 * @param {Object} params Summary cache entry.
 * @param {string} params.documentId Document UUID.
 * @param {"en" | "te"} params.language Output language code.
 * @param {"simple" | "detailed"} [params.readingLevel="simple"] Reading level used.
 * @param {string} [params.title] Document display title.
 * @param {any} params.data Full AnalysisResponse JSON payload.
 * @returns {Promise<void>}
 */
export async function saveCachedSummary({
  documentId,
  language,
  readingLevel = "simple",
  title = "",
  data,
}) {
  if (!documentId || !data) return;
  try {
    const key = `${documentId}:${language}:${readingLevel}`;
    await db.summaries.put({
      key,
      document_id: documentId,
      language,
      reading_level: readingLevel,
      title,
      updated_at: Date.now(),
      data,
    });

    const total = await db.summaries.count();
    if (total > MAX_CACHED_SUMMARIES) {
      const oldest = await db.summaries
        .orderBy("updated_at")
        .limit(total - MAX_CACHED_SUMMARIES)
        .primaryKeys();
      if (oldest.length > 0) {
        await db.summaries.bulkDelete(oldest);
      }
    }
  } catch {
    // Ignore IndexedDB quota/availability errors gracefully.
  }
}

/**
 * Load a cached document summary from IndexedDB for offline reading (FR26).
 *
 * Falls back to any cached reading level for the same (documentId, language) if exact key missing.
 *
 * @param {string} documentId Document UUID.
 * @param {"en" | "te"} language Preferred output language.
 * @param {"simple" | "detailed"} [readingLevel="simple"] Preferred reading level.
 * @returns {Promise<{ data: any, updatedAt: number, title: string } | null>}
 */
export async function loadCachedSummary(documentId, language, readingLevel = "simple") {
  if (!documentId) return null;
  try {
    const exact = await db.summaries.get(`${documentId}:${language}:${readingLevel}`);
    if (exact) {
      return { data: exact.data, updatedAt: exact.updated_at, title: exact.title };
    }
    const candidates = await db.summaries
      .where("document_id")
      .equals(documentId)
      .toArray();
    if (candidates.length === 0) return null;
    candidates.sort((a, b) => b.updated_at - a.updated_at);
    const sameLang = candidates.find((row) => row.language === language) ?? candidates[0];
    return { data: sameLang.data, updatedAt: sameLang.updated_at, title: sameLang.title };
  } catch {
    return null;
  }
}

/**
 * Save curated content (glossary, rights cards, checklists, legal aid) into IndexedDB (FR26).
 *
 * @param {string} kind glossary | rights | checklists | aid.
 * @param {"en" | "te"} language Language code.
 * @param {any[]} items Array of content items.
 * @returns {Promise<void>}
 */
export async function saveOfflineContent(kind, language, items) {
  if (!Array.isArray(items)) return;
  try {
    await db.content.put({
      key: `${kind}:${language}`,
      kind,
      language,
      updated_at: Date.now(),
      items,
    });
  } catch {
    // Ignore IndexedDB errors cleanly.
  }
}

/**
 * Read cached curated content from IndexedDB (FR26).
 *
 * @param {string} kind glossary | rights | checklists | aid.
 * @param {"en" | "te"} language Language code.
 * @returns {Promise<any[]>}
 */
export async function loadOfflineContent(kind, language) {
  try {
    const row = await db.content.get(`${kind}:${language}`);
    return Array.isArray(row?.items) ? row.items : [];
  } catch {
    return [];
  }
}

/**
 * Remove all cached private document summaries on sign-out or account deletion (FR15).
 *
 * @returns {Promise<void>}
 */
export async function clearOfflineSummaries() {
  try {
    await db.summaries.clear();
  } catch {
    // Ignore errors during cleanup.
  }
}

/**
 * Save a lawyer case bundle (brief, notes, hearings, tasks, evidence, authorities, clauses)
 * into IndexedDB for court-room offline mode (L14).
 *
 * @param {string} caseId Case UUID.
 * @param {Record<string, any>} bundle Complete offline case snapshot.
 * @returns {Promise<void>}
 */
export async function saveOfflineLawyerCase(caseId, bundle) {
  if (!caseId || !bundle) return;
  try {
    await db.lawyerCases.put({
      case_id: caseId,
      updated_at: Date.now(),
      bundle,
    });
  } catch {
    // Ignore IndexedDB quota/availability errors gracefully.
  }
}

/**
 * Load a cached lawyer case bundle from IndexedDB for court-room offline mode (L14).
 *
 * @param {string} caseId Case UUID.
 * @returns {Promise<{ bundle: Record<string, any>, updatedAt: number } | null>}
 */
export async function loadOfflineLawyerCase(caseId) {
  if (!caseId) return null;
  try {
    const row = await db.lawyerCases.get(caseId);
    return row ? { bundle: row.bundle, updatedAt: row.updated_at } : null;
  } catch {
    return null;
  }
}

/**
 * Remove a cached lawyer case bundle from IndexedDB.
 *
 * @param {string} caseId Case UUID.
 * @returns {Promise<void>}
 */
export async function removeOfflineLawyerCase(caseId) {
  if (!caseId) return;
  try {
    await db.lawyerCases.delete(caseId);
  } catch {
    // Ignore cleanup errors.
  }
}

/**
 * List IDs of cases currently available offline in IndexedDB (L14).
 *
 * @returns {Promise<string[]>}
 */
export async function listOfflineLawyerCaseIds() {
  try {
    return await db.lawyerCases.toCollection().primaryKeys();
  } catch {
    return [];
  }
}
