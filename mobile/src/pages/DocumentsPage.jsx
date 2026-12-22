import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowLeftRight,
  CheckCircle2,
  Clock,
  FilePlus2,
  FileText,
  GitCommitHorizontal,
  Search,
  Trash2,
  XCircle,
} from "lucide-react";
import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import { ApiError } from "../api/client.js";
import { deleteDocument, listDocuments } from "../api/documents.js";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import EmptyState from "../components/EmptyState.jsx";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";

const STATUS_BADGES = {
  uploaded: { cls: "bg-slate-100 text-slate-800 border-slate-300", Icon: Clock },
  processing: { cls: "bg-brand-50 text-brand-800 border-brand-200", Icon: Clock },
  ready: { cls: "bg-risk-greenBg text-risk-greenText border-risk-greenBorder", Icon: CheckCircle2 },
  failed: { cls: "bg-risk-redBg text-risk-redText border-risk-redBorder", Icon: XCircle },
};

export default function DocumentsPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [pendingDelete, setPendingDelete] = useState(null);
  const [actionError, setActionError] = useState(null);

  const docsQuery = useQuery({
    queryKey: ["documents"],
    queryFn: listDocuments,
  });

  const deleteMutation = useMutation({
    mutationFn: (docId) => deleteDocument(docId),
    onSuccess: () => {
      setPendingDelete(null);
      setActionError(null);
      queryClient.invalidateQueries({ queryKey: ["documents"] });
      queryClient.invalidateQueries({ queryKey: ["deadlines"] });
    },
    onError: (error) => {
      setActionError(
        error instanceof ApiError
          ? { key: error.i18nKey, code: error.code }
          : { key: "errors.UNKNOWN", code: null }
      );
      setPendingDelete(null);
    },
  });

  const filtered = useMemo(() => {
    const rows = docsQuery.data ?? [];
    const needle = search.trim().toLowerCase();
    if (!needle) {
      return rows;
    }
    return rows.filter(
      (doc) =>
        doc.title.toLowerCase().includes(needle) ||
        (doc.case_id ?? "").toLowerCase().includes(needle) ||
        (doc.doc_type ?? "").toLowerCase().includes(needle)
    );
  }, [docsQuery.data, search]);

  const handleOpen = (doc) => {
    if (doc.status === "ready") {
      navigate(`/documents/${doc.id}/summary`);
    } else {
      navigate(`/documents/${doc.id}/processing`);
    }
  };

  return (
    <div className="flex flex-col gap-5">
      <header className="flex items-center justify-between gap-3">
        <h1 className="text-2xl font-bold text-slate-900">{t("documents.title")}</h1>
        <Link
          to="/documents/add"
          className="btn-primary inline-flex min-h-[48px] items-center gap-2 rounded-xl bg-brand-700 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-brand-800"
        >
          <FilePlus2 className="h-5 w-5" aria-hidden="true" />
          <span>{t("documents.addButton")}</span>
        </Link>
      </header>

      {actionError ? <ErrorState message={t(actionError.key)} code={actionError.code} /> : null}

      <div className="grid grid-cols-2 gap-2">
        <Link
          to="/compare"
          className="surface-card flex min-h-[48px] items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold text-slate-900 hover:bg-slate-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-700"
        >
          <ArrowLeftRight className="h-4 w-4 text-brand-700" aria-hidden="true" />
          <span>{t("compare.title")}</span>
        </Link>
        <Link
          to="/timeline"
          className="surface-card flex min-h-[48px] items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold text-slate-900 hover:bg-slate-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-700"
        >
          <GitCommitHorizontal className="h-4 w-4 text-brand-700" aria-hidden="true" />
          <span>{t("timeline.title")}</span>
        </Link>
      </div>

      <div className="relative">
        <Search
          className="pointer-events-none absolute left-3.5 top-1/2 h-5 w-5 -translate-y-1/2 text-slate-500"
          aria-hidden="true"
        />
        <input
          type="search"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder={t("documents.searchPlaceholder")}
          aria-label={t("documents.searchPlaceholder")}
          className="min-h-[48px] w-full rounded-xl border border-slate-300 bg-white pl-11 pr-4 text-base text-slate-900 focus:border-brand-700 focus:outline-none focus:ring-2 focus:ring-brand-200"
        />
      </div>

      {docsQuery.isLoading ? (
        <LoadingState />
      ) : docsQuery.isError ? (
        <ErrorState
          message={t(
            docsQuery.error instanceof ApiError
              ? docsQuery.error.i18nKey
              : "errors.UNKNOWN"
          )}
          code={docsQuery.error instanceof ApiError ? docsQuery.error.code : null}
          onRetry={() => docsQuery.refetch()}
        />
      ) : (docsQuery.data ?? []).length === 0 ? (
        <EmptyState
          icon={FileText}
          title={t("documents.emptyTitle")}
          message={t("documents.emptyMessage")}
          action={
            <Link
              to="/documents/add"
              className="btn-primary inline-flex min-h-[48px] w-full items-center justify-center rounded-xl bg-brand-700 px-4 py-2 text-base font-semibold text-white hover:bg-brand-800"
            >
              {t("documents.addButton")}
            </Link>
          }
        />
      ) : filtered.length === 0 ? (
        <EmptyState icon={Search} title={t("documents.noMatches")} />
      ) : (
        <ul className="flex flex-col gap-3">
          {filtered.map((doc) => {
            const badge = STATUS_BADGES[doc.status] ?? STATUS_BADGES.uploaded;
            const StatusIcon = badge.Icon;
            return (
              <li
                key={doc.id}
                className="surface-card flex flex-col gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <button
                      type="button"
                      onClick={() => handleOpen(doc)}
                      className="min-h-[48px] text-left text-base font-bold text-slate-900 hover:text-brand-700"
                    >
                      {doc.title}
                    </button>
                    <div className="mt-1 flex flex-wrap items-center gap-2">
                      <span
                        className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${badge.cls}`}
                      >
                        <StatusIcon className="h-3.5 w-3.5" aria-hidden="true" />
                        {t(`documents.status.${doc.status}`)}
                      </span>
                      {doc.ocr_warning ? (
                        <span className="inline-flex items-center gap-1 rounded-full border border-risk-amberBorder bg-risk-amberBg px-2.5 py-0.5 text-xs font-semibold text-risk-amberText">
                          <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
                          {t("documents.ocrLowBadge")}
                        </span>
                      ) : null}
                      {doc.case_id ? (
                        <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
                          {doc.case_id}
                        </span>
                      ) : null}
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => setPendingDelete(doc)}
                    aria-label={`${t("documents.deleteButton")} ${doc.title}`}
                    className="flex min-h-[48px] min-w-[48px] shrink-0 items-center justify-center rounded-xl border border-slate-200 text-red-700 hover:bg-red-50"
                  >
                    <Trash2 className="h-5 w-5" aria-hidden="true" />
                  </button>
                </div>

                <button
                  type="button"
                  onClick={() => handleOpen(doc)}
                  className="min-h-[48px] w-full rounded-xl border border-brand-200 bg-brand-50 px-4 py-2 text-sm font-semibold text-brand-800 hover:bg-brand-100"
                >
                  {doc.status === "ready"
                    ? t("documents.openSummary")
                    : t("documents.openProcessing")}
                </button>
              </li>
            );
          })}
        </ul>
      )}

      {pendingDelete ? (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="surface-card w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-xl">
            <h2 className="text-lg font-bold text-slate-900">
              {t("documents.deleteConfirmTitle")}
            </h2>
            <p className="mt-2 text-base text-slate-700">
              {pendingDelete.title} — {t("documents.deleteConfirmMessage")}
            </p>
            <div className="mt-5 flex flex-col gap-2 sm:flex-row">
              <button
                type="button"
                disabled={deleteMutation.isPending}
                onClick={() => deleteMutation.mutate(pendingDelete.id)}
                className="min-h-[48px] flex-1 rounded-xl bg-red-700 px-4 py-2 text-base font-semibold text-white hover:bg-red-800 disabled:opacity-60"
              >
                {deleteMutation.isPending ? t("documents.deleting") : t("documents.deleteButton")}
              </button>
              <button
                type="button"
                disabled={deleteMutation.isPending}
                onClick={() => setPendingDelete(null)}
                className="min-h-[48px] flex-1 rounded-xl border border-slate-300 bg-white px-4 py-2 text-base font-semibold text-slate-800 hover:bg-slate-50"
              >
                {t("common.cancel")}
              </button>
            </div>
          </div>
        </div>
      ) : null}

      <DisclaimerBanner />
    </div>
  );
}
