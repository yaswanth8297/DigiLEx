import { Preferences } from "@capacitor/preferences";

const PREF_KEYS = {
  consentAccepted: "digilex_consent_accepted",
  language: "digilex_language",
  textSize: "digilex_text_size",
  highContrast: "digilex_high_contrast",
  readingLevel: "digilex_reading_level",
  theme: "digilex_theme",
};

/**
 * Load non-secret user preferences from Capacitor Preferences.
 *
 * @returns {Promise<{ consentAccepted: boolean, language: "en" | "te", textSize: "normal" | "large" | "xlarge", highContrast: boolean, readingLevel: "simple" | "detailed", theme: "light" | "dark" }>}
 */
export async function loadPreferences() {
  const [consent, lang, size, contrast, level, storedTheme] = await Promise.all([
    Preferences.get({ key: PREF_KEYS.consentAccepted }),
    Preferences.get({ key: PREF_KEYS.language }),
    Preferences.get({ key: PREF_KEYS.textSize }),
    Preferences.get({ key: PREF_KEYS.highContrast }),
    Preferences.get({ key: PREF_KEYS.readingLevel }),
    Preferences.get({ key: PREF_KEYS.theme }),
  ]);

  const rawLang = lang.value;
  const language = rawLang === "te" ? "te" : "en";
  const textSize =
    size.value === "large" || size.value === "xlarge" ? size.value : "normal";
  const readingLevel = level.value === "detailed" ? "detailed" : "simple";
  const theme =
    storedTheme.value === "dark" || storedTheme.value === "light"
      ? storedTheme.value
      : "light";

  return {
    consentAccepted: consent.value === "true",
    language,
    textSize,
    highContrast: contrast.value === "true",
    readingLevel,
    theme,
  };
}

/**
 * Persist a single non-secret preference key using Capacitor Preferences.
 *
 * @param {keyof typeof PREF_KEYS} name Preference name.
 * @param {string | boolean} value Preference value.
 * @returns {Promise<void>}
 */
export async function savePreference(name, value) {
  await Preferences.set({ key: PREF_KEYS[name], value: String(value) });
}
