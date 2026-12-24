import { useQuery } from "@tanstack/react-query";
import {
  AlertOctagon,
  ArrowLeft,
  CheckSquare,
  ExternalLink,
  FileEdit,
  PhoneCall,
  RotateCcw,
  Search,
  Square,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useSearchParams } from "react-router-dom";
import { fetchChecklists, fetchLegalAid } from "../api/content.js";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import EmptyState from "../components/EmptyState.jsx";
import LanguageToggle from "../components/LanguageToggle.jsx";
import LoadingState from "../components/LoadingState.jsx";
import { loadCachedContent, saveCachedContent } from "../features/contentCache.js";
import { useAppStore } from "../store/useAppStore.js";

const CHECK_KEY_PREFIX = "digilex_checklist_done_v1_";

function loadCheckedSteps(docType) {
  try {
    const raw = window.localStorage.getItem(`${CHECK_KEY_PREFIX}${docType}`);
    const parsed = raw ? JSON.parse(raw) : [];
    return new Set(Array.isArray(parsed) ? parsed : []);
  } catch {
    return new Set();
  }
}

function saveCheckedSteps(docType, set) {
  try {
    window.localStorage.setItem(`${CHECK_KEY_PREFIX}${docType}`, JSON.stringify([...set]));
  } catch {
    // Ignore storage quota issues.
  }
}

export default function NextStepsPage() {
  const { t } = useTranslation();
  const [searchParams, setSearchParams] = useSearchParams();
  const language = useAppStore((state) => state.language);
  const isOffline = useAppStore((state) => state.isOffline);

  const requestedType = searchParams.get("doc_type") ?? "";
  const [aidSearch, setAidSearch] = useState("");
  const [checked, setChecked] = useState(() => new Set());

  const cachedChecklists = useMemo(
    () => loadCachedContent("checklists", language),
    [language]
  );
  const cachedAid = useMemo(() => loadCachedContent("aid", language), [language]);

  const checklistsQuery = useQuery({
    queryKey: ["checklists", language],
    queryFn: async () => {
      const items = await fetchChecklists(language);
      saveCachedContent("checklists", language, items);
      return items;
    },
    initialData: cachedChecklists.length > 0 ? cachedChecklists : undefined,
    staleTime: 10 * 60_000,
    retry: isOffline ? 0 : 1,
  });

  const aidQuery = useQuery({
    queryKey: ["legal-aid", language],
    queryFn: async () => {
      const items = await fetchLegalAid(language);
      saveCachedContent("aid", language, items);
      return items;
    },
    initialData: cachedAid.length > 0 ? cachedAid : undefined,
    staleTime: 10 * 60_000,
    retry: isOffline ? 0 : 1,
  });

  const checklists = useMemo(() => checklistsQuery.data ?? [], [checklistsQuery.data]);
  const activeChecklist = useMemo(() => {
    if (checklists.length === 0) return null;
    return checklists.find((item) => item.doc_type === requestedType) ?? checklists[0];
  }, [checklists, requestedType]);

  const activeDocType = activeChecklist?.doc_type ?? "";

  useEffect(() => {
    if (activeDocType) {
      setChecked(loadCheckedSteps(activeDocType));
    }
  }, [activeDocType]);

  const toggleStep = (idx) => {
    setChecked((prev) => {
      const next = new Set(prev);
      if (next.has(idx)) next.delete(idx);
      else next.add(idx);
      saveCheckedSteps(activeDocType, next);
      return next;
    });
  };

  const resetSteps = () => {
    const empty = new Set();
    saveCheckedSteps(activeDocType, empty);
    setChecked(empty);
  };

  const filteredAid = useMemo(() => {
    const rows = aidQuery.data ?? [];
    const q = aidSearch.trim().toLowerCase();
    if (!q) return rows;
    return rows.filter((item) =>
      `${item.name} ${item.description} ${item.region} ${item.phone} ${item.category}`
        .toLowerCase()
        .includes(q)
    );
  }, [aidQuery.data, aidSearch]);

  const showingCached =
    (isOffline || checklistsQuery.isError) && cachedChecklists.length > 0;

  return (
    <div className="flex flex-col gap-5">
      <header className="flex flex-col gap-3">
        <Link
          to="/"
          className="inline-flex min-h-[48px] w-fit items-center gap-1.5 text-sm font-semibold text-citizen-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-citizen-600"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          <span>{t("nav.home")}</span>
        </Link>
        <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <h1 className="font-serif text-3xl font-medium text-ink">{t("nextSteps.title")}</h1>
            <p className="text-muted mt-1 text-base text-ink-2">{t("nextSteps.subtitle")}</p>
          </div>
          <LanguageToggle />
        </div>
        {showingCached ? (
          <p
            role="status"
            className="w-fit rounded-full border border-risk-amberBorder bg-risk-amberBg px-3 py-1 text-xs font-semibold text-risk-amber"
          >
            {t("learn.offlineCachedBadge")}
          </p>
        ) : null}
      </header>

      {checklistsQuery.isLoading && checklists.length === 0 ? (
        <LoadingState />
      ) : checklists.length === 0 ? (
        <EmptyState
          icon={CheckSquare}
          title={t("nextSteps.emptyTitle")}
          message={t("nextSteps.emptyMessage")}
        />
      ) : (
        <>
          <section aria-label={t("nextSteps.docTypeLabel")}>
            <p className="mb-2 text-sm font-semibold text-ink">
              {t("nextSteps.docTypeLabel")}
            </p>
            <div className="flex flex-wrap gap-2" role="group" aria-label={t("nextSteps.docTypeLabel")}>
              {checklists.map((item) => {
                const selected = item.doc_type === activeDocType;
                return (
                  <button
                    key={item.doc_type}
                    type="button"
                    aria-pressed={selected}
                    onClick={() => setSearchParams({ doc_type: item.doc_type }, { replace: true })}
                    className={`min-h-[48px] rounded-control border px-3.5 py-2 text-sm font-semibold transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-citizen-600 ${
                      selected
                        ? "btn-primary border-citizen-600 bg-citizen-600 text-white"
                        : "border-line-strong bg-surface text-ink hover:bg-sunken/60"
                    }`}
                  >
                    {t(`addDocument.types.${item.doc_type}`, { defaultValue: item.doc_type })}
                  </button>
                );
              })}
            </div>
          </section>

          {activeChecklist ? (
            <section className="surface-card flex flex-col gap-4 rounded-card border border-line bg-surface p-5 shadow-soft">
              <div>
                <h2 className="text-xl font-semibold text-ink">{activeChecklist.title}</h2>
                <p className="text-muted mt-1 text-sm font-medium text-ink-2">
                  {t("nextSteps.completedCount", {
                    done: checked.size,
                    total: activeChecklist.steps?.length ?? 0,
                  })}
                </p>
              </div>

              {activeChecklist.urgent ? (
                <div
                  role="alert"
                  className="flex items-start gap-3 rounded-card border-2 border-risk-redBorder bg-risk-redBg p-4 text-risk-red"
                >
                  <AlertOctagon className="mt-0.5 h-6 w-6 shrink-0" aria-hidden="true" />
                  <div className="space-y-1">
                    <p className="text-base font-semibold">{t("nextSteps.urgentHeading")}</p>
                    <p className="text-sm leading-relaxed">{activeChecklist.lawyer_warning}</p>
                    <a
                      href="tel:15100"
                      className="mt-2 inline-flex min-h-[48px] items-center gap-2 rounded-control bg-red-800 px-4 py-2 text-sm font-semibold text-white hover:bg-red-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900"
                    >
                      <PhoneCall className="h-4 w-4" aria-hidden="true" />
                      <span>{t("aid.callButton", { phone: "15100" })}</span>
                    </a>
                  </div>
                </div>
              ) : activeChecklist.lawyer_warning ? (
                <p className="rounded-control border border-risk-amberBorder bg-risk-amberBg p-3 text-sm font-medium text-risk-amber">
                  {activeChecklist.lawyer_warning}
                </p>
              ) : null}

              <div className="flex items-center justify-between gap-2">
                <h3 className="text-base font-semibold text-ink">
                  {t("nextSteps.checklistHeading")}
                </h3>
                {checked.size > 0 ? (
                  <button
                    type="button"
                    onClick={resetSteps}
                    className="inline-flex min-h-[48px] items-center gap-1.5 rounded-control border border-line-strong bg-surface px-3 text-sm font-semibold text-ink-2 hover:bg-sunken/60 focus-visible:outline focus-visible:outline-2 focus-visible:outline-citizen-600"
                  >
                    <RotateCcw className="h-4 w-4" aria-hidden="true" />
                    <span>{t("nextSteps.resetChecklist")}</span>
                  </button>
                ) : null}
              </div>

              <ul className="flex flex-col gap-2">
                {(activeChecklist.steps ?? []).map((stepText, idx) => {
                  const isDone = checked.has(idx);
                  return (
                    <li key={`${activeDocType}-step-${idx}`}>
                      <button
                        type="button"
                        onClick={() => toggleStep(idx)}
                        aria-pressed={isDone}
                        className={`flex min-h-[56px] w-full items-start gap-3 rounded-control border p-3.5 text-left transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-citizen-600 ${
                          isDone
                            ? "border-risk-greenBorder bg-risk-greenBg text-risk-green"
                            : "border-line bg-sunken/60 text-ink hover:bg-sunken"
                        }`}
                      >
                        {isDone ? (
                          <CheckSquare className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
                        ) : (
                          <Square className="mt-0.5 h-5 w-5 shrink-0 text-ink-2" aria-hidden="true" />
                        )}
                        <span
                          className={`text-base leading-relaxed ${isDone ? "line-through" : ""}`}
                        >
                          {stepText}
                        </span>
                      </button>
                    </li>
                  );
                })}
              </ul>

              {activeChecklist.needs_human_review ? (
                <p className="text-muted text-xs text-ink-3">{t("nextSteps.reviewNote")}</p>
              ) : null}

              <Link
                to="/drafts"
                className="btn-primary inline-flex min-h-[48px] w-full items-center justify-center gap-2 rounded-control bg-citizen-600 px-4 py-2 text-base font-semibold text-white hover:bg-citizen-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900"
              >
                <FileEdit className="h-5 w-5" aria-hidden="true" />
                <span>{t("nextSteps.openDrafts")}</span>
              </Link>
            </section>
          ) : null}
        </>
      )}

      {/* Free legal aid & tap-to-call section (FR21) */}
      <section className="surface-card flex flex-col gap-3 rounded-card border border-line bg-surface p-5 shadow-soft">
        <div>
          <h2 className="text-xl font-semibold text-ink">{t("aid.title")}</h2>
          <p className="text-muted mt-1 text-sm text-ink-2">{t("aid.subtitle")}</p>
        </div>

        <div className="relative">
          <Search
            className="pointer-events-none absolute left-3.5 top-1/2 h-5 w-5 -translate-y-1/2 text-ink-3"
            aria-hidden="true"
          />
          <input
            type="search"
            value={aidSearch}
            onChange={(event) => setAidSearch(event.target.value)}
            placeholder={t("aid.searchPlaceholder")}
            aria-label={t("aid.searchPlaceholder")}
            className="min-h-[48px] w-full rounded-control border border-line-strong bg-surface pl-11 pr-4 text-base text-ink focus:border-citizen-600 focus:outline-none focus:ring-2 focus:ring-citizen-600/30"
          />
        </div>

        {filteredAid.length === 0 ? (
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
                className="flex flex-col gap-2 rounded-control border border-line bg-sunken/60 p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="rounded-full border border-citizen-600/30 bg-citizen-50 px-2.5 py-0.5 text-xs font-semibold text-citizen-700">
                    {t(`aid.categories.${contact.category}`, {
                      defaultValue: contact.category,
                    })}
                  </span>
                  <span className="text-muted text-xs font-medium text-ink-2">
                    {contact.region}
                  </span>
                </div>
                <h3 className="text-base font-semibold text-ink">{contact.name}</h3>
                <p className="text-reading leading-relaxed text-ink-2">{contact.description}</p>
                <div className="mt-1 flex flex-wrap gap-2">
                  {contact.phone ? (
                    <a
                      href={`tel:${contact.phone.replace(/[^\d+]/g, "")}`}
                      aria-label={`${contact.name}: ${t("aid.callButton", { phone: contact.phone })}`}
                      className="btn-primary inline-flex min-h-[48px] items-center gap-2 rounded-control bg-citizen-600 px-4 py-2 text-sm font-semibold text-white hover:bg-citizen-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900"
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
                      className="inline-flex min-h-[48px] items-center gap-1.5 rounded-control border border-line-strong bg-surface px-4 py-2 text-sm font-semibold text-ink hover:bg-sunken focus-visible:outline focus-visible:outline-2 focus-visible:outline-citizen-600"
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

      <DisclaimerBanner />
    </div>
  );
}
