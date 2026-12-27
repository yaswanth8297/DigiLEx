import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, Calendar as CalendarIcon, CheckCircle2, Clock, List, Trash2 } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { ApiError } from "../api/client.js";
import {
  deleteDeadline,
  exportDeadlineIcs,
  listDeadlines,
  updateDeadline,
} from "../api/deadlines.js";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import EmptyState from "../components/EmptyState.jsx";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import { Button, Modal } from "../components/ui/index.js";
import { exportAndOpenIcs } from "../features/calendarExport.js";
import {
  cancelDeadlineReminders,
  checkNotificationPermission,
  reconcileReminders,
  requestNotificationPermission,
  scheduleDeadlineReminders,
} from "../features/notifications.js";

function monthLabel(year, month) {
  return new Date(year, month, 1).toLocaleString(undefined, {
    month: "long",
    year: "numeric",
  });
}

export default function DeadlinesPage() {
  const { t } = useTranslation();
  const queryClient = useQueryClient();

  const [viewMode, setViewMode] = useState("list");
  const [editingId, setEditingId] = useState(null);
  const [editTitle, setEditTitle] = useState("");
  const [editDueDate, setEditDueDate] = useState("");
  const [editBaseDate, setEditBaseDate] = useState("");
  const [permState, setPermState] = useState("web");
  const [statusNotice, setStatusNotice] = useState(null);
  const [errorInfo, setErrorInfo] = useState(null);
  const [pendingDelete, setPendingDelete] = useState(null);

  const now = new Date();
  const [calYear, setCalYear] = useState(now.getFullYear());
  const [calMonth, setCalMonth] = useState(now.getMonth());

  const deadlinesQuery = useQuery({
    queryKey: ["deadlines"],
    queryFn: () => listDeadlines(),
  });

  const deadlines = useMemo(() => deadlinesQuery.data ?? [], [deadlinesQuery.data]);

  useEffect(() => {
    checkNotificationPermission().then(setPermState).catch(() => {});
  }, []);

  useEffect(() => {
    if (deadlines.length > 0 && permState === "granted") {
      reconcileReminders(deadlines, t).catch(() => {});
    }
  }, [deadlines, permState, t]);

  const updateMutation = useMutation({
    mutationFn: ({ id, patch }) => updateDeadline(id, patch),
    onSuccess: async (updated, variables) => {
      setEditingId(null);
      setErrorInfo(null);
      if (variables.patch.clear_due_date) {
        await cancelDeadlineReminders(updated.id);
        setStatusNotice(t("deadlines.dateCleared"));
      } else {
        const scheduledCount = await scheduleDeadlineReminders(updated, t);
        setStatusNotice(
          scheduledCount > 0
            ? t("deadlines.reminderScheduled", { count: scheduledCount })
            : t("deadlines.confirmedBadge")
        );
      }
      queryClient.invalidateQueries({ queryKey: ["deadlines"] });
    },
    onError: (error) => {
      setErrorInfo(
        error instanceof ApiError
          ? { key: error.i18nKey, code: error.code }
          : { key: "errors.UNKNOWN", code: null }
      );
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id) => deleteDeadline(id),
    onSuccess: async (_res, id) => {
      setPendingDelete(null);
      setEditingId(null);
      setErrorInfo(null);
      await cancelDeadlineReminders(id);
      setStatusNotice(t("deadlines.deletedNotice"));
      queryClient.invalidateQueries({ queryKey: ["deadlines"] });
    },
    onError: (error) => {
      setPendingDelete(null);
      setErrorInfo(
        error instanceof ApiError
          ? { key: error.i18nKey, code: error.code }
          : { key: "errors.UNKNOWN", code: null }
      );
    },
  });

  const handleRequestNotifications = async () => {
    const granted = await requestNotificationPermission();
    setPermState(granted ? "granted" : "denied");
    if (granted) {
      await reconcileReminders(deadlines, t);
    }
  };

  const handleOpenEdit = (dl) => {
    setEditingId(dl.id);
    setEditTitle(dl.title);
    setEditDueDate(dl.due_date ?? "");
    setEditBaseDate("");
    setStatusNotice(null);
    setErrorInfo(null);
  };

  const handleSave = (dl) => {
    const patch = {
      title: editTitle.trim() || dl.title,
      confirmed: true,
    };
    if (editBaseDate) {
      patch.base_date = editBaseDate;
    } else if (editDueDate) {
      patch.due_date = editDueDate;
    }
    updateMutation.mutate({ id: dl.id, patch });
  };

  const handleExportIcs = async (dl) => {
    setErrorInfo(null);
    setStatusNotice(null);
    try {
      const ics = await exportDeadlineIcs(dl.id);
      await exportAndOpenIcs(ics, `digilex-${dl.id.slice(0, 8)}.ics`, dl.title);
      setStatusNotice(t("deadlines.icsReady"));
    } catch (error) {
      setErrorInfo(
        error instanceof ApiError
          ? { key: error.i18nKey, code: error.code }
          : { key: "errors.UNKNOWN", code: null }
      );
    }
  };

  const monthItems = useMemo(() => {
    const prefix = `${calYear}-${String(calMonth + 1).padStart(2, "0")}`;
    return deadlines.filter((dl) => (dl.due_date ?? "").startsWith(prefix));
  }, [deadlines, calYear, calMonth]);

  const calendarCells = useMemo(() => {
    const firstDay = new Date(calYear, calMonth, 1).getDay();
    const daysInMonth = new Date(calYear, calMonth + 1, 0).getDate();
    const cells = [];
    for (let i = 0; i < firstDay; i += 1) cells.push(null);
    for (let day = 1; day <= daysInMonth; day += 1) {
      const dateStr = `${calYear}-${String(calMonth + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
      cells.push({
        day,
        dateStr,
        items: deadlines.filter((d) => d.due_date === dateStr),
      });
    }
    return cells;
  }, [calYear, calMonth, deadlines]);

  const stepMonth = (delta) => {
    const next = new Date(calYear, calMonth + delta, 1);
    setCalYear(next.getFullYear());
    setCalMonth(next.getMonth());
  };

  return (
    <div className="flex flex-col gap-5">
      <header className="flex flex-col gap-2">
        <h1 className="font-serif text-3xl font-medium text-ink">{t("deadlines.title")}</h1>
        <p className="text-muted text-base text-ink-3">{t("deadlines.subtitle")}</p>
        <div className="grid grid-cols-2 gap-2" role="group" aria-label={t("deadlines.title")}>
          <button
            type="button"
            onClick={() => setViewMode("list")}
            aria-pressed={viewMode === "list"}
            className={`inline-flex min-h-[48px] items-center justify-center gap-2 rounded-control border text-sm font-semibold ${
              viewMode === "list"
                ? "btn-primary border-citizen-600 bg-citizen-600 text-white"
                : "border-line-strong bg-surface text-ink-2"
            }`}
          >
            <List className="h-4 w-4" aria-hidden="true" />
            <span>{t("deadlines.viewList")}</span>
          </button>
          <button
            type="button"
            onClick={() => setViewMode("calendar")}
            aria-pressed={viewMode === "calendar"}
            className={`inline-flex min-h-[48px] items-center justify-center gap-2 rounded-control border text-sm font-semibold ${
              viewMode === "calendar"
                ? "btn-primary border-citizen-600 bg-citizen-600 text-white"
                : "border-line-strong bg-surface text-ink-2"
            }`}
          >
            <CalendarIcon className="h-4 w-4" aria-hidden="true" />
            <span>{t("deadlines.viewCalendar")}</span>
          </button>
        </div>
      </header>

      {permState === "prompt" ? (
        <section className="surface-card flex flex-col gap-3 rounded-card border border-citizen-600/30 bg-citizen-50 p-4">
          <div className="flex items-start gap-3">
            <Bell className="mt-0.5 h-5 w-5 shrink-0 text-citizen-600" aria-hidden="true" />
            <div>
              <h2 className="text-base font-semibold text-citizen-700">
                {t("deadlines.permBannerTitle")}
              </h2>
              <p className="mt-1 text-sm text-citizen-700/90">{t("deadlines.permBannerBody")}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={handleRequestNotifications}
            className="btn-primary min-h-[48px] w-full rounded-control bg-citizen-600 px-4 py-2 text-sm font-semibold text-white"
          >
            {t("deadlines.permEnableButton")}
          </button>
        </section>
      ) : permState === "denied" ? (
        <p className="rounded-control border border-risk-amberBorder bg-risk-amberBg px-4 py-3 text-sm font-medium text-risk-amber">
          {t("deadlines.permDenied")}
        </p>
      ) : null}

      {errorInfo ? <ErrorState message={t(errorInfo.key)} code={errorInfo.code} /> : null}
      {statusNotice ? (
        <p
          role="status"
          className="rounded-control border border-risk-greenBorder bg-risk-greenBg px-4 py-3 text-sm font-semibold text-risk-green"
        >
          {statusNotice}
        </p>
      ) : null}

      {deadlinesQuery.isLoading ? (
        <LoadingState />
      ) : deadlinesQuery.isError ? (
        <ErrorState
          message={t(
            deadlinesQuery.error instanceof ApiError
              ? deadlinesQuery.error.i18nKey
              : "errors.UNKNOWN"
          )}
          onRetry={() => deadlinesQuery.refetch()}
        />
      ) : deadlines.length === 0 ? (
        <EmptyState
          icon={CalendarIcon}
          title={t("deadlines.emptyTitle")}
          message={t("deadlines.emptyMessage")}
        />
      ) : viewMode === "calendar" ? (
        <section className="surface-card flex flex-col gap-4 rounded-card border border-line bg-surface p-4 shadow-soft">
          <div className="flex items-center justify-between">
            <button
              type="button"
              onClick={() => stepMonth(-1)}
              className="min-h-[48px] rounded-control border border-line-strong px-3 text-sm font-semibold text-ink-2"
            >
              {t("deadlines.prevMonth")}
            </button>
            <h2 className="text-base font-semibold text-ink">
              {monthLabel(calYear, calMonth)}
            </h2>
            <button
              type="button"
              onClick={() => stepMonth(1)}
              className="min-h-[48px] rounded-control border border-line-strong px-3 text-sm font-semibold text-ink-2"
            >
              {t("deadlines.nextMonth")}
            </button>
          </div>
          <div className="grid grid-cols-7 gap-1 text-center text-xs font-semibold text-ink-3">
            {["S", "M", "T", "W", "T", "F", "S"].map((label, idx) => (
              <div key={`${label}-${idx}`}>{label}</div>
            ))}
          </div>
          <div className="grid grid-cols-7 gap-1">
            {calendarCells.map((cell, idx) =>
              cell ? (
                <div
                  key={cell.dateStr}
                  className={`flex min-h-[48px] flex-col items-center justify-center rounded-lg border text-xs ${
                    cell.items.length > 0
                      ? "border-citizen-600 bg-citizen-50 font-semibold text-citizen-700"
                      : "border-line text-ink-2"
                  }`}
                >
                  <span>{cell.day}</span>
                  {cell.items.length > 0 ? (
                    <span className="mt-0.5 h-1.5 w-1.5 rounded-full bg-citizen-600" />
                  ) : null}
                </div>
              ) : (
                <div key={`empty-${idx}`} />
              )
            )}
          </div>
          {monthItems.length === 0 ? (
            <p className="text-sm text-ink-3">{t("deadlines.noDatesThisMonth")}</p>
          ) : (
            <ul className="divide-y divide-line">
              {monthItems.map((dl) => (
                <li key={dl.id} className="flex items-center justify-between gap-2 py-2">
                  <div>
                    <p className="text-sm font-semibold text-ink">{dl.title}</p>
                    <p className="text-xs text-ink-3">{dl.due_date}</p>
                  </div>
                  <div className="flex shrink-0 items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => handleExportIcs(dl)}
                      className="min-h-[48px] rounded-lg border border-citizen-600/30 bg-citizen-50 px-3 text-xs font-semibold text-citizen-700"
                    >
                      .ics
                    </button>
                    <button
                      type="button"
                      onClick={() => setPendingDelete(dl)}
                      aria-label={`${t("deadlines.delete")} ${dl.title}`}
                      className="inline-flex min-h-[48px] min-w-[48px] items-center justify-center rounded-lg border border-risk-redBorder bg-risk-redBg text-risk-red"
                    >
                      <Trash2 className="h-4 w-4" aria-hidden="true" />
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      ) : (
        <ul className="flex flex-col gap-3">
          {deadlines.map((dl) => {
            const isEditing = editingId === dl.id;
            return (
              <li
                key={dl.id}
                className="surface-card flex flex-col gap-3 rounded-card border border-line bg-surface p-4 shadow-soft"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0 flex-1">
                    <h2 className="text-base font-semibold text-ink">{dl.title}</h2>
                    <p className="text-xs text-ink-3">{dl.document_title}</p>
                  </div>
                  <span
                    className={`inline-flex shrink-0 items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${
                      dl.confirmed
                        ? "border-risk-greenBorder bg-risk-greenBg text-risk-green"
                        : "border-risk-amberBorder bg-risk-amberBg text-risk-amber"
                    }`}
                  >
                    {dl.confirmed ? (
                      <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                    ) : (
                      <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                    )}
                    {dl.confirmed ? t("deadlines.confirmedBadge") : t("deadlines.unconfirmedBadge")}
                  </span>
                </div>

                <p className="rounded-control bg-sunken/60 p-3 text-sm text-ink-2">{dl.base_text}</p>

                {dl.due_date ? (
                  <p className="text-sm font-semibold text-citizen-700">
                    {t("deadlines.dueDateLabel")}: <span className="font-mono">{dl.due_date}</span>
                  </p>
                ) : dl.needs_base_date ? (
                  <p className="text-sm font-semibold text-risk-amber">
                    {t("deadlines.needsBaseDate", { days: dl.relative_days })}
                  </p>
                ) : null}

                {isEditing ? (
                  <div className="flex flex-col gap-3 border-t border-line pt-3">
                    <label className="flex flex-col gap-1 text-sm font-semibold text-ink-2">
                      {t("deadlines.titleLabel")}
                      <input
                        type="text"
                        value={editTitle}
                        onChange={(e) => setEditTitle(e.target.value)}
                        className="min-h-[48px] rounded-control border border-line-strong px-3 text-base"
                      />
                    </label>
                    {dl.needs_base_date ? (
                      <label className="flex flex-col gap-1 text-sm font-semibold text-ink-2">
                        {t("deadlines.baseDateLabel")}
                        <input
                          type="date"
                          value={editBaseDate}
                          onChange={(e) => setEditBaseDate(e.target.value)}
                          className="min-h-[48px] rounded-control border border-line-strong px-3 text-base"
                        />
                      </label>
                    ) : (
                      <label className="flex flex-col gap-1 text-sm font-semibold text-ink-2">
                        {t("deadlines.dueDateLabel")}
                        <input
                          type="date"
                          value={editDueDate}
                          onChange={(e) => setEditDueDate(e.target.value)}
                          className="min-h-[48px] rounded-control border border-line-strong px-3 text-base"
                        />
                      </label>
                    )}
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        disabled={updateMutation.isPending}
                        onClick={() => handleSave(dl)}
                        className="btn-primary min-h-[48px] flex-1 rounded-control bg-citizen-600 px-4 text-sm font-semibold text-white"
                      >
                        {t("deadlines.saveConfirm")}
                      </button>
                      {dl.due_date ? (
                        <button
                          type="button"
                          disabled={updateMutation.isPending}
                          onClick={() =>
                            updateMutation.mutate({
                              id: dl.id,
                              patch: { clear_due_date: true, confirmed: false },
                            })
                          }
                          className="min-h-[48px] rounded-control border border-risk-amberBorder bg-risk-amberBg px-4 text-sm font-semibold text-risk-amber"
                        >
                          {t("deadlines.clearDate")}
                        </button>
                      ) : null}
                      <button
                        type="button"
                        onClick={() => setEditingId(null)}
                        className="min-h-[48px] rounded-control border border-line-strong px-4 text-sm font-semibold text-ink-2"
                      >
                        {t("common.cancel")}
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={() => handleOpenEdit(dl)}
                      className="min-h-[48px] flex-1 rounded-control border border-line-strong bg-surface px-4 text-sm font-semibold text-ink-2 hover:bg-sunken/60"
                    >
                      {dl.needs_base_date ? t("deadlines.baseDateLabel") : t("deadlines.edit")}
                    </button>
                    {dl.due_date ? (
                      <button
                        type="button"
                        onClick={() => handleExportIcs(dl)}
                        className="btn-primary min-h-[48px] flex-1 rounded-control bg-citizen-600 px-4 text-sm font-semibold text-white hover:bg-citizen-700"
                      >
                        {t("deadlines.exportIcs")}
                      </button>
                    ) : null}
                    <button
                      type="button"
                      onClick={() => setPendingDelete(dl)}
                      aria-label={`${t("deadlines.delete")} ${dl.title}`}
                      className="inline-flex min-h-[48px] items-center justify-center gap-1.5 rounded-control border border-risk-redBorder bg-risk-redBg px-4 text-sm font-semibold text-risk-red hover:opacity-90"
                    >
                      <Trash2 className="h-4 w-4" aria-hidden="true" />
                      <span>{t("deadlines.delete")}</span>
                    </button>
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}

      <DisclaimerBanner />

      <Modal
        open={Boolean(pendingDelete)}
        title={t("deadlines.deleteConfirmTitle")}
        module="citizen"
        onClose={() => {
          if (!deleteMutation.isPending) setPendingDelete(null);
        }}
        footer={
          <div className="flex w-full justify-end gap-2">
            <Button
              variant="secondary"
              module="citizen"
              disabled={deleteMutation.isPending}
              onClick={() => setPendingDelete(null)}
            >
              {t("common.cancel")}
            </Button>
            <Button
              variant="danger"
              module="citizen"
              disabled={deleteMutation.isPending}
              onClick={() => {
                if (pendingDelete) deleteMutation.mutate(pendingDelete.id);
              }}
            >
              {deleteMutation.isPending ? t("deadlines.deleting") : t("deadlines.delete")}
            </Button>
          </div>
        }
      >
        <p className="text-sm text-ink-2">
          {t("deadlines.deleteConfirmBody", { title: pendingDelete?.title ?? "" })}
        </p>
      </Modal>
    </div>
  );
}
