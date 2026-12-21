import { useQueryClient } from "@tanstack/react-query";
import { LogOut, Trash2 } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { deleteAccount, updateMe } from "../api/auth.js";
import { ApiError } from "../api/client.js";
import { getApiBaseUrl } from "../api/config.js";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import ErrorState from "../components/ErrorState.jsx";
import LanguageToggle from "../components/LanguageToggle.jsx";
import { useAppStore } from "../store/useAppStore.js";

const TEXT_SIZES = [
  { id: "normal", labelKey: "settings.textSizeNormal" },
  { id: "large", labelKey: "settings.textSizeLarge" },
  { id: "xlarge", labelKey: "settings.textSizeXLarge" },
];

export default function SettingsPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const user = useAppStore((state) => state.user);
  const textSize = useAppStore((state) => state.textSize);
  const highContrast = useAppStore((state) => state.highContrast);
  const setTextSize = useAppStore((state) => state.setTextSize);
  const setHighContrast = useAppStore((state) => state.setHighContrast);
  const clearSession = useAppStore((state) => state.clearSession);

  const [saveMessage, setSaveMessage] = useState(null);
  const [errorInfo, setErrorInfo] = useState(null);
  const [confirmingDelete, setConfirmingDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const apiUrl = getApiBaseUrl().url ?? "—";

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
    await clearSession();
    queryClient.clear();
    navigate("/login", { replace: true });
  };

  const handleDeleteAccount = async () => {
    setDeleting(true);
    setErrorInfo(null);
    try {
      await deleteAccount();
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
        <h1 className="text-2xl font-bold text-slate-900">{t("settings.title")}</h1>
      </header>

      {errorInfo ? <ErrorState message={t(errorInfo.key)} code={errorInfo.code} /> : null}

      <section className="surface-card flex flex-col gap-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-base font-semibold text-slate-900">{t("settings.accountSection")}</h2>
        <div>
          <p className="text-muted text-sm text-slate-600">{t("settings.signedInAs")}</p>
          <p className="break-all text-base font-medium text-slate-900">{user?.email ?? "—"}</p>
        </div>
        <button
          type="button"
          onClick={handleSignOut}
          className="inline-flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2 text-base font-semibold text-slate-800 hover:bg-slate-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-700"
        >
          <LogOut className="h-5 w-5" aria-hidden="true" />
          <span>{t("settings.signOut")}</span>
        </button>
      </section>

      <section className="surface-card flex flex-col gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-base font-semibold text-slate-900">
            {t("settings.preferencesSection")}
          </h2>
          {saveMessage ? (
            <span className="text-sm font-medium text-brand-700" role="status">
              {saveMessage}
            </span>
          ) : null}
        </div>

        <div className="flex flex-col gap-2">
          <p className="text-sm font-semibold text-slate-800">{t("languageLabel")}</p>
          <LanguageToggle onChange={handleLanguageChange} />
          <p className="text-muted text-sm text-slate-600">{t("settings.languageHelp")}</p>
        </div>

        <div className="flex flex-col gap-2">
          <p className="text-sm font-semibold text-slate-800">{t("settings.textSizeLabel")}</p>
          <div className="grid grid-cols-3 gap-2" role="group" aria-label={t("settings.textSizeLabel")}>
            {TEXT_SIZES.map((item) => {
              const active = textSize === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => handleTextSizeChange(item.id)}
                  aria-pressed={active}
                  className={`min-h-[48px] rounded-xl border px-2 text-sm font-semibold transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-700 ${
                    active
                      ? "btn-primary border-brand-700 bg-brand-700 text-white"
                      : "border-slate-300 bg-white text-slate-800 hover:bg-slate-50"
                  }`}
                >
                  {t(item.labelKey)}
                </button>
              );
            })}
          </div>
        </div>

        <label className="flex min-h-[48px] cursor-pointer items-center justify-between gap-4 rounded-xl border border-slate-200 p-3">
          <div>
            <p className="text-sm font-semibold text-slate-900">
              {t("settings.highContrastLabel")}
            </p>
            <p className="text-muted text-sm text-slate-600">{t("settings.highContrastHelp")}</p>
          </div>
          <input
            type="checkbox"
            checked={highContrast}
            onChange={(event) => setHighContrast(event.target.checked)}
            className="h-6 w-6 shrink-0 accent-brand-700"
          />
        </label>
      </section>

      <section className="surface-card flex flex-col gap-2 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-base font-semibold text-slate-900">{t("settings.serverSection")}</h2>
        <p className="text-muted text-sm text-slate-600">{t("settings.apiBaseUrl")}</p>
        <p className="break-all font-mono text-sm text-slate-900">{apiUrl}</p>
      </section>

      <section className="surface-card flex flex-col gap-3 rounded-2xl border border-red-200 bg-red-50 p-5">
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
                className="min-h-[48px] flex-1 rounded-xl bg-red-700 px-4 py-2 text-base font-semibold text-white hover:bg-red-800 disabled:opacity-60"
              >
                {deleting ? t("settings.deleting") : t("settings.deleteConfirmButton")}
              </button>
              <button
                type="button"
                disabled={deleting}
                onClick={() => setConfirmingDelete(false)}
                className="min-h-[48px] flex-1 rounded-xl border border-slate-300 bg-white px-4 py-2 text-base font-semibold text-slate-800 hover:bg-slate-50"
              >
                {t("common.cancel")}
              </button>
            </div>
          </div>
        ) : (
          <button
            type="button"
            onClick={() => setConfirmingDelete(true)}
            className="inline-flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl border border-red-400 bg-white px-4 py-2 text-base font-semibold text-red-800 hover:bg-red-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-red-700"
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
