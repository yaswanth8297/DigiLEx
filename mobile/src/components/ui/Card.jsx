import { getModuleAccent } from "./theme.js";

export default function Card({
  children,
  module = "citizen",
  tinted = false,
  className = "",
  ...props
}) {
  const accent = getModuleAccent(module);
  const bgClass = tinted ? `${accent.softBg} border-transparent` : "bg-surface border-line";
  return (
    <div
      className={`surface-card min-w-0 max-w-full rounded-card border shadow-soft ${bgClass} ${className}`}
      {...props}
    >
      {children}
    </div>
  );
}
