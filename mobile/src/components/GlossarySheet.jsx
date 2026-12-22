import { BookOpen, X } from "lucide-react";
import { useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";

export default function GlossarySheet({ item, onClose }) {
  const { t } = useTranslation();
  const closeBtnRef = useRef(null);

  useEffect(() => {
    if (!item) return undefined;
    closeBtnRef.current?.focus();
    const handleKey = (event) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [item, onClose]);

  if (!item) {
    return null;
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center bg-slate-900/50 p-0 sm:items-center sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="glossary-sheet-title"
      onClick={onClose}
    >
      <div
        className="surface-card safe-bottom w-full max-w-lg rounded-t-3xl border border-slate-200 bg-white p-6 shadow-xl sm:rounded-3xl"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-2 text-brand-800">
            <BookOpen className="h-5 w-5 shrink-0" aria-hidden="true" />
            <p className="text-xs font-semibold uppercase tracking-wide">
              {t("glossary.sheetLabel")}
            </p>
          </div>
          <button
            ref={closeBtnRef}
            type="button"
            onClick={onClose}
            aria-label={t("glossary.close")}
            className="flex min-h-[48px] min-w-[48px] items-center justify-center rounded-xl text-slate-700 hover:bg-slate-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-700"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        <h2
          id="glossary-sheet-title"
          className="mt-1 text-xl font-bold text-slate-900"
        >
          {item.term}
        </h2>
        <p className="mt-3 text-base leading-relaxed text-slate-800">
          {item.definition}
        </p>

        {item.example ? (
          <div className="mt-4 rounded-xl border border-brand-100 bg-brand-50 p-4">
            <p className="text-xs font-semibold uppercase tracking-wide text-brand-800">
              {t("glossary.exampleLabel")}
            </p>
            <p className="mt-1 text-base text-brand-950">{item.example}</p>
          </div>
        ) : null}

        {item.needs_human_review ? (
          <p className="mt-3 text-xs text-slate-500">{t("glossary.reviewNote")}</p>
        ) : null}

        <button
          type="button"
          onClick={onClose}
          className="btn-primary mt-5 min-h-[48px] w-full rounded-xl bg-brand-700 px-4 py-2 text-base font-semibold text-white hover:bg-brand-800"
        >
          {t("glossary.close")}
        </button>
      </div>
    </div>
  );
}
