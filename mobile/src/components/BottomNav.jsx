import {
  ArrowLeftRight,
  BookOpen,
  Briefcase,
  Calendar,
  CheckSquare,
  ChevronDown,
  FileEdit,
  FileText,
  GitCommitHorizontal,
  Home,
  MessageSquare,
  MoreHorizontal,
  Settings,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, NavLink, useLocation } from "react-router-dom";
import BrandLogo from "./BrandLogo.jsx";
import LanguageToggle from "./LanguageToggle.jsx";
import ThemeToggle from "./ThemeToggle.jsx";
import { Drawer } from "./ui/index.js";
import { useAppStore } from "../store/useAppStore.js";

const PRIMARY_NAV = [
  { to: "/dashboard", labelKey: "nav.home", Icon: Home, end: true },
  { to: "/documents", labelKey: "nav.documents", Icon: FileText, end: false },
  { to: "/ask", labelKey: "nav.ask", Icon: MessageSquare, end: false },
  { to: "/learn", labelKey: "nav.learn", Icon: BookOpen, end: false },
  { to: "/settings", labelKey: "nav.settings", Icon: Settings, end: false },
];

const TOOL_NAV = [
  { to: "/deadlines", labelKey: "deadlines.title", Icon: Calendar },
  { to: "/next-steps", labelKey: "nextSteps.title", Icon: CheckSquare },
  { to: "/drafts", labelKey: "drafts.title", Icon: FileEdit },
  { to: "/compare", labelKey: "compare.title", Icon: ArrowLeftRight },
  { to: "/timeline", labelKey: "timeline.title", Icon: GitCommitHorizontal },
];

export default function BottomNav() {
  const { t } = useTranslation();
  const location = useLocation();
  const user = useAppStore((state) => state.user);
  const isLawyer = user?.role === "lawyer";
  const [menuOpen, setMenuOpen] = useState(false);
  const [sheetOpen, setSheetOpen] = useState(false);
  const menuRef = useRef(null);

  const isToolRoute = TOOL_NAV.some((item) => location.pathname.startsWith(item.to));

  useEffect(() => {
    setMenuOpen(false);
    setSheetOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!menuOpen) return undefined;
    const handleOutside = (event) => {
      if (menuRef.current && !menuRef.current.contains(event.target)) {
        setMenuOpen(false);
      }
    };
    const handleEsc = (event) => {
      if (event.key === "Escape") setMenuOpen(false);
    };
    window.addEventListener("mousedown", handleOutside);
    window.addEventListener("keydown", handleEsc);
    return () => {
      window.removeEventListener("mousedown", handleOutside);
      window.removeEventListener("keydown", handleEsc);
    };
  }, [menuOpen]);

  return (
    <>
      {/* Web / desktop top bar (Civic Clarity: no left rail for citizens) */}
      <header className="sticky top-0 z-30 hidden border-b border-line bg-surface/95 backdrop-blur-sm lg:block">
        <div className="mx-auto flex w-full max-w-public items-center justify-between gap-4 px-6 py-2.5">
          <Link to="/dashboard" className="focus-citizen inline-flex items-center rounded-control">
            <BrandLogo size="md" wordmark={t("appName")} />
          </Link>

          <nav aria-label={t("nav.label")} className="flex items-center gap-1">
            {PRIMARY_NAV.map(({ to, labelKey, Icon, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                className={({ isActive }) =>
                  `focus-citizen inline-flex min-h-[48px] items-center gap-2 rounded-control px-3.5 text-sm font-medium transition-colors duration-150 ${
                    isActive
                      ? "bg-citizen-50 text-citizen-700"
                      : "text-ink-2 hover:bg-sunken hover:text-ink"
                  }`
                }
              >
                <Icon className="h-[18px] w-[18px] shrink-0" strokeWidth={1.6} aria-hidden="true" />
                <span className="whitespace-nowrap">{t(labelKey)}</span>
              </NavLink>
            ))}

            {/* More tools dropdown */}
            <div ref={menuRef} className="relative">
              <button
                type="button"
                aria-expanded={menuOpen}
                aria-haspopup="menu"
                onClick={() => setMenuOpen((prev) => !prev)}
                className={`focus-citizen inline-flex min-h-[48px] items-center gap-1.5 rounded-control px-3.5 text-sm font-medium transition-colors duration-150 ${
                  isToolRoute || menuOpen
                    ? "bg-citizen-50 text-citizen-700"
                    : "text-ink-2 hover:bg-sunken hover:text-ink"
                }`}
              >
                <span>{t("nav.more")}</span>
                <ChevronDown
                  className={`h-4 w-4 transition-transform duration-150 ${menuOpen ? "rotate-180" : ""}`}
                  aria-hidden="true"
                />
              </button>

              {menuOpen ? (
                <div
                  role="menu"
                  aria-label={t("nav.toolsMenu")}
                  className="enter-rise absolute right-0 mt-2 w-60 rounded-card border border-line bg-surface p-1.5 shadow-float"
                >
                  {TOOL_NAV.map(({ to, labelKey, Icon }) => (
                    <NavLink
                      key={to}
                      to={to}
                      role="menuitem"
                      className={({ isActive }) =>
                        `focus-citizen flex min-h-[48px] items-center gap-2.5 rounded-control px-3 text-sm font-medium transition-colors ${
                          isActive
                            ? "bg-citizen-50 text-citizen-700"
                            : "text-ink hover:bg-sunken"
                        }`
                      }
                    >
                      <Icon className="h-[18px] w-[18px] shrink-0" strokeWidth={1.6} aria-hidden="true" />
                      <span>{t(labelKey)}</span>
                    </NavLink>
                  ))}
                </div>
              ) : null}
            </div>
          </nav>

          <div className="flex shrink-0 items-center gap-2">
            {isLawyer ? (
              <Link
                to="/lawyer"
                className="focus-lawyer inline-flex min-h-[42px] items-center gap-1.5 rounded-control bg-lawyer-700 px-3 text-sm font-medium text-white transition-colors hover:bg-lawyer-800"
              >
                <Briefcase className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span className="whitespace-nowrap">{t("lawyer.nav.backToLawyer")}</span>
              </Link>
            ) : null}
            <ThemeToggle module="citizen" />
            <LanguageToggle />
          </div>
        </div>
      </header>

      {/* Phone / tablet compact top header for logo + language */}
      <header className="safe-top sticky top-0 z-20 border-b border-line bg-surface/95 backdrop-blur-sm lg:hidden">
        <div className="flex items-center justify-between gap-2 px-3 py-2 sm:px-4 sm:py-2.5">
          <Link to="/dashboard" className="focus-citizen inline-flex min-w-0 items-center rounded-control">
            <BrandLogo size="sm" wordmark={t("appName")} />
          </Link>
          <div className="flex shrink-0 items-center gap-1.5 sm:gap-2">
            <ThemeToggle module="citizen" />
            <LanguageToggle />
          </div>
        </div>

        {/* Shown ONLY for lawyer accounts browsing citizen view */}
        {isLawyer ? (
          <div className="flex items-center justify-between gap-2 border-t border-line bg-lawyer-50 px-3 py-1.5 sm:px-4">
            <span className="truncate text-xs font-medium text-lawyer-900">
              {t("lawyer.nav.viewingCitizen")}
            </span>
            <Link
              to="/lawyer"
              className="focus-lawyer inline-flex min-h-[38px] shrink-0 items-center gap-1.5 rounded-control bg-lawyer-700 px-3 text-xs font-semibold text-white hover:bg-lawyer-800"
            >
              <Briefcase className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span className="whitespace-nowrap">{t("lawyer.nav.backToLawyer")}</span>
            </Link>
          </div>
        ) : null}
      </header>

      {/* Phone / tablet bottom navigation: 5 items + More sheet (>= 48dp touch targets) */}
      <nav
        aria-label={t("nav.label")}
        className="safe-bottom fixed inset-x-0 bottom-0 z-30 border-t border-line bg-surface/95 backdrop-blur-sm lg:hidden"
      >
        <ul className="mx-auto flex max-w-2xl items-stretch justify-around px-1">
          {PRIMARY_NAV.map(({ to, labelKey, Icon, end }) => (
            <li key={to} className="min-w-0 flex-1">
              <NavLink
                to={to}
                end={end}
                className={({ isActive }) =>
                  `focus-citizen relative flex min-h-[56px] w-full flex-col items-center justify-center gap-0.5 px-1 py-1.5 text-[11px] font-medium transition-colors ${
                    isActive ? "text-citizen-700" : "text-ink-3 hover:text-ink"
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    {isActive ? (
                      <span
                        aria-hidden="true"
                        className="absolute inset-x-3 top-0 h-[3px] rounded-pill bg-citizen-600"
                      />
                    ) : null}
                    <Icon
                      className="h-[18px] w-[18px] shrink-0"
                      strokeWidth={isActive ? 2 : 1.6}
                      aria-hidden="true"
                    />
                    <span className="max-w-full truncate">{t(labelKey)}</span>
                  </>
                )}
              </NavLink>
            </li>
          ))}

          <li className="min-w-0 flex-1">
            <button
              type="button"
              onClick={() => setSheetOpen(true)}
              aria-label={t("nav.toolsMenu")}
              aria-expanded={sheetOpen}
              className={`focus-citizen relative flex min-h-[56px] w-full flex-col items-center justify-center gap-0.5 px-1 py-1.5 text-[11px] font-medium transition-colors ${
                isToolRoute ? "text-citizen-700" : "text-ink-3 hover:text-ink"
              }`}
            >
              {isToolRoute ? (
                <span
                  aria-hidden="true"
                  className="absolute inset-x-3 top-0 h-[3px] rounded-pill bg-citizen-600"
                />
              ) : null}
              <MoreHorizontal className="h-[18px] w-[18px] shrink-0" strokeWidth={1.8} aria-hidden="true" />
              <span className="max-w-full truncate">{t("nav.more")}</span>
            </button>
          </li>
        </ul>
      </nav>

      {/* Mobile More tools sheet */}
      <Drawer
        open={sheetOpen}
        title={t("nav.toolsMenu")}
        module="citizen"
        closeLabel={t("common.close", { defaultValue: "Close" })}
        onClose={() => setSheetOpen(false)}
      >
        <nav aria-label={t("nav.toolsMenu")} className="flex flex-col gap-2">
          {TOOL_NAV.map(({ to, labelKey, Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `focus-citizen flex min-h-[52px] items-center gap-3 rounded-card border px-4 text-base font-medium transition-colors ${
                  isActive
                    ? "border-citizen-600 bg-citizen-50 text-citizen-700"
                    : "border-line bg-surface text-ink hover:bg-sunken"
                }`
              }
            >
              <Icon className="h-5 w-5 shrink-0 text-citizen-600" strokeWidth={1.6} aria-hidden="true" />
              <span>{t(labelKey)}</span>
            </NavLink>
          ))}
        </nav>
      </Drawer>
    </>
  );
}
