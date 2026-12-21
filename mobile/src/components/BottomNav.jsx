import { BookOpen, FileText, Home, MessageSquare, Settings } from "lucide-react";
import { useTranslation } from "react-i18next";
import { NavLink } from "react-router-dom";

const NAV_ITEMS = [
  { to: "/", labelKey: "nav.home", Icon: Home, end: true },
  { to: "/documents", labelKey: "nav.documents", Icon: FileText, end: false },
  { to: "/ask", labelKey: "nav.ask", Icon: MessageSquare, end: false },
  { to: "/learn", labelKey: "nav.learn", Icon: BookOpen, end: false },
  { to: "/settings", labelKey: "nav.settings", Icon: Settings, end: false },
];

export default function BottomNav() {
  const { t } = useTranslation();

  return (
    <nav
      aria-label={t("nav.label")}
      className="safe-bottom fixed inset-x-0 bottom-0 z-20 border-t border-slate-200 bg-white shadow-sm"
    >
      <ul className="mx-auto flex max-w-xl items-stretch justify-around px-1">
        {NAV_ITEMS.map(({ to, labelKey, Icon, end }) => (
          <li key={to} className="flex-1">
            <NavLink
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex min-h-[56px] w-full flex-col items-center justify-center gap-0.5 px-1 py-1.5 text-xs font-semibold transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-brand-700 ${
                  isActive
                    ? "text-brand-700"
                    : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <Icon
                    className={`h-5 w-5 shrink-0 ${isActive ? "stroke-[2.5]" : "stroke-2"}`}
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
  );
}
