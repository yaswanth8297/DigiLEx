import { useQuery } from "@tanstack/react-query";
import {
  BookOpen,
  CheckSquare,
  ExternalLink,
  FileEdit,
  PhoneCall,
  Search,
  ShieldCheck,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { fetchGlossary, fetchLegalAid, fetchRightsCards } from "../api/content.js";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import EmptyState from "../components/EmptyState.jsx";
import LanguageToggle from "../components/LanguageToggle.jsx";
import LoadingState from "../components/LoadingState.jsx";
import { loadCachedContent, saveCachedContent } from "../features/contentCache.js";
import { loadOfflineContent, saveOfflineContent } from "../features/offlineDb.js";
import { useAppStore } from "../store/useAppStore.js";

const TABS = [
  { id: "glossary", labelKey: "learn.tabGlossary", Icon: BookOpen },
  { id: "rights", labelKey: "learn.tabRights", Icon: ShieldCheck },
  { id: "aid", labelKey: "learn.tabAid", Icon: PhoneCall },
];

export default function LearnPage() {
  const { t } = useTranslation();
  const language = useAppStore((state) => state.language);
  const isOffline = useAppStore((state) => state.isOffline);

  const [tab, setTab] = useState("glossary");
  const [search, setSearch] = useState("");

  const cachedGlossary = useMemo(
    () => loadCachedContent("glossary", language),
    [language]
  );
  const cachedRights = useMemo(() => loadCachedContent("rights", language), [language]);
  const cachedAid = useMemo(() => loadCachedContent("aid", language), [language]);

  const [idbGlossary, setIdbGlossary] = useState([]);
  const [idbRights, setIdbRights] = useState([]);
  const [idbAid, setIdbAid] = useState([]);

  useEffect(() => {
    let active = true;
    Promise.all([
      loadOfflineContent("glossary", language),
      loadOfflineContent("rights", language),
      loadOfflineContent("aid", language),
    ]).then(([g, r, a]) => {
      if (!active) return;
      if (g.length > 0) setIdbGlossary(g);
      if (r.length > 0) setIdbRights(r);
      if (a.length > 0) setIdbAid(a);
    });
    return () => {
      active = false;
    };
  }, [language]);

  const glossaryQuery = useQuery({
    queryKey: ["glossary", language],
    queryFn: async () => {
      const items = await fetchGlossary(language);
      saveCachedContent("glossary", language, items);
      await saveOfflineContent("glossary", language, items);
      return items;
    },
    initialData: cachedGlossary.length > 0 ? cachedGlossary : undefined,
    staleTime: 10 * 60_000,
    retry: isOffline ? 0 : 1,
  });

  const rightsQuery = useQuery({
    queryKey: ["rights-cards", language],
    queryFn: async () => {
      const items = await fetchRightsCards(language);
      saveCachedContent("rights", language, items);
      await saveOfflineContent("rights", language, items);
      return items;
    },
    initialData: cachedRights.length > 0 ? cachedRights : undefined,
    staleTime: 10 * 60_000,
    retry: isOffline ? 0 : 1,
  });

  const aidQuery = useQuery({
    queryKey: ["legal-aid", language],
    queryFn: async () => {
      const items = await fetchLegalAid(language);
      saveCachedContent("aid", language, items);
      await saveOfflineContent("aid", language, items);
      return items;
    },
    initialData: cachedAid.length > 0 ? cachedAid : undefined,
    staleTime: 10 * 60_000,
    retry: isOffline ? 0 : 1,
  });

  const needle = search.trim().toLowerCase();

  const filteredGlossary = useMemo(() => {
    const rows = glossaryQuery.data ?? idbGlossary;
    if (!needle) return rows;
    return rows.filter((item) =>
      `${item.term} ${item.definition} ${item.example ?? ""}`.toLowerCase().includes(needle)
    );
  }, [glossaryQuery.data, idbGlossary, needle]);

  const filteredRights = useMemo(() => {
    const rows = rightsQuery.data ?? idbRights;
    if (!needle) return rows;
    return rows.filter((item) =>
      `${item.title} ${item.topic} ${item.summary} ${(item.points ?? []).join(" ")}`
        .toLowerCase()
        .includes(needle)
    );
  }, [rightsQuery.data, idbRights, needle]);

  const filteredAid = useMemo(() => {
    const rows = aidQuery.data ?? idbAid;
    if (!needle) return rows;
    return rows.filter((item) =>
      `${item.name} ${item.description} ${item.region} ${item.phone}`
        .toLowerCase()
        .includes(needle)
    );
  }, [aidQuery.data, idbAid, needle]);

  const isUsingCache =
    (isOffline || glossaryQuery.isError || rightsQuery.isError) &&
    (cachedGlossary.length > 0 ||
      cachedRights.length > 0 ||
      cachedAid.length > 0 ||
      idbGlossary.length > 0 ||
      idbRights.length > 0);

  const searchPlaceholder =
    tab === "glossary"
      ? t("learn.searchGlossary")
      : tab === "rights"
        ? t("learn.searchRights")
        : t("aid.searchPlaceholder");

  return (
    <div className="flex flex-col gap-5">
      <header className="flex flex-col gap-3">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <h1 className="font-serif text-3xl font-normal tracking-[-0.02em] text-ink-primary">{t("learn.title")}</h1>
            <p className="text-muted mt-1 text-base text-ink-secondary">{t("learn.subtitle")}</p>
          </div>
          <LanguageToggle />
        </div>
        {isUsingCache ? (
          <p
            role="status"
            className="w-fit rounded-full border border-risk-amberBorder bg-risk-amberBg px-3 py-1 text-xs font-semibold text-risk-amberText"
          >
            {t("learn.offlineCachedBadge")}
          </p>
        ) : null}
      </header>

      {/* Quick actions to Next Steps & Drafts */}
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
        <Link
          to="/next-steps"
          className="surface-card flex min-h-[56px] items-center gap-3 rounded-card border border-brand-200 bg-brand-50 p-3.5 text-sm font-semibold text-brand-900 hover:bg-brand-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-700"
        >
          <CheckSquare className="h-5 w-5 shrink-0 text-brand-700" aria-hidden="true" />
          <span>{t("learn.openNextSteps")}</span>
        </Link>
        <Link
          to="/drafts"
          className="surface-card flex min-h-[56px] items-center gap-3 rounded-card border border-line bg-surface p-3.5 text-sm font-semibold text-ink-primary hover:bg-surface-raised/60 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-700"
        >
          <FileEdit className="h-5 w-5 shrink-0 text-brand-700" aria-hidden="true" />
          <span>{t("learn.openDrafts")}</span>
        </Link>
      </div>

      {/* Accessible tab bar */}
      <div
        role="tablist"
        aria-label={t("learn.title")}
        className="grid grid-cols-3 gap-2 rounded-card border border-line bg-surface-raised p-1"
      >
        {TABS.map(({ id, labelKey, Icon }) => {
          const active = tab === id;
          return (
            <button
              key={id}
              type="button"
              role="tab"
              id={`learn-tab-${id}`}
              aria-selected={active}
              aria-controls={`learn-panel-${id}`}
              onClick={() => {
                setTab(id);
                setSearch("");
              }}
              className={`flex min-h-[48px] flex-col items-center justify-center gap-0.5 rounded-control px-2 py-1.5 text-xs font-semibold transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-700 ${
                active
                  ? "btn-primary bg-brand-700 text-white shadow-soft"
                  : "text-ink-secondary hover:bg-surface"
              }`}
            >
              <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>{t(labelKey)}</span>
            </button>
          );
        })}
      </div>

      <div className="relative">
        <Search
          className="pointer-events-none absolute left-3.5 top-1/2 h-5 w-5 -translate-y-1/2 text-ink-muted"
          aria-hidden="true"
        />
        <input
          type="search"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder={searchPlaceholder}
          aria-label={searchPlaceholder}
          className="min-h-[48px] w-full rounded-control border border-line-strong bg-surface pl-11 pr-4 text-base text-ink-primary focus:border-brand-700 focus:outline-none focus:ring-2 focus:ring-brand-200"
        />
      </div>

      {tab === "glossary" ? (
        <section
          role="tabpanel"
          id="learn-panel-glossary"
          aria-labelledby="learn-tab-glossary"
          className="flex flex-col gap-3"
        >
          {glossaryQuery.isLoading && (glossaryQuery.data ?? []).length === 0 ? (
            <LoadingState />
          ) : (glossaryQuery.data ?? []).length === 0 ? (
            <EmptyState
              icon={BookOpen}
              title={t("learn.emptyTitle")}
              message={t("learn.emptyMessage")}
            />
          ) : filteredGlossary.length === 0 ? (
            <EmptyState icon={Search} title={t("learn.noMatches")} />
          ) : (
            <ul className="flex flex-col gap-3">
              {filteredGlossary.map((item) => (
                <li
                  key={item.id}
                  className="surface-card rounded-card border border-line bg-surface p-4 shadow-soft"
                >
                  <h2 className="text-lg font-semibold text-ink-primary">{item.term}</h2>
                  <p className="mt-1.5 text-base leading-relaxed text-ink-secondary">
                    {item.definition}
                  </p>
                  {item.example ? (
                    <div className="mt-3 rounded-control border border-brand-100 bg-brand-50 p-3">
                      <p className="text-xs font-semibold text-brand-800">
                        {t("glossary.exampleLabel")}
                      </p>
                      <p className="mt-1 text-sm text-brand-950">{item.example}</p>
                    </div>
                  ) : null}
                </li>
              ))}
            </ul>
          )}
        </section>
      ) : null}

      {tab === "rights" ? (
        <section
          role="tabpanel"
          id="learn-panel-rights"
          aria-labelledby="learn-tab-rights"
          className="flex flex-col gap-3"
        >
          {rightsQuery.isLoading && (rightsQuery.data ?? []).length === 0 ? (
            <LoadingState />
          ) : (rightsQuery.data ?? []).length === 0 ? (
            <EmptyState
              icon={ShieldCheck}
              title={t("learn.emptyTitle")}
              message={t("learn.emptyMessage")}
            />
          ) : filteredRights.length === 0 ? (
            <EmptyState icon={Search} title={t("learn.noMatches")} />
          ) : (
            <ul className="flex flex-col gap-4">
              {filteredRights.map((card) => (
                <li
                  key={card.id}
                  className="surface-card flex flex-col gap-2 rounded-card border border-line bg-surface p-5 shadow-soft"
                >
                  <span className="w-fit rounded-full border border-brand-200 bg-brand-50 px-2.5 py-0.5 text-xs font-semibold text-brand-800">
                    {card.topic.replace(/_/g, " ")}
                  </span>
                  <h2 className="text-lg font-semibold text-ink-primary">{card.title}</h2>
                  <p className="text-muted text-sm font-medium text-ink-secondary">{card.summary}</p>
                  <ul className="mt-1 list-disc space-y-1.5 pl-5 text-base leading-relaxed text-ink-primary">
                    {(card.points ?? []).map((pt, idx) => (
                      <li key={`${card.id}-pt-${idx}`}>{pt}</li>
                    ))}
                  </ul>
                </li>
              ))}
            </ul>
          )}
        </section>
      ) : null}

      {tab === "aid" ? (
        <section
          role="tabpanel"
          id="learn-panel-aid"
          aria-labelledby="learn-tab-aid"
          className="flex flex-col gap-3"
        >
          {aidQuery.isLoading && (aidQuery.data ?? []).length === 0 ? (
            <LoadingState />
          ) : filteredAid.length === 0 ? (
            <EmptyState
              icon={PhoneCall}
              title={t("aid.emptyTitle")}
              message={t("aid.emptyMessage")}
            />
          ) : (
            <ul className="flex flex-col gap-3">
              {filteredAid.map((contact) => (
                <li
                  key={contact.id}
                  className="surface-card flex flex-col gap-2 rounded-card border border-line bg-surface p-4 shadow-soft"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="rounded-full border border-brand-200 bg-brand-50 px-2.5 py-0.5 text-xs font-semibold text-brand-800">
                      {t(`aid.categories.${contact.category}`, {
                        defaultValue: contact.category,
                      })}
                    </span>
                    <span className="text-muted text-xs font-medium text-ink-secondary">
                      {contact.region}
                    </span>
                  </div>
                  <h2 className="text-base font-semibold text-ink-primary">{contact.name}</h2>
                  <p className="text-sm leading-relaxed text-ink-secondary">{contact.description}</p>
                  <div className="mt-1 flex flex-wrap gap-2">
                    {contact.phone ? (
                      <a
                        href={`tel:${contact.phone.replace(/[^\d+]/g, "")}`}
                        aria-label={`${contact.name}: ${t("aid.callButton", { phone: contact.phone })}`}
                        className="btn-primary inline-flex min-h-[48px] items-center gap-2 rounded-control bg-brand-700 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900"
                      >
                        <PhoneCall className="h-4 w-4" aria-hidden="true" />
                        <span>{t("aid.callButton", { phone: contact.phone })}</span>
                      </a>
                    ) : null}
                    {contact.website ? (
                      <a
                        href={contact.website}
                        target="_blank"
                        rel="noopener noreferrer"
                        aria-label={`${contact.name} — ${t("aid.websiteButton")}`}
                        className="inline-flex min-h-[48px] items-center gap-1.5 rounded-control border border-line-strong bg-surface px-4 py-2 text-sm font-semibold text-ink-primary hover:bg-surface-raised focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-700"
                      >
                        <ExternalLink className="h-4 w-4" aria-hidden="true" />
                        <span>{t("aid.websiteButton")}</span>
                      </a>
                    ) : null}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      ) : null}

      <p className="text-muted text-xs text-ink-muted">{t("learn.reviewNote")}</p>
      <DisclaimerBanner />
    </div>
  );
}
