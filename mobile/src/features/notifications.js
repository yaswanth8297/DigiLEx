import { Capacitor } from "@capacitor/core";
import { LocalNotifications } from "@capacitor/local-notifications";

const OFFSETS = [
  { slot: 0, daysBefore: 7, key: "deadlines.reminder7d" },
  { slot: 1, daysBefore: 1, key: "deadlines.reminder1d" },
  { slot: 2, daysBefore: 0, key: "deadlines.reminderDay" },
];

/**
 * Derive a stable positive 31-bit integer notification ID for (deadlineId, offsetSlot).
 *
 * @param {string} deadlineId Deadline UUID.
 * @param {number} slot 0 (7 days before), 1 (1 day before), or 2 (due day).
 * @returns {number} Deterministic notification ID for Android AlarmManager.
 */
export function notificationIdFor(deadlineId, slot) {
  let hash = 0;
  for (let i = 0; i < deadlineId.length; i += 1) {
    hash = (hash * 31 + deadlineId.charCodeAt(i)) | 0;
  }
  const base = Math.abs(hash) % 200_000_000;
  return base * 10 + slot;
}

/**
 * Check notification permission without prompting the user.
 *
 * @returns {Promise<"granted" | "denied" | "prompt" | "web">}
 */
export async function checkNotificationPermission() {
  if (!Capacitor.isNativePlatform()) {
    return "web";
  }
  const status = await LocalNotifications.checkPermissions();
  return status?.display ?? "prompt";
}

/**
 * Request native Android notification permission (call only after explaining why).
 *
 * @returns {Promise<boolean>} True if permission was granted.
 */
export async function requestNotificationPermission() {
  if (!Capacitor.isNativePlatform()) {
    return false;
  }
  const status = await LocalNotifications.requestPermissions();
  return status?.display === "granted";
}

/**
 * Cancel all 3 reminder notifications associated with a deadline.
 *
 * @param {string} deadlineId Deadline UUID.
 * @returns {Promise<void>}
 */
export async function cancelDeadlineReminders(deadlineId) {
  if (!Capacitor.isNativePlatform()) {
    return;
  }
  const notifications = OFFSETS.map(({ slot }) => ({
    id: notificationIdFor(deadlineId, slot),
  }));
  await LocalNotifications.cancel({ notifications });
}

/**
 * Schedule 7-day, 1-day, and due-date 09:00 local notifications for a confirmed deadline.
 *
 * Cancels previous alarms for the same deadline first so edits always reschedule cleanly.
 *
 * @param {{ id: string, title: string, due_date: string | null, confirmed: boolean }} deadline Deadline record.
 * @param {(key: string, opts?: Record<string, unknown>) => string} t i18n translator.
 * @returns {Promise<number>} Number of future reminders scheduled.
 */
export async function scheduleDeadlineReminders(deadline, t) {
  if (!Capacitor.isNativePlatform()) {
    return 0;
  }
  await cancelDeadlineReminders(deadline.id);
  if (!deadline.confirmed || !deadline.due_date) {
    return 0;
  }

  const perm = await checkNotificationPermission();
  if (perm !== "granted") {
    return 0;
  }

  const [year, month, day] = deadline.due_date.split("-").map(Number);
  const now = Date.now();
  const toSchedule = [];

  for (const offset of OFFSETS) {
    const triggerAt = new Date(year, month - 1, day - offset.daysBefore, 9, 0, 0, 0);
    if (triggerAt.getTime() <= now) {
      continue;
    }
    toSchedule.push({
      id: notificationIdFor(deadline.id, offset.slot),
      title: t("deadlines.notificationTitle"),
      body: t(offset.key, { title: deadline.title }),
      schedule: { at: triggerAt, allowWhileIdle: true },
      extra: { deadlineId: deadline.id },
    });
  }

  if (toSchedule.length > 0) {
    await LocalNotifications.schedule({ notifications: toSchedule });
  }
  return toSchedule.length;
}

/**
 * Reconcile OS-scheduled alarms with the latest confirmed deadlines list (used on restart).
 *
 * @param {Array<{ id: string, title: string, due_date: string | null, confirmed: boolean }>} deadlines Deadlines from server/cache.
 * @param {(key: string, opts?: Record<string, unknown>) => string} t i18n translator.
 * @returns {Promise<void>}
 */
export async function reconcileReminders(deadlines, t) {
  if (!Capacitor.isNativePlatform()) {
    return;
  }
  const perm = await checkNotificationPermission();
  if (perm !== "granted") {
    return;
  }

  const pending = await LocalNotifications.getPending();
  const activeConfirmedIds = new Set(
    deadlines.filter((d) => d.confirmed && d.due_date).map((d) => d.id)
  );
  const stale = (pending?.notifications ?? []).filter(
    (n) => n.extra?.deadlineId && !activeConfirmedIds.has(n.extra.deadlineId)
  );
  if (stale.length > 0) {
    await LocalNotifications.cancel({ notifications: stale.map((n) => ({ id: n.id })) });
  }

  for (const deadline of deadlines) {
    if (deadline.confirmed && deadline.due_date) {
      await scheduleDeadlineReminders(deadline, t);
    }
  }
}

/**
 * Cancel scheduled local notifications for a lawyer hearing (L5).
 *
 * @param {string} hearingId Hearing UUID.
 * @returns {Promise<void>}
 */
export async function cancelHearingReminders(hearingId) {
  if (!Capacitor.isNativePlatform() || !hearingId) {
    return;
  }
  const notifications = OFFSETS.map(({ slot }) => ({
    id: notificationIdFor(`hearing:${hearingId}`, slot),
  }));
  await LocalNotifications.cancel({ notifications });
}

/**
 * Schedule 7-day, 1-day, and morning-of (09:00) local notifications for a hearing (L5).
 *
 * @param {{ id: string, hearing_date: string, stage?: string | null, case_title?: string | null, reminder_offsets_days?: number[] }} hearing Hearing record.
 * @param {(key: string, opts?: Record<string, unknown>) => string} t i18n translator.
 * @returns {Promise<number>} Number of reminders scheduled.
 */
export async function scheduleHearingReminders(hearing, t) {
  if (!Capacitor.isNativePlatform() || !hearing?.id || !hearing?.hearing_date) {
    return 0;
  }
  await cancelHearingReminders(hearing.id);
  const perm = await checkNotificationPermission();
  if (perm !== "granted") {
    return 0;
  }
  const offsets = Array.isArray(hearing.reminder_offsets_days)
    ? hearing.reminder_offsets_days
    : [7, 1, 0];
  const [year, month, day] = hearing.hearing_date.split("-").map(Number);
  const now = Date.now();
  const label = hearing.case_title || hearing.stage || t("lawyer.tabs.hearings");
  const toSchedule = [];

  for (const daysBefore of offsets) {
    const slot = daysBefore === 7 ? 0 : daysBefore === 1 ? 1 : 2;
    const triggerAt = new Date(year, month - 1, day - Number(daysBefore), 9, 0, 0, 0);
    if (triggerAt.getTime() <= now) continue;
    toSchedule.push({
      id: notificationIdFor(`hearing:${hearing.id}`, slot),
      title: t("lawyer.hearingReminderTitle"),
      body: t("lawyer.hearingReminderBody", { title: label, days: daysBefore }),
      schedule: { at: triggerAt, allowWhileIdle: true },
      extra: { hearingId: hearing.id },
    });
  }

  if (toSchedule.length > 0) {
    await LocalNotifications.schedule({ notifications: toSchedule });
  }
  return toSchedule.length;
}
