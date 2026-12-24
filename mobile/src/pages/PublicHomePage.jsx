import { useQuery } from "@tanstack/react-query";
import {
  BookOpen,
  Briefcase,
  CalendarClock,
  FileCheck2,
  FileDiff,
  FileText,
  GitBranch,
  Languages,
  ListChecks,
  Lock,
  MessageSquareText,
  Mic,
  PhoneCall,
  ShieldAlert,
  Upload,
} from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link, Navigate } from "react-router-dom";
import { fetchPublicStats } from "../api/public.js";
import { Badge, Button, Card, Stat } from "../components/ui/index.js";
import { useAppStore } from "../store/useAppStore.js";
import { getRoleHome } from "../utils/navigation.js";

const FEATURE_ITEMS = [
  { key: "summaries", icon: FileText, next: "/documents/add" },
  { key: "risks", icon: ShieldAlert, next: "/documents" },
  { key: "chat", icon: MessageSquareText, next: "/ask" },
  { key: "deadlines", icon: CalendarClock, next: "/deadlines" },
  { key: "drafts", icon: FileCheck2, next: "/drafts" },
  { key: "nextSteps", icon: ListChecks, next: "/next-steps" },
  { key: "learn", icon: BookOpen, next: "/learn" },
  { key: "voice", icon: Mic, next: "/ask" },
  { key: "compare", icon: FileDiff, next: "/compare" },
  { key: "timeline", icon: GitBranch, next: "/timeline" },
];

export default function PublicHomePage() {
  const { t } = useTranslation();
  const isAuthenticated = useAppStore((state) => state.isAuthenticated);
  const user = useAppStore((state) => state.user);

  const statsQuery = useQuery({
    queryKey: ["public-stats"],
    queryFn: fetchPublicStats,
    staleTime: 10 * 60 * 1000,
    retry: 0,
  });

  if (isAuthenticated) {
    return <Navigate to={getRoleHome(user?.role)} replace />;
  }

  const stats = statsQuery.data;

  const metricCards = [
    {
      key: "docs",
      label: t("public.metrics.documentsLabel"),
      value:
        stats && stats.documents_processed !== null
          ? String(stats.documents_processed)
          : t("public.metrics.documentsFallback"),
      hint:
        stats && stats.documents_processed !== null
          ? t("public.metrics.last30Days")
          : t("public.metrics.documentsHint"),
    },
    {
      key: "questions",
      label: t("public.metrics.questionsLabel"),
      value:
        stats && stats.questions_answered !== null
          ? String(stats.questions_answered)
          : t("public.metrics.questionsFallback"),
      hint:
        stats && stats.questions_answered !== null
          ? t("public.metrics.last30Days")
          : t("public.metrics.questionsHint"),
    },
    {
      key: "clauses",
      label: t("public.metrics.clausesLabel"),
      value:
        stats && stats.clauses_flagged !== null
          ? String(stats.clauses_flagged)
          : t("public.metrics.clausesFallback"),
      hint:
        stats && stats.clauses_flagged !== null
          ? t("public.metrics.last30Days")
          : t("public.metrics.clausesHint"),
    },
    {
      key: "speed",
      label: t("public.metrics.speedLabel"),
      value:
        stats && stats.median_processing_seconds !== null
          ? `${Math.round(stats.median_processing_seconds)}s`
          : t("public.metrics.speedFallback"),
      hint:
        stats && stats.median_processing_seconds !== null
          ? t("public.metrics.medianWindow")
          : t("public.metrics.speedHint"),
    },
  ];

  return (
    <main>
      {/* H2: Hero */}
      <section className="mx-auto w-full max-w-public px-4 pb-12 pt-12 sm:px-6 sm:pt-16">
        <div className="max-w-3xl">
          <Badge module="citizen" tone="highlight">
            {t("public.hero.badge")}
          </Badge>
          <h1 className="mt-5 font-serif text-[32px] font-medium leading-[1.2] text-ink sm:text-[44px]">
            {t("public.hero.title")}
          </h1>
          <p className="mt-4 text-lg text-ink-2">{t("public.hero.subtitle")}</p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link to="/login?next=%2Fdocuments%2Fadd">
              <Button module="citizen" size="lg">
                <Upload className="h-5 w-5" aria-hidden="true" />
                {t("public.hero.upload")}
              </Button>
            </Link>
            <Link to="/login?next=%2Fask">
              <Button module="citizen" variant="secondary" size="lg">
                <MessageSquareText className="h-5 w-5" aria-hidden="true" />
                {t("public.hero.ask")}
              </Button>
            </Link>
            <Link to="/legal-aid">
              <Button module="citizen" variant="ghost" size="lg">
                <PhoneCall className="h-5 w-5" aria-hidden="true" />
                {t("public.hero.legalAid")}
              </Button>
            </Link>
          </div>
        </div>
      </section>

      {/* H3: Metrics strip (honest numbers >= 50 or fixed capability text) */}
      <section className="border-y border-line bg-surface py-10">
        <div className="mx-auto grid w-full max-w-public gap-4 px-4 sm:grid-cols-2 sm:px-6 lg:grid-cols-4">
          {metricCards.map((card) => (
            <Stat
              key={card.key}
              module="citizen"
              label={card.label}
              value={card.value}
              hint={card.hint}
              accentBadge
            />
          ))}
        </div>
      </section>

      {/* H4: Feature grid for citizens */}
      <section className="mx-auto w-full max-w-public px-4 py-14 sm:px-6">
        <div className="max-w-2xl">
          <h2 className="font-serif text-[28px] font-medium text-ink sm:text-[32px]">
            {t("public.features.title")}
          </h2>
          <p className="mt-2 text-base text-ink-2">{t("public.features.subtitle")}</p>
        </div>
        <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURE_ITEMS.map(({ key, icon: Icon, next }) => (
            <Card key={key} module="citizen" className="flex flex-col justify-between p-5">
              <div>
                <span className="inline-flex h-10 w-10 items-center justify-center rounded-control bg-citizen-50 text-citizen-700">
                  <Icon className="h-5 w-5" aria-hidden="true" />
                </span>
                <h3 className="mt-4 text-base font-semibold text-ink">
                  {t(`public.features.items.${key}.title`)}
                </h3>
                <p className="mt-1.5 text-sm text-ink-2">
                  {t(`public.features.items.${key}.body`)}
                </p>
              </div>
              <div className="mt-5">
                <Link to={`/login?next=${encodeURIComponent(next)}`}>
                  <Button module="citizen" variant="secondary" className="w-full justify-center">
                    {t(`public.features.items.${key}.cta`)}
                  </Button>
                </Link>
              </div>
            </Card>
          ))}
        </div>
      </section>

      {/* H5: How it works */}
      <section className="border-y border-line bg-surface py-14">
        <div className="mx-auto w-full max-w-public px-4 sm:px-6">
          <h2 className="font-serif text-[28px] font-medium text-ink sm:text-[32px]">
            {t("public.howItWorks.title")}
          </h2>
          <div className="mt-8 grid gap-6 md:grid-cols-3">
            {[1, 2, 3].map((step) => (
              <div key={step} className="rounded-card border border-line bg-page p-6">
                <span className="inline-flex h-9 w-9 items-center justify-center rounded-pill bg-citizen-600 text-sm font-semibold text-white">
                  {step}
                </span>
                <h3 className="mt-4 text-lg font-semibold text-ink">
                  {t(`public.howItWorks.step${step}Title`)}
                </h3>
                <p className="mt-2 text-sm text-ink-2">
                  {t(`public.howItWorks.step${step}Body`)}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* H6 & H7: Languages/Accessibility + Privacy/Trust */}
      <section className="mx-auto grid w-full max-w-public gap-6 px-4 py-14 sm:px-6 md:grid-cols-2">
        <Card module="citizen" tinted className="p-6">
          <span className="inline-flex h-11 w-11 items-center justify-center rounded-control bg-surface text-citizen-700">
            <Languages className="h-5 w-5" aria-hidden="true" />
          </span>
          <h2 className="mt-4 font-serif text-[24px] font-medium text-ink">
            {t("public.languages.title")}
          </h2>
          <p className="mt-2 text-base text-ink-2">{t("public.languages.body")}</p>
        </Card>

        <Card module="citizen" className="p-6">
          <span className="inline-flex h-11 w-11 items-center justify-center rounded-control bg-citizen-50 text-citizen-700">
            <Lock className="h-5 w-5" aria-hidden="true" />
          </span>
          <h2 className="mt-4 font-serif text-[24px] font-medium text-ink">
            {t("public.privacy.title")}
          </h2>
          <p className="mt-2 text-base text-ink-2">{t("public.privacy.body")}</p>
          <p className="mt-3 text-sm font-medium text-citizen-700">{t("disclaimer")}</p>
        </Card>
      </section>

      {/* H8: For lawyers */}
      <section className="border-t border-line bg-lawyer-50 py-14">
        <div className="mx-auto flex w-full max-w-public flex-col items-start justify-between gap-6 px-4 sm:px-6 md:flex-row md:items-center">
          <div className="max-w-2xl">
            <Badge module="lawyer">{t("roles.lawyer")}</Badge>
            <h2 className="mt-3 font-serif text-[28px] font-medium text-lawyer-900 sm:text-[32px]">
              {t("public.lawyers.title")}
            </h2>
            <p className="mt-2 text-base text-ink-2">{t("public.lawyers.body")}</p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link to="/login?next=%2Flawyer%2Fcases">
              <Button module="lawyer" size="lg">
                <Briefcase className="h-5 w-5" aria-hidden="true" />
                {t("public.lawyers.loginButton")}
              </Button>
            </Link>
            <Link to="/lawyer/register">
              <Button module="lawyer" variant="secondary" size="lg">
                {t("public.lawyers.registerButton")}
              </Button>
            </Link>
          </div>
        </div>
      </section>
    </main>
  );
}
