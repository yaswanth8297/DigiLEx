import { useQuery } from "@tanstack/react-query";
import {
  ArrowLeftRight,
  ArrowUpRight,
  CheckSquare,
  ChevronRight,
  FileEdit,
  GitCommitHorizontal,
  Plus,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { ApiError } from "../api/client.js";
import { listDeadlines } from "../api/deadlines.js";
import { getDocumentAnalysis, listDocuments } from "../api/documents.js";
import { checkBackendHealth } from "../api/health.js";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import ErrorState from "../components/ErrorState.jsx";
import { loadDashboardCache, saveDashboardCache } from "../features/dashboardCache.js";
import { reconcileReminders } from "../features/notifications.js";
import { useAppStore } from "../store/useAppStore.js";

const TOOL_LINKS = [
  { to: "/next-steps", labelKey: "nextSteps.title", Icon: CheckSquare },
  { to: "/drafts", labelKey: "drafts.title", Icon: FileEdit },
  { to: "/compare", labelKey: "compare.title", Icon: ArrowLeftRight },
  { to: "/timeline", labelKey: "timeline.title", Icon: GitCommitHorizontal },
];

export default function HomePage() {
  const { t } = useTranslation();
  const language = useAppStore((state) => state.language);
  const readingLevel = useAppStore((state) => state.readingLevel);
  const [cached] = useState(() => loadDashboardCache());
  const [redClauseCount, setRedClauseCount] = useState(cached.redClauseCount);

  const docsQuery = useQuery({
    queryKey: ["documents"],
    queryFn: listDocuments,
    initialData: cached.documents.length > 0 ? cached.documents : undefined,
    staleTime: 15_000,
  });

  const deadlinesQuery = useQuery({
    queryKey: ["deadlines"],
    queryFn: () => listDeadlines(),
    initialData: cached.deadlines.length > 0 ? cached.deadlines : undefined,
    staleTime: 15_000,
  });

  const healthQuery = useQuery({
    queryKey: ["backend-health"],
    queryFn: ({ signal }) => checkBackendHealth({ signal }),
    staleTime: 30_000,
  });

  const documents = useMemo(() => docsQuery.data ?? [], [docsQuery.data]);
  const deadlines = useMemo(() => deadlinesQuery.data ?? [], [deadlinesQuery.data]);

  useEffect(() => {
    if (docsQuery.data || deadlinesQuery.data) {
      saveDashboardCache({
        documents: docsQuery.data,
        deadlines: deadlinesQuery.data,
      });
    }
  }, [docsQuery.data, deadlinesQuery.data]);

  useEffect(() => {
    if (deadlines.length > 0) {
      reconcileReminders(deadlines, t).catch(() => {});
    }
  }, [deadlines, t]);

  useEffect(() => {
    const readyDocs = documents.filter((d) => d.status === "ready").slice(0, 5);
    if (readyDocs.length === 0) return undefined;
    let active = true;
    Promise.allSettled(
      readyDocs.map((d) => getDocumentAnalysis(d.id, language, readingLevel))
    ).then((results) => {
      if (!active) return;
      let total = 0;
      let sawSuccess = false;
      for (const r of results) {
        if (r.status === "fulfilled") {
          sawSuccess = true;
          total += Number(r.value?.red_clause_count ?? 0);
        }
      }
      if (sawSuccess) {
        setRedClauseCount(total);
        saveDashboardCache({ redClauseCount: total });
      }
    });
    return () => {
      active = false;
    };
  }, [documents, language, readingLevel]);

  const nextThreeDeadlines = useMemo(() => deadlines.slice(0, 3), [deadlines]);
  const recentDocs = useMemo(() => documents.slice(0, 4), [documents]);
  const unconfirmedCount = deadlines.filter((d) => !d.confirmed).length;
  const lowOcrCount = documents.filter((d) => d.ocr_warning).length;
  const healthState = healthQuery.data?.state ?? "loading";
  const statusDotClass =
    healthState === "healthy"
      ? "bg-[#16a34a]"
      : healthState === "offline"
        ? "bg-ink-muted"
        : "bg-[#d97706]";

  return (
    <div className="flex flex-col gap-8">
      {/* Editorial context header — calm status dot instead of loud pill */}
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="flex items-center gap-2 text-xs text-ink-muted">
            <span className={`h-2 w-2 rounded-full ${statusDotClass}`} aria-hidden="true" />
            <span>{t(`health.statusLabels.${healthState}`)}</span>
          </div>
          <h1 className="mt-2 font-serif text-3xl font-normal tracking-[-0.02em] text-ink-primary sm:text-4xl">
            {t("home.greeting")}
          </h1>
          <p className="text-muted mt-1 max-w-xl text-sm text-ink-secondary">
            {t("home.subtitle")}
          </p>
        </div>

        <Link to="/documents/add" className="ui-btn-primary shrink-0 px-5 sm:min-h-[44px]">
          <Plus className="h-[18px] w-[18px]" strokeWidth={1.7} aria-hidden="true" />
          <span>{t("home.addDocument")}</span>
        </Link>
      </header>

      {docsQuery.isError && documents.length === 0 ? (
        <ErrorState
          message={t(
            docsQuery.error instanceof ApiError ? docsQuery.error.i18nKey : "errors.UNKNOWN"
          )}
          code={docsQuery.error instanceof ApiError ? docsQuery.error.code : null}
          onRetry={() => {
            docsQuery.refetch();
            deadlinesQuery.refetch();
          }}
        />
      ) : null}

      {/* Quiet numbers-only strip (unslop: no loud colored slabs, tabular-nums) */}
      <section
        aria-label={t("dashboard.alertsTitle")}
        className="grid grid-cols-2 gap-3 sm:grid-cols-4"
      >
        <div className="ui-card flex flex-col gap-1.5 p-5">
          <p className="text-muted text-xs text-ink-muted">{t("documents.title")}</p>
          <p className="tabular-nums text-3xl font-medium tracking-tight text-ink-primary">
            {documents.length}
          </p>
        </div>

        <div className="ui-card flex flex-col gap-1.5 p-5">
          <p className="text-muted text-xs text-ink-muted">{t("dashboard.redClausesLabel")}</p>
          <p
            className={`tabular-nums text-3xl font-medium tracking-tight ${
              redClauseCount > 0 ? "text-risk-redText" : "text-ink-primary"
            }`}
          >
            {redClauseCount}
          </p>
        </div>

        <Link to="/deadlines" className="ui-card flex flex-col gap-1.5 p-5 transition-colors hover:bg-surface-raised">
          <p className="text-muted text-xs text-ink-muted">{t("dashboard.unconfirmedLabel")}</p>
          <p
            className={`tabular-nums text-3xl font-medium tracking-tight ${
              unconfirmedCount > 0 ? "text-risk-amberText" : "text-ink-primary"
            }`}
          >
            {unconfirmedCount}
          </p>
        </Link>

        <div className="ui-card flex flex-col gap-1.5 p-5">
          <p className="text-muted text-xs text-ink-muted">{t("dashboard.lowOcrLabel")}</p>
          <p className="tabular-nums text-3xl font-medium tracking-tight text-ink-primary">
            {lowOcrCount}
          </p>
        </div>
      </section>

      {/* Asymmetric 2-column reading workspace on desktop */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Primary left column: Upcoming deadlines with legal margin rule */}
        <section className="ui-card flex flex-col p-6 lg:col-span-7">
          <div className="flex items-center justify-between gap-2 pb-4">
            <h2 className="text-base font-semibold text-ink-primary">
              {t("dashboard.nextDeadlines")}
            </h2>
            <Link
              to="/deadlines"
              className="inline-flex min-h-[40px] items-center gap-1 text-sm font-medium text-brand-700 hover:text-brand-800"
            >
              <span>{t("dashboard.viewAllDeadlines")}</span>
              <ArrowUpRight className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
            </Link>
          </div>

          {nextThreeDeadlines.length === 0 ? (
            <p className="border-t border-line py-8 text-sm text-ink-muted">
              {t("dashboard.noDeadlines")}
            </p>
          ) : (
            <ul className="divide-y divide-line border-t border-line">
              {nextThreeDeadlines.map((dl) => (
                <li key={dl.id} className="flex items-start justify-between gap-4 py-4">
                  <div className="legal-margin min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-ink-primary">{dl.title}</p>
                    <p className="text-muted mt-0.5 truncate text-xs text-ink-muted">
                      {dl.document_title}
                    </p>
                  </div>
                  <span className="shrink-0 font-mono text-xs tabular-nums text-ink-secondary">
                    {dl.due_date ?? t("deadlines.unconfirmedBadge")}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>

        {/* Secondary right column: Recent documents + mobile-visible quick tools */}
        <div className="flex flex-col gap-6 lg:col-span-5">
          <section className="ui-card flex flex-col p-6">
            <div className="flex items-center justify-between gap-2 pb-4">
              <h2 className="text-base font-semibold text-ink-primary">
                {t("dashboard.recentDocs")}
              </h2>
              <Link
                to="/documents"
                className="inline-flex min-h-[40px] items-center gap-1 text-sm font-medium text-brand-700 hover:text-brand-800"
              >
                <span>{t("dashboard.viewAllDocs")}</span>
                <ArrowUpRight className="h-4 w-4" strokeWidth={1.5} aria-hidden="true" />
              </Link>
            </div>

            {recentDocs.length === 0 ? (
              <p className="border-t border-line py-6 text-sm text-ink-muted">
                {t("documents.emptyTitle")}
              </p>
            ) : (
              <ul className="divide-y divide-line border-t border-line">
                {recentDocs.map((doc) => (
                  <li key={doc.id}>
                    <Link
                      to={
                        doc.status === "ready"
                          ? `/documents/${doc.id}/summary`
                          : `/documents/${doc.id}/processing`
                      }
                      className="flex min-h-[48px] items-center justify-between gap-3 py-2 transition-colors hover:text-brand-700"
                    >
                      <span className="truncate text-sm font-medium text-ink-primary">
                        {doc.title}
                      </span>
                      <ChevronRight
                        className="h-4 w-4 shrink-0 text-ink-muted"
                        strokeWidth={1.5}
                        aria-hidden="true"
                      />
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="ui-card p-5 lg:hidden">
            <h2 className="mb-3 text-sm font-medium text-ink-muted">
              {t("home.quickToolsLabel")}
            </h2>
            <div className="grid grid-cols-2 gap-2">
              {TOOL_LINKS.map(({ to, labelKey, Icon }) => (
                <Link
                  key={to}
                  to={to}
                  className="flex min-h-[48px] items-center gap-2 rounded-control border border-line bg-surface-raised/60 px-3 text-sm font-medium text-ink-primary transition-colors hover:bg-surface-raised"
                >
                  <Icon className="h-4 w-4 shrink-0 text-ink-secondary" strokeWidth={1.5} aria-hidden="true" />
                  <span className="truncate">{t(labelKey)}</span>
                </Link>
              ))}
            </div>
          </section>
        </div>
      </div>

      <DisclaimerBanner />
    </div>
  );
}
