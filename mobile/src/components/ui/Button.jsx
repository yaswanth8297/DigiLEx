import { getModuleAccent } from "./theme.js";

export default function Button({
  children,
  variant = "primary",
  module = "citizen",
  type = "button",
  size = "md",
  className = "",
  disabled = false,
  ...props
}) {
  const accent = getModuleAccent(module);
  const sizeClass =
    size === "lg" ? "min-h-[52px] px-6 text-base" : "min-h-[48px] px-4 text-sm sm:text-base";

  let variantClass = `${accent.primaryBg} text-white shadow-soft`;
  if (variant === "secondary") {
    variantClass = `border border-line-strong bg-surface text-ink hover:bg-sunken`;
  } else if (variant === "ghost") {
    variantClass = `bg-transparent text-ink-2 hover:bg-sunken hover:text-ink`;
  } else if (variant === "destructive") {
    variantClass = `bg-risk-red text-white hover:opacity-90`;
  } else if (variant === "warn") {
    variantClass = `bg-admin-warn text-white hover:opacity-90`;
  }

  return (
    <button
      type={type}
      disabled={disabled}
      className={`inline-flex items-center justify-center gap-2 rounded-control font-medium transition-colors duration-150 disabled:cursor-not-allowed disabled:opacity-50 ${accent.focus} ${sizeClass} ${variantClass} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}
