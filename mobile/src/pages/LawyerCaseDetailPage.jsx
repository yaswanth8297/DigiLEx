import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  CheckCircle2,
  CloudOff,
  Download,
  Mic,
  Trash2,
} from "lucide-react";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import {
  createCaseEvidence,
  createCaseNote,
  createCaseTask,
  deleteCaseAuthority,
  deleteCaseEvidence,
  deleteCaseNote,
  deleteCaseTask,
  fetchLawyerDocumentClauses,
  getCaseBrief,
  getCaseTimeline,
  getLawyerCase,
  listCaseAuthorities,
  listCaseDocuments,
  listCaseEvidence,
  listCaseHearings,
  listCaseNotes,
  listCaseTasks,
  updateCaseEvidence,
  updateCaseTask,
} from "../api/lawyer.js";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import LawyerBriefTab from "../components/lawyer/LawyerBriefTab.jsx";
import LawyerChatTab from "../components/lawyer/LawyerChatTab.jsx";
import LawyerDocumentsTab from "../components/lawyer/LawyerDocumentsTab.jsx";
import LawyerHearingsTab from "../components/lawyer/LawyerHearingsTab.jsx";
import { Badge, Button, Card, EmptyState, Tabs, Toast } from "../components/ui/index.js";
import {
  loadOfflineLawyerCase,
  removeOfflineLawyerCase,
  saveOfflineLawyerCase,
} from "../features/offlineDb.js";
import { listenWithNativeSpeech } from "../features/voice.js";
import { useAppStore } from "../store/useAppStore.js";

function getCountdownLabel(nextDateStr, t) {
  if (!nextDateStr) return null;
  const target = new Date(`${nextDateStr}T00:00:00`);
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const days = Math.round((target - today) / (1000 * 60 * 60 * 24));
  if (days === 0) return t("lawyer.cases.hearingToday");
  if (days > 0) return t("lawyer.cases.daysLeft", { count: days });
  return nextDateStr;
}

export default function LawyerCaseDetailPage() {
  const { caseId } = useParams();
  const { t } = useTranslation();
  const qc = useQueryClient();
  const language = useAppStore((state) => state.language);
  const isOffline = useAppStore((state) => state.isOffline);

  const [tab, setTab] = useState("brief");
  const [selectedDocId, setSelectedDocId] = useState(null);
  const [offlineBundle, setOfflineBundle] = useState(null);
  const [savingOffline, setSavingOffline] = useState(false);
  const [toast, setToast] = useState("");
  const [noteBody, setNoteBody] = useState("");
  const [taskTitle, setTaskTitle] = useState("");
  const [taskDue, setTaskDue] = useState("");
  const [taskPriority, setTaskPriority] = useState("medium");
  const [evTitle, setEvTitle] = useState("");
  const [evKind, setEvKind] = useState("exhibit");

  useEffect(() => {
    loadOfflineLawyerCase(caseId).then((res) => setOfflineBundle(res?.bundle || null));
  }, [caseId]);

  const caseQuery = useQuery({
    queryKey: ["lawyer-case", caseId],
    queryFn: () => getLawyerCase(caseId),
    enabled: !isOffline,
  });
  const briefQuery = useQuery({
    queryKey: ["lawyer-brief", caseId],
    queryFn: () => getCaseBrief(caseId).catch((err) => (err?.status === 404 ? null : Promise.reject(err))),
    enabled: !isOffline,
  });
  const docsQuery = useQuery({
    queryKey: ["lawyer-case-docs", caseId],
    queryFn: () => listCaseDocuments(caseId),
    enabled: !isOffline,
  });
  const timelineQuery = useQuery({
    queryKey: ["lawyer-case-timeline", caseId],
    queryFn: () => getCaseTimeline(caseId),
    enabled: !isOffline,
  });
  const hearingsQuery = useQuery({
    queryKey: ["lawyer-case-hearings", caseId],
    queryFn: () => listCaseHearings(caseId),
    enabled: !isOffline,
  });
  const notesQuery = useQuery({
    queryKey: ["lawyer-case-notes", caseId],
    queryFn: () => listCaseNotes(caseId),
    enabled: !isOffline,
  });
  const tasksQuery = useQuery({
    queryKey: ["lawyer-case-tasks", caseId],
    queryFn: () => listCaseTasks(caseId),
    enabled: !isOffline,
  });
  const evidenceQuery = useQuery({
    queryKey: ["lawyer-case-evidence", caseId],
    queryFn: () => listCaseEvidence(caseId),
    enabled: !isOffline,
  });
  const authoritiesQuery = useQuery({
    queryKey: ["lawyer-case-authorities", caseId],
    queryFn: () => listCaseAuthorities(caseId),
    enabled: !isOffline,
  });

  const caseData = isOffline ? offlineBundle?.case : caseQuery.data ?? offlineBundle?.case;
  const briefRow = isOffline ? offlineBundle?.brief : briefQuery.data ?? offlineBundle?.brief;
  const docs = isOffline ? offlineBundle?.documents || [] : docsQuery.data || [];
  const timeline = isOffline ? offlineBundle?.timeline : timelineQuery.data;
  const hearings = isOffline ? offlineBundle?.hearings || [] : hearingsQuery.data || [];
  const notes = isOffline ? offlineBundle?.notes || [] : notesQuery.data || [];
  const tasks = isOffline ? offlineBundle?.tasks || [] : tasksQuery.data || [];
  const evidence = isOffline ? offlineBundle?.evidence || [] : evidenceQuery.data || [];
  const authorities = isOffline ? offlineBundle?.authorities || [] : authoritiesQuery.data || [];

  const handleToggleOffline = async () => {
    if (offlineBundle && !isOffline) {
      await removeOfflineLawyerCase(caseId);
      setOfflineBundle(null);
      return;
    }
    setSavingOffline(true);
    try {
      const clausesByDoc = {};
      for (const d of docs.slice(0, 5)) {
        try {
          clausesByDoc[d.id] = await fetchLawyerDocumentClauses(d.id, "professional");
        } catch {
          // Ignore individual doc clause fetch failure.
        }
      }
      const bundle = {
        case: caseData,
        brief: briefRow,
        documents: docs,
        timeline,
        hearings,
        notes,
        tasks,
        evidence,
        authorities,
        clausesByDoc,
      };
      await saveOfflineLawyerCase(caseId, bundle);
      setOfflineBundle(bundle);
      setToast(t("lawyer.offline.savedBadge"));
    } finally {
      setSavingOffline(false);
    }
  };

  const addNoteMut = useMutation({
    mutationFn: () => createCaseNote(caseId, { body: noteBody.trim() }),
    onSuccess: () => {
      setNoteBody("");
      qc.invalidateQueries({ queryKey: ["lawyer-case-notes", caseId] });
      qc.invalidateQueries({ queryKey: ["lawyer-brief", caseId] });
    },
  });
  const delNoteMut = useMutation({
    mutationFn: (id) => deleteCaseNote(caseId, id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["lawyer-case-notes", caseId] });
      qc.invalidateQueries({ queryKey: ["lawyer-brief", caseId] });
    },
  });

  const addTaskMut = useMutation({
    mutationFn: () =>
      createCaseTask(caseId, {
        title: taskTitle.trim(),
        due_date: taskDue || null,
        priority: taskPriority,
      }),
    onSuccess: () => {
      setTaskTitle("");
      setTaskDue("");
      qc.invalidateQueries({ queryKey: ["lawyer-case-tasks", caseId] });
    },
  });
  const toggleTaskMut = useMutation({
    mutationFn: (task) => updateCaseTask(caseId, task.id, { done: !task.done }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["lawyer-case-tasks", caseId] }),
  });
  const delTaskMut = useMutation({
    mutationFn: (id) => deleteCaseTask(caseId, id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["lawyer-case-tasks", caseId] }),
  });

  const addEvMut = useMutation({
    mutationFn: () => createCaseEvidence(caseId, { kind: evKind, title: evTitle.trim() }),
    onSuccess: () => {
      setEvTitle("");
      qc.invalidateQueries({ queryKey: ["lawyer-case-evidence", caseId] });
    },
  });
  const cycleEvMut = useMutation({
    mutationFn: (item) => {
      const nextStatus =
        item.status === "pending" ? "ready" : item.status === "ready" ? "filed" : "pending";
      return updateCaseEvidence(caseId, item.id, { status: nextStatus });
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["lawyer-case-evidence", caseId] }),
  });
  const delEvMut = useMutation({
    mutationFn: (id) => deleteCaseEvidence(caseId, id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["lawyer-case-evidence", caseId] }),
  });

  const delAuthMut = useMutation({
    mutationFn: (id) => deleteCaseAuthority(caseId, id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["lawyer-case-authorities", caseId] }),
  });

  const handleDictateNote = async () => {
    const res = await listenWithNativeSpeech(language);
    if (res.ok) {
      setNoteBody((prev) => `${prev ? `${prev} ` : ""}${res.text}`);
    } else {
      setToast(t(res.errorKey));
    }
  };

  if (!caseData && caseQuery.isLoading && !isOffline) {
    return <LoadingState />;
  }
  if (!caseData) {
    return (
      <div className="flex flex-col gap-4">
        <ErrorState message={t("errors.UNKNOWN")} />
        <Link to="/lawyer/cases">
          <Button module="lawyer" variant="secondary">{t("lawyer.cases.backToCases")}</Button>
        </Link>
      </div>
    );
  }

  const countdown = getCountdownLabel(caseData.next_hearing_date, t);
  const tabList = [
    "brief",
    "documents",
    "timeline",
    "hearings",
    "notes",
    "tasks",
    "evidence",
    "authorities",
    "chat",
  ].map((key) => ({ key, label: t(`lawyer.tabs.${key}`) }));

  const openDocumentSource = (src) => {
    if (src?.document_id) {
      setSelectedDocId(src.document_id);
      setTab("documents");
    }
  };

  return (
    <div className="flex flex-col gap-5">
      <div className="no-print">
        <Link
          to="/lawyer/cases"
          className="focus-lawyer inline-flex min-h-[48px] items-center gap-1.5 text-sm font-medium text-lawyer-700 hover:underline"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          {t("lawyer.cases.backToCases")}
        </Link>
      </div>

      {isOffline && offlineBundle ? (
        <Toast module="lawyer" tone="warn" message={t("lawyer.offline.loadedFromCache")} />
      ) : null}
      {toast ? <Toast module="lawyer" tone="success" message={toast} onDismiss={() => setToast("")} /> : null}

      {/* Case Header */}
      <Card module="lawyer" className="p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              {caseData.case_number ? <Badge module="lawyer">{caseData.case_number}</Badge> : null}
              {caseData.stage ? <Badge module="lawyer" tone="neutral">{caseData.stage}</Badge> : null}
              {countdown ? <Badge module="lawyer" tone="highlight">{countdown}</Badge> : null}
              {offlineBundle ? (
                <Badge module="lawyer" tone="neutral">
                  <CloudOff className="h-3 w-3" aria-hidden="true" />
                  {t("lawyer.offline.savedBadge")}
                </Badge>
              ) : null}
            </div>
            <h1 className="mt-2 font-serif text-2xl font-medium text-lawyer-900 sm:text-3xl">
              {caseData.title}
            </h1>
            <p className="mt-1 text-sm text-ink-2">
              {[
                caseData.court,
                caseData.client_name && caseData.opposite_party
                  ? `${caseData.client_name} v. ${caseData.opposite_party}`
                  : caseData.client_name || caseData.opposite_party,
              ]
                .filter(Boolean)
                .join(" · ")}
            </p>
          </div>

          <Button
            module="lawyer"
            variant={offlineBundle ? "secondary" : "primary"}
            disabled={savingOffline}
            onClick={handleToggleOffline}
            className="no-print"
          >
            <Download className="h-4 w-4" aria-hidden="true" />
            {savingOffline
              ? t("lawyer.offline.saving")
              : offlineBundle
                ? t("lawyer.offline.removeOffline")
                : t("lawyer.offline.makeAvailable")}
          </Button>
        </div>
      </Card>

      <div className="no-print">
        <Tabs module="lawyer" tabs={tabList} activeKey={tab} onChange={setTab} />
      </div>

      {tab === "brief" ? (
        <LawyerBriefTab
          caseId={caseId}
          briefRow={briefRow}
          language={language}
          isOffline={isOffline}
          onSelectSource={openDocumentSource}
        />
      ) : null}

      {tab === "documents" ? (
        <LawyerDocumentsTab
          caseId={caseId}
          documents={docs}
          language={language}
          isOffline={isOffline}
          initialDocId={selectedDocId}
        />
      ) : null}

      {tab === "timeline" ? (
        <Card module="lawyer" className="p-5">
          {(timeline?.events || []).length === 0 ? (
            <EmptyState module="lawyer" title={t("lawyer.hearings.emptyTitle")} />
          ) : (
            <ul className="flex flex-col gap-3">
              {timeline.events.map((ev, idx) => (
                <li key={idx} className="border-l-2 border-lawyer-700 pl-3.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="tabular-nums text-xs font-semibold text-lawyer-900">
                      {ev.date || "—"}
                    </span>
                    <Badge module="lawyer" tone="neutral">{ev.event_type}</Badge>
                  </div>
                  <p className="mt-1 text-base font-medium text-ink">{ev.title}</p>
                  {ev.context ? <p className="text-sm text-ink-2">{ev.context}</p> : null}
                </li>
              ))}
            </ul>
          )}
        </Card>
      ) : null}

      {tab === "hearings" ? (
        <LawyerHearingsTab
          caseId={caseId}
          caseTitle={caseData.title}
          hearings={hearings}
          isOffline={isOffline}
        />
      ) : null}

      {tab === "notes" ? (
        <div className="flex flex-col gap-4">
          <Card module="lawyer" className="flex flex-col gap-3 p-4">
            <textarea
              rows={3}
              value={noteBody}
              onChange={(e) => setNoteBody(e.target.value)}
              placeholder={t("lawyer.notes.addPlaceholder")}
              className="ui-input min-h-[96px] py-3"
            />
            <div className="flex flex-wrap justify-between gap-2">
              <Button module="lawyer" variant="secondary" disabled={isOffline} onClick={handleDictateNote}>
                <Mic className="h-4 w-4" aria-hidden="true" />
                {t("lawyer.notes.dictate")}
              </Button>
              <Button
                module="lawyer"
                disabled={!noteBody.trim() || isOffline || addNoteMut.isPending}
                onClick={() => addNoteMut.mutate()}
              >
                {t("lawyer.notes.addButton")}
              </Button>
            </div>
          </Card>

          {notes.length === 0 ? (
            <EmptyState module="lawyer" title={t("lawyer.notes.emptyTitle")} />
          ) : (
            notes.map((n) => (
              <Card key={n.id} module="lawyer" className="flex items-start justify-between gap-3 p-4">
                <p className="whitespace-pre-wrap text-base text-ink">{n.body}</p>
                <Button
                  module="lawyer"
                  variant="ghost"
                  disabled={isOffline}
                  aria-label="Delete"
                  onClick={() => delNoteMut.mutate(n.id)}
                >
                  <Trash2 className="h-4 w-4 text-risk-red" aria-hidden="true" />
                </Button>
              </Card>
            ))
          )}
        </div>
      ) : null}

      {tab === "tasks" ? (
        <div className="flex flex-col gap-4">
          <Card module="lawyer" className="grid gap-3 p-4 sm:grid-cols-12">
            <input
              value={taskTitle}
              onChange={(e) => setTaskTitle(e.target.value)}
              placeholder={t("lawyer.tasks.titlePlaceholder")}
              className="ui-input sm:col-span-5"
            />
            <input
              type="date"
              value={taskDue}
              onChange={(e) => setTaskDue(e.target.value)}
              className="ui-input sm:col-span-3"
            />
            <select
              value={taskPriority}
              onChange={(e) => setTaskPriority(e.target.value)}
              className="ui-input sm:col-span-2"
            >
              <option value="low">{t("lawyer.tasks.priorityLow")}</option>
              <option value="medium">{t("lawyer.tasks.priorityMedium")}</option>
              <option value="high">{t("lawyer.tasks.priorityHigh")}</option>
            </select>
            <Button
              module="lawyer"
              className="sm:col-span-2"
              disabled={!taskTitle.trim() || isOffline || addTaskMut.isPending}
              onClick={() => addTaskMut.mutate()}
            >
              {t("lawyer.tasks.addButton")}
            </Button>
          </Card>

          {tasks.length === 0 ? (
            <EmptyState module="lawyer" title={t("lawyer.tasks.emptyTitle")} />
          ) : (
            tasks.map((task) => (
              <Card key={task.id} module="lawyer" className="flex flex-wrap items-center justify-between gap-3 p-4">
                <button
                  type="button"
                  disabled={isOffline}
                  onClick={() => toggleTaskMut.mutate(task)}
                  className="focus-lawyer flex min-h-[48px] items-center gap-3 text-left"
                >
                  <CheckCircle2
                    className={`h-5 w-5 ${task.done ? "text-risk-green" : "text-ink-3"}`}
                    aria-hidden="true"
                  />
                  <div>
                    <p className={`text-base font-medium ${task.done ? "line-through text-ink-3" : "text-ink"}`}>
                      {task.title}
                    </p>
                    <p className="text-xs text-ink-3">{task.due_date || "—"}</p>
                  </div>
                </button>
                <div className="flex items-center gap-2">
                  <Badge module="lawyer" tone={task.priority === "high" ? "warn" : "neutral"}>
                    {task.priority}
                  </Badge>
                  <Button
                    module="lawyer"
                    variant="ghost"
                    disabled={isOffline}
                    aria-label="Delete"
                    onClick={() => delTaskMut.mutate(task.id)}
                  >
                    <Trash2 className="h-4 w-4 text-risk-red" aria-hidden="true" />
                  </Button>
                </div>
              </Card>
            ))
          )}
        </div>
      ) : null}

      {tab === "evidence" ? (
        <div className="flex flex-col gap-4">
          <Card module="lawyer" className="grid gap-3 p-4 sm:grid-cols-12">
            <select
              value={evKind}
              onChange={(e) => setEvKind(e.target.value)}
              className="ui-input sm:col-span-3"
            >
              <option value="exhibit">{t("lawyer.evidence.kindExhibit")}</option>
              <option value="witness">{t("lawyer.evidence.kindWitness")}</option>
            </select>
            <input
              value={evTitle}
              onChange={(e) => setEvTitle(e.target.value)}
              placeholder={t("lawyer.evidence.titlePlaceholder")}
              className="ui-input sm:col-span-6"
            />
            <Button
              module="lawyer"
              className="sm:col-span-3"
              disabled={!evTitle.trim() || isOffline || addEvMut.isPending}
              onClick={() => addEvMut.mutate()}
            >
              {t("lawyer.evidence.addButton")}
            </Button>
          </Card>

          {evidence.length === 0 ? (
            <EmptyState module="lawyer" title={t("lawyer.evidence.emptyTitle")} />
          ) : (
            evidence.map((item) => (
              <Card key={item.id} module="lawyer" className="flex flex-wrap items-center justify-between gap-3 p-4">
                <div>
                  <Badge module="lawyer" tone="neutral">{item.kind}</Badge>
                  <p className="mt-1 text-base font-medium text-ink">{item.title}</p>
                </div>
                <div className="flex items-center gap-2">
                  <Button
                    module="lawyer"
                    variant="secondary"
                    disabled={isOffline}
                    onClick={() => cycleEvMut.mutate(item)}
                  >
                    {item.status}
                  </Button>
                  <Button
                    module="lawyer"
                    variant="ghost"
                    disabled={isOffline}
                    aria-label="Delete"
                    onClick={() => delEvMut.mutate(item.id)}
                  >
                    <Trash2 className="h-4 w-4 text-risk-red" aria-hidden="true" />
                  </Button>
                </div>
              </Card>
            ))
          )}
        </div>
      ) : null}

      {tab === "authorities" ? (
        <div className="flex flex-col gap-4">
          <Link to="/lawyer/search">
            <Button module="lawyer" variant="secondary">
              {t("lawyer.authorities.searchTitle")}
            </Button>
          </Link>
          {authorities.length === 0 ? (
            <EmptyState module="lawyer" title={t("lawyer.authorities.emptyTitle")} />
          ) : (
            authorities.map((auth) => (
              <Card key={auth.id} module="lawyer" className="flex items-start justify-between gap-3 p-4">
                <div>
                  <h3 className="text-base font-semibold text-lawyer-900">{auth.law_name}</h3>
                  <Badge module="lawyer" className="mt-1">{auth.section}</Badge>
                  <p className="mt-2 text-sm text-ink-2">{auth.text}</p>
                </div>
                <Button
                  module="lawyer"
                  variant="ghost"
                  disabled={isOffline}
                  aria-label="Delete"
                  onClick={() => delAuthMut.mutate(auth.id)}
                >
                  <Trash2 className="h-4 w-4 text-risk-red" aria-hidden="true" />
                </Button>
              </Card>
            ))
          )}
        </div>
      ) : null}

      {tab === "chat" ? (
        <LawyerChatTab
          caseId={caseId}
          language={language}
          isOffline={isOffline}
          onOpenCitation={openDocumentSource}
        />
      ) : null}
    </div>
  );
}
