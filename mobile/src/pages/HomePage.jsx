import { useQuery } from "@tanstack/react-query";
import { PlusCircle } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { checkBackendHealth } from "../api/health.js";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import RiskBadge from "../components/RiskBadge.jsx";
import StatusCard from "../components/StatusCard.jsx";
import { useAppStore } from "../store/useAppStore.js";

export default function HomePage() {
  const { t } = useTranslation();
  const user = useAppStore((state) => state.user);
  const [isWaking, setIsWaking] = useState(false);

  const healthQuery = useQuery({
    queryKey: ["backend-health"],
    queryFn: async ({ signal }) => {
      setIsWaking(false);
      try {
        return await checkBackendHealth({
          signal,
          onWaking: () => setIsWaking(true),
        });
      } finally {
        setIsWaking(false);
      }
    },
    staleTime: 30_000,
  });

  const status = healthQuery.isFetching
    ? isWaking
      ? "waking"
      : "loading"
    : healthQuery.data?.state ?? "loading";

  return (
    <div className="flex flex-col gap-5">
      <header>
        <p className="text-sm font-semibold uppercase tracking-wide text-brand-700">
          {t("appName")}
        </p>
        <h1 className="mt-1 text-2xl font-bold text-slate-900">
          {t("home.greeting")}
          {user?.email ? `, ${user.email.split("@")[0]}` : ""}
        </h1>
        <p className="text-muted mt-1 text-base text-slate-600">{t("home.subtitle")}</p>
      </header>

      <DisclaimerBanner />

      <Link
        to="/documents/add"
        className="surface-card flex min-h-[72px] items-start gap-3 rounded-2xl border border-brand-200 bg-brand-50 p-5 transition-colors hover:bg-brand-100"
      >
        <PlusCircle className="mt-0.5 h-6 w-6 shrink-0 text-brand-700" aria-hidden="true" />
        <div>
          <h2 className="text-base font-semibold text-brand-900">{t("home.addDocument")}</h2>
          <p className="mt-1 text-sm text-brand-900/80">{t("home.addDocumentHint")}</p>
        </div>
      </Link>

      <section className="surface-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-base font-semibold text-slate-900">{t("home.riskGuideTitle")}</h2>
        <p className="text-muted mt-1 text-sm text-slate-600">{t("home.riskGuideDesc")}</p>
        <div className="mt-3 flex flex-wrap gap-2">
          <RiskBadge level="green" />
          <RiskBadge level="amber" />
          <RiskBadge level="red" />
        </div>
      </section>

      <div className="flex flex-col gap-2">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-600">
          {t("home.statusHeading")}
        </h2>
        <StatusCard
          status={status}
          baseUrl={healthQuery.data?.baseUrl ?? null}
          healthData={healthQuery.data?.data ?? null}
          errorKey={healthQuery.data?.errorKey ?? null}
          errorCode={healthQuery.data?.errorCode ?? null}
          onRetry={() => healthQuery.refetch()}
        />
      </div>
    </div>
  );
}
