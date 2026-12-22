import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  Calendar,
  ChevronRight,
  FileText,
  PlusCircle,
  ShieldAlert,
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
import RiskBadge from "../components/RiskBadge.jsx";
import { loadDashboardCache, saveDashboardCache } from "../features/dashboardCache.js";
import { reconcileReminders } from "../features/notifications.js";
import { useAppStore } from "../store/useAppStore.js";

export default function HomePage() {
  const { t } = useTranslation();
  const user = useAppStore((state) => state.user);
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
    if (readyDocs.length === 0) {
      return undefined;
    }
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
  const recentDocs = useMemo(() => documents.slice(0, 3), [documents]);
  const unconfirmedCount = deadlines.filter((d) => !d.confirmed).length;
  const lowOcrCount = documents.filter((d) => d.ocr_warning).length;
  const healthState = healthQuery.data?.state ?? "loading";

  return (
    <div className="flex flex-col gap-5">
      <header className="flex items-start justify-between gap-2">
        <div>
          <p className="text-sm font-semibold uppercase tracking-wide text-brand-700">
            {t("appName")}
          </p>
          <h1 className="mt-0.5 text-2xl font-bold text-slate-900">
            {t("home.greeting")}
            {user?.email ? `, ${user.email.split("@")[0]}` : ""}
          </h1>
          <p className="text-muted mt-1 text-sm text-slate-600">{t("home.subtitle")}</p>
        </div>
        <span
          className={`shrink-0 rounded-full border px-2.5 py-1 text-xs font-semibold ${
            healthState === "healthy"
              ? "border-risk-greenBorder bg-risk-greenBg text-risk-greenText"
              : healthState === "offline"
                ? "border-slate-300 bg-slate-100 text-slate-700"
                : "border-risk-amberBorder bg-risk-amberBg text-risk-amberText"
          }`}
        >
          {t(`health.statusLabels.${healthState}`)}
        </span>
      </header>

      {/* Big primary action */}
      {docsQuery.isError && documents.length === 0 ? (
        <ErrorState
          message={t(
            docsQuery.error instanceof ApiError
              ? docsQuery.error.i18nKey
              : "errors.UNKNOWN"
          )}
          code={docsQuery.error instanceof ApiError ? docsQuery.error.code : null}
          onRetry={() => {
            docsQuery.refetch();
            deadlinesQuery.refetch();
          }}
        />
      ) : null}

      <Link
        to="/documents/add"
        className="btn-primary flex min-h-[72px] items-center justify-between gap-3 rounded-2xl bg-brand-700 p-5 text-white shadow-sm hover:bg-brand-800"
      >
        <div className="flex items-center gap-3">
          <PlusCircle className="h-7 w-7 shrink-0" aria-hidden="true" />
          <div>
            <h2 className="text-lg font-bold">{t("home.addDocument")}</h2>
            <p className="text-sm text-brand-100">{t("home.addDocumentHint")}</p>
          </div>
        </div>
        <ChevronRight className="h-5 w-5 shrink-0" aria-hidden="true" />
      </Link>

      {/* Alerts & Red Clause Count */}
      <section className="grid grid-cols-2 gap-3">
        <div className="surface-card rounded-2xl border border-risk-redBorder bg-risk-redBg p-4 text-risk-redText">
          <div className="flex items-center gap-1.5">
            <ShieldAlert className="h-5 w-5 shrink-0" aria-hidden="true" />
            <span className="text-xs font-semibold uppercase">{t("dashboard.redClausesLabel")}</span>
          </div>
          <p className="mt-2 text-3xl font-bold">{redClauseCount}</p>
        </div>

        <Link
          to="/deadlines"
          className="surface-card flex flex-col justify-between rounded-2xl border border-risk-amberBorder bg-risk-amberBg p-4 text-risk-amberText"
        >
          <div className="flex items-center gap-1.5">
            <AlertTriangle className="h-5 w-5 shrink-0" aria-hidden="true" />
            <span className="text-xs font-semibold uppercase">{t("dashboard.alertsTitle")}</span>
          </div>
          <div className="mt-2 space-y-0.5 text-sm font-semibold">
            <p>
              {unconfirmedCount} {t("dashboard.unconfirmedLabel")}
            </p>
            {lowOcrCount > 0 ? (
              <p>
                {lowOcrCount} {t("dashboard.lowOcrLabel")}
              </p>
            ) : null}
          </div>
        </Link>
      </section>

      {/* Next 3 Deadlines */}
      <section className="surface-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-center justify-between gap-2">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Calendar className="h-5 w-5 text-brand-700" aria-hidden="true" />
            <span>{t("dashboard.nextDeadlines")}</span>
          </h2>
          <Link
            to="/deadlines"
            className="inline-flex min-h-[48px] items-center text-sm font-semibold text-brand-700"
          >
            {t("dashboard.viewAllDeadlines")}
          </Link>
        </div>
        {nextThreeDeadlines.length === 0 ? (
          <p className="mt-2 text-sm text-slate-500">{t("dashboard.noDeadlines")}</p>
        ) : (
          <ul className="mt-2 divide-y divide-slate-100">
            {nextThreeDeadlines.map((dl) => (
              <li key={dl.id} className="flex items-center justify-between gap-2 py-2.5">
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-semibold text-slate-900">{dl.title}</p>
                  <p className="text-xs text-slate-500">{dl.document_title}</p>
                </div>
                <span className="shrink-0 font-mono text-xs font-semibold text-brand-800">
                  {dl.due_date ?? t("deadlines.unconfirmedBadge")}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      {/* Recent Documents */}
      <section className="surface-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-center justify-between gap-2">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <FileText className="h-5 w-5 text-brand-700" aria-hidden="true" />
            <span>{t("dashboard.recentDocs")}</span>
          </h2>
          <Link
            to="/documents"
            className="inline-flex min-h-[48px] items-center text-sm font-semibold text-brand-700"
          >
            {t("dashboard.viewAllDocs")}
          </Link>
        </div>
        {recentDocs.length === 0 ? (
          <p className="mt-2 text-sm text-slate-500">{t("documents.emptyTitle")}</p>
        ) : (
          <ul className="mt-2 divide-y divide-slate-100">
            {recentDocs.map((doc) => (
              <li key={doc.id}>
                <Link
                  to={
                    doc.status === "ready"
                      ? `/documents/${doc.id}/summary`
                      : `/documents/${doc.id}/processing`
                  }
                  className="flex min-h-[48px] items-center justify-between gap-2 py-2"
                >
                  <span className="truncate text-sm font-semibold text-slate-900">
                    {doc.title}
                  </span>
                  <ChevronRight className="h-4 w-4 shrink-0 text-slate-600" aria-hidden="true" />
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>

      <div className="flex flex-wrap gap-2">
        <RiskBadge level="green" />
        <RiskBadge level="amber" />
        <RiskBadge level="red" />
      </div>

      <DisclaimerBanner />
    </div>
  );
}
