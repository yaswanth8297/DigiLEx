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
          className="inline-flex min-h-[48px] w-fit items-center gap-1.5 text-sm font-semibold text-brand-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-700"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          <span>{t("nav.home")}</span>
        </Link>
        <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <h1 className="font-serif text-3xl font-normal tracking-[-0.02em] text-ink-primary">{t("nextSteps.title")}</h1>
            <p className="text-muted mt-1 text-base text-ink-secondary">{t("nextSteps.subtitle")}</p>
          </div>
          <LanguageToggle />
        </div>
        {showingCached ? (
          <p
            role="status"
            className="w-fit rounded-full border border-risk-amberBorder bg-risk-amberBg px-3 py-1 text-xs font-semibold text-risk-amberText"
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
            <p className="mb-2 text-sm font-semibold text-ink-primary">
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
                    className={`min-h-[48px] rounded-control border px-3.5 py-2 text-sm font-semibold transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-700 ${
                      selected
                        ? "btn-primary border-brand-700 bg-brand-700 text-white"
                        : "border-line-strong bg-surface text-ink-primary hover:bg-surface-raised/60"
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
                <h2 className="text-xl font-semibold text-ink-primary">{activeChecklist.title}</h2>
                <p className="text-muted mt-1 text-sm font-medium text-ink-secondary">
                  {t("nextSteps.completedCount", {
                    done: checked.size,
                    total: activeChecklist.steps?.length ?? 0,
                  })}
                </p>
              </div>

              {activeChecklist.urgent ? (
                <div
                  role="alert"
                  className="flex items-start gap-3 rounded-card border-2 border-risk-redBorder bg-risk-redBg p-4 text-risk-redText"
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
                <p className="rounded-control border border-risk-amberBorder bg-risk-amberBg p-3 text-sm font-medium text-risk-amberText">
                  {activeChecklist.lawyer_warning}
                </p>
              ) : null}

              <div className="flex items-center justify-between gap-2">
                <h3 className="text-base font-semibold text-ink-primary">
                  {t("nextSteps.checklistHeading")}
                </h3>
                {checked.size > 0 ? (
                  <button
                    type="button"
                    onClick={resetSteps}
                    className="inline-flex min-h-[48px] items-center gap-1.5 rounded-control border border-line-strong bg-surface px-3 text-sm font-semibold text-ink-secondary hover:bg-surface-raised/60 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-700"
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
                        className={`flex min-h-[56px] w-full items-start gap-3 rounded-control border p-3.5 text-left transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-700 ${
                          isDone
                            ? "border-risk-greenBorder bg-risk-greenBg text-risk-greenText"
                            : "border-line bg-surface-raised/60 text-ink-primary hover:bg-surface-raised"
                        }`}
                      >
                        {isDone ? (
                          <CheckSquare className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
                        ) : (
                          <Square className="mt-0.5 h-5 w-5 shrink-0 text-ink-secondary" aria-hidden="true" />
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
                <p className="text-muted text-xs text-ink-muted">{t("nextSteps.reviewNote")}</p>
              ) : null}

              <Link
                to="/drafts"
                className="btn-primary inline-flex min-h-[48px] w-full items-center justify-center gap-2 rounded-control bg-brand-700 px-4 py-2 text-base font-semibold text-white hover:bg-brand-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900"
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
          <h2 className="text-xl font-semibold text-ink-primary">{t("aid.title")}</h2>
          <p className="text-muted mt-1 text-sm text-ink-secondary">{t("aid.subtitle")}</p>
        </div>

        <div className="relative">
          <Search
            className="pointer-events-none absolute left-3.5 top-1/2 h-5 w-5 -translate-y-1/2 text-ink-muted"
            aria-hidden="true"
          />
          <input
            type="search"
            value={aidSearch}
            onChange={(event) => setAidSearch(event.target.value)}
            placeholder={t("aid.searchPlaceholder")}
            aria-label={t("aid.searchPlaceholder")}
            className="min-h-[48px] w-full rounded-control border border-line-strong bg-surface pl-11 pr-4 text-base text-ink-primary focus:border-brand-700 focus:outline-none focus:ring-2 focus:ring-brand-200"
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
                className="flex flex-col gap-2 rounded-control border border-line bg-surface-raised/60 p-4"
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
                <h3 className="text-base font-semibold text-ink-primary">{contact.name}</h3>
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

      <DisclaimerBanner />
    </div>
  );
}
