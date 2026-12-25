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
      className="surface-card inline-flex shrink-0 rounded-control border border-line-strong bg-sunken p-1"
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
            className={`min-h-[44px] min-w-[54px] rounded-[7px] px-2.5 text-xs font-medium transition-colors sm:min-h-[40px] sm:min-w-[72px] sm:px-3.5 sm:text-sm ${
              isActive
                ? "btn-primary bg-surface text-ink shadow-soft"
                : "text-ink-2 hover:text-ink"
            }`}
          >
            {lang.label}
          </button>
        );
      })}
    </div>
  );
}
