import { create } from "zustand";
import { fetchMe, signOutLocal } from "../api/auth.js";
import { loadPreferences, savePreference } from "../api/preferencesStorage.js";
import { clearTokens, loadTokens } from "../api/tokenStorage.js";
import i18n from "../i18n/index.js";
import { readStoredNext, writeStoredNext } from "../utils/navigation.js";

function applyDisplayPreferences({ textSize, highContrast, readingLevel, theme }) {
  if (typeof document === "undefined") {
    return;
  }
  const activeTheme = theme === "dark" ? "dark" : "light";
  document.documentElement.setAttribute("data-text-size", textSize);
  document.documentElement.setAttribute("data-contrast", highContrast ? "high" : "normal");
  document.documentElement.setAttribute(
    "data-reading-level",
    readingLevel === "detailed" ? "detailed" : "simple"
  );
  document.documentElement.setAttribute("data-theme", activeTheme);

  const metaTheme = document.querySelector('meta[name="theme-color"]');
  if (metaTheme) {
    metaTheme.setAttribute("content", activeTheme === "dark" ? "#0B1220" : "#0F766E");
  }
}

export const useAppStore = create((set, get) => ({
  bootstrapped: false,
  consentAccepted: false,
  user: null,
  isAuthenticated: false,
  language: "en",
  textSize: "normal",
  highContrast: false,
  readingLevel: "simple",
  theme: "light",
  isOffline: typeof navigator !== "undefined" ? navigator.onLine === false : false,
  isServerWaking: false,
  pendingNext: typeof window !== "undefined" ? readStoredNext() : null,

  setPendingNext: (rawPath) => {
    const safe = writeStoredNext(rawPath);
    set({ pendingNext: safe });
    return safe;
  },

  clearPendingNext: () => {
    writeStoredNext(null);
    set({ pendingNext: null });
  },

  bootstrap: async () => {
    const prefs = await loadPreferences();
    await i18n.changeLanguage(prefs.language);
    applyDisplayPreferences(prefs);

    let user = null;
    const { accessToken, refreshToken } = await loadTokens();
    if (accessToken || refreshToken) {
      try {
        user = await fetchMe();
        if (user?.language && user.language !== prefs.language) {
          await i18n.changeLanguage(user.language);
          await savePreference("language", user.language);
          prefs.language = user.language;
        }
        if (user?.text_size && user.text_size !== prefs.textSize) {
          await savePreference("textSize", user.text_size);
          prefs.textSize = user.text_size;
          applyDisplayPreferences(prefs);
        }
      } catch (error) {
        if (error?.status === 401) {
          await clearTokens();
        }
      }
    }

    set({
      bootstrapped: true,
      consentAccepted: prefs.consentAccepted,
      language: prefs.language,
      textSize: prefs.textSize,
      highContrast: prefs.highContrast,
      readingLevel: prefs.readingLevel,
      theme: prefs.theme,
      user,
      isAuthenticated: Boolean(user),
    });
  },

  acceptConsent: async () => {
    await savePreference("consentAccepted", true);
    set({ consentAccepted: true });
  },

  setSession: async (user) => {
    const nextLanguage = user?.language === "te" ? "te" : get().language;
    const nextTextSize =
      user?.text_size === "large" || user?.text_size === "xlarge"
        ? user.text_size
        : get().textSize;
    await i18n.changeLanguage(nextLanguage);
    await savePreference("language", nextLanguage);
    await savePreference("textSize", nextTextSize);
    applyDisplayPreferences({
      textSize: nextTextSize,
      highContrast: get().highContrast,
      readingLevel: get().readingLevel,
      theme: get().theme,
    });
    set({
      user,
      isAuthenticated: Boolean(user),
      language: nextLanguage,
      textSize: nextTextSize,
    });
  },

  clearSession: async () => {
    await signOutLocal();
    set({ user: null, isAuthenticated: false });
  },

  setLanguage: async (language) => {
    const normalized = language === "te" ? "te" : "en";
    await i18n.changeLanguage(normalized);
    await savePreference("language", normalized);
    set((state) => ({
      language: normalized,
      user: state.user ? { ...state.user, language: normalized } : null,
    }));
  },

  setTextSize: async (textSize) => {
    const normalized =
      textSize === "large" || textSize === "xlarge" ? textSize : "normal";
    await savePreference("textSize", normalized);
    applyDisplayPreferences({
      textSize: normalized,
      highContrast: get().highContrast,
      readingLevel: get().readingLevel,
      theme: get().theme,
    });
    set((state) => ({
      textSize: normalized,
      user: state.user ? { ...state.user, text_size: normalized } : null,
    }));
  },

  setHighContrast: async (highContrast) => {
    const enabled = Boolean(highContrast);
    await savePreference("highContrast", enabled);
    applyDisplayPreferences({
      textSize: get().textSize,
      highContrast: enabled,
      readingLevel: get().readingLevel,
      theme: get().theme,
    });
    set({ highContrast: enabled });
  },

  setReadingLevel: async (readingLevel) => {
    const normalized = readingLevel === "detailed" ? "detailed" : "simple";
    await savePreference("readingLevel", normalized);
    applyDisplayPreferences({
      textSize: get().textSize,
      highContrast: get().highContrast,
      readingLevel: normalized,
      theme: get().theme,
    });
    set({ readingLevel: normalized });
  },

  setTheme: async (theme) => {
    const normalized = theme === "dark" ? "dark" : "light";
    await savePreference("theme", normalized);
    applyDisplayPreferences({
      textSize: get().textSize,
      highContrast: get().highContrast,
      readingLevel: get().readingLevel,
      theme: normalized,
    });
    set({ theme: normalized });
  },

  setOffline: (isOffline) => set({ isOffline: Boolean(isOffline) }),
  setServerWaking: (isServerWaking) => set({ isServerWaking: Boolean(isServerWaking) }),
}));
