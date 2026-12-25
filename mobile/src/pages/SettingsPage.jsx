import { useQueryClient } from "@tanstack/react-query";
import { LogOut, Trash2 } from "lucide-react";
import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { deleteAccount, updateMe } from "../api/auth.js";
import { ApiError } from "../api/client.js";
import {
  getApiBaseUrl,
  getBackendOverride,
  getConfiguredBackendUrls,
  setBackendOverride,
} from "../api/config.js";
import { checkBackendHealth } from "../api/health.js";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import ErrorState from "../components/ErrorState.jsx";
import LanguageToggle from "../components/LanguageToggle.jsx";
import { clearOfflineSummaries } from "../features/offlineDb.js";
import { useAppStore } from "../store/useAppStore.js";

const TEXT_SIZES = [
  { id: "normal", labelKey: "settings.textSizeNormal" },
  { id: "large", labelKey: "settings.textSizeLarge" },
  { id: "xlarge", labelKey: "settings.textSizeXLarge" },
];

const READING_LEVELS = [
  { id: "simple", labelKey: "settings.readingLevelSimple" },
  { id: "detailed", labelKey: "settings.readingLevelDetailed" },
];

export default function SettingsPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const user = useAppStore((state) => state.user);
  const textSize = useAppStore((state) => state.textSize);
  const highContrast = useAppStore((state) => state.highContrast);
  const readingLevel = useAppStore((state) => state.readingLevel);
  const theme = useAppStore((state) => state.theme);
  const setTextSize = useAppStore((state) => state.setTextSize);
  const setHighContrast = useAppStore((state) => state.setHighContrast);
  const setReadingLevel = useAppStore((state) => state.setReadingLevel);
  const setTheme = useAppStore((state) => state.setTheme);
  const clearSession = useAppStore((state) => state.clearSession);

  const [saveMessage, setSaveMessage] = useState(null);
  const [errorInfo, setErrorInfo] = useState(null);
  const [confirmingDelete, setConfirmingDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);

  // Hidden backup backend switcher (unlocked by tapping "Server connection" 5 times).
  const serverTapCountRef = useRef(0);
  const [showBackendSwitcher, setShowBackendSwitcher] = useState(false);
  const [overrideMode, setOverrideMode] = useState(() => getBackendOverride().mode);
  const [customBackendUrl, setCustomBackendUrl] = useState(
    () => getBackendOverride().customUrl
  );
  const [backendStatus, setBackendStatus] = useState(null);
  const configuredUrls = getConfiguredBackendUrls();

  const apiUrl = getApiBaseUrl().url ?? "—";

  const handleServerHeadingTap = () => {
    serverTapCountRef.current += 1;
    if (serverTapCountRef.current >= 5) {
      setShowBackendSwitcher(true);
      serverTapCountRef.current = 0;
    }
  };

  const handleApplyBackend = async (mode) => {
    setBackendStatus(null);
    const res = setBackendOverride(mode, customBackendUrl);
    if (!res.ok) {
      setBackendStatus({ ok: false, text: t(res.errorKey) });
      return;
    }
    setOverrideMode(mode);
    queryClient.invalidateQueries();
    const health = await checkBackendHealth();
    setBackendStatus({
      ok: health.state === "healthy",
      text: t(`health.statusLabels.${health.state}`),
    });
  };

  const persistProfilePatch = async (patch) => {
    setErrorInfo(null);
    setSaveMessage(t("settings.saving"));
    try {
      await updateMe(patch);
      setSaveMessage(t("settings.saved"));
    } catch (error) {
      setSaveMessage(null);
      if (error instanceof ApiError) {
        setErrorInfo({ key: error.i18nKey, code: error.code });
      } else {
        setErrorInfo({ key: "errors.UNKNOWN", code: null });
      }
    }
  };

  const handleLanguageChange = async (lang) => {
    if (user) {
      await persistProfilePatch({ language: lang });
    }
  };

  const handleTextSizeChange = async (size) => {
    await setTextSize(size);
    if (user) {
      await persistProfilePatch({ text_size: size });
    }
  };

  const handleSignOut = async () => {
    await clearOfflineSummaries();
    await clearSession();
    queryClient.clear();
    navigate("/login", { replace: true });
  };

  const handleDeleteAccount = async () => {
    setDeleting(true);
    setErrorInfo(null);
    try {
      await deleteAccount();
      await clearOfflineSummaries();
      await clearSession();
      queryClient.clear();
      navigate("/login", { replace: true });
    } catch (error) {
      if (error instanceof ApiError) {
        setErrorInfo({ key: error.i18nKey, code: error.code });
      } else {
        setErrorInfo({ key: "errors.UNKNOWN", code: null });
      }
      setDeleting(false);
      setConfirmingDelete(false);
    }
  };

  return (
    <div className="flex flex-col gap-5">
      <header>
        <h1 className="font-serif text-3xl font-medium text-ink">{t("settings.title")}</h1>
      </header>

      {errorInfo ? <ErrorState message={t(errorInfo.key)} code={errorInfo.code} /> : null}

      <section className="surface-card flex flex-col gap-3 rounded-card border border-line bg-surface p-5 shadow-soft">
        <h2 className="text-base font-semibold text-ink">{t("settings.accountSection")}</h2>
        <div>
          <p className="text-muted text-sm text-ink-3">{t("settings.signedInAs")}</p>
          <p className="break-all text-base font-medium text-ink">{user?.email ?? "—"}</p>
        </div>
        <button
          type="button"
          onClick={handleSignOut}
          className="inline-flex min-h-[48px] w-full items-center justify-center gap-2 rounded-control border border-line-strong bg-surface px-4 py-2 text-base font-semibold text-ink-2 hover:bg-sunken/60 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-citizen-600"
        >
          <LogOut className="h-5 w-5" aria-hidden="true" />
          <span>{t("settings.signOut")}</span>
        </button>
      </section>

      <section className="surface-card flex flex-col gap-4 rounded-card border border-line bg-surface p-5 shadow-soft">
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-base font-semibold text-ink">
            {t("settings.preferencesSection")}
          </h2>
          {saveMessage ? (
            <span className="text-sm font-medium text-citizen-600" role="status">
              {saveMessage}
            </span>
          ) : null}
        </div>

        <div className="flex flex-col gap-2">
          <p className="text-sm font-semibold text-ink-2">{t("languageLabel")}</p>
          <LanguageToggle onChange={handleLanguageChange} />
          <p className="text-muted text-sm text-ink-3">{t("settings.languageHelp")}</p>
        </div>

        <div className="flex flex-col gap-2">
          <p className="text-sm font-semibold text-ink-2">{t("settings.textSizeLabel")}</p>
          <div className="grid grid-cols-3 gap-2" role="group" aria-label={t("settings.textSizeLabel")}>
            {TEXT_SIZES.map((item) => {
              const active = textSize === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => handleTextSizeChange(item.id)}
                  aria-pressed={active}
                  className={`min-h-[48px] rounded-control border px-2 text-sm font-semibold transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-citizen-600 ${
                    active
                      ? "btn-primary border-citizen-600 bg-citizen-600 text-white"
                      : "border-line-strong bg-surface text-ink-2 hover:bg-sunken/60"
                  }`}
                >
                  {t(item.labelKey)}
                </button>
              );
            })}
          </div>
        </div>

        <label className="flex min-h-[48px] cursor-pointer items-center justify-between gap-4 rounded-control border border-line p-3">
          <div>
            <p className="text-sm font-semibold text-ink">
              {t("settings.darkThemeLabel")}
            </p>
            <p className="text-muted text-sm text-ink-3">{t("settings.darkThemeHelp")}</p>
          </div>
          <input
            type="checkbox"
            checked={theme === "dark"}
            onChange={(event) => setTheme(event.target.checked ? "dark" : "light")}
            aria-label={t("settings.darkThemeLabel")}
            className="h-6 w-6 shrink-0 accent-citizen-600"
          />
        </label>

        <label className="flex min-h-[48px] cursor-pointer items-center justify-between gap-4 rounded-control border border-line p-3">
          <div>
            <p className="text-sm font-semibold text-ink">
              {t("settings.highContrastLabel")}
            </p>
            <p className="text-muted text-sm text-ink-3">{t("settings.highContrastHelp")}</p>
          </div>
          <input
            type="checkbox"
            checked={highContrast}
            onChange={(event) => setHighContrast(event.target.checked)}
            aria-label={t("settings.highContrastLabel")}
            className="h-6 w-6 shrink-0 accent-citizen-600"
          />
        </label>

        <div className="flex flex-col gap-2">
          <p className="text-sm font-semibold text-ink-2">{t("settings.readingLevelLabel")}</p>
          <div
            className="grid grid-cols-2 gap-2"
            role="group"
            aria-label={t("settings.readingLevelLabel")}
          >
            {READING_LEVELS.map((item) => {
              const active = readingLevel === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => {
                    setReadingLevel(item.id);
                    queryClient.invalidateQueries({ queryKey: ["document-analysis"] });
                  }}
                  aria-pressed={active}
                  className={`min-h-[48px] rounded-control border px-3 text-sm font-semibold transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-citizen-600 ${
                    active
                      ? "btn-primary border-citizen-600 bg-citizen-600 text-white"
                      : "border-line-strong bg-surface text-ink-2 hover:bg-sunken/60"
                  }`}
                >
                  {t(item.labelKey)}
                </button>
              );
            })}
          </div>
          <p className="text-muted text-sm text-ink-3">{t("settings.readingLevelHelp")}</p>
        </div>
      </section>

      <section className="surface-card flex flex-col gap-3 rounded-card border border-line bg-surface p-5 shadow-soft">
        <button
          type="button"
          onClick={handleServerHeadingTap}
          className="w-fit text-left text-base font-semibold text-ink focus-visible:outline focus-visible:outline-2 focus-visible:outline-citizen-600"
        >
          {t("settings.serverSection")}
        </button>
        <div>
          <p className="text-muted text-sm text-ink-3">{t("settings.apiBaseUrl")}</p>
          <p className="break-all font-mono text-sm text-ink">{apiUrl}</p>
        </div>

        {showBackendSwitcher ? (
          <div className="mt-2 flex flex-col gap-3 rounded-control border border-citizen-600/30 bg-citizen-50 p-4">
            <p className="text-sm font-semibold text-citizen-700">
              {t("settings.backendSwitcherTitle")}
            </p>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                aria-pressed={overrideMode === "primary"}
                onClick={() => handleApplyBackend("primary")}
                className={`min-h-[48px] rounded-control border px-3 text-sm font-semibold ${
                  overrideMode === "primary"
                    ? "btn-primary border-citizen-600 bg-citizen-600 text-white"
                    : "border-line-strong bg-surface text-ink"
                }`}
              >
                {t("settings.useMainServer")}
              </button>
              <button
                type="button"
                disabled={!configuredUrls.backup}
                aria-pressed={overrideMode === "backup"}
                onClick={() => handleApplyBackend("backup")}
                className={`min-h-[48px] rounded-control border px-3 text-sm font-semibold disabled:opacity-50 ${
                  overrideMode === "backup"
                    ? "btn-primary border-citizen-600 bg-citizen-600 text-white"
                    : "border-line-strong bg-surface text-ink"
                }`}
              >
                {t("settings.useBackupServer")}
              </button>
            </div>

            <div className="flex flex-col gap-1.5">
              <label
                htmlFor="custom-backend-url"
                className="text-xs font-semibold text-ink-2"
              >
                {t("settings.customServerLabel")}
              </label>
              <input
                id="custom-backend-url"
                type="url"
                value={customBackendUrl}
                onChange={(event) => setCustomBackendUrl(event.target.value)}
                placeholder="https://your-tunnel.trycloudflare.com"
                className="min-h-[48px] w-full rounded-control border border-line-strong bg-surface px-3 text-sm text-ink"
              />
              <button
                type="button"
                onClick={() => handleApplyBackend("custom")}
                className="btn-primary min-h-[48px] w-full rounded-control bg-citizen-600 px-4 py-2 text-sm font-semibold text-white hover:bg-citizen-700"
              >
                {t("settings.applyCustomServer")}
              </button>
            </div>

            {backendStatus ? (
              <p
                role="status"
                className={`text-sm font-semibold ${
                  backendStatus.ok ? "text-risk-green" : "text-risk-red"
                }`}
              >
                {backendStatus.text}
              </p>
            ) : null}
          </div>
        ) : null}
      </section>

      <section className="surface-card flex flex-col gap-3 rounded-card border border-red-200 bg-red-50 p-5">
        <h2 className="text-base font-semibold text-red-950">{t("settings.dangerSection")}</h2>
        {confirmingDelete ? (
          <div className="flex flex-col gap-3">
            <p className="text-base font-semibold text-red-950">
              {t("settings.deleteConfirmTitle")}
            </p>
            <p className="text-sm leading-relaxed text-red-900">
              {t("settings.deleteConfirmMessage")}
            </p>
            <div className="flex flex-col gap-2 sm:flex-row">
              <button
                type="button"
                disabled={deleting}
                onClick={handleDeleteAccount}
                className="min-h-[48px] flex-1 rounded-control bg-red-700 px-4 py-2 text-base font-semibold text-white hover:bg-red-800 disabled:opacity-60"
              >
                {deleting ? t("settings.deleting") : t("settings.deleteConfirmButton")}
              </button>
              <button
                type="button"
                disabled={deleting}
                onClick={() => setConfirmingDelete(false)}
                className="min-h-[48px] flex-1 rounded-control border border-line-strong bg-surface px-4 py-2 text-base font-semibold text-ink-2 hover:bg-sunken/60"
              >
                {t("common.cancel")}
              </button>
            </div>
          </div>
        ) : (
          <button
            type="button"
            onClick={() => setConfirmingDelete(true)}
            className="inline-flex min-h-[48px] w-full items-center justify-center gap-2 rounded-control border border-red-400 bg-surface px-4 py-2 text-base font-semibold text-red-800 hover:bg-red-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-red-700"
          >
            <Trash2 className="h-5 w-5" aria-hidden="true" />
            <span>{t("settings.deleteAccountButton")}</span>
          </button>
        )}
      </section>

      <DisclaimerBanner />
    </div>
  );
}
