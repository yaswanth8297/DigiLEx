import { useQuery } from "@tanstack/react-query";
import { ChevronRight, MessageSquare } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { ApiError } from "../api/client.js";
import { listDocuments } from "../api/documents.js";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import EmptyState from "../components/EmptyState.jsx";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";

export default function AskPage() {
  const { t } = useTranslation();
  const docsQuery = useQuery({
    queryKey: ["documents"],
    queryFn: listDocuments,
  });

  const readyDocs = (docsQuery.data ?? []).filter((doc) => doc.status === "ready");

  return (
    <div className="flex flex-col gap-5">
      <header>
        <h1 className="font-serif text-3xl font-normal tracking-[-0.02em] text-ink-primary">{t("ask.title")}</h1>
        <p className="text-muted mt-1 text-base text-ink-muted">{t("ask.subtitle")}</p>
      </header>

      {docsQuery.isLoading ? (
        <LoadingState />
      ) : docsQuery.isError ? (
        <ErrorState
          message={t(
            docsQuery.error instanceof ApiError
              ? docsQuery.error.i18nKey
              : "errors.UNKNOWN"
          )}
          onRetry={() => docsQuery.refetch()}
        />
      ) : readyDocs.length === 0 ? (
        <EmptyState
          icon={MessageSquare}
          title={t("ask.emptyTitle")}
          message={t("ask.emptyMessage")}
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
        <ul className="flex flex-col gap-3">
          {readyDocs.map((doc) => (
            <li key={doc.id}>
              <Link
                to={`/documents/${doc.id}/chat`}
                className="surface-card flex min-h-[64px] items-center justify-between gap-3 rounded-card border border-line bg-surface p-4 shadow-soft hover:border-brand-400"
              >
                <div className="min-w-0 flex-1">
                  <p className="truncate text-base font-semibold text-ink-primary">{doc.title}</p>
                  <p className="text-sm font-medium text-brand-700">{t("ask.openChat")}</p>
                </div>
                <ChevronRight className="h-5 w-5 shrink-0 text-ink-muted" aria-hidden="true" />
              </Link>
            </li>
          ))}
        </ul>
      )}

      <DisclaimerBanner />
    </div>
  );
}
