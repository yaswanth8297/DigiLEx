import { getModuleAccent } from "./theme.js";

export default function Stat({
  label,
  value,
  hint,
  module = "citizen",
  accentBadge = false,
  className = "",
}) {
  const accent = getModuleAccent(module);
  return (
    <div
      className={`rounded-card border border-line bg-surface p-5 shadow-soft ${className}`}
    >
      <div className="flex items-center justify-between gap-2">
        <p className="text-sm font-medium text-ink-2">{label}</p>
        {accentBadge ? (
          <span className="h-2.5 w-2.5 rounded-pill bg-highlight" aria-hidden="true" />
        ) : null}
      </div>
      <p className={`tabular-nums mt-2 text-2xl font-semibold ${accent.heading}`}>{value}</p>
      {hint ? <p className="mt-1 text-xs text-ink-3">{hint}</p> : null}
    </div>
  );
}
