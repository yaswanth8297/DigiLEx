import { Capacitor } from "@capacitor/core";
import { SecureStoragePlugin } from "capacitor-secure-storage-plugin";

const ACCESS_TOKEN_KEY = "digilex_access_token";
const REFRESH_TOKEN_KEY = "digilex_refresh_token";

/** @type {Map<string, string>} */
const memoryFallback = new Map();

/**
 * Check whether native Android/iOS Keystore-backed storage is available.
 *
 * @returns {boolean}
 */
function isNativePlatform() {
  return Capacitor.isNativePlatform();
}

/**
 * Read a secret string from Capacitor SecureStorage (or sessionStorage on web dev).
 *
 * @param {string} key Storage key name.
 * @returns {Promise<string | null>} Stored value or null if absent.
 */
async function readSecret(key) {
  if (isNativePlatform()) {
    try {
      const result = await SecureStoragePlugin.get({ key });
      return result?.value ?? null;
    } catch {
      return null;
    }
  }
  try {
    return window.sessionStorage.getItem(key) ?? memoryFallback.get(key) ?? null;
  } catch {
    return memoryFallback.get(key) ?? null;
  }
}

/**
 * Persist a secret string in Capacitor SecureStorage (or sessionStorage on web dev).
 *
 * @param {string} key Storage key name.
 * @param {string} value Secret string to store.
 * @returns {Promise<void>}
 */
async function writeSecret(key, value) {
  if (isNativePlatform()) {
    await SecureStoragePlugin.set({ key, value });
    return;
  }
  memoryFallback.set(key, value);
  try {
    window.sessionStorage.setItem(key, value);
  } catch {
    // Keep value in memory if browser storage is blocked.
  }
}

/**
 * Remove a secret string from secure storage.
 *
 * @param {string} key Storage key name.
 * @returns {Promise<void>}
 */
async function removeSecret(key) {
  if (isNativePlatform()) {
    try {
      await SecureStoragePlugin.remove({ key });
    } catch {
      // Ignore missing-key errors on native remove.
    }
    return;
  }
  memoryFallback.delete(key);
  try {
    window.sessionStorage.removeItem(key);
  } catch {
    // Ignore blocked storage errors.
  }
}

/**
 * Save JWT access and refresh tokens securely.
 *
 * @param {{ accessToken: string, refreshToken: string }} tokens Token pair from auth endpoints.
 * @returns {Promise<void>}
 */
export async function saveTokens({ accessToken, refreshToken }) {
  await writeSecret(ACCESS_TOKEN_KEY, accessToken);
  await writeSecret(REFRESH_TOKEN_KEY, refreshToken);
}

/**
 * Load stored JWT access and refresh tokens.
 *
 * @returns {Promise<{ accessToken: string | null, refreshToken: string | null }>}
 */
export async function loadTokens() {
  const [accessToken, refreshToken] = await Promise.all([
    readSecret(ACCESS_TOKEN_KEY),
    readSecret(REFRESH_TOKEN_KEY),
  ]);
  return { accessToken, refreshToken };
}

/**
 * Clear stored JWT tokens during logout or account deletion.
 *
 * @returns {Promise<void>}
 */
export async function clearTokens() {
  await Promise.all([removeSecret(ACCESS_TOKEN_KEY), removeSecret(REFRESH_TOKEN_KEY)]);
}
