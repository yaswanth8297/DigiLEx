import { useTranslation } from "react-i18next";
import { Link, Outlet } from "react-router-dom";
import BrandLogo from "../components/BrandLogo.jsx";
import LanguageToggle from "../components/LanguageToggle.jsx";
import ThemeToggle from "../components/ThemeToggle.jsx";
import { Button, ModuleShell } from "../components/ui/index.js";

export default function PublicLayout() {
  const { t } = useTranslation();

  return (
    <ModuleShell className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-30 border-b border-line bg-surface/95 backdrop-blur-sm">
        <div className="mx-auto flex w-full max-w-public flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <Link to="/" className="focus-citizen inline-flex items-center rounded-control">
            <BrandLogo size="sm" wordmark={t("appName")} />
          </Link>

          <nav
            aria-label={t("public.nav.label")}
            className="flex flex-wrap items-center gap-2 sm:gap-3"
          >
            <Link
              to="/for-lawyers"
              className="focus-citizen hidden min-h-[48px] items-center rounded-control px-3 text-sm font-medium text-ink-2 transition-colors hover:text-lawyer-700 sm:inline-flex"
            >
              {t("public.nav.forLawyers")}
            </Link>
            <LanguageToggle />
            <ThemeToggle module="citizen" />
            <Link to="/login">
              <Button module="citizen" variant="secondary" className="px-3.5 text-sm">
                {t("public.nav.login")}
              </Button>
            </Link>
            <Link to="/register">
              <Button module="citizen" className="px-3.5 text-sm">
                {t("public.nav.getStarted")}
              </Button>
            </Link>
          </nav>
        </div>
      </header>

      <div className="flex-1">
        <Outlet />
      </div>

      <footer className="border-t border-line bg-surface">
        <div className="mx-auto flex w-full max-w-public flex-col gap-6 px-4 py-10 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <div>
            <BrandLogo size="sm" wordmark={t("appName")} />
            <p className="mt-2 max-w-md text-sm text-ink-2">{t("disclaimer")}</p>
          </div>
          <nav
            aria-label={t("public.footer.label")}
            className="flex flex-wrap items-center gap-x-5 gap-y-2 text-sm font-medium text-ink-2"
          >
            <Link to="/legal-aid" className="inline-flex min-h-[48px] items-center hover:text-citizen-600">
              {t("public.footer.legalAid")}
            </Link>
            <Link to="/glossary" className="inline-flex min-h-[48px] items-center hover:text-citizen-600">
              {t("public.footer.glossary")}
            </Link>
            <Link to="/for-lawyers" className="inline-flex min-h-[48px] items-center hover:text-lawyer-700">
              {t("public.footer.forLawyers")}
            </Link>
            <Link to="/privacy" className="inline-flex min-h-[48px] items-center hover:text-citizen-600">
              {t("public.footer.privacy")}
            </Link>
            <Link to="/terms" className="inline-flex min-h-[48px] items-center hover:text-citizen-600">
              {t("public.footer.terms")}
            </Link>
          </nav>
        </div>
      </footer>
    </ModuleShell>
  );
}
