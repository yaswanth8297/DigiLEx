import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, CalendarClock, ChevronRight, FileText, GitCommitHorizontal } from "lucide-react";
import { useMemo } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import { ApiError } from "../api/client.js";
import { getCaseTimeline } from "../api/compare.js";
import { listDocuments } from "../api/documents.js";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import EmptyState from "../components/EmptyState.jsx";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";

export default function TimelinePage() {
  const { caseId } = useParams();
  const { t } = useTranslation();

  const docsQuery = useQuery({
    queryKey: ["documents"],
    queryFn: listDocuments,
  });

  const caseNames = useMemo(() => {
    const names = new Set();
    for (const doc of docsQuery.data ?? []) {
      if (doc.case_id && doc.case_id.trim()) {
        names.add(doc.case_id.trim());
      }
    }
    return [...names].sort((a, b) => a.localeCompare(b));
  }, [docsQuery.data]);

  const timelineQuery = useQuery({
    queryKey: ["case-timeline", caseId],
    queryFn: () => getCaseTimeline(caseId),
    enabled: Boolean(caseId),
  });

  return (
    <div className="flex flex-col gap-5">
      <header className="flex flex-col gap-2">
        <Link
          to={caseId ? "/timeline" : "/documents"}
          className="inline-flex min-h-[48px] w-fit items-center gap-1.5 text-sm font-semibold text-brand-700"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          <span>{caseId ? t("timeline.allCases") : t("documents.title")}</span>
        </Link>
        <h1 className="font-serif text-3xl font-normal tracking-[-0.02em] text-ink-primary">
          {caseId ? `${t("timeline.title")}: ${caseId}` : t("timeline.title")}
        </h1>
        <p className="text-muted text-base text-ink-secondary">{t("timeline.subtitle")}</p>
      </header>

      {!caseId ? (
        docsQuery.isLoading ? (
          <LoadingState />
        ) : caseNames.length === 0 ? (
          <EmptyState
            icon={GitCommitHorizontal}
            title={t("timeline.emptyTitle")}
            message={t("timeline.emptyMessage")}
            action={
              <Link
                to="/documents/add"
                className="btn-primary inline-flex min-h-[48px] w-full items-center justify-center rounded-control bg-brand-700 px-4 py-2 text-base font-semibold text-white"
              >
                {t("documents.addButton")}
              </Link>
            }
          />
        ) : (
          <ul className="flex flex-col gap-3">
            {caseNames.map((name) => (
              <li key={name}>
                <Link
                  to={`/cases/${encodeURIComponent(name)}/timeline`}
                  className="surface-card flex min-h-[64px] items-center justify-between gap-3 rounded-card border border-line bg-surface p-4 shadow-soft hover:border-brand-500"
                >
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-base font-semibold text-ink-primary">{name}</p>
                    <p className="text-sm text-brand-700">{t("timeline.openCase")}</p>
                  </div>
                  <ChevronRight className="h-5 w-5 shrink-0 text-ink-muted" aria-hidden="true" />
                </Link>
              </li>
            ))}
          </ul>
        )
      ) : timelineQuery.isLoading ? (
        <LoadingState />
      ) : timelineQuery.isError ? (
        <ErrorState
          message={t(
            timelineQuery.error instanceof ApiError
              ? timelineQuery.error.i18nKey
              : "errors.UNKNOWN"
          )}
          code={timelineQuery.error instanceof ApiError ? timelineQuery.error.code : null}
          onRetry={() => timelineQuery.refetch()}
        />
      ) : (
        <>
          <p className="text-sm font-semibold text-ink-secondary">
            {t("timeline.docCount", { count: timelineQuery.data?.document_count ?? 0 })}
          </p>

          <ol className="relative flex flex-col gap-4 border-l-2 border-brand-200 pl-5">
            {(timelineQuery.data?.events ?? []).map((ev, idx) => {
              const isDeadline = ev.event_type === "deadline";
              const Icon = isDeadline ? CalendarClock : FileText;
              return (
                <li
                  key={`ev-${idx}`}
                  className="surface-card relative rounded-card border border-line bg-surface p-4 shadow-soft"
                >
                  <span
                    aria-hidden="true"
                    className={`absolute -left-[29px] top-5 h-3.5 w-3.5 rounded-full border-2 border-white ${
                      isDeadline ? "bg-risk-amberBorder" : "bg-brand-700"
                    }`}
                  />
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-brand-800">
                      <Icon className="h-4 w-4" aria-hidden="true" />
                      {isDeadline ? t("timeline.eventDeadline") : t("timeline.eventDocument")}
                    </span>
                    <span className="font-mono text-xs font-semibold text-ink-secondary">
                      {ev.date ?? "—"}
                    </span>
                  </div>
                  <Link
                    to={`/documents/${ev.document_id}/summary`}
                    className="mt-1 block text-base font-semibold text-ink-primary hover:text-brand-700"
                  >
                    {ev.title}
                  </Link>
                  {ev.document_title && ev.document_title !== ev.title ? (
                    <p className="text-muted text-sm text-ink-muted">{ev.document_title}</p>
                  ) : null}
                </li>
              );
            })}
          </ol>

          {(timelineQuery.data?.undated_events ?? []).length > 0 ? (
            <section className="surface-card flex flex-col gap-2 rounded-card border border-risk-amberBorder bg-risk-amberBg p-4 text-risk-amberText">
              <h2 className="text-base font-semibold">{t("timeline.undatedHeading")}</h2>
              <ul className="space-y-1.5 text-sm">
                {timelineQuery.data.undated_events.map((ev, idx) => (
                  <li key={`undated-${idx}`}>
                    <strong>{ev.title}</strong> — {ev.context}
                  </li>
                ))}
              </ul>
              <Link
                to="/deadlines"
                className="mt-1 inline-flex min-h-[48px] w-fit items-center rounded-control bg-surface px-4 py-2 text-sm font-semibold text-risk-amberText border border-risk-amberBorder"
              >
                {t("deadlines.title")}
              </Link>
            </section>
          ) : null}
        </>
      )}

      <DisclaimerBanner />
    </div>
  );
}
