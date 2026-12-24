import { useQuery } from "@tanstack/react-query";
import { BookOpen, Search } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { fetchPublicGlossary } from "../api/public.js";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import { Card, EmptyState, PageHeader } from "../components/ui/index.js";
import { useAppStore } from "../store/useAppStore.js";

export default function PublicGlossaryPage() {
  const { t } = useTranslation();
  const language = useAppStore((state) => state.language);
  const [query, setQuery] = useState("");

  const glossaryQuery = useQuery({
    queryKey: ["public-glossary", language, query],
    queryFn: () => fetchPublicGlossary(language, query),
  });

  const items = Array.isArray(glossaryQuery.data) ? glossaryQuery.data : [];

  return (
    <main className="mx-auto w-full max-w-public px-4 py-12 sm:px-6">
      <PageHeader
        module="citizen"
        serif
        title={t("public.glossary.title")}
        subtitle={t("public.glossary.subtitle")}
      />

      <div className="relative mt-6 max-w-md">
        <Search className="pointer-events-none absolute left-3.5 top-3.5 h-5 w-5 text-ink-3" aria-hidden="true" />
        <input
          type="search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder={t("public.glossary.searchPlaceholder")}
          aria-label={t("public.glossary.searchPlaceholder")}
          className="ui-input pl-11"
        />
      </div>

      <div className="mt-6">
        {glossaryQuery.isLoading ? (
          <LoadingState />
        ) : glossaryQuery.isError ? (
          <ErrorState message={t("errors.UNKNOWN")} />
        ) : items.length === 0 ? (
          <EmptyState
            icon={BookOpen}
            title={t("public.glossary.emptyTitle")}
            description={t("public.glossary.emptyBody")}
          />
        ) : (
          <div className="grid gap-4 sm:grid-cols-2">
            {items.map((item, idx) => (
              <Card key={item.id || idx} module="citizen" className="p-5">
                <h2 className="text-base font-semibold text-ink">
                  {String(item.term || item.title || "")}
                </h2>
                <p className="mt-1.5 text-sm text-ink-2">
                  {String(item.definition || item.description || "")}
                </p>
                {item.example ? (
                  <p className="mt-2 rounded-control bg-sunken px-3 py-2 text-xs text-ink-2">
                    {String(item.example)}
                  </p>
                ) : null}
              </Card>
            ))}
          </div>
        )}
      </div>
    </main>
  );
}
