const CACHE_KEY = "digilex_dashboard_cache_v1";

/**
 * Read cached dashboard snapshot synchronously so Home renders in < 2 s (FR14).
 *
 * @returns {{ documents: any[], deadlines: any[], redClauseCount: number, updatedAt: string | null }}
 */
export function loadDashboardCache() {
  try {
    const raw = window.localStorage.getItem(CACHE_KEY);
    if (!raw) {
      return { documents: [], deadlines: [], redClauseCount: 0, updatedAt: null };
    }
    const parsed = JSON.parse(raw);
    return {
      documents: Array.isArray(parsed?.documents) ? parsed.documents : [],
      deadlines: Array.isArray(parsed?.deadlines) ? parsed.deadlines : [],
      redClauseCount: Number(parsed?.redClauseCount ?? 0),
      updatedAt: parsed?.updatedAt ?? null,
    };
  } catch {
    return { documents: [], deadlines: [], redClauseCount: 0, updatedAt: null };
  }
}

/**
 * Persist dashboard snapshot for instant offline/cold-start Home rendering (FR14).
 *
 * @param {{ documents?: any[], deadlines?: any[], redClauseCount?: number }} snapshot Fresh snapshot fields.
 * @returns {void}
 */
export function saveDashboardCache(snapshot) {
  try {
    const prev = loadDashboardCache();
    window.localStorage.setItem(
      CACHE_KEY,
      JSON.stringify({
        documents: snapshot.documents ?? prev.documents,
        deadlines: snapshot.deadlines ?? prev.deadlines,
        redClauseCount: snapshot.redClauseCount ?? prev.redClauseCount,
        updatedAt: new Date().toISOString(),
      })
    );
  } catch {
    // Ignore storage quota errors cleanly.
  }
}
