import { Briefcase, Clock } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link, Outlet } from "react-router-dom";
import BrandLogo from "../components/BrandLogo.jsx";
import LanguageToggle from "../components/LanguageToggle.jsx";
import { Badge, Button, Card, ModuleShell } from "../components/ui/index.js";
import { useAppStore } from "../store/useAppStore.js";

export default function LawyerLayout() {
  const { t } = useTranslation();
  const user = useAppStore((state) => state.user);
  const clearSession = useAppStore((state) => state.clearSession);
  const isVerified = user?.verification_status === "verified";

  return (
    <ModuleShell className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-30 border-b border-line bg-surface">
        <div className="mx-auto flex w-full max-w-public flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <BrandLogo size="sm" wordmark={t("appName")} />
            <Badge module="lawyer">{t("roles.lawyer")}</Badge>
          </div>
          <div className="flex items-center gap-2">
            <LanguageToggle />
            <Button module="lawyer" variant="secondary" onClick={clearSession}>
              {t("auth.signOut", { defaultValue: "Log out" })}
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-public flex-1 px-4 py-8 sm:px-6">
        {!isVerified ? (
          <Card module="lawyer" className="mx-auto max-w-xl p-6">
            <div className="flex items-center gap-3 text-lawyer-900">
              <Clock className="h-6 w-6 shrink-0" aria-hidden="true" />
              <h1 className="font-serif text-2xl font-medium">
                {t("lawyer.pendingTitle")}
              </h1>
            </div>
            <p className="mt-3 text-base text-ink-2">{t("lawyer.pendingBody")}</p>
            <div className="mt-5 flex flex-wrap gap-3">
              <Link to="/dashboard">
                <Button module="citizen">{t("lawyer.openCitizenFeatures")}</Button>
              </Link>
              <Link to="/documents/add">
                <Button module="lawyer" variant="secondary">
                  {t("public.hero.upload")}
                </Button>
              </Link>
            </div>
          </Card>
        ) : (
          <>
            <div className="mb-4 inline-flex items-center gap-2 text-sm text-lawyer-900">
              <Briefcase className="h-4 w-4" aria-hidden="true" />
              <span>{t("lawyer.verifiedBadge")}</span>
            </div>
            <Outlet />
          </>
        )}
      </main>
    </ModuleShell>
  );
}
