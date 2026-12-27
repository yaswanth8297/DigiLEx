import { useQuery } from "@tanstack/react-query";
import { CalendarDays, ChevronLeft, ChevronRight } from "lucide-react";
import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { fetchUpcomingHearings } from "../api/lawyer.js";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import { Badge, Button, Card, EmptyState, PageHeader } from "../components/ui/index.js";

function formatMonthLabel(year, month) {
  return new Date(year, month, 1).toLocaleString(undefined, {
    month: "long",
    year: "numeric",
  });
}

export default function LawyerCalendarPage() {
  const { t } = useTranslation();
  const [view, setView] = useState("list");
  const [calYear, setCalYear] = useState(() => new Date().getFullYear());
  const [calMonth, setCalMonth] = useState(() => new Date().getMonth());

  const hearingsQuery = useQuery({
    queryKey: ["lawyer-upcoming-hearings", 90],
    queryFn: () => fetchUpcomingHearings(90),
  });

  const hearings = useMemo(() => hearingsQuery.data ?? [], [hearingsQuery.data]);

  const stepMonth = (delta) => {
    const next = new Date(calYear, calMonth + delta, 1);
    setCalYear(next.getFullYear());
    setCalMonth(next.getMonth());
  };

  const monthItems = useMemo(() => {
    const prefix = `${calYear}-${String(calMonth + 1).padStart(2, "0")}`;
    return hearings.filter((h) => (h.hearing_date ?? "").startsWith(prefix));
  }, [hearings, calYear, calMonth]);

  const calendarCells = useMemo(() => {
    const firstDay = new Date(calYear, calMonth, 1).getDay();
    const totalDays = new Date(calYear, calMonth + 1, 0).getDate();
    const cells = [];
    for (let i = 0; i < firstDay; i += 1) cells.push(null);
    for (let d = 1; d <= totalDays; d += 1) {
      const dateStr = `${calYear}-${String(calMonth + 1).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
      cells.push({
        day: d,
        dateStr,
        items: hearings.filter((h) => h.hearing_date === dateStr),
      });
    }
    return cells;
  }, [hearings, calYear, calMonth]);

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        module="lawyer"
        serif
        title={t("lawyer.hearings.title")}
        subtitle={t("lawyer.hearings.subtitle")}
        actions={
          <div className="flex gap-2">
            <Button
              module="lawyer"
              variant={view === "list" ? "primary" : "secondary"}
              onClick={() => setView("list")}
            >
              {t("lawyer.hearings.listView")}
            </Button>
            <Button
              module="lawyer"
              variant={view === "month" ? "primary" : "secondary"}
              onClick={() => setView("month")}
            >
              {t("lawyer.hearings.monthView")}
            </Button>
          </div>
        }
      />

      {hearingsQuery.isLoading ? (
        <LoadingState />
      ) : hearingsQuery.isError ? (
        <ErrorState message={t("errors.UNKNOWN")} onRetry={() => hearingsQuery.refetch()} />
      ) : view === "month" ? (
        <Card module="lawyer" className="flex flex-col gap-4 p-4">
          <div className="flex items-center justify-between gap-2">
            <button
              type="button"
              onClick={() => stepMonth(-1)}
              aria-label={t("deadlines.prevMonth")}
              className="focus-lawyer inline-flex min-h-[48px] min-w-[48px] items-center justify-center rounded-control border border-line-strong text-ink-2 hover:bg-sunken"
            >
              <ChevronLeft className="h-5 w-5" aria-hidden="true" />
            </button>
            <h2 className="text-center text-base font-semibold text-lawyer-900">
              {formatMonthLabel(calYear, calMonth)}
            </h2>
            <button
              type="button"
              onClick={() => stepMonth(1)}
              aria-label={t("deadlines.nextMonth")}
              className="focus-lawyer inline-flex min-h-[48px] min-w-[48px] items-center justify-center rounded-control border border-line-strong text-ink-2 hover:bg-sunken"
            >
              <ChevronRight className="h-5 w-5" aria-hidden="true" />
            </button>
          </div>
          <div className="grid grid-cols-7 gap-1 text-center text-xs font-semibold text-ink-3">
            {["S", "M", "T", "W", "T", "F", "S"].map((lbl, i) => (
              <div key={i}>{lbl}</div>
            ))}
          </div>
          <div className="grid grid-cols-7 gap-1">
            {calendarCells.map((cell, idx) =>
              cell ? (
                <div
                  key={cell.dateStr}
                  className={`flex min-h-[56px] flex-col items-center justify-center rounded-control border text-xs ${
                    cell.items.length > 0
                      ? "border-lawyer-700 bg-lawyer-50 font-semibold text-lawyer-900"
                      : "border-line text-ink-2"
                  }`}
                >
                  <span className="tabular-nums">{cell.day}</span>
                  {cell.items.length > 0 ? (
                    <Badge module="lawyer" className="mt-1 px-1.5 py-0 text-[10px]">
                      {cell.items.length}
                    </Badge>
                  ) : null}
                </div>
              ) : (
                <div key={`e-${idx}`} />
              )
            )}
          </div>
          {monthItems.length === 0 ? (
            <p className="border-t border-line pt-3 text-sm text-ink-3">
              {t("lawyer.hearings.emptyTitle")}
            </p>
          ) : (
            <ul className="divide-y divide-line border-t border-line">
              {monthItems.map((h) => (
                <li
                  key={h.id}
                  className="flex flex-wrap items-center justify-between gap-2 py-3"
                >
                  <div className="min-w-0 flex-1">
                    <Link
                      to={`/lawyer/cases/${h.case_id}`}
                      className="focus-lawyer block truncate text-sm font-semibold text-lawyer-900 hover:underline"
                    >
                      {h.case_title || h.stage || t("lawyer.tabs.hearings")}
                    </Link>
                    {h.stage ? <p className="truncate text-xs text-ink-3">{h.stage}</p> : null}
                  </div>
                  <Badge module="lawyer" className="shrink-0 tabular-nums">
                    {h.hearing_date}
                  </Badge>
                </li>
              ))}
            </ul>
          )}
        </Card>
      ) : hearings.length === 0 ? (
        <EmptyState
          module="lawyer"
          icon={CalendarDays}
          title={t("lawyer.hearings.emptyTitle")}
          description={t("lawyer.hearings.emptyBody")}
        />
      ) : (
        <ul className="flex flex-col gap-3">
          {hearings.map((h) => (
            <Card key={h.id} module="lawyer" className="flex flex-wrap items-center justify-between gap-3 p-4">
              <div>
                <Link
                  to={`/lawyer/cases/${h.case_id}`}
                  className="focus-lawyer text-base font-semibold text-lawyer-900 hover:underline"
                >
                  {h.case_title || h.stage || t("lawyer.tabs.hearings")}
                </Link>
                <p className="text-sm text-ink-2">{h.stage}</p>
              </div>
              <Badge module="lawyer">{h.hearing_date}</Badge>
            </Card>
          ))}
        </ul>
      )}
    </div>
  );
}
