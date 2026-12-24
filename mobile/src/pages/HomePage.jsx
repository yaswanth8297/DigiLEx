import { useQuery } from "@tanstack/react-query";
import {
  ArrowLeftRight,
  ArrowUpRight,
  BookOpen,
  CalendarClock,
  CheckSquare,
  ChevronRight,
  FileEdit,
  GitCommitHorizontal,
  MessageSquareText,
  Upload,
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
import { Badge, Button, Card, EmptyState, RiskBadge } from "../components/ui/index.js";
import { loadDashboardCache, saveDashboardCache } from "../features/dashboardCache.js";
import { reconcileReminders } from "../features/notifications.js";
import { useAppStore } from "../store/useAppStore.js";

const BENTO_TOOLS = [
  { to: "/next-steps", labelKey: "nextSteps.title", bodyKey: "home.nextStepsTileBody", Icon: CheckSquare },
  { to: "/drafts", labelKey: "drafts.title", bodyKey: "home.draftsTileBody", Icon: FileEdit },
  { to: "/compare", labelKey: "compare.title", bodyKey: "home.compareTileBody", Icon: ArrowLeftRight },
  { to: "/timeline", labelKey: "timeline.title", bodyKey: "home.timelineTileBody", Icon: GitCommitHorizontal },
  { to: "/learn", labelKey: "nav.learn", bodyKey: "home.learnTileBody", Icon: BookOpen },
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
      ? "bg-risk-green"
      : healthState === "offline"
        ? "bg-ink-3"
        : "bg-highlight";

  return (
    <div className="flex flex-col gap-6">
      {/* Greeting + calm health dot */}
      <header className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="flex items-center gap-2 text-xs font-medium text-ink-3">
            <span className={`h-2.5 w-2.5 rounded-pill ${statusDotClass}`} aria-hidden="true" />
            <span>{t(`health.statusLabels.${healthState}`)}</span>
          </div>
          <h1 className="mt-1.5 font-serif text-3xl font-medium text-ink sm:text-4xl">
            {t("home.greeting")}
          </h1>
          <p className="mt-1 max-w-2xl text-base text-ink-2">{t("home.subtitle")}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Badge module="citizen" tone="neutral">
            {t("documents.title")}: <span className="tabular-nums">{documents.length}</span>
          </Badge>
          {lowOcrCount > 0 ? (
            <Badge module="citizen" tone="warn">
              {t("dashboard.lowOcrLabel")}: <span className="tabular-nums">{lowOcrCount}</span>
            </Badge>
          ) : null}
        </div>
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

      {/* Bento Grid — Primary Hero Actions (largest tiles) */}
      <section aria-label={t("home.greeting")} className="grid grid-cols-1 gap-4 md:grid-cols-12">
        {/* Largest tile 1: Explain a document */}
        <Card
          module="citizen"
          className="flex flex-col justify-between border-citizen-600/30 bg-citizen-50 p-6 md:col-span-7"
        >
          <div>
            <span className="inline-flex h-12 w-12 items-center justify-center rounded-control bg-citizen-600 text-white shadow-soft">
              <Upload className="h-6 w-6" strokeWidth={1.8} aria-hidden="true" />
            </span>
            <h2 className="mt-4 font-serif text-2xl font-medium text-ink sm:text-3xl">
              {t("home.explainDocumentTitle")}
            </h2>
            <p className="mt-2 max-w-lg text-base text-ink-2">
              {t("home.explainDocumentBody")}
            </p>
          </div>
          <div className="mt-6">
            <Link to="/documents/add">
              <Button module="citizen" size="lg">
                <Upload className="h-5 w-5" aria-hidden="true" />
                <span>{t("home.explainDocumentCta")}</span>
              </Button>
            </Link>
          </div>
        </Card>

        {/* Largest tile 2: Ask the AI */}
        <Card
          module="citizen"
          className="flex flex-col justify-between p-6 md:col-span-5"
        >
          <div>
            <span className="inline-flex h-12 w-12 items-center justify-center rounded-control bg-citizen-50 text-citizen-700">
              <MessageSquareText className="h-6 w-6" strokeWidth={1.8} aria-hidden="true" />
            </span>
            <h2 className="mt-4 font-serif text-2xl font-medium text-ink">
              {t("home.askAiTitle")}
            </h2>
            <p className="mt-2 text-base text-ink-2">{t("home.askAiBody")}</p>
          </div>
          <div className="mt-6">
            <Link to="/ask">
              <Button module="citizen" variant="secondary" size="lg" className="w-full sm:w-auto">
                <MessageSquareText className="h-5 w-5" aria-hidden="true" />
                <span>{t("home.askAiCta")}</span>
              </Button>
            </Link>
          </div>
        </Card>

        {/* Red clause count tile */}
        <Card module="citizen" className="flex flex-col justify-between p-5 md:col-span-4">
          <div className="flex items-start justify-between gap-3">
            <div>
              <p className="text-sm font-medium text-ink-2">{t("dashboard.redClausesLabel")}</p>
              <p
                className={`tabular-nums mt-2 text-4xl font-semibold ${
                  redClauseCount > 0 ? "text-risk-red" : "text-ink"
                }`}
              >
                {redClauseCount}
              </p>
            </div>
            <RiskBadge level={redClauseCount > 0 ? "red" : "green"} />
          </div>
          <Link
            to="/documents"
            className="focus-citizen mt-4 inline-flex min-h-[48px] items-center gap-1 rounded-control text-sm font-medium text-citizen-700 hover:underline"
          >
            <span>{t("dashboard.viewAllDocs")}</span>
            <ArrowUpRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </Card>

        {/* Next deadlines tile */}
        <Card module="citizen" className="flex flex-col justify-between p-5 md:col-span-8">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <CalendarClock className="h-5 w-5 text-citizen-600" aria-hidden="true" />
              <h2 className="text-base font-semibold text-ink">{t("dashboard.nextDeadlines")}</h2>
            </div>
            <div className="flex items-center gap-2">
              {unconfirmedCount > 0 ? (
                <RiskBadge level="yellow" label={`${unconfirmedCount} ${t("dashboard.unconfirmedLabel")}`} />
              ) : null}
              <Link
                to="/deadlines"
                className="focus-citizen inline-flex min-h-[48px] items-center gap-1 rounded-control px-2 text-sm font-medium text-citizen-700 hover:underline"
              >
                <span>{t("dashboard.viewAllDeadlines")}</span>
                <ArrowUpRight className="h-4 w-4" aria-hidden="true" />
              </Link>
            </div>
          </div>

          {nextThreeDeadlines.length === 0 ? (
            <p className="mt-4 text-sm text-ink-3">{t("dashboard.noDeadlines")}</p>
          ) : (
            <ul className="mt-3 divide-y divide-line border-t border-line">
              {nextThreeDeadlines.map((dl) => (
                <li key={dl.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
                  <div className="min-w-0 flex-1 border-l-2 border-citizen-600 pl-3">
                    <p className="truncate text-base font-medium text-ink">{dl.title}</p>
                    <p className="truncate text-xs text-ink-3">{dl.document_title}</p>
                  </div>
                  <span className="tabular-nums shrink-0 rounded-pill bg-sunken px-3 py-1 text-xs font-medium text-ink-2">
                    {dl.due_date ?? t("deadlines.unconfirmedBadge")}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>

        {/* Recent documents tile */}
        <Card module="citizen" className="flex flex-col p-5 md:col-span-6">
          <div className="flex items-center justify-between gap-2 pb-2">
            <h2 className="text-base font-semibold text-ink">{t("dashboard.recentDocs")}</h2>
            <Link
              to="/documents"
              className="focus-citizen inline-flex min-h-[48px] items-center gap-1 rounded-control px-2 text-sm font-medium text-citizen-700 hover:underline"
            >
              <span>{t("dashboard.viewAllDocs")}</span>
              <ArrowUpRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </div>
          {recentDocs.length === 0 ? (
            <EmptyState
              module="citizen"
              icon={Upload}
              title={t("documents.emptyTitle")}
              className="border-0 bg-sunken/40 py-6"
            />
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
                    className="focus-citizen flex min-h-[48px] items-center justify-between gap-3 py-2 text-base font-medium text-ink transition-colors hover:text-citizen-700"
                  >
                    <span className="truncate">{doc.title}</span>
                    <ChevronRight className="h-4 w-4 shrink-0 text-ink-3" aria-hidden="true" />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Card>

        {/* Secondary tool tiles: Next steps, Drafts, Compare, Timeline, Learn */}
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 md:col-span-6">
          {BENTO_TOOLS.map(({ to, labelKey, bodyKey, Icon }, idx) => (
            <Link
              key={to}
              to={to}
              className={`focus-citizen group flex flex-col justify-between rounded-card border border-line bg-surface p-4 shadow-soft transition-colors hover:border-citizen-600/40 hover:bg-citizen-50/40 ${
                idx === BENTO_TOOLS.length - 1 ? "sm:col-span-2" : ""
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <span className="inline-flex h-10 w-10 items-center justify-center rounded-control bg-citizen-50 text-citizen-700">
                  <Icon className="h-5 w-5" strokeWidth={1.7} aria-hidden="true" />
                </span>
                <ArrowUpRight className="h-4 w-4 text-ink-3 transition-colors group-hover:text-citizen-600" aria-hidden="true" />
              </div>
              <div className="mt-3">
                <h3 className="text-base font-semibold text-ink">{t(labelKey)}</h3>
                <p className="mt-0.5 text-sm text-ink-2">{t(bodyKey)}</p>
              </div>
            </Link>
          ))}
        </div>
      </section>

      <DisclaimerBanner />
    </div>
  );
}
