import { getModuleAccent } from "./theme.js";

export default function PageHeader({
  eyebrow,
  title,
  subtitle,
  actions,
  module = "citizen",
  serif = false,
  className = "",
}) {
  const accent = getModuleAccent(module);
  return (
    <header className={`flex flex-wrap items-start justify-between gap-4 ${className}`}>
      <div className="min-w-0">
        {eyebrow ? (
          <p className={`text-xs font-semibold uppercase tracking-wider ${accent.primaryText}`}>
            {eyebrow}
          </p>
        ) : null}
        <h1
          className={`mt-1 text-2xl font-semibold sm:text-3xl ${accent.heading} ${
            serif ? "font-serif font-medium" : ""
          }`}
        >
          {title}
        </h1>
        {subtitle ? <p className="mt-1.5 text-base text-ink-2">{subtitle}</p> : null}
      </div>
      {actions ? <div className="flex flex-wrap items-center gap-2">{actions}</div> : null}
    </header>
  );
}
