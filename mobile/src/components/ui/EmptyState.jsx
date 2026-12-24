import { getModuleAccent } from "./theme.js";

export default function EmptyState({
  icon: Icon,
  title,
  description,
  action,
  module = "citizen",
  className = "",
}) {
  const accent = getModuleAccent(module);
  return (
    <div
      className={`flex flex-col items-center justify-center gap-3 rounded-card border border-dashed border-line-strong bg-surface px-6 py-10 text-center ${className}`}
    >
      {Icon ? (
        <span
          className={`flex h-12 w-12 items-center justify-center rounded-pill ${accent.softBg} ${accent.softText}`}
        >
          <Icon className="h-6 w-6" aria-hidden="true" />
        </span>
      ) : null}
      <h3 className="text-base font-semibold text-ink">{title}</h3>
      {description ? <p className="max-w-md text-sm text-ink-2">{description}</p> : null}
      {action ? <div className="pt-2">{action}</div> : null}
    </div>
  );
}
