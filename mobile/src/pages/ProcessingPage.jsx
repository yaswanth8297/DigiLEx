import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, Clock, Loader2, XCircle } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ApiError } from "../api/client.js";
import { getDocument, updateDocument } from "../api/documents.js";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";

const PIPELINE_STEPS = [
  "queued",
  "extracting_text",
  "detecting_language",
  "masking_pii",
  "segmenting_clauses",
  "embedding_clauses",
  "extracting_deadlines",
  "analyzing_document",
  "completed",
];

export default function ProcessingPage() {
  const { documentId } = useParams();
  const { t } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const pollDelayRef = useRef(1500);
  const [langFeedback, setLangFeedback] = useState(null);

  const docQuery = useQuery({
    queryKey: ["document", documentId],
    queryFn: ({ signal }) => getDocument(documentId, signal),
    enabled: Boolean(documentId),
  });

  const doc = docQuery.data;
  const isTerminal = doc?.status === "ready" || doc?.status === "failed";

  useEffect(() => {
    if (!doc || isTerminal) {
      return undefined;
    }
    const timer = window.setTimeout(() => {
      pollDelayRef.current = Math.min(10000, Math.round(pollDelayRef.current * 1.5));
      docQuery.refetch();
    }, pollDelayRef.current);
    return () => window.clearTimeout(timer);
  }, [doc, isTerminal, docQuery]);

  const handleLanguageFix = async (newLang) => {
    if (!documentId) return;
    setLangFeedback(null);
    await updateDocument(documentId, { language: newLang });
    setLangFeedback(t("processing.langUpdated"));
    queryClient.invalidateQueries({ queryKey: ["document", documentId] });
  };

  if (docQuery.isLoading) {
    return <LoadingState />;
  }

  if (docQuery.isError) {
    return (
      <ErrorState
        message={t(
          docQuery.error instanceof ApiError
            ? docQuery.error.i18nKey
            : "errors.UNKNOWN"
        )}
        code={docQuery.error instanceof ApiError ? docQuery.error.code : null}
        onRetry={() => docQuery.refetch()}
      />
    );
  }

  const currentStep = doc?.latest_job?.step ?? "queued";
  const currentIdx = Math.max(0, PIPELINE_STEPS.indexOf(currentStep));
  const isFailed = doc?.status === "failed";
  const isReady = doc?.status === "ready";
  const showOcrWarning = Boolean(
    doc?.ocr_warning || (doc?.ocr_confidence != null && doc.ocr_confidence < 70)
  );

  return (
    <div className="flex flex-col gap-5">
      <header>
        <h1 className="font-serif text-3xl font-normal tracking-[-0.02em] text-ink-primary">
          {isReady
            ? t("processing.completedTitle")
            : isFailed
              ? t("processing.failedTitle")
              : t("processing.title")}
        </h1>
        <p className="text-muted mt-1 text-base text-ink-muted">
          {doc?.title} · {t("processing.subtitle")}
        </p>
      </header>

      {showOcrWarning ? (
        <section
          role="alert"
          className="surface-card flex flex-col gap-3 rounded-card border border-risk-amberBorder bg-risk-amberBg p-5 text-risk-amberText"
        >
          <div className="flex items-start gap-3">
            <AlertTriangle className="mt-0.5 h-6 w-6 shrink-0" aria-hidden="true" />
            <div>
              <h2 className="text-base font-semibold">{t("processing.ocrWarningTitle")}</h2>
              <p className="mt-1 text-sm font-medium">
                {t("processing.ocrLabel", {
                  score: Math.round(doc.ocr_confidence ?? 0),
                })}
              </p>
              <p className="mt-1 text-sm">{t("processing.ocrWarningMessage")}</p>
            </div>
          </div>
          <Link
            to="/documents/add"
            className="inline-flex min-h-[48px] w-full items-center justify-center rounded-control border border-risk-amberBorder bg-surface px-4 py-2 text-sm font-semibold text-risk-amberText hover:bg-amber-100"
          >
            {t("processing.retakeButton")}
          </Link>
        </section>
      ) : doc?.ocr_confidence != null ? (
        <p className="text-sm font-semibold text-risk-greenText">
          {t("processing.ocrLabel", { score: Math.round(doc.ocr_confidence) })}
        </p>
      ) : null}

      <section className="surface-card rounded-card border border-line bg-surface p-5 shadow-soft">
        <ol className="space-y-3">
          {PIPELINE_STEPS.map((step, idx) => {
            const done = isReady || (!isFailed && idx < currentIdx);
            const active = !isReady && !isFailed && idx === currentIdx;
            return (
              <li key={step} className="flex items-center gap-3">
                {done ? (
                  <CheckCircle2 className="h-5 w-5 shrink-0 text-risk-greenBorder" aria-hidden="true" />
                ) : active ? (
                  <Loader2 className="h-5 w-5 shrink-0 animate-spin text-brand-700" aria-hidden="true" />
                ) : isFailed && idx === currentIdx ? (
                  <XCircle className="h-5 w-5 shrink-0 text-risk-redBorder" aria-hidden="true" />
                ) : (
                  <Clock className="h-5 w-5 shrink-0 text-ink-muted" aria-hidden="true" />
                )}
                <span
                  className={`text-sm ${
                    done || active ? "font-semibold text-ink-primary" : "text-ink-muted"
                  }`}
                >
                  {t(`processing.steps.${step}`)}
                </span>
              </li>
            );
          })}
        </ol>
      </section>

      {isReady ? (
        <section className="surface-card flex flex-col gap-2 rounded-card border border-line bg-surface p-4">
          <div className="flex items-center justify-between">
            <span className="text-sm font-semibold text-ink-secondary">
              {t("processing.detectedLanguageLabel")}:{" "}
              <strong className="">{doc.language}</strong>
            </span>
            {langFeedback ? (
              <span className="text-xs font-semibold text-brand-700">{langFeedback}</span>
            ) : null}
          </div>
          <div className="flex gap-2">
            {["en", "te"].map((code) => (
              <button
                key={code}
                type="button"
                onClick={() => handleLanguageFix(code)}
                className={`min-h-[48px] flex-1 rounded-control border px-3 text-sm font-semibold ${
                  doc.language === code
                    ? "btn-primary border-brand-700 bg-brand-700 text-white"
                    : "border-line-strong bg-surface text-ink-secondary"
                }`}
              >
                {code === "en" ? "English" : "తెలుగు"}
              </button>
            ))}
          </div>
        </section>
      ) : null}

      {isReady && (doc.language === "hi" || doc.language === "sa") ? (
        <div
          role="note"
          className="surface-card rounded-card border border-risk-amberBorder bg-risk-amberBg p-4 text-risk-amberText"
        >
          <p className="text-sm font-semibold">{t("devanagari.warningTitle")}</p>
          <p className="mt-1 text-sm">{t("devanagari.warningBody")}</p>
        </div>
      ) : null}

      {isReady ? (
        <button
          type="button"
          onClick={() => navigate(`/documents/${documentId}/summary`)}
          className="btn-primary min-h-[52px] w-full rounded-control bg-brand-700 px-5 py-3 text-base font-semibold text-white hover:bg-brand-800"
        >
          {t("processing.viewSummary")}
        </button>
      ) : isFailed ? (
        <div className="flex flex-col gap-2">
          <ErrorState
            message={doc?.latest_job?.error || t("processing.failedTitle")}
            onRetry={() => docQuery.refetch()}
          />
          <Link
            to="/documents/add"
            className="inline-flex min-h-[48px] w-full items-center justify-center rounded-control border border-line-strong bg-surface px-4 py-2 text-base font-semibold text-ink-secondary"
          >
            {t("processing.retryUpload")}
          </Link>
        </div>
      ) : null}

      <DisclaimerBanner />
    </div>
  );
}
