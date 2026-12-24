import { getModuleAccent } from "./theme.js";

export default function Badge({
  children,
  module = "citizen",
  tone = "module",
  className = "",
}) {
  const accent = getModuleAccent(module);
  let toneClass = `${accent.softBg} ${accent.softText}`;
  if (tone === "neutral") {
    toneClass = "bg-sunken text-ink-2";
  } else if (tone === "highlight") {
    // Highlight color is always paired with dark ink text (7.7:1 contrast).
    toneClass = "bg-highlight text-ink";
  } else if (tone === "warn") {
    toneClass = "bg-admin-warn text-white";
  } else if (tone === "solid") {
    toneClass = `${accent.primaryBg.split(" ")[0]} text-white`;
  }

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-pill px-3 py-1 text-xs font-semibold ${toneClass} ${className}`}
    >
      {children}
    </span>
  );
}
