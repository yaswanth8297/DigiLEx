import { create } from "zustand";

// Marker constant verified absent from APK builds when VITE_ENABLE_ADMIN=false (R11).
export const ADMIN_PORTAL_MARKER = "DIGILEX_ADMIN_PORTAL_CHUNK_MARKER";

/**
 * Strictly in-memory admin session store (never persisted to localStorage,
 * sessionStorage, or Capacitor SecureStorage).
 */
export const useAdminStore = create((set) => ({
  accessToken: null,
  preAuthToken: null,
  email: null,
  expiresAt: null,
  sessionWarning: false,

  setPreAuth: ({ token, email }) =>
    set({
      preAuthToken: token,
      email: email || null,
      accessToken: null,
      expiresAt: null,
      sessionWarning: false,
    }),

  setAdminSession: ({ accessToken, email, expiresIn = 1800 }) =>
    set({
      accessToken,
      preAuthToken: null,
      email: email || null,
      expiresAt: Date.now() + Number(expiresIn) * 1000,
      sessionWarning: false,
    }),

  setSessionWarning: (sessionWarning) => set({ sessionWarning: Boolean(sessionWarning) }),

  clearAdminSession: () =>
    set({
      accessToken: null,
      preAuthToken: null,
      email: null,
      expiresAt: null,
      sessionWarning: false,
    }),
}));
