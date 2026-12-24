import { Capacitor } from "@capacitor/core";
import { Directory, Encoding, Filesystem } from "@capacitor/filesystem";
import { Share } from "@capacitor/share";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  ChevronLeft,
  ChevronRight,
  Maximize2,
  Pencil,
  Printer,
  RefreshCw,
  X,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { exportCaseJson, generateCaseBrief, patchCaseBrief } from "../../api/lawyer.js";
import ErrorState from "../ErrorState.jsx";
import { Badge, Button, Card, EmptyState, RiskBadge, Toast } from "../ui/index.js";

const BRIEF_SECTIONS = [
  "snapshot",
  "key_facts",
  "chronology",
  "claims_and_amounts",
  "risks_and_issues",
  "open_tasks",
  "latest_notes",
  "evidence",
  "authorities",
  "verify_points",
];

function renderSourceChip(src, onSelectSource, idx) {
  if (!src) return null;
  const label = src.document_title
    ? `${src.document_title}${src.page_no ? ` p.${src.page_no}` : ""}${src.clause_no ? ` cl.${src.clause_no}` : ""}`
    : src.source_kind || "source";
  return (
    <button
      key={`${src.source_id || src.ref_id || idx}-${idx}`}
      type="button"
      onClick={() => onSelectSource?.(src)}
      className="focus-lawyer inline-flex min-h-[28px] items-center rounded-pill border border-line bg-lawyer-50 px-2.5 text-xs font-medium text-lawyer-900 hover:bg-lawyer-100"
    >
      {label}
    </button>
  );
}

export default function LawyerBriefTab({
  caseId,
  briefRow,
  language,
  onSelectSource,
  isOffline = false,
}) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [editing, setEditing] = useState(false);
  const [draftSnapshot, setDraftSnapshot] = useState("");
  const [hearingMode, setHearingMode] = useState(false);
  const [sectionIdx, setSectionIdx] = useState(0);
  const [toast, setToast] = useState("");
  const touchStartX = useRef(null);

  const brief = briefRow?.brief || null;

  const regenMutation = useMutation({
    mutationFn: () => generateCaseBrief(caseId, language),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["lawyer-brief", caseId] });
      setEditing(false);
    },
  });

  const patchMutation = useMutation({
    mutationFn: (sections) => patchCaseBrief(caseId, sections),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["lawyer-brief", caseId] });
      setEditing(false);
      setToast(t("lawyer.brief.saveEdits"));
    },
  });

  useEffect(() => {
    if (!hearingMode) return undefined;
    const onKey = (e) => {
      if (e.key === "ArrowRight") setSectionIdx((i) => Math.min(BRIEF_SECTIONS.length - 1, i + 1));
      if (e.key === "ArrowLeft") setSectionIdx((i) => Math.max(0, i - 1));
      if (e.key === "Escape") setHearingMode(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [hearingMode]);

  const handleExport = async () => {
    if (!Capacitor.isNativePlatform()) {
      window.print();
      return;
    }
    try {
      const data = await exportCaseJson(caseId);
      const lines = [
        `${data.case?.title || "Case Brief"}`,
        `${data.case?.case_number || ""} | ${data.case?.court || ""}`,
        "",
        ...(data.brief?.brief?.snapshot || []).map((s) => `- ${s.text}`),
        "",
        data.disclaimer || t("lawyer.brief.disclaimer"),
      ];
      const fileName = `digilex-brief-${caseId.slice(0, 8)}.txt`;
      const written = await Filesystem.writeFile({
        path: fileName,
        data: lines.join("\n"),
        directory: Directory.Cache,
        encoding: Encoding.UTF8,
      });
      await Share.share({ title: data.case?.title || "Case Brief", url: written.uri });
    } catch {
      setToast(t("errors.UNKNOWN"));
    }
  };

  const startEdit = () => {
    const existing = (brief?.snapshot || []).map((s) => s.text).join("\n");
    setDraftSnapshot(existing);
    setEditing(true);
  };

  const saveEdit = () => {
    const lines = draftSnapshot
      .split("\n")
      .map((l) => l.trim())
      .filter(Boolean)
      .slice(0, 5);
    const baseSources = brief?.snapshot?.[0]?.sources || [
      { source_kind: "case", ref_id: caseId },
    ];
    patchMutation.mutate({
      snapshot: lines.map((text, idx) => ({
        text,
        sources: brief?.snapshot?.[idx]?.sources || baseSources,
      })),
    });
  };

  const renderSectionContent = (key, large = false) => {
    const items = brief?.[key] || [];
    const textCls = large ? "text-xl leading-relaxed text-ink" : "text-base text-ink";
    if (!items.length) {
      return <p className="text-sm text-ink-3">—</p>;
    }
    return (
      <ul className="flex flex-col gap-3">
        {items.map((item, idx) => (
          <li key={idx} className="rounded-control border border-line bg-page/60 p-3">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div className="min-w-0 flex-1">
                {item.date ? (
                  <span className="tabular-nums mr-2 rounded-pill bg-lawyer-50 px-2.5 py-0.5 text-xs font-semibold text-lawyer-900">
                    {item.date}
                  </span>
                ) : null}
                {item.law_name ? (
                  <p className={textCls}>
                    <strong>{item.law_name}</strong> — {item.section}
                  </p>
                ) : item.title ? (
                  <p className={textCls}>
                    <strong>{item.title}</strong>
                    {item.status ? ` (${item.status})` : ""}
                  </p>
                ) : item.body ? (
                  <p className={textCls}>{item.body}</p>
                ) : (
                  <p className={textCls}>{item.text}</p>
                )}
              </div>
              {item.risk_level ? <RiskBadge level={item.risk_level} /> : null}
            </div>
            {Array.isArray(item.sources) && item.sources.length > 0 ? (
              <div className="mt-2 flex flex-wrap gap-1.5">
                {item.sources.map((src, sIdx) => renderSourceChip(src, onSelectSource, sIdx))}
              </div>
            ) : null}
          </li>
        ))}
      </ul>
    );
  };

  if (!brief) {
    return (
      <EmptyState
        module="lawyer"
        title={t("lawyer.brief.emptyTitle")}
        description={t("lawyer.brief.emptyBody")}
        action={
          <Button
            module="lawyer"
            disabled={isOffline || regenMutation.isPending}
            onClick={() => regenMutation.mutate()}
          >
            {regenMutation.isPending ? t("lawyer.brief.generating") : t("lawyer.brief.generateFirst")}
          </Button>
        }
      />
    );
  }

  return (
    <div className="print-brief flex flex-col gap-5">
      {toast ? <Toast module="lawyer" message={toast} onDismiss={() => setToast("")} /> : null}

      {briefRow.is_stale ? (
        <div
          role="status"
          className="no-print flex flex-wrap items-center justify-between gap-3 rounded-card border border-risk-amberBorder bg-risk-amberBg px-4 py-3 text-sm text-risk-amber"
        >
          <span className="inline-flex items-center gap-2 font-medium">
            <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
            {t("lawyer.brief.staleBanner")}
          </span>
          <Button
            module="lawyer"
            disabled={isOffline || regenMutation.isPending}
            onClick={() => regenMutation.mutate()}
          >
            {t("lawyer.brief.regenerate")}
          </Button>
        </div>
      ) : null}

      <div className="no-print flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <Badge module="lawyer">
            {t("lawyer.brief.versionLabel", { version: briefRow.version })}
          </Badge>
          {briefRow.edited_by_user ? (
            <Badge module="lawyer" tone="neutral">
              {t("lawyer.brief.editedBadge")}
            </Badge>
          ) : null}
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            module="lawyer"
            variant="secondary"
            onClick={() => {
              setSectionIdx(0);
              setHearingMode(true);
            }}
          >
            <Maximize2 className="h-4 w-4" aria-hidden="true" />
            {t("lawyer.brief.hearingMode")}
          </Button>
          <Button module="lawyer" variant="secondary" onClick={handleExport}>
            <Printer className="h-4 w-4" aria-hidden="true" />
            {t("lawyer.brief.exportPdf")}
          </Button>
          <Button module="lawyer" variant="secondary" disabled={isOffline} onClick={startEdit}>
            <Pencil className="h-4 w-4" aria-hidden="true" />
            {t("lawyer.brief.edit")}
          </Button>
          <Button
            module="lawyer"
            disabled={isOffline || regenMutation.isPending}
            onClick={() => regenMutation.mutate()}
          >
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
            {regenMutation.isPending ? t("lawyer.brief.generating") : t("lawyer.brief.regenerate")}
          </Button>
        </div>
      </div>

      {regenMutation.isError ? <ErrorState message={t("errors.UNKNOWN")} /> : null}

      {editing ? (
        <Card module="lawyer" className="no-print flex flex-col gap-3 p-5">
          <h3 className="font-semibold text-lawyer-900">{t("lawyer.brief.sections.snapshot")}</h3>
          <textarea
            rows={5}
            value={draftSnapshot}
            onChange={(e) => setDraftSnapshot(e.target.value)}
            className="ui-input min-h-[140px] py-3"
          />
          <div className="flex flex-wrap justify-end gap-2">
            <Button module="lawyer" variant="secondary" onClick={() => setEditing(false)}>
              {t("lawyer.brief.cancelEdit")}
            </Button>
            <Button module="lawyer" disabled={patchMutation.isPending} onClick={saveEdit}>
              {t("lawyer.brief.saveEdits")}
            </Button>
          </div>
        </Card>
      ) : null}

      <div className="grid gap-4">
        {BRIEF_SECTIONS.map((key) => (
          <Card key={key} module="lawyer" className="p-5">
            <h3 className="mb-3 font-serif text-xl font-medium text-lawyer-900">
              {t(`lawyer.brief.sections.${key}`)}
            </h3>
            {renderSectionContent(key)}
          </Card>
        ))}
      </div>

      <p className="border-l-2 border-lawyer-700 pl-3.5 text-sm text-ink-2">
        {brief.disclaimer || t("lawyer.brief.disclaimer")}
      </p>

      {/* Hearing Mode: large text, one section at a time, arrow keys or swipe */}
      {hearingMode ? (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={t("lawyer.brief.hearingMode")}
          className="fixed inset-0 z-50 flex flex-col bg-page p-6"
          onTouchStart={(e) => {
            touchStartX.current = e.touches[0]?.clientX ?? null;
          }}
          onTouchEnd={(e) => {
            if (touchStartX.current === null) return;
            const dx = (e.changedTouches[0]?.clientX ?? 0) - touchStartX.current;
            if (dx < -50) setSectionIdx((i) => Math.min(BRIEF_SECTIONS.length - 1, i + 1));
            if (dx > 50) setSectionIdx((i) => Math.max(0, i - 1));
            touchStartX.current = null;
          }}
        >
          <div className="flex items-center justify-between gap-3 border-b border-line pb-4">
            <div>
              <p className="text-xs font-semibold uppercase text-lawyer-700">
                {sectionIdx + 1} / {BRIEF_SECTIONS.length}
              </p>
              <h2 className="font-serif text-3xl font-medium text-lawyer-900">
                {t(`lawyer.brief.sections.${BRIEF_SECTIONS[sectionIdx]}`)}
              </h2>
            </div>
            <Button module="lawyer" variant="secondary" onClick={() => setHearingMode(false)}>
              <X className="h-5 w-5" aria-hidden="true" />
              {t("lawyer.brief.exitHearingMode")}
            </Button>
          </div>
          <div className="mx-auto my-6 w-full max-w-3xl flex-1 overflow-y-auto">
            {renderSectionContent(BRIEF_SECTIONS[sectionIdx], true)}
          </div>
          <div className="flex items-center justify-between gap-3 border-t border-line pt-4">
            <Button
              module="lawyer"
              variant="secondary"
              disabled={sectionIdx === 0}
              onClick={() => setSectionIdx((i) => Math.max(0, i - 1))}
            >
              <ChevronLeft className="h-5 w-5" aria-hidden="true" />
              {t("lawyer.brief.prevSection")}
            </Button>
            <Button
              module="lawyer"
              disabled={sectionIdx === BRIEF_SECTIONS.length - 1}
              onClick={() => setSectionIdx((i) => Math.min(BRIEF_SECTIONS.length - 1, i + 1))}
            >
              {t("lawyer.brief.nextSection")}
              <ChevronRight className="h-5 w-5" aria-hidden="true" />
            </Button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
