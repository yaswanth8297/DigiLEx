import {
  Briefcase,
  CalendarDays,
  Clock,
  Home,
  LayoutDashboard,
  LogOut,
  Search,
} from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link, NavLink, Outlet } from "react-router-dom";
import BrandLogo from "../components/BrandLogo.jsx";
import LanguageToggle from "../components/LanguageToggle.jsx";
import ThemeToggle from "../components/ThemeToggle.jsx";
import { Badge, Button, Card, ModuleShell } from "../components/ui/index.js";
import { useAppStore } from "../store/useAppStore.js";

const DESKTOP_NAV = [
  { to: "/lawyer", labelKey: "lawyer.nav.dashboard", Icon: LayoutDashboard, end: true },
  { to: "/lawyer/cases", labelKey: "lawyer.nav.cases", Icon: Briefcase, end: false },
  { to: "/lawyer/calendar", labelKey: "lawyer.nav.calendar", Icon: CalendarDays, end: false },
  { to: "/lawyer/search", labelKey: "lawyer.nav.search", Icon: Search, end: false },
];

// Synced 1:1 with DESKTOP_NAV: Dashboard first, followed by Cases, Calendar, Law Search,
// plus Citizen view so lawyers on mobile can switch between both workspaces cleanly.
const MOBILE_NAV = [
  { to: "/lawyer", labelKey: "lawyer.nav.dashboard", Icon: LayoutDashboard, end: true },
  { to: "/lawyer/cases", labelKey: "lawyer.nav.cases", Icon: Briefcase, end: false },
  { to: "/lawyer/calendar", labelKey: "lawyer.nav.calendar", Icon: CalendarDays, end: false },
  { to: "/lawyer/search", labelKey: "lawyer.nav.search", Icon: Search, end: false },
  { to: "/dashboard", labelKey: "lawyer.nav.citizenShort", Icon: Home, end: true },
];

export default function LawyerLayout() {
  const { t } = useTranslation();
  const user = useAppStore((state) => state.user);
  const clearSession = useAppStore((state) => state.clearSession);
  const isVerified = user?.verification_status === "verified";

  if (!isVerified) {
    return (
      <ModuleShell className="flex min-h-screen flex-col">
        <header className="safe-top sticky top-0 z-30 border-b border-line bg-surface">
          <div className="mx-auto flex w-full max-w-public flex-wrap items-center justify-between gap-2 px-3 py-2.5 sm:gap-3 sm:px-6">
            <div className="flex min-w-0 items-center gap-2">
              <BrandLogo size="sm" wordmark={t("appName")} />
              <Badge module="lawyer" className="hidden sm:inline-flex">
                {t("roles.lawyer")}
              </Badge>
            </div>
            <div className="flex items-center gap-2">
              <ThemeToggle module="lawyer" />
              <LanguageToggle />
              <Button module="lawyer" variant="secondary" onClick={clearSession}>
                {t("auth.signOut")}
              </Button>
            </div>
          </div>
        </header>
        <main className="mx-auto flex w-full max-w-public flex-1 items-center justify-center px-4 py-12 sm:px-6">
          <Card module="lawyer" className="w-full max-w-xl p-6">
            <div className="flex items-center gap-3 text-lawyer-900">
              <Clock className="h-6 w-6 shrink-0" aria-hidden="true" />
              <h1 className="font-serif text-2xl font-medium">{t("lawyer.pendingTitle")}</h1>
            </div>
            <p className="mt-3 text-base text-ink-2">{t("lawyer.pendingBody")}</p>
            <div className="mt-6 flex flex-wrap gap-3">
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
        </main>
      </ModuleShell>
    );
  }

  return (
    <ModuleShell className="flex min-h-screen flex-col pb-28 lg:pb-0 lg:pl-[240px]">
      {/* Desktop 240px royal-navy left rail */}
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-[240px] flex-col bg-lawyer-900 px-4 py-5 text-white lg:flex">
        <div className="flex items-center justify-between gap-2 px-1">
          <span className="font-serif text-xl font-medium text-white">{t("appName")}</span>
          <Badge module="lawyer" className="bg-white/15 text-white">
            {t("roles.lawyer")}
          </Badge>
        </div>

        <nav aria-label={t("roles.lawyer")} className="mt-7 flex flex-col gap-1">
          {DESKTOP_NAV.map(({ to, labelKey, Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `focus-lawyer flex min-h-[48px] items-center gap-3 rounded-control px-3 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-white/15 text-white"
                    : "text-white/80 hover:bg-white/10 hover:text-white"
                }`
              }
            >
              <Icon className="h-5 w-5 shrink-0" aria-hidden="true" />
              <span>{t(labelKey)}</span>
            </NavLink>
          ))}
        </nav>

        <div className="mt-auto flex flex-col gap-2 border-t border-white/15 pt-4">
          <Link
            to="/dashboard"
            className="flex min-h-[48px] items-center gap-3 rounded-control px-3 text-sm text-white/85 hover:bg-white/10 hover:text-white"
          >
            <Home className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{t("lawyer.nav.citizenView")}</span>
          </Link>
          <button
            type="button"
            onClick={clearSession}
            className="flex min-h-[48px] w-full items-center gap-3 rounded-control px-3 text-sm text-white/85 hover:bg-white/10 hover:text-white"
          >
            <LogOut className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{t("auth.signOut")}</span>
          </button>
        </div>
      </aside>

      {/* Top utility bar — sized to fit cleanly inside 360px phones with zero horizontal overflow */}
      <header className="safe-top sticky top-0 z-20 border-b border-line bg-surface/95 backdrop-blur-sm">
        <div className="mx-auto flex w-full max-w-public items-center justify-between gap-1.5 px-3 py-2 sm:gap-3 sm:px-6 sm:py-2.5">
          <div className="flex min-w-0 items-center gap-2 lg:hidden">
            <BrandLogo size="sm" wordmark={t("appName")} className="min-w-0" />
            <Badge module="lawyer" className="hidden sm:inline-flex">
              {t("roles.lawyer")}
            </Badge>
          </div>
          <span className="hidden text-sm font-medium text-lawyer-900 lg:inline">
            {t("lawyer.verifiedBadge")}
          </span>
          <div className="flex shrink-0 items-center gap-1.5 sm:gap-2">
            <ThemeToggle module="lawyer" />
            <LanguageToggle />
            <button
              type="button"
              onClick={clearSession}
              aria-label={t("auth.signOut")}
              className="focus-lawyer inline-flex min-h-[48px] min-w-[44px] shrink-0 items-center justify-center rounded-control border border-line text-ink-2 hover:bg-sunken lg:hidden"
            >
              <LogOut className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </div>
      </header>

      <main className="enter-rise mx-auto w-full min-w-0 max-w-public flex-1 px-4 py-5 sm:px-6 lg:py-8">
        <Outlet />
      </main>

      {/* Mobile bottom nav: Dashboard, Cases, Calendar, Law Search, Citizen view */}
      <nav
        aria-label={t("roles.lawyer")}
        className="safe-bottom fixed inset-x-0 bottom-0 z-30 border-t border-line bg-surface/95 backdrop-blur-sm lg:hidden"
      >
        <ul className="flex items-stretch justify-around px-1">
          {MOBILE_NAV.map(({ to, labelKey, Icon, end }) => (
            <li key={to} className="min-w-0 flex-1">
              <NavLink
                to={to}
                end={end}
                className={({ isActive }) =>
                  `focus-lawyer relative flex min-h-[56px] w-full flex-col items-center justify-center gap-0.5 px-1 py-1.5 text-[11px] font-medium ${
                    isActive ? "text-lawyer-700" : "text-ink-3"
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    {isActive ? (
                      <span className="absolute inset-x-3 top-0 h-[3px] rounded-pill bg-lawyer-700" />
                    ) : null}
                    <Icon className="h-[18px] w-[18px] shrink-0" aria-hidden="true" />
                    <span className="max-w-full truncate">{t(labelKey)}</span>
                  </>
                )}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </ModuleShell>
  );
}
