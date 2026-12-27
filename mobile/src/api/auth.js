import { apiRequest } from "./client.js";
import { clearTokens, saveTokens } from "./tokenStorage.js";

/**
 * @typedef {Object} UserProfile
 * @property {string} id User UUID.
 * @property {string} email User email address.
 * @property {"citizen" | "lawyer" | "admin"} [role] Account role.
 * @property {"active" | "suspended"} [status] Account status.
 * @property {"pending" | "verified" | "rejected" | null} [verification_status] Lawyer verification state.
 * @property {"en" | "te"} language Preferred UI and AI output language.
 * @property {"normal" | "large" | "xlarge"} text_size Preferred text scale.
 * @property {string} created_at ISO-8601 timestamp.
 */

/**
 * @typedef {Object} AuthResponse
 * @property {string} access_token JWT access token (60 min expiry).
 * @property {string} refresh_token JWT refresh token.
 * @property {"bearer"} token_type Token scheme.
 * @property {number} expires_in Expiry in seconds.
 * @property {UserProfile} user Authenticated user profile.
 */

/**
 * Register a new citizen user account and store issued JWT tokens securely.
 *
 * @param {{ email: string, password: string, language?: "en" | "te", text_size?: "normal" | "large" | "xlarge" }} payload Registration fields.
 * @returns {Promise<AuthResponse>}
 */
export async function registerUser(payload) {
  const data = await apiRequest("/auth/register", {
    method: "POST",
    body: payload,
    auth: false,
  });
  await saveTokens({
    accessToken: data.access_token,
    refreshToken: data.refresh_token,
  });
  return data;
}

/**
 * Register a new lawyer account (starts with verification_status="pending").
 *
 * @param {{
 *   email: string,
 *   password: string,
 *   full_name: string,
 *   enrolment_no: string,
 *   state_bar_council: string,
 *   practice_areas?: string[],
 *   courts?: string[],
 *   languages?: string[],
 *   language?: "en" | "te",
 *   text_size?: "normal" | "large" | "xlarge",
 * }} payload Lawyer registration details.
 * @returns {Promise<AuthResponse>}
 */
export async function registerLawyer(payload) {
  const data = await apiRequest("/auth/lawyer/register", {
    method: "POST",
    body: payload,
    auth: false,
  });
  await saveTokens({
    accessToken: data.access_token,
    refreshToken: data.refresh_token,
  });
  return data;
}

/**
 * Sign in with email and password and store issued JWT tokens securely.
 *
 * @param {{ email: string, password: string }} payload Login credentials.
 * @returns {Promise<AuthResponse>}
 */
export async function loginUser(payload) {
  const data = await apiRequest("/auth/login", {
    method: "POST",
    body: payload,
    auth: false,
  });
  await saveTokens({
    accessToken: data.access_token,
    refreshToken: data.refresh_token,
  });
  return data;
}

/**
 * Fetch the authenticated user's profile from GET /api/v1/me.
 *
 * @returns {Promise<UserProfile>}
 */
export async function fetchMe() {
  return apiRequest("/me", { method: "GET", auth: true });
}

/**
 * Update the authenticated user's language or text size via PATCH /api/v1/me.
 *
 * @param {{ language?: "en" | "te", text_size?: "normal" | "large" | "xlarge" }} updates Editable profile fields.
 * @returns {Promise<UserProfile>}
 */
export async function updateMe(updates) {
  return apiRequest("/me", {
    method: "PATCH",
    body: updates,
    auth: true,
  });
}

/**
 * Permanently delete the authenticated user's account and clear stored tokens.
 *
 * @returns {Promise<void>}
 */
export async function deleteAccount() {
  await apiRequest("/me", { method: "DELETE", auth: true });
  await clearTokens();
}

/**
 * Request a 6-digit password reset code sent to the user's email address.
 *
 * @param {{ email: string }} payload Account email address.
 * @returns {Promise<{ message: string }>}
 */
export async function requestPasswordReset(payload) {
  return apiRequest("/auth/forgot-password", {
    method: "POST",
    body: payload,
    auth: false,
  });
}

/**
 * Verify a 6-digit email reset code and set a new password.
 *
 * @param {{ email: string, code: string, new_password: string }} payload Reset details.
 * @returns {Promise<{ message: string }>}
 */
export async function confirmPasswordReset(payload) {
  return apiRequest("/auth/reset-password", {
    method: "POST",
    body: payload,
    auth: false,
  });
}

/**
 * Clear local tokens without calling the backend (client-side sign out).
 *
 * @returns {Promise<void>}
 */
export async function signOutLocal() {
  await clearTokens();
}
