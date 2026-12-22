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
      className="fixed inset-0 z-50 flex items-end justify-center bg-slate-900/50 p-0 sm:items-center sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="citation-sheet-title"
      onClick={onClose}
    >
      <div
        className="surface-card safe-bottom w-full max-w-lg rounded-t-3xl border border-slate-200 bg-white p-6 shadow-xl sm:rounded-3xl"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-2 text-brand-800">
            <Icon className="h-5 w-5 shrink-0" aria-hidden="true" />
            <span className="text-xs font-semibold uppercase tracking-wide">
              {isLaw ? t("chat.citationModalLaw") : t("chat.citationModalDoc")} ·{" "}
              {citation.source_id}
            </span>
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

        <h2 id="citation-sheet-title" className="mt-1 text-lg font-bold text-slate-900">
          {isLaw
            ? `${citation.law_name ?? ""} — ${citation.section ?? ""}`
            : t("chat.citationPageClause", {
                page: citation.page_no ?? "?",
                clause: citation.clause_no ?? "?",
              })}
        </h2>

        <blockquote className="mt-3 rounded-xl border border-slate-200 bg-slate-50 p-4 text-base leading-relaxed text-slate-800">
          {citation.excerpt}
        </blockquote>

        {isLaw && citation.source_url ? (
          <a
            href={citation.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="mt-4 inline-flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl border border-brand-200 bg-brand-50 px-4 py-2 text-sm font-semibold text-brand-800 hover:bg-brand-100"
          >
            <ExternalLink className="h-4 w-4" aria-hidden="true" />
            <span>{t("chat.openOfficialSource")}</span>
          </a>
        ) : null}

        <button
          type="button"
          onClick={onClose}
          className="btn-primary mt-4 min-h-[48px] w-full rounded-xl bg-brand-700 px-4 py-2 text-base font-semibold text-white hover:bg-brand-800"
        >
          {t("glossary.close")}
        </button>
      </div>
    </div>
  );
}
