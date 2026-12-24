import { getModuleAccent } from "./theme.js";

export default function FormField({
  id,
  label,
  hint,
  error,
  required = false,
  module = "citizen",
  children,
  className = "",
}) {
  const accent = getModuleAccent(module);
  return (
    <div className={`flex flex-col gap-1.5 ${className}`}>
      {label ? (
        <label htmlFor={id} className="text-sm font-medium text-ink">
          {label}
          {required ? (
            <span className={`ml-1 ${accent.primaryText}`} aria-hidden="true">
              *
            </span>
          ) : null}
        </label>
      ) : null}
      {children}
      {hint && !error ? <p className="text-xs text-ink-3">{hint}</p> : null}
      {error ? (
        <p role="alert" className="text-xs font-medium text-risk-red">
          {error}
        </p>
      ) : null}
    </div>
  );
}
