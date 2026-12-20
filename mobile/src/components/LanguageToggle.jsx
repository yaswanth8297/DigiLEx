import { useTranslation } from "react-i18next";

const LANGUAGES = [
  { code: "en", label: "English" },
  { code: "te", label: "తెలుగు" },
];

export default function LanguageToggle() {
  const { i18n, t } = useTranslation();
  const activeLanguage = i18n.resolvedLanguage ?? i18n.language ?? "en";

  return (
    <div
      className="inline-flex rounded-xl border border-slate-200 bg-white p-1 shadow-sm"
      role="group"
      aria-label={t("languageLabel")}
    >
      {LANGUAGES.map((lang) => {
        const isActive = activeLanguage.startsWith(lang.code);
        return (
          <button
            key={lang.code}
            type="button"
            onClick={() => i18n.changeLanguage(lang.code)}
            aria-pressed={isActive}
            className={`min-h-[48px] min-w-[72px] rounded-lg px-4 text-sm font-semibold transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-700 ${
              isActive
                ? "bg-brand-700 text-white"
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
