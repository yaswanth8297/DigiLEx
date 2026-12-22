import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, FileText } from "lucide-react";
import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import { ApiError } from "../api/client.js";
import { fetchGlossary } from "../api/content.js";
import { getDocumentClauses } from "../api/documents.js";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import EmptyState from "../components/EmptyState.jsx";
import ErrorState from "../components/ErrorState.jsx";
import GlossarySheet from "../components/GlossarySheet.jsx";
import GlossaryText from "../components/GlossaryText.jsx";
import LanguageToggle from "../components/LanguageToggle.jsx";
import LoadingState from "../components/LoadingState.jsx";
import RiskBadge from "../components/RiskBadge.jsx";
import { useAppStore } from "../store/useAppStore.js";

export default function ClauseReviewPage() {
  const { documentId } = useParams();
  const { t } = useTranslation();
  const language = useAppStore((state) => state.language);
  const [sortMode, setSortMode] = useState("risk");
  const [selectedId, setSelectedId] = useState(null);
  const [selectedGlossary, setSelectedGlossary] = useState(null);
  const explanationRefs = useRef(new Map());

  const clausesQuery = useQuery({
    queryKey: ["document-clauses", documentId, language, sortMode],
    queryFn: () => getDocumentClauses(documentId, language, sortMode),
    enabled: Boolean(documentId),
  });

  const glossaryQuery = useQuery({
    queryKey: ["glossary", language],
    queryFn: () => fetchGlossary(language),
    staleTime: 10 * 60_000,
  });

  const glossary = glossaryQuery.data ?? [];
  const clauses = clausesQuery.data ?? [];

  const handleSelectClause = (clauseId) => {
    setSelectedId(clauseId);
    const node = explanationRefs.current.get(clauseId);
    if (node) {
      node.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  };

  return (
    <div className="flex flex-col gap-5">
      <header className="flex flex-col gap-3">
        <Link
          to={`/documents/${documentId}/summary`}
          className="inline-flex min-h-[48px] w-fit items-center gap-1.5 text-sm font-semibold text-brand-700"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          <span>{t("clauses.backToSummary")}</span>
        </Link>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <h1 className="font-serif text-3xl font-normal tracking-[-0.02em] text-ink-primary">{t("clauses.title")}</h1>
            <p className="text-muted mt-1 text-sm text-ink-muted">{t("clauses.subtitle")}</p>
          </div>
          <LanguageToggle />
        </div>

        <div className="grid grid-cols-2 gap-2" role="group" aria-label={t("clauses.title")}>
          <button
            type="button"
            onClick={() => setSortMode("risk")}
            aria-pressed={sortMode === "risk"}
            className={`min-h-[48px] rounded-control border px-3 text-sm font-semibold ${
              sortMode === "risk"
                ? "btn-primary border-brand-700 bg-brand-700 text-white"
                : "border-line-strong bg-surface text-ink-secondary"
            }`}
          >
            {t("clauses.sortRisk")}
          </button>
          <button
            type="button"
            onClick={() => setSortMode("order")}
            aria-pressed={sortMode === "order"}
            className={`min-h-[48px] rounded-control border px-3 text-sm font-semibold ${
              sortMode === "order"
                ? "btn-primary border-brand-700 bg-brand-700 text-white"
                : "border-line-strong bg-surface text-ink-secondary"
            }`}
          >
            {t("clauses.sortOrder")}
          </button>
        </div>
      </header>

      <DisclaimerBanner />

      {clausesQuery.isLoading ? (
        <LoadingState />
      ) : clausesQuery.isError ? (
        <ErrorState
          message={t(
            clausesQuery.error instanceof ApiError
              ? clausesQuery.error.i18nKey
              : "errors.UNKNOWN"
          )}
          code={clausesQuery.error instanceof ApiError ? clausesQuery.error.code : null}
          onRetry={() => clausesQuery.refetch()}
        />
      ) : clauses.length === 0 ? (
        <EmptyState
          icon={FileText}
          title={t("clauses.emptyTitle")}
          message={t("clauses.emptyMessage")}
        />
      ) : (
        <ul className="flex flex-col gap-4">
          {clauses.map((clause) => {
            const isSelected = selectedId === clause.id;
            return (
              <li
                key={clause.id}
                className={`surface-card rounded-card border p-4 shadow-soft transition-colors ${
                  isSelected
                    ? "border-brand-700 bg-brand-50/40 ring-2 ring-brand-200"
                    : "border-line bg-surface"
                }`}
              >
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-ink-muted">
                    {t("clauses.pageClause", {
                      page: clause.page_no,
                      clause: clause.clause_no,
                    })}
                  </span>
                  {clause.risk_level ? <RiskBadge level={clause.risk_level} /> : null}
                </div>

                {/* Side-by-side on medium+ screens, stacked on small phones (FR16) */}
                <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                  <button
                    type="button"
                    onClick={() => handleSelectClause(clause.id)}
                    aria-pressed={isSelected}
                    className={`rounded-control border p-3 text-left transition-colors ${
                      isSelected
                        ? "border-brand-500 bg-surface"
                        : "border-line bg-surface-raised/60 hover:border-brand-300"
                    }`}
                  >
                    <p className="text-xs font-semibold text-ink-muted">
                      {t("clauses.originalHeading")}
                    </p>
                    <p className="mt-1 text-base leading-relaxed text-ink-primary">
                      {clause.text}
                    </p>
                  </button>

                  <div
                    ref={(el) => {
                      if (el) explanationRefs.current.set(clause.id, el);
                      else explanationRefs.current.delete(clause.id);
                    }}
                    className={`rounded-control border p-3 transition-colors ${
                      isSelected
                        ? "border-brand-700 bg-brand-50"
                        : "border-line bg-surface"
                    }`}
                  >
                    <p className="text-xs font-semibold text-brand-800">
                      {t("clauses.explanationHeading")}
                    </p>
                    {clause.risk_reason || clause.summary ? (
                      <div className="mt-1 space-y-2 text-base leading-relaxed text-ink-primary">
                        {clause.summary ? (
                          <p>
                            <GlossaryText
                              text={clause.summary}
                              glossaryItems={glossary}
                              onTermClick={setSelectedGlossary}
                            />
                          </p>
                        ) : null}
                        {clause.risk_reason ? (
                          <p className="text-sm font-medium text-ink-secondary">
                            <GlossaryText
                              text={clause.risk_reason}
                              glossaryItems={glossary}
                              onTermClick={setSelectedGlossary}
                            />
                          </p>
                        ) : null}
                      </div>
                    ) : (
                      <p className="text-muted mt-1 text-sm text-ink-muted">
                        {t("clauses.noExplanation")}
                      </p>
                    )}
                  </div>
                </div>
              </li>
            );
          })}
        </ul>
      )}

      <DisclaimerBanner />
      <GlossarySheet item={selectedGlossary} onClose={() => setSelectedGlossary(null)} />
    </div>
  );
}
