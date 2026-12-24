import { useQuery } from "@tanstack/react-query";
import { PhoneCall, Search } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { fetchPublicLegalAid } from "../api/public.js";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import { Card, EmptyState, PageHeader } from "../components/ui/index.js";
import { useAppStore } from "../store/useAppStore.js";

export default function PublicLegalAidPage() {
  const { t } = useTranslation();
  const language = useAppStore((state) => state.language);
  const [query, setQuery] = useState("");

  const legalAidQuery = useQuery({
    queryKey: ["public-legal-aid", language, query],
    queryFn: () => fetchPublicLegalAid(language, query),
  });

  const items = Array.isArray(legalAidQuery.data) ? legalAidQuery.data : [];

  return (
    <main className="mx-auto w-full max-w-public px-4 py-12 sm:px-6">
      <PageHeader
        module="citizen"
        serif
        title={t("public.legalAid.title")}
        subtitle={t("public.legalAid.subtitle")}
      />

      <div className="relative mt-6 max-w-md">
        <Search className="pointer-events-none absolute left-3.5 top-3.5 h-5 w-5 text-ink-3" aria-hidden="true" />
        <input
          type="search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder={t("public.legalAid.searchPlaceholder")}
          aria-label={t("public.legalAid.searchPlaceholder")}
          className="ui-input pl-11"
        />
      </div>

      <div className="mt-6">
        {legalAidQuery.isLoading ? (
          <LoadingState />
        ) : legalAidQuery.isError ? (
          <ErrorState message={t("errors.UNKNOWN")} />
        ) : items.length === 0 ? (
          <EmptyState
            icon={PhoneCall}
            title={t("public.legalAid.emptyTitle")}
            description={t("public.legalAid.emptyBody")}
          />
        ) : (
          <div className="grid gap-4 sm:grid-cols-2">
            {items.map((item, idx) => {
              const name = item.name || item.title || item.organization || t("public.legalAid.title");
              const phone = item.phone || item.helpline || "";
              return (
                <Card key={item.id || idx} module="citizen" className="flex flex-col justify-between p-5">
                  <div>
                    <h2 className="text-base font-semibold text-ink">{String(name)}</h2>
                    {item.description ? (
                      <p className="mt-1.5 text-sm text-ink-2">{String(item.description)}</p>
                    ) : null}
                    {item.region || item.state ? (
                      <p className="mt-1 text-xs text-ink-3">{String(item.region || item.state)}</p>
                    ) : null}
                  </div>
                  {phone ? (
                    <a
                      href={`tel:${String(phone).replace(/\s+/g, "")}`}
                      className="focus-citizen mt-4 inline-flex min-h-[48px] items-center justify-center gap-2 rounded-control bg-citizen-50 px-4 text-sm font-semibold text-citizen-700 hover:bg-citizen-600 hover:text-white"
                    >
                      <PhoneCall className="h-4 w-4" aria-hidden="true" />
                      {String(phone)}
                    </a>
                  ) : null}
                </Card>
              );
            })}
          </div>
        )}
      </div>
    </main>
  );
}
