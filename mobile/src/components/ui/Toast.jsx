import { X } from "lucide-react";
import { getModuleAccent } from "./theme.js";

export default function Toast({
  message,
  tone = "info",
  module = "citizen",
  onDismiss,
  dismissLabel = "Dismiss",
}) {
  if (!message) {
    return null;
  }
  const accent = getModuleAccent(module);
  let toneClass = `${accent.softBg} ${accent.softText} border ${accent.border}`;
  if (tone === "error") {
    toneClass = "bg-risk-redBg text-risk-red border border-risk-redBorder";
  } else if (tone === "success") {
    toneClass = "bg-risk-greenBg text-risk-green border border-risk-greenBorder";
  } else if (tone === "warn") {
    toneClass = "bg-admin-warnBg text-risk-amber border border-risk-amberBorder";
  }

  return (
    <div
      role="status"
      aria-live="polite"
      className={`enter-rise inline-flex w-full items-center justify-between gap-3 rounded-card px-4 py-3 text-sm font-medium shadow-soft ${toneClass}`}
    >
      <span>{message}</span>
      {onDismiss ? (
        <button
          type="button"
          onClick={onDismiss}
          aria-label={dismissLabel}
          className="inline-flex min-h-[36px] min-w-[36px] items-center justify-center rounded-control hover:bg-ink/10"
        >
          <X className="h-4 w-4" aria-hidden="true" />
        </button>
      ) : null}
    </div>
  );
}
