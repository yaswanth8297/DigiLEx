export const NEXT_STORAGE_KEY = "digilex_pending_next";

const ALLOWED_EXACT_ROUTES = new Set([
  "/",
  "/dashboard",
  "/documents",
  "/documents/add",
  "/ask",
  "/deadlines",
  "/next-steps",
  "/drafts",
  "/compare",
  "/timeline",
  "/learn",
  "/settings",
  "/lawyer",
  "/lawyer/cases",
  "/lawyer/calendar",
  "/lawyer/search",
  "/admin",
]);

const ALLOWED_PREFIX_PATTERNS = [
  /^\/documents\/[a-zA-Z0-9_-]+\/(processing|summary|clauses|chat)$/,
  /^\/cases\/[a-zA-Z0-9_-]+\/timeline$/,
  /^\/lawyer\/cases\/[a-zA-Z0-9_-]+$/,
];

/**
 * Validate a post-login redirect path against an explicit allowlist to prevent open redirects.
 *
 * @param {string | null | undefined} raw Candidate redirect path.
 * @returns {string | null} Safe internal path, or null if invalid.
 */
export function validateNextPath(raw) {
  if (!raw || typeof raw !== "string") {
    return null;
  }
  const trimmed = raw.trim();
  if (!trimmed.startsWith("/") || trimmed.startsWith("//") || trimmed.includes("://")) {
    return null;
  }
  // Reject control chars or backslashes that browsers may normalize as scheme-relative.
  if (trimmed.includes("\\") || /[\r\n\t]/.test(trimmed)) {
    return null;
  }
  const pathname = trimmed.split("?")[0].split("#")[0];
  if (ALLOWED_EXACT_ROUTES.has(pathname)) {
    return pathname;
  }
  if (ALLOWED_PREFIX_PATTERNS.some((pattern) => pattern.test(pathname))) {
    return pathname;
  }
  return null;
}

/**
 * Return the default home route for an authenticated user role.
 *
 * @param {string | null | undefined} role User role ("citizen" | "lawyer" | "admin").
 * @returns {string}
 */
export function getRoleHome(role) {
  if (role === "admin") {
    return "/admin";
  }
  if (role === "lawyer") {
    return "/lawyer";
  }
  return "/dashboard";
}

/**
 * Check whether a user role is permitted to access a known route path.
 *
 * @param {string} path Validated internal route path.
 * @param {string | null | undefined} role Authenticated user role.
 * @returns {boolean}
 */
export function isRoleAllowedForPath(path, role) {
  const normalizedRole = role || "citizen";
  if (path.startsWith("/admin")) {
    return normalizedRole === "admin";
  }
  if (path.startsWith("/lawyer")) {
    return normalizedRole === "lawyer";
  }
  if (normalizedRole === "admin") {
    return false;
  }
  return true;
}

export function readStoredNext() {
  try {
    return validateNextPath(window.sessionStorage.getItem(NEXT_STORAGE_KEY));
  } catch {
    return null;
  }
}

export function writeStoredNext(path) {
  const safe = validateNextPath(path);
  try {
    if (safe) {
      window.sessionStorage.setItem(NEXT_STORAGE_KEY, safe);
    } else {
      window.sessionStorage.removeItem(NEXT_STORAGE_KEY);
    }
  } catch {
    // Ignore storage quota/privacy mode errors.
  }
  return safe;
}
