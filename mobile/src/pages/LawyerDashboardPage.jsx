import { useQuery } from "@tanstack/react-query";
import { ArrowUpRight, Briefcase, Plus } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import {
  fetchLawyerDashboard,
  fetchUpcomingHearings,
  listLawyerCases,
} from "../api/lawyer.js";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import { Badge, Button, Card, EmptyState, PageHeader, Stat } from "../components/ui/index.js";

export default function LawyerDashboardPage() {
  const { t } = useTranslation();

  const dashQuery = useQuery({
    queryKey: ["lawyer-dashboard"],
    queryFn: fetchLawyerDashboard,
  });
  const casesQuery = useQuery({
    queryKey: ["lawyer-cases", { page: 1, page_size: 5 }],
    queryFn: () => listLawyerCases({ page: 1, page_size: 5 }),
  });
  const hearingsQuery = useQuery({
    queryKey: ["lawyer-upcoming-hearings", 7],
    queryFn: () => fetchUpcomingHearings(7),
  });

  if (dashQuery.isLoading && !dashQuery.data) {
    return <LoadingState />;
  }

  const stats = dashQuery.data ?? {
    open_cases: 0,
    hearings_this_week: 0,
    overdue_tasks: 0,
    documents_processing: 0,
  };
  const recentCases = casesQuery.data?.items ?? [];
  const hearings = hearingsQuery.data ?? [];

  return (
    <div className="flex min-w-0 max-w-full flex-col gap-6">
      <PageHeader
        module="lawyer"
        serif
        title={t("lawyer.dashboard.title")}
        subtitle={t("lawyer.dashboard.subtitle")}
        actions={
          <Link to="/lawyer/cases">
            <Button module="lawyer">
              <Plus className="h-4 w-4" aria-hidden="true" />
              {t("lawyer.dashboard.newCase")}
            </Button>
          </Link>
        }
      />

      {dashQuery.isError ? <ErrorState message={t("errors.UNKNOWN")} onRetry={() => dashQuery.refetch()} /> : null}

      <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
        <Stat module="lawyer" label={t("lawyer.dashboard.openCases")} value={stats.open_cases} />
        <Stat
          module="lawyer"
          label={t("lawyer.dashboard.hearingsThisWeek")}
          value={stats.hearings_this_week}
          accentBadge
        />
        <Stat
          module="lawyer"
          label={t("lawyer.dashboard.overdueTasks")}
          value={stats.overdue_tasks}
        />
        <Stat
          module="lawyer"
          label={t("lawyer.dashboard.docsProcessing")}
          value={stats.documents_processing}
        />
      </div>

      <div className="grid grid-cols-1 gap-4 sm:gap-6 lg:grid-cols-12">
        <Card module="lawyer" className="min-w-0 overflow-hidden p-4 sm:p-5 lg:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 pb-3">
            <h2 className="min-w-0 text-base font-semibold text-lawyer-900">
              {t("lawyer.dashboard.recentCases")}
            </h2>
            <Link
              to="/lawyer/cases"
              className="focus-lawyer inline-flex min-h-[48px] shrink-0 items-center gap-1 whitespace-nowrap text-sm font-medium text-lawyer-700 hover:underline"
            >
              {t("lawyer.dashboard.viewAllCases")}
              <ArrowUpRight className="h-4 w-4 shrink-0" aria-hidden="true" />
            </Link>
          </div>

          {recentCases.length === 0 ? (
            <EmptyState
              module="lawyer"
              icon={Briefcase}
              title={t("lawyer.cases.emptyTitle")}
              description={t("lawyer.cases.emptyBody")}
              className="border-0 bg-sunken/40 py-6"
            />
          ) : (
            <ul className="divide-y divide-line border-t border-line">
              {recentCases.map((c) => (
                <li key={c.id} className="min-w-0">
                  <Link
                    to={`/lawyer/cases/${c.id}`}
                    className="focus-lawyer flex min-h-[56px] min-w-0 items-center justify-between gap-2 py-2.5 hover:text-lawyer-700"
                  >
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-base font-medium text-ink">{c.title}</p>
                      <p className="truncate text-xs text-ink-3">
                        {[c.case_number, c.court].filter(Boolean).join(" · ")}
                      </p>
                    </div>
                    <Badge module="lawyer" className="shrink-0">
                      {c.status}
                    </Badge>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card module="lawyer" className="min-w-0 overflow-hidden p-4 sm:p-5 lg:col-span-5">
          <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 pb-3">
            <h2 className="min-w-0 text-base font-semibold text-lawyer-900">
              {t("lawyer.dashboard.hearingsThisWeek")}
            </h2>
            <Link
              to="/lawyer/calendar"
              className="focus-lawyer inline-flex min-h-[48px] shrink-0 items-center gap-1 whitespace-nowrap text-sm font-medium text-lawyer-700 hover:underline"
            >
              {t("lawyer.nav.calendar")}
              <ArrowUpRight className="h-4 w-4 shrink-0" aria-hidden="true" />
            </Link>
          </div>

          {hearings.length === 0 ? (
            <p className="border-t border-line py-6 text-sm text-ink-3">
              {t("lawyer.hearings.emptyTitle")}
            </p>
          ) : (
            <ul className="divide-y divide-line border-t border-line">
              {hearings.map((h) => (
                <li key={h.id} className="flex min-w-0 items-center justify-between gap-2 py-3">
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-ink">{h.case_title || h.stage}</p>
                    <p className="truncate text-xs text-ink-3">{h.stage}</p>
                  </div>
                  <span className="tabular-nums shrink-0 rounded-pill bg-lawyer-50 px-3 py-1 text-xs font-semibold text-lawyer-900">
                    {h.hearing_date}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}
