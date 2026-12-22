import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, ArrowLeft, ChevronRight, MessageSquareText } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import { ApiError } from "../api/client.js";
import { fetchGlossary } from "../api/content.js";
import { getDocument, getDocumentAnalysis } from "../api/documents.js";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import ErrorState from "../components/ErrorState.jsx";
import GlossarySheet from "../components/GlossarySheet.jsx";
import GlossaryText from "../components/GlossaryText.jsx";
import LanguageToggle from "../components/LanguageToggle.jsx";
import LoadingState from "../components/LoadingState.jsx";
import RiskBadge from "../components/RiskBadge.jsx";
import { useAppStore } from "../store/useAppStore.js";

function BulletList({ title, items, glossary, onTermClick, emptyText }) {
  return (
    <div className="surface-card rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <h2 className="text-base font-semibold text-slate-900">{title}</h2>
      {items && items.length > 0 ? (
        <ul className="mt-2 list-disc space-y-1.5 pl-5 text-base leading-relaxed text-slate-800">
          {items.map((entry, idx) => (
            <li key={`${title}-${idx}`}>
              <GlossaryText text={entry} glossaryItems={glossary} onTermClick={onTermClick} />
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-muted mt-1 text-sm text-slate-500">{emptyText}</p>
      )}
    </div>
  );
}

export default function SummaryPage() {
  const { documentId } = useParams();
  const { t } = useTranslation();
  const language = useAppStore((state) => state.language);
  const [selectedGlossary, setSelectedGlossary] = useState(null);

  const docQuery = useQuery({
    queryKey: ["document", documentId],
    queryFn: ({ signal }) => getDocument(documentId, signal),
    enabled: Boolean(documentId),
  });

  const analysisQuery = useQuery({
    queryKey: ["document-analysis", documentId, language],
    queryFn: () => getDocumentAnalysis(documentId, language),
    enabled: Boolean(documentId),
  });

  const glossaryQuery = useQuery({
    queryKey: ["glossary", language],
    queryFn: () => fetchGlossary(language),
    staleTime: 10 * 60_000,
  });

  const glossary = glossaryQuery.data ?? [];
  const doc = docQuery.data;
  const analysis = analysisQuery.data;

  const hasPartial =
    analysis &&
    (analysis.summary_status === "partial" ||
      analysis.fields_status === "partial" ||
      analysis.risks_status === "partial");

  return (
    <div className="flex flex-col gap-5">
      <header className="flex flex-col gap-3">
        <Link
          to="/documents"
          className="inline-flex min-h-[48px] w-fit items-center gap-1.5 text-sm font-semibold text-brand-700"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          <span>{t("documents.title")}</span>
        </Link>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <p className="text-sm font-semibold uppercase tracking-wide text-brand-700">
              {t("summary.title")}
            </p>
            <h1 className="mt-0.5 text-2xl font-bold text-slate-900">
              {doc?.title ?? t("summary.title")}
            </h1>
          </div>
          <LanguageToggle />
        </div>
        <p className="text-muted text-xs text-slate-600">{t("summary.switchLanguageHint")}</p>
      </header>

      {doc?.ocr_warning ? (
        <div className="surface-card flex items-start gap-3 rounded-2xl border border-risk-amberBorder bg-risk-amberBg p-4 text-risk-amberText">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
          <div>
            <p className="text-sm font-bold">{t("processing.ocrWarningTitle")}</p>
            <p className="text-sm">{t("processing.ocrWarningMessage")}</p>
          </div>
        </div>
      ) : null}

      {analysisQuery.isLoading || analysisQuery.isFetching ? (
        <LoadingState message={t("summary.reloadingLang")} />
      ) : analysisQuery.isError ? (
        <ErrorState
          message={t(
            analysisQuery.error instanceof ApiError
              ? analysisQuery.error.i18nKey
              : "errors.UNKNOWN"
          )}
          code={analysisQuery.error instanceof ApiError ? analysisQuery.error.code : null}
          onRetry={() => analysisQuery.refetch()}
        />
      ) : analysis ? (
        <>
          <DisclaimerBanner />

          {hasPartial ? (
            <p className="rounded-xl border border-risk-amberBorder bg-risk-amberBg px-4 py-3 text-sm font-medium text-risk-amberText">
              {t("summary.partialNote")}
            </p>
          ) : null}

          <section className="surface-card flex flex-col gap-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="text-lg font-bold text-slate-900">{t("summary.overview")}</h2>
            <p className="text-base leading-relaxed text-slate-800">
              <GlossaryText
                text={analysis.summary.overview}
                glossaryItems={glossary}
                onTermClick={setSelectedGlossary}
              />
            </p>

            <div className="flex flex-wrap gap-2 pt-2">
              <RiskBadge level="red" />
              <span className="inline-flex items-center text-sm font-bold text-risk-redText">
                {t("summary.redClauseCount", { count: analysis.red_clause_count })}
              </span>
              <RiskBadge level="amber" />
              <span className="inline-flex items-center text-sm font-semibold text-slate-700">
                {analysis.yellow_clause_count}
              </span>
              <RiskBadge level="green" />
              <span className="inline-flex items-center text-sm font-semibold text-slate-700">
                {analysis.green_clause_count}
              </span>
            </div>

            <div className="mt-2 flex flex-col gap-2">
              <Link
                to={`/documents/${documentId}/clauses`}
                className="btn-primary inline-flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl bg-brand-700 px-4 py-2 text-base font-semibold text-white hover:bg-brand-800"
              >
                <span>{t("summary.reviewClauses")}</span>
                <ChevronRight className="h-5 w-5" aria-hidden="true" />
              </Link>
              <Link
                to={`/documents/${documentId}/chat`}
                className="inline-flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl border border-brand-200 bg-brand-50 px-4 py-2 text-base font-semibold text-brand-800 hover:bg-brand-100"
              >
                <MessageSquareText className="h-5 w-5" aria-hidden="true" />
                <span>{t("dashboard.askCta")}</span>
              </Link>
            </div>
          </section>

          <section className="surface-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="text-base font-semibold text-slate-900">{t("summary.keyFacts")}</h2>
            <dl className="mt-2 divide-y divide-slate-100 text-sm">
              <div className="flex justify-between gap-4 py-2">
                <dt className="font-medium text-slate-600">{t("summary.documentType")}</dt>
                <dd className="font-semibold text-slate-900">
                  {analysis.fields.document_type || "—"}
                </dd>
              </div>
              <div className="flex justify-between gap-4 py-2">
                <dt className="font-medium text-slate-600">{t("summary.jurisdiction")}</dt>
                <dd className="font-semibold text-slate-900">
                  {analysis.fields.jurisdiction || t("summary.noneListed")}
                </dd>
              </div>
              <div className="flex justify-between gap-4 py-2">
                <dt className="font-medium text-slate-600">{t("summary.purpose")}</dt>
                <dd className="text-right text-slate-900">{analysis.summary.purpose || "—"}</dd>
              </div>
            </dl>
          </section>

          <BulletList
            title={t("summary.parties")}
            items={analysis.summary.parties}
            glossary={glossary}
            onTermClick={setSelectedGlossary}
            emptyText={t("summary.noneListed")}
          />
          <BulletList
            title={t("summary.rights")}
            items={analysis.summary.rights}
            glossary={glossary}
            onTermClick={setSelectedGlossary}
            emptyText={t("summary.noneListed")}
          />
          <BulletList
            title={t("summary.obligations")}
            items={analysis.summary.obligations}
            glossary={glossary}
            onTermClick={setSelectedGlossary}
            emptyText={t("summary.noneListed")}
          />
          <BulletList
            title={t("summary.amounts")}
            items={analysis.summary.amounts}
            glossary={glossary}
            onTermClick={setSelectedGlossary}
            emptyText={t("summary.noneListed")}
          />
          <BulletList
            title={t("summary.penalties")}
            items={analysis.summary.penalties}
            glossary={glossary}
            onTermClick={setSelectedGlossary}
            emptyText={t("summary.noneListed")}
          />
          <BulletList
            title={t("summary.dates")}
            items={analysis.summary.dates}
            glossary={glossary}
            onTermClick={setSelectedGlossary}
            emptyText={t("summary.noneListed")}
          />

          {analysis.summary.confidence_note ? (
            <p className="rounded-xl border border-slate-200 bg-slate-100 p-4 text-sm text-slate-700">
              <strong>{t("summary.confidenceNote")}:</strong> {analysis.summary.confidence_note}
            </p>
          ) : null}

          <DisclaimerBanner />
        </>
      ) : null}

      <GlossarySheet item={selectedGlossary} onClose={() => setSelectedGlossary(null)} />
    </div>
  );
}
