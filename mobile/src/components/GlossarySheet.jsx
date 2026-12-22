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
      className="fixed inset-0 z-50 flex items-end justify-center bg-ink-primary/40 p-0 backdrop-blur-[1px] sm:items-center sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="glossary-sheet-title"
      onClick={onClose}
    >
      <div
        className="surface-card safe-bottom w-full max-w-lg rounded-t-panel border border-line bg-surface p-6 shadow-float sm:rounded-panel"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-2 text-ink-muted">
            <BookOpen className="h-4 w-4 shrink-0" strokeWidth={1.5} aria-hidden="true" />
            <p className="text-xs font-medium">{t("glossary.sheetLabel")}</p>
          </div>
          <button
            ref={closeBtnRef}
            type="button"
            onClick={onClose}
            aria-label={t("glossary.close")}
            className="flex min-h-[48px] min-w-[48px] items-center justify-center rounded-control text-ink-secondary transition-colors hover:bg-surface-raised hover:text-ink-primary"
          >
            <X className="h-[18px] w-[18px]" strokeWidth={1.5} aria-hidden="true" />
          </button>
        </div>

        <h2
          id="glossary-sheet-title"
          className="mt-1 font-serif text-2xl font-medium text-ink-primary"
        >
          {item.term}
        </h2>
        <p className="mt-3 text-base leading-relaxed text-ink-secondary">{item.definition}</p>

        {item.example ? (
          <div className="legal-margin mt-4 bg-surface-raised/60 py-2.5 pr-3">
            <p className="text-xs font-medium text-ink-muted">{t("glossary.exampleLabel")}</p>
            <p className="mt-1 text-sm leading-relaxed text-ink-primary">{item.example}</p>
          </div>
        ) : null}

        {item.needs_human_review ? (
          <p className="text-muted mt-4 text-xs text-ink-muted">{t("glossary.reviewNote")}</p>
        ) : null}

        <button type="button" onClick={onClose} className="ui-btn-primary mt-5 w-full">
          {t("glossary.close")}
        </button>
      </div>
    </div>
  );
}
