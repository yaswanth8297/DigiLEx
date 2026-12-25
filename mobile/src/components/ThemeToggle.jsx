import { Moon, Sun } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useAppStore } from "../store/useAppStore.js";

const FOCUS_MAP = {
  citizen: "focus-citizen",
  lawyer: "focus-lawyer",
  admin: "focus-admin",
};

export default function ThemeToggle({ module = "citizen", className = "" }) {
  const { t } = useTranslation();
  const theme = useAppStore((state) => state.theme);
  const setTheme = useAppStore((state) => state.setTheme);
  const isDark = theme === "dark";
  const focusClass = FOCUS_MAP[module] || FOCUS_MAP.citizen;

  const label = isDark
    ? t("theme.switchToLight", { defaultValue: "Switch to light theme" })
    : t("theme.switchToDark", { defaultValue: "Switch to dark theme" });

  return (
    <button
      type="button"
      onClick={() => setTheme(isDark ? "light" : "dark")}
      aria-label={label}
      aria-pressed={isDark}
      title={label}
      className={`${focusClass} inline-flex min-h-[48px] min-w-[48px] shrink-0 items-center justify-center rounded-control border border-line-strong bg-surface text-ink-2 transition-colors duration-150 hover:bg-sunken hover:text-ink sm:min-h-[42px] sm:min-w-[42px] ${className}`}
    >
      {isDark ? (
        <Sun className="h-[18px] w-[18px]" strokeWidth={1.75} aria-hidden="true" />
      ) : (
        <Moon className="h-[18px] w-[18px]" strokeWidth={1.75} aria-hidden="true" />
      )}
    </button>
  );
}
