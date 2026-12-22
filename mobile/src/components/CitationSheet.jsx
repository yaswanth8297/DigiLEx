import { ExternalLink, FileText, Scale, X } from "lucide-react";
import { useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";

export default function CitationSheet({ citation, onClose }) {
  const { t } = useTranslation();
  const closeBtnRef = useRef(null);

  useEffect(() => {
    if (!citation) return undefined;
    closeBtnRef.current?.focus();
    const handleKey = (event) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [citation, onClose]);

  if (!citation) {
    return null;
  }

  const isLaw = citation.kind === "law_chunk";
  const Icon = isLaw ? Scale : FileText;

  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center bg-ink-primary/40 p-0 backdrop-blur-[1px] sm:items-center sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="citation-sheet-title"
      onClick={onClose}
    >
      <div
        className="surface-card safe-bottom w-full max-w-lg rounded-t-panel border border-line bg-surface p-6 shadow-float sm:rounded-panel"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-2 text-ink-muted">
            <Icon className="h-4 w-4 shrink-0" strokeWidth={1.5} aria-hidden="true" />
            <span className="text-xs font-medium">
              {isLaw ? t("chat.citationModalLaw") : t("chat.citationModalDoc")}
              <span className="mx-1.5 opacity-50">·</span>
              <span className="font-mono">{citation.source_id}</span>
            </span>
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

        <h2 id="citation-sheet-title" className="mt-1 font-serif text-xl font-medium text-ink-primary">
          {isLaw
            ? `${citation.law_name ?? ""} — ${citation.section ?? ""}`
            : t("chat.citationPageClause", {
                page: citation.page_no ?? "?",
                clause: citation.clause_no ?? "?",
              })}
        </h2>

        <blockquote className="legal-margin mt-4 bg-surface-raised/60 py-3 pr-3 text-base leading-relaxed text-ink-primary">
          {citation.excerpt}
        </blockquote>

        {isLaw && citation.source_url ? (
          <a
            href={citation.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="ui-btn-secondary mt-4 w-full"
          >
            <ExternalLink className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
            <span>{t("chat.openOfficialSource")}</span>
          </a>
        ) : null}

        <button type="button" onClick={onClose} className="ui-btn-primary mt-4 w-full">
          {t("glossary.close")}
        </button>
      </div>
    </div>
  );
}
