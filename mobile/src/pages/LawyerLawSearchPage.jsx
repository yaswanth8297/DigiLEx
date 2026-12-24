import { useMutation, useQuery } from "@tanstack/react-query";
import { BookOpen, BookmarkPlus, Search } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import {
  addCaseAuthority,
  listLawyerCases,
  searchLawyerLaw,
} from "../api/lawyer.js";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import { Badge, Button, Card, EmptyState, PageHeader, Toast } from "../components/ui/index.js";

export default function LawyerLawSearchPage() {
  const { t } = useTranslation();
  const [q, setQ] = useState("");
  const [section, setSection] = useState("");
  const [submitted, setSubmitted] = useState({ q: "", section: "" });
  const [selectedCaseId, setSelectedCaseId] = useState("");
  const [toast, setToast] = useState("");

  const casesQuery = useQuery({
    queryKey: ["lawyer-cases", { page: 1, page_size: 50 }],
    queryFn: () => listLawyerCases({ page: 1, page_size: 50 }),
  });

  const searchQuery = useQuery({
    queryKey: ["lawyer-law-search", submitted],
    queryFn: () => searchLawyerLaw(submitted),
    enabled: Boolean(submitted.q.trim()),
  });

  const saveMutation = useMutation({
    mutationFn: ({ caseId, chunkId }) =>
      addCaseAuthority(caseId, { law_chunk_id: chunkId }),
    onSuccess: () => setToast(t("lawyer.authorities.savedToast")),
  });

  const results = searchQuery.data || [];
  const cases = casesQuery.data?.items || [];

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!q.trim()) return;
    setSubmitted({ q: q.trim(), section: section.trim() });
  };

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        module="lawyer"
        serif
        title={t("lawyer.authorities.searchTitle")}
        subtitle={t("lawyer.authorities.searchSubtitle")}
      />

      {toast ? <Toast module="lawyer" message={toast} tone="success" onDismiss={() => setToast("")} /> : null}

      <Card module="lawyer" className="p-4">
        <form onSubmit={handleSubmit} className="grid gap-3 sm:grid-cols-12">
          <div className="relative sm:col-span-5">
            <Search className="pointer-events-none absolute left-3.5 top-3.5 h-5 w-5 text-ink-3" aria-hidden="true" />
            <input
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder={t("lawyer.authorities.searchPlaceholder")}
              aria-label={t("lawyer.authorities.searchPlaceholder")}
              className="ui-input pl-11"
            />
          </div>
          <input
            value={section}
            onChange={(e) => setSection(e.target.value)}
            placeholder={t("lawyer.authorities.sectionPlaceholder")}
            aria-label={t("lawyer.authorities.sectionPlaceholder")}
            className="ui-input sm:col-span-3"
          />
          <select
            value={selectedCaseId}
            onChange={(e) => setSelectedCaseId(e.target.value)}
            aria-label={t("lawyer.cases.title")}
            className="ui-input sm:col-span-2"
          >
            <option value="">{t("lawyer.cases.title")}</option>
            {cases.map((c) => (
              <option key={c.id} value={c.id}>{c.title}</option>
            ))}
          </select>
          <Button type="submit" module="lawyer" className="sm:col-span-2">
            {t("lawyer.authorities.searchButton")}
          </Button>
        </form>
      </Card>

      {!submitted.q ? (
        <EmptyState
          module="lawyer"
          icon={BookOpen}
          title={t("lawyer.authorities.emptySearch")}
        />
      ) : searchQuery.isLoading ? (
        <LoadingState />
      ) : searchQuery.isError ? (
        <ErrorState message={t("errors.UNKNOWN")} />
      ) : results.length === 0 ? (
        <EmptyState
          module="lawyer"
          icon={BookOpen}
          title={t("lawyer.authorities.emptyTitle")}
        />
      ) : (
        <div className="flex flex-col gap-3">
          {results.map((item) => (
            <Card key={item.law_chunk_id} module="lawyer" className="p-5">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <h2 className="text-base font-semibold text-lawyer-900">{item.law_name}</h2>
                  <Badge module="lawyer" className="mt-1">
                    {item.section}
                  </Badge>
                </div>
                {selectedCaseId ? (
                  <Button
                    module="lawyer"
                    variant="secondary"
                    disabled={saveMutation.isPending}
                    onClick={() =>
                      saveMutation.mutate({ caseId: selectedCaseId, chunkId: item.law_chunk_id })
                    }
                  >
                    <BookmarkPlus className="h-4 w-4" aria-hidden="true" />
                    {t("lawyer.authorities.saveToCase")}
                  </Button>
                ) : null}
              </div>
              <p className="mt-3 text-base text-ink-2">{item.text}</p>
              {item.source_url ? (
                <a
                  href={item.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-2 inline-block text-xs font-medium text-lawyer-700 underline"
                >
                  {item.source_url}
                </a>
              ) : null}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
