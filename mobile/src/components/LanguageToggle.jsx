import { useTranslation } from "react-i18next";
import { useAppStore } from "../store/useAppStore.js";

const LANGUAGES = [
  { code: "en", label: "English" },
  { code: "te", label: "తెలుగు" },
];

export default function LanguageToggle({ onChange }) {
  const { t } = useTranslation();
  const activeLanguage = useAppStore((state) => state.language);
  const setLanguage = useAppStore((state) => state.setLanguage);

  const handleSelect = async (code) => {
    await setLanguage(code);
    if (typeof onChange === "function") {
      await onChange(code);
    }
  };

  return (
    <div
      className="surface-card inline-flex rounded-xl border border-slate-200 bg-white p-1 shadow-sm"
      role="group"
      aria-label={t("languageLabel")}
    >
      {LANGUAGES.map((lang) => {
        const isActive = activeLanguage === lang.code;
        return (
          <button
            key={lang.code}
            type="button"
            onClick={() => handleSelect(lang.code)}
            aria-pressed={isActive}
            className={`min-h-[48px] min-w-[72px] rounded-lg px-4 text-sm font-semibold transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-700 ${
              isActive
                ? "btn-primary bg-brand-700 text-white"
                : "text-slate-700 hover:bg-slate-100"
            }`}
          >
            {lang.label}
          </button>
        );
      })}
    </div>
  );
}
