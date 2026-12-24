import { useMutation, useQueryClient } from "@tanstack/react-query";
import { CalendarDays, Trash2 } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { createCaseHearing, deleteCaseHearing } from "../../api/lawyer.js";
import {
  cancelHearingReminders,
  checkNotificationPermission,
  requestNotificationPermission,
  scheduleHearingReminders,
} from "../../features/notifications.js";
import { Button, Card, EmptyState, FormField, Toast } from "../ui/index.js";

export default function LawyerHearingsTab({ caseId, caseTitle, hearings = [], isOffline = false }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [form, setForm] = useState({
    hearing_date: "",
    stage: "",
    outcome: "",
    next_date: "",
    notes: "",
  });
  const [toast, setToast] = useState("");

  const createMutation = useMutation({
    mutationFn: () =>
      createCaseHearing(caseId, {
        hearing_date: form.hearing_date,
        stage: form.stage.trim() || null,
        outcome: form.outcome.trim() || null,
        next_date: form.next_date || null,
        notes: form.notes.trim() || null,
        reminder_offsets_days: [7, 1, 0],
      }),
    onSuccess: async (saved) => {
      qc.invalidateQueries({ queryKey: ["lawyer-case-hearings", caseId] });
      qc.invalidateQueries({ queryKey: ["lawyer-upcoming-hearings"] });
      qc.invalidateQueries({ queryKey: ["lawyer-brief", caseId] });
      setForm({ hearing_date: "", stage: "", outcome: "", next_date: "", notes: "" });
      const perm = await checkNotificationPermission();
      if (perm === "prompt") {
        await requestNotificationPermission().catch(() => {});
      }
      await scheduleHearingReminders({ ...saved, case_title: caseTitle }, t).catch(() => {});
      setToast(t("lawyer.hearings.remindersHint"));
    },
  });

  const deleteMutation = useMutation({
    mutationFn: async (hearingId) => {
      await deleteCaseHearing(caseId, hearingId);
      await cancelHearingReminders(hearingId).catch(() => {});
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["lawyer-case-hearings", caseId] });
      qc.invalidateQueries({ queryKey: ["lawyer-upcoming-hearings"] });
      qc.invalidateQueries({ queryKey: ["lawyer-brief", caseId] });
    },
  });

  return (
    <div className="flex flex-col gap-5">
      {toast ? <Toast module="lawyer" message={toast} tone="success" onDismiss={() => setToast("")} /> : null}

      <Card module="lawyer" className="grid gap-3 p-5 sm:grid-cols-2">
        <FormField id="h-date" label={t("lawyer.hearings.dateLabel")} module="lawyer" required>
          <input
            id="h-date"
            type="date"
            value={form.hearing_date}
            onChange={(e) => setForm({ ...form, hearing_date: e.target.value })}
            className="ui-input"
          />
        </FormField>
        <FormField id="h-stage" label={t("lawyer.hearings.stageLabel")} module="lawyer">
          <input
            id="h-stage"
            value={form.stage}
            onChange={(e) => setForm({ ...form, stage: e.target.value })}
            className="ui-input"
          />
        </FormField>
        <FormField id="h-outcome" label={t("lawyer.hearings.outcomeLabel")} module="lawyer">
          <input
            id="h-outcome"
            value={form.outcome}
            onChange={(e) => setForm({ ...form, outcome: e.target.value })}
            className="ui-input"
          />
        </FormField>
        <FormField id="h-next" label={t("lawyer.hearings.nextDateLabel")} module="lawyer">
          <input
            id="h-next"
            type="date"
            value={form.next_date}
            onChange={(e) => setForm({ ...form, next_date: e.target.value })}
            className="ui-input"
          />
        </FormField>
        <div className="sm:col-span-2">
          <FormField id="h-notes" label={t("lawyer.hearings.notesLabel")} module="lawyer">
            <input
              id="h-notes"
              value={form.notes}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
              className="ui-input"
            />
          </FormField>
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3 sm:col-span-2">
          <p className="text-xs text-ink-3">{t("lawyer.hearings.remindersHint")}</p>
          <Button
            module="lawyer"
            disabled={!form.hearing_date || isOffline || createMutation.isPending}
            onClick={() => createMutation.mutate()}
          >
            {t("lawyer.hearings.addButton")}
          </Button>
        </div>
      </Card>

      {hearings.length === 0 ? (
        <EmptyState
          module="lawyer"
          icon={CalendarDays}
          title={t("lawyer.hearings.emptyTitle")}
          description={t("lawyer.hearings.emptyBody")}
        />
      ) : (
        <ul className="flex flex-col gap-3">
          {hearings.map((h) => (
            <Card key={h.id} module="lawyer" className="flex flex-wrap items-start justify-between gap-3 p-4">
              <div>
                <p className="tabular-nums text-base font-semibold text-lawyer-900">
                  {h.hearing_date} {h.stage ? `· ${h.stage}` : ""}
                </p>
                {h.outcome ? <p className="mt-1 text-sm text-ink">{h.outcome}</p> : null}
                {h.notes ? <p className="mt-1 text-sm text-ink-2">{h.notes}</p> : null}
              </div>
              <Button
                module="lawyer"
                variant="ghost"
                disabled={isOffline}
                aria-label="Delete"
                onClick={() => deleteMutation.mutate(h.id)}
              >
                <Trash2 className="h-4 w-4 text-risk-red" aria-hidden="true" />
              </Button>
            </Card>
          ))}
        </ul>
      )}
    </div>
  );
}
