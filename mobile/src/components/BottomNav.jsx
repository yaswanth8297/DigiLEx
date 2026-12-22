import {
  ArrowLeftRight,
  BookOpen,
  Calendar,
  CheckSquare,
  FileEdit,
  FileText,
  GitCommitHorizontal,
  Home,
  MessageSquare,
  Scale,
  Settings,
} from "lucide-react";
import { useTranslation } from "react-i18next";
import { NavLink } from "react-router-dom";

const PRIMARY_NAV = [
  { to: "/", labelKey: "nav.home", Icon: Home, end: true },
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

  return (
    <>
      {/* Desktop / wide tablet left rail (unslop: quiet 248px hairline sidebar) */}
      <aside
        aria-label={t("nav.label")}
        className="surface-card fixed inset-y-0 left-0 z-20 hidden w-[248px] flex-col border-r border-line bg-surface px-4 py-6 lg:flex"
      >
        <div className="mb-6 flex items-center gap-2.5 px-2">
          <Scale className="h-5 w-5 shrink-0 text-brand-700" strokeWidth={1.6} aria-hidden="true" />
          <span className="font-serif text-xl font-medium tracking-tight text-ink-primary">
            {t("appName")}
          </span>
        </div>

        <nav className="flex flex-col gap-1">
          {PRIMARY_NAV.map(({ to, labelKey, Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex min-h-[40px] items-center gap-2.5 rounded-control px-2.5 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-surface-raised text-brand-700"
                    : "text-ink-secondary hover:bg-surface-raised hover:text-ink-primary"
                }`
              }
            >
              <Icon className="h-[18px] w-[18px] shrink-0" strokeWidth={1.5} aria-hidden="true" />
              <span className="truncate">{t(labelKey)}</span>
            </NavLink>
          ))}
        </nav>

        <p className="text-muted mb-2 mt-6 px-2.5 text-xs font-medium text-ink-muted">
          {t("home.quickToolsLabel")}
        </p>
        <nav className="flex flex-col gap-1">
          {TOOL_NAV.map(({ to, labelKey, Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex min-h-[36px] items-center gap-2.5 rounded-control px-2.5 text-sm transition-colors ${
                  isActive
                    ? "bg-surface-raised font-medium text-brand-700"
                    : "text-ink-secondary hover:bg-surface-raised hover:text-ink-primary"
                }`
              }
            >
              <Icon className="h-[16px] w-[16px] shrink-0" strokeWidth={1.5} aria-hidden="true" />
              <span className="truncate">{t(labelKey)}</span>
            </NavLink>
          ))}
        </nav>

        <div className="mt-auto border-t border-line pt-4">
          <p className="legal-margin text-muted text-xs leading-relaxed text-ink-muted">
            {t("disclaimer")}
          </p>
        </div>
      </aside>

      {/* Mobile / portrait tablet bottom navigation (>= 48dp touch targets) */}
      <nav
        aria-label={t("nav.label")}
        className="surface-card safe-bottom fixed inset-x-0 bottom-0 z-20 border-t border-line bg-surface/95 backdrop-blur lg:hidden"
      >
        <ul className="mx-auto flex max-w-2xl items-stretch justify-around px-1">
          {PRIMARY_NAV.map(({ to, labelKey, Icon, end }) => (
            <li key={to} className="flex-1">
              <NavLink
                to={to}
                end={end}
                className={({ isActive }) =>
                  `relative flex min-h-[56px] w-full flex-col items-center justify-center gap-1 px-1 py-1.5 text-xs font-medium transition-colors ${
                    isActive
                      ? "text-brand-700"
                      : "text-ink-muted hover:text-ink-primary"
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    {isActive ? (
                      <span
                        aria-hidden="true"
                        className="absolute inset-x-4 top-0 h-[2px] rounded-full bg-brand-700"
                      />
                    ) : null}
                    <Icon
                      className="h-[18px] w-[18px] shrink-0"
                      strokeWidth={isActive ? 1.9 : 1.5}
                      aria-hidden="true"
                    />
                    <span className="truncate">{t(labelKey)}</span>
                  </>
                )}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </>
  );
}
