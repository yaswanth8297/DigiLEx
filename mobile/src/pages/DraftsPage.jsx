import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowLeft,
  FileDown,
  FileEdit,
  Loader2,
  Share2,
} from "lucide-react";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { ApiError } from "../api/client.js";
import { createDraft, fetchDraftTemplates } from "../api/drafts.js";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import EmptyState from "../components/EmptyState.jsx";
import ErrorState from "../components/ErrorState.jsx";
import LanguageToggle from "../components/LanguageToggle.jsx";
import LoadingState from "../components/LoadingState.jsx";
import { shareDraftAsPdf, shareDraftAsText } from "../features/draftShare.js";
import { useAppStore } from "../store/useAppStore.js";

export default function DraftsPage() {
  const { t } = useTranslation();
  const language = useAppStore((state) => state.language);
  const isOffline = useAppStore((state) => state.isOffline);

  const [selectedId, setSelectedId] = useState("");
  const [answers, setAnswers] = useState({});
  const [generating, setGenerating] = useState(false);
  const [draftResult, setDraftResult] = useState(null);
  const [editedText, setEditedText] = useState("");
  const [errorInfo, setErrorInfo] = useState(null);
  const [notice, setNotice] = useState(null);

  const templatesQuery = useQuery({
    queryKey: ["draft-templates", language],
    queryFn: () => fetchDraftTemplates(language),
    staleTime: 10 * 60_000,
  });

  const templates = templatesQuery.data ?? [];
  const activeTemplate =
    templates.find((tpl) => tpl.id === selectedId) ?? templates[0] ?? null;

  useEffect(() => {
    if (activeTemplate && activeTemplate.id !== selectedId) {
      setSelectedId(activeTemplate.id);
      setAnswers({});
    }
  }, [activeTemplate, selectedId]);

  const handleTemplateSelect = (tplId) => {
    setSelectedId(tplId);
    setAnswers({});
    setErrorInfo(null);
    setNotice(null);
  };

  const handleAnswerChange = (key, value) => {
    setAnswers((prev) => ({ ...prev, [key]: value }));
  };

  const handleGenerate = async (event) => {
    event.preventDefault();
    if (!activeTemplate || generating) return;
    setErrorInfo(null);
    setNotice(null);

    if (isOffline) {
      setErrorInfo({ message: t("drafts.offlineNote"), code: "OFFLINE" });
      return;
    }

    for (const q of activeTemplate.questions ?? []) {
      if (q.required && !String(answers[q.key] ?? "").trim()) {
        setErrorInfo({
          message: t("drafts.missingRequired", { field: q.label }),
          code: "VALIDATION_ERROR",
        });
        return;
      }
    }

    setGenerating(true);
    try {
      const response = await createDraft(activeTemplate.id, answers, language);
      setDraftResult(response);
      setEditedText(response.draft_text);
    } catch (error) {
      setErrorInfo(
        error instanceof ApiError
          ? { message: t(error.i18nKey), code: error.code }
          : { message: t("errors.UNKNOWN"), code: null }
      );
    } finally {
      setGenerating(false);
    }
  };

  const handleShareText = async () => {
    if (!draftResult) return;
    setNotice(null);
    const fullText = `${editedText}\n\n${draftResult.disclaimer || t("disclaimer")}`;
    const outcome = await shareDraftAsText(draftResult.title, fullText);
    if (outcome === "shared") setNotice(t("drafts.statusShared"));
    else if (outcome === "copied") setNotice(t("drafts.statusCopied"));
    else setNotice(t("drafts.statusDownloaded"));
  };

  const handleSharePdf = async () => {
    if (!draftResult) return;
    setNotice(null);
    const outcome = await shareDraftAsPdf(
      draftResult.title,
      editedText,
      draftResult.disclaimer || t("disclaimer")
    );
    if (!outcome.ok && outcome.reason === "non_latin") {
      setNotice(t("drafts.pdfNonLatinNote"));
    } else if (outcome.mode === "shared") {
      setNotice(t("drafts.statusShared"));
    } else {
      setNotice(t("drafts.statusDownloaded"));
    }
  };

  return (
    <div className="flex flex-col gap-5">
      <header className="flex flex-col gap-3">
        <Link
          to="/learn"
          className="inline-flex min-h-[48px] w-fit items-center gap-1.5 text-sm font-semibold text-brand-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-700"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          <span>{t("learn.title")}</span>
        </Link>
        <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <h1 className="font-serif text-3xl font-normal tracking-[-0.02em] text-ink-primary">{t("drafts.title")}</h1>
            <p className="text-muted mt-1 text-base text-ink-secondary">{t("drafts.subtitle")}</p>
          </div>
          <LanguageToggle />
        </div>
      </header>

      <DisclaimerBanner />

      {errorInfo ? <ErrorState message={errorInfo.message} code={errorInfo.code} /> : null}
      {notice ? (
        <p
          role="status"
          aria-live="polite"
          className="rounded-control border border-brand-200 bg-brand-50 px-4 py-3 text-sm font-medium text-brand-900"
        >
          {notice}
        </p>
      ) : null}

      {templatesQuery.isLoading ? (
        <LoadingState />
      ) : templates.length === 0 ? (
        <EmptyState
          icon={FileEdit}
          title={t("drafts.emptyTitle")}
          message={t("drafts.emptyMessage")}
        />
      ) : (
        <>
          <section className="surface-card flex flex-col gap-3 rounded-card border border-line bg-surface p-5 shadow-soft">
            <h2 className="text-base font-semibold text-ink-primary">{t("drafts.templateLabel")}</h2>
            <div className="flex flex-col gap-2" role="group" aria-label={t("drafts.templateLabel")}>
              {templates.map((tpl) => {
                const selected = tpl.id === activeTemplate?.id;
                return (
                  <button
                    key={tpl.id}
                    type="button"
                    aria-pressed={selected}
                    onClick={() => handleTemplateSelect(tpl.id)}
                    className={`flex min-h-[56px] w-full flex-col items-start rounded-control border p-4 text-left transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-700 ${
                      selected
                        ? "border-brand-700 bg-brand-50 ring-2 ring-brand-200"
                        : "border-line bg-surface hover:bg-surface-raised/60"
                    }`}
                  >
                    <span className="text-base font-semibold text-ink-primary">{tpl.title}</span>
                    <span className="text-muted mt-0.5 text-sm text-ink-secondary">
                      {tpl.description}
                    </span>
                  </button>
                );
              })}
            </div>
          </section>

          {activeTemplate ? (
            <form
              onSubmit={handleGenerate}
              className="surface-card flex flex-col gap-4 rounded-card border border-line bg-surface p-5 shadow-soft"
            >
              <h2 className="text-base font-semibold text-ink-primary">{t("drafts.questionsLabel")}</h2>

              {(activeTemplate.questions ?? []).map((q) => {
                const fieldId = `draft-q-${q.key}`;
                return (
                  <div key={q.key} className="flex flex-col gap-1.5">
                    <label htmlFor={fieldId} className="text-sm font-semibold text-ink-primary">
                      {q.label}
                      {q.required ? (
                        <span className="ml-1 text-red-700" aria-hidden="true">
                          *
                        </span>
                      ) : null}
                    </label>
                    <textarea
                      id={fieldId}
                      rows={2}
                      required={Boolean(q.required)}
                      value={answers[q.key] ?? ""}
                      onChange={(event) => handleAnswerChange(q.key, event.target.value)}
                      className="min-h-[48px] w-full resize-y rounded-control border border-line-strong bg-surface px-3 py-2.5 text-base text-ink-primary focus:border-brand-700 focus:outline-none focus:ring-2 focus:ring-brand-200"
                    />
                  </div>
                );
              })}

              <button
                type="submit"
                disabled={generating}
                className="btn-primary inline-flex min-h-[48px] w-full items-center justify-center gap-2 rounded-control bg-brand-700 px-4 py-2 text-base font-semibold text-white hover:bg-brand-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900 disabled:opacity-60"
              >
                {generating ? (
                  <>
                    <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
                    <span>{t("drafts.generating")}</span>
                  </>
                ) : (
                  <>
                    <FileEdit className="h-5 w-5" aria-hidden="true" />
                    <span>{t("drafts.generateButton")}</span>
                  </>
                )}
              </button>
            </form>
          ) : null}

          {draftResult ? (
            <section className="surface-card flex flex-col gap-4 rounded-card border border-line bg-surface p-5 shadow-soft">
              <div>
                <h2 className="text-lg font-semibold text-ink-primary">{draftResult.title}</h2>
                <label
                  htmlFor="draft-editor"
                  className="text-muted mt-1 block text-sm font-medium text-ink-secondary"
                >
                  {t("drafts.editorLabel")}
                </label>
              </div>

              <div
                role="note"
                className="flex items-start gap-2.5 rounded-control border border-risk-amberBorder bg-risk-amberBg p-3 text-sm font-medium text-risk-amberText"
              >
                <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
                <span>{t("drafts.lawyerWarning")}</span>
              </div>

              <textarea
                id="draft-editor"
                rows={12}
                value={editedText}
                onChange={(event) => setEditedText(event.target.value)}
                aria-label={t("drafts.editorLabel")}
                className="w-full resize-y rounded-control border border-line-strong bg-surface p-3.5 text-base leading-relaxed text-ink-primary focus:border-brand-700 focus:outline-none focus:ring-2 focus:ring-brand-200"
              />

              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                <button
                  type="button"
                  onClick={handleShareText}
                  className="btn-primary inline-flex min-h-[48px] items-center justify-center gap-2 rounded-control bg-brand-700 px-4 py-2 text-base font-semibold text-white hover:bg-brand-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900"
                >
                  <Share2 className="h-5 w-5" aria-hidden="true" />
                  <span>{t("drafts.shareText")}</span>
                </button>
                <button
                  type="button"
                  onClick={handleSharePdf}
                  className="inline-flex min-h-[48px] items-center justify-center gap-2 rounded-control border border-brand-700 bg-surface px-4 py-2 text-base font-semibold text-brand-800 hover:bg-brand-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-700"
                >
                  <FileDown className="h-5 w-5" aria-hidden="true" />
                  <span>{t("drafts.sharePdf")}</span>
                </button>
              </div>
            </section>
          ) : null}
        </>
      )}

      <DisclaimerBanner />
    </div>
  );
}
