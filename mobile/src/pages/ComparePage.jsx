import { useQuery } from "@tanstack/react-query";
import {
  ArrowLeft,
  ArrowLeftRight,
  MinusCircle,
  PencilLine,
  PlusCircle,
} from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { ApiError } from "../api/client.js";
import { compareDocuments } from "../api/compare.js";
import { listDocuments } from "../api/documents.js";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import EmptyState from "../components/EmptyState.jsx";
import ErrorState from "../components/ErrorState.jsx";
import LanguageToggle from "../components/LanguageToggle.jsx";
import LoadingState from "../components/LoadingState.jsx";
import RiskBadge from "../components/RiskBadge.jsx";
import { useAppStore } from "../store/useAppStore.js";

const CHANGE_META = {
  added: {
    cls: "border-risk-greenBorder bg-risk-greenBg text-risk-greenText",
    Icon: PlusCircle,
    labelKey: "compare.added",
  },
  removed: {
    cls: "border-risk-redBorder bg-risk-redBg text-risk-redText",
    Icon: MinusCircle,
    labelKey: "compare.removed",
  },
  changed: {
    cls: "border-risk-amberBorder bg-risk-amberBg text-risk-amberText",
    Icon: PencilLine,
    labelKey: "compare.changed",
  },
};

export default function ComparePage() {
  const { t } = useTranslation();
  const language = useAppStore((state) => state.language);
  const isOffline = useAppStore((state) => state.isOffline);

  const [docAId, setDocAId] = useState("");
  const [docBId, setDocBId] = useState("");
  const [comparing, setComparing] = useState(false);
  const [result, setResult] = useState(null);
  const [errorInfo, setErrorInfo] = useState(null);

  const docsQuery = useQuery({
    queryKey: ["documents"],
    queryFn: listDocuments,
  });

  const readyDocs = (docsQuery.data ?? []).filter((d) => d.status === "ready");

  const handleCompare = async (event) => {
    event.preventDefault();
    setErrorInfo(null);
    if (isOffline) {
      setErrorInfo({ key: "errors.OFFLINE", code: "OFFLINE" });
      return;
    }
    if (!docAId || !docBId) {
      setErrorInfo({ key: "compare.selectTwoError", code: "VALIDATION_ERROR" });
      return;
    }
    if (docAId === docBId) {
      setErrorInfo({ key: "errors.SAME_DOCUMENT", code: "SAME_DOCUMENT" });
      return;
    }
    setComparing(true);
    try {
      const data = await compareDocuments(docAId, docBId, language);
      setResult(data);
    } catch (error) {
      setErrorInfo(
        error instanceof ApiError
          ? { key: error.i18nKey, code: error.code }
          : { key: "errors.UNKNOWN", code: null }
      );
    } finally {
      setComparing(false);
    }
  };

  return (
    <div className="flex flex-col gap-5">
      <header className="flex flex-col gap-3">
        <Link
          to="/documents"
          className="inline-flex min-h-[48px] w-fit items-center gap-1.5 text-sm font-semibold text-brand-700"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          <span>{t("documents.title")}</span>
        </Link>
        <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <h1 className="font-serif text-3xl font-normal tracking-[-0.02em] text-ink-primary">{t("compare.title")}</h1>
            <p className="text-muted mt-1 text-base text-ink-secondary">{t("compare.subtitle")}</p>
          </div>
          <LanguageToggle />
        </div>
      </header>

      <DisclaimerBanner />

      {errorInfo ? <ErrorState message={t(errorInfo.key)} code={errorInfo.code} /> : null}

      {docsQuery.isLoading ? (
        <LoadingState />
      ) : readyDocs.length < 2 ? (
        <EmptyState
          icon={ArrowLeftRight}
          title={t("compare.needTwoTitle")}
          message={t("compare.needTwoMessage")}
          action={
            <Link
              to="/documents/add"
              className="btn-primary inline-flex min-h-[48px] w-full items-center justify-center rounded-control bg-brand-700 px-4 py-2 text-base font-semibold text-white"
            >
              {t("documents.addButton")}
            </Link>
          }
        />
      ) : (
        <form
          onSubmit={handleCompare}
          className="surface-card flex flex-col gap-4 rounded-card border border-line bg-surface p-5 shadow-soft"
        >
          <div className="flex flex-col gap-1.5">
            <label htmlFor="compare-doc-a" className="text-sm font-semibold text-ink-primary">
              {t("compare.docALabel")}
            </label>
            <select
              id="compare-doc-a"
              value={docAId}
              onChange={(event) => setDocAId(event.target.value)}
              className="min-h-[48px] w-full rounded-control border border-line-strong bg-surface px-3 text-base text-ink-primary focus:border-brand-700 focus:outline-none focus:ring-2 focus:ring-brand-200"
            >
              <option value="">{t("compare.selectPlaceholder")}</option>
              {readyDocs.map((doc) => (
                <option key={`a-${doc.id}`} value={doc.id}>
                  {doc.title}
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-col gap-1.5">
            <label htmlFor="compare-doc-b" className="text-sm font-semibold text-ink-primary">
              {t("compare.docBLabel")}
            </label>
            <select
              id="compare-doc-b"
              value={docBId}
              onChange={(event) => setDocBId(event.target.value)}
              className="min-h-[48px] w-full rounded-control border border-line-strong bg-surface px-3 text-base text-ink-primary focus:border-brand-700 focus:outline-none focus:ring-2 focus:ring-brand-200"
            >
              <option value="">{t("compare.selectPlaceholder")}</option>
              {readyDocs.map((doc) => (
                <option key={`b-${doc.id}`} value={doc.id}>
                  {doc.title}
                </option>
              ))}
            </select>
          </div>

          <button
            type="submit"
            disabled={comparing}
            className="btn-primary inline-flex min-h-[48px] w-full items-center justify-center gap-2 rounded-control bg-brand-700 px-4 py-2 text-base font-semibold text-white hover:bg-brand-800 disabled:opacity-60"
          >
            <ArrowLeftRight className="h-5 w-5" aria-hidden="true" />
            <span>{comparing ? t("compare.comparing") : t("compare.compareButton")}</span>
          </button>
        </form>
      )}

      {result ? (
        <section className="flex flex-col gap-4">
          <div className="grid grid-cols-3 gap-2">
            <div className="rounded-control border border-risk-greenBorder bg-risk-greenBg p-3 text-center text-risk-greenText">
              <p className="text-xs font-semibold">{t("compare.added")}</p>
              <p className="text-2xl font-semibold">{result.added_count}</p>
            </div>
            <div className="rounded-control border border-risk-amberBorder bg-risk-amberBg p-3 text-center text-risk-amberText">
              <p className="text-xs font-semibold">{t("compare.changed")}</p>
              <p className="text-2xl font-semibold">{result.changed_count}</p>
            </div>
            <div className="rounded-control border border-risk-redBorder bg-risk-redBg p-3 text-center text-risk-redText">
              <p className="text-xs font-semibold">{t("compare.removed")}</p>
              <p className="text-2xl font-semibold">{result.removed_count}</p>
            </div>
          </div>

          {(result.changes ?? []).length === 0 ? (
            <p className="surface-card rounded-card border border-line bg-surface p-6 text-center text-base font-medium text-ink-secondary">
              {t("compare.identical")}
            </p>
          ) : (
            <ul className="flex flex-col gap-4">
              {result.changes.map((chg, idx) => {
                const meta = CHANGE_META[chg.change_type] ?? CHANGE_META.changed;
                const Icon = meta.Icon;
                return (
                  <li
                    key={`chg-${idx}`}
                    className="surface-card flex flex-col gap-3 rounded-card border border-line bg-surface p-4 shadow-soft"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span
                        className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${meta.cls}`}
                      >
                        <Icon className="h-4 w-4" aria-hidden="true" />
                        {t(meta.labelKey)}
                      </span>
                      {chg.risk_level ? <RiskBadge level={chg.risk_level} /> : null}
                    </div>
                    <p className="text-base font-medium text-ink-primary">{chg.summary}</p>
                    {chg.text_a ? (
                      <div className="rounded-control border border-line bg-surface-raised/60 p-3">
                        <p className="text-xs font-semibold text-ink-muted">
                          {result.document_a_title} ({chg.clause_no_a ?? "—"})
                        </p>
                        <p className="mt-1 text-sm leading-relaxed text-ink-secondary">{chg.text_a}</p>
                      </div>
                    ) : null}
                    {chg.text_b ? (
                      <div className="rounded-control border border-brand-200 bg-brand-50 p-3">
                        <p className="text-xs font-semibold text-brand-800">
                          {result.document_b_title} ({chg.clause_no_b ?? "—"})
                        </p>
                        <p className="mt-1 text-sm leading-relaxed text-brand-950">{chg.text_b}</p>
                      </div>
                    ) : null}
                  </li>
                );
              })}
            </ul>
          )}

          <DisclaimerBanner />
        </section>
      ) : null}
    </div>
  );
}
