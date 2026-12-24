import { useQuery } from "@tanstack/react-query";
import { CalendarDays } from "lucide-react";
import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { fetchUpcomingHearings } from "../api/lawyer.js";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import { Badge, Button, Card, EmptyState, PageHeader } from "../components/ui/index.js";

export default function LawyerCalendarPage() {
  const { t } = useTranslation();
  const [view, setView] = useState("list");
  const now = new Date();
  const year = now.getFullYear();
  const month = now.getMonth();

  const hearingsQuery = useQuery({
    queryKey: ["lawyer-upcoming-hearings", 90],
    queryFn: () => fetchUpcomingHearings(90),
  });

  const hearings = useMemo(() => hearingsQuery.data ?? [], [hearingsQuery.data]);

  const calendarCells = useMemo(() => {
    const firstDay = new Date(year, month, 1).getDay();
    const totalDays = new Date(year, month + 1, 0).getDate();
    const cells = [];
    for (let i = 0; i < firstDay; i += 1) cells.push(null);
    for (let d = 1; d <= totalDays; d += 1) {
      const dateStr = `${year}-${String(month + 1).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
      cells.push({
        day: d,
        dateStr,
        items: hearings.filter((h) => h.hearing_date === dateStr),
      });
    }
    return cells;
  }, [hearings, year, month]);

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
        <Card module="lawyer" className="p-4">
          <div className="grid grid-cols-7 gap-1 pb-2 text-center text-xs font-semibold text-ink-3">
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
