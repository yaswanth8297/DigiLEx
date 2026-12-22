import { SpeechRecognition } from "@capacitor-community/speech-recognition";
import { TextToSpeech } from "@capacitor-community/text-to-speech";
import { Capacitor } from "@capacitor/core";

/**
 * Resolve Android BCP-47 locale tag for DigiLEx languages.
 *
 * @param {"en" | "te"} lang App language code.
 * @returns {string} Locale tag for native Android SpeechRecognizer / TTS.
 */
function localeForLang(lang) {
  return lang === "te" ? "te-IN" : "en-IN";
}

/**
 * Capture speech-to-text strictly via the native Android Capacitor plugin (FR19).
 *
 * Does NOT use the browser Web Speech API inside the WebView.
 *
 * @param {"en" | "te"} lang Desired recognition language.
 * @returns {Promise<{ ok: true, text: string } | { ok: false, errorKey: string }>}
 */
export async function listenWithNativeSpeech(lang) {
  if (!Capacitor.isNativePlatform()) {
    return { ok: false, errorKey: "chat.voiceNativeOnly" };
  }

  try {
    const availability = await SpeechRecognition.available();
    if (!availability?.available) {
      return { ok: false, errorKey: "chat.voiceUnavailable" };
    }

    const perm = await SpeechRecognition.checkPermissions();
    if (perm?.speechRecognition !== "granted") {
      const requested = await SpeechRecognition.requestPermissions();
      if (requested?.speechRecognition !== "granted") {
        return { ok: false, errorKey: "chat.voicePermissionDenied" };
      }
    }

    const result = await SpeechRecognition.start({
      language: localeForLang(lang),
      maxResults: 1,
      partialResults: false,
      popup: false,
    });
    const transcript = (result?.matches?.[0] ?? "").trim();
    if (!transcript) {
      return { ok: false, errorKey: "chat.voiceNoSpeech" };
    }
    return { ok: true, text: transcript };
  } catch (err) {
    const msg = String(err?.message ?? "").toLowerCase();
    if (msg.includes("permission")) {
      return { ok: false, errorKey: "chat.voicePermissionDenied" };
    }
    if (msg.includes("no match") || msg.includes("no speech")) {
      return { ok: false, errorKey: "chat.voiceNoSpeech" };
    }
    if (msg.includes("network")) {
      return { ok: false, errorKey: "errors.NETWORK_ERROR" };
    }
    return { ok: false, errorKey: "chat.voiceLangUnsupported" };
  }
}

/**
 * Stop active native speech recognition without blocking.
 *
 * The Android plugin's stop() method does not resolve its JS promise, so we fire-and-forget.
 *
 * @returns {void}
 */
export function stopNativeSpeech() {
  if (!Capacitor.isNativePlatform()) {
    return;
  }
  try {
    SpeechRecognition.stop().catch(() => {});
  } catch {
    // Ignore stop errors when nothing is listening.
  }
}

/**
 * Read an answer aloud strictly via native Android TextToSpeech (FR19).
 *
 * @param {string} text Answer text to speak.
 * @param {"en" | "te"} lang Desired speech language.
 * @returns {Promise<{ ok: true } | { ok: false, errorKey: string }>}
 */
export async function speakWithNativeTts(text, lang) {
  if (!Capacitor.isNativePlatform()) {
    return { ok: false, errorKey: "chat.ttsNativeOnly" };
  }

  const targetLocale = localeForLang(lang);
  try {
    const supported = await TextToSpeech.isLanguageSupported({ lang: targetLocale });
    if (supported && supported.supported === false) {
      return { ok: false, errorKey: "chat.ttsLangUnsupported" };
    }
    await TextToSpeech.stop().catch(() => {});
    await TextToSpeech.speak({
      text,
      lang: targetLocale,
      rate: 0.95,
      pitch: 1.0,
      volume: 1.0,
      category: "playback",
    });
    return { ok: true };
  } catch {
    return { ok: false, errorKey: "chat.ttsLangUnsupported" };
  }
}

/**
 * Stop any active native TextToSpeech playback.
 *
 * @returns {Promise<void>}
 */
export async function stopNativeTts() {
  if (!Capacitor.isNativePlatform()) {
    return;
  }
  try {
    await TextToSpeech.stop();
  } catch {
    // Ignore stop errors when nothing is playing.
  }
}
