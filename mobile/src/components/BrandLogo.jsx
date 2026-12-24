/**
 * Flat geometric DigiLEx mark ("Ruled Folio" — Civic Clarity design system).
 * Uses Tailwind token classes (currentColor / surface) with zero hard-coded hex values.
 */
export function BrandMark({ className = "h-6 w-6", inverted = false }) {
  return (
    <svg
      viewBox="0 0 32 32"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={`${inverted ? "text-page" : "text-citizen-600"} ${className}`}
      aria-hidden="true"
    >
      <path
        d="M8.5 3.5H19.8L25.5 9.2V26C25.5 27.38 24.38 28.5 23 28.5H8.5C7.12 28.5 6 27.38 6 26V6C6 4.62 7.12 3.5 8.5 3.5Z"
        fill="currentColor"
      />
      <path d="M19.5 3.5V9.5H25.5" className={inverted ? "fill-citizen-600" : "fill-page"} fillOpacity="0.3" />
      <path
        d="M19.5 3.5L25.5 9.5H20.5C19.95 9.5 19.5 9.05 19.5 8.5V3.5Z"
        className={inverted ? "fill-citizen-600" : "fill-page"}
        fillOpacity="0.22"
      />
      <rect x="10" y="9.5" width="1.9" height="14" rx="0.95" className={inverted ? "fill-citizen-600" : "fill-page"} />
      <rect x="14" y="12" width="7.5" height="1.9" rx="0.95" className={inverted ? "fill-citizen-600" : "fill-page"} />
      <rect x="14" y="16.5" width="7.5" height="1.9" rx="0.95" className={inverted ? "fill-citizen-600" : "fill-page"} />
      <rect x="14" y="21" width="4.6" height="1.9" rx="0.95" className={inverted ? "fill-citizen-600" : "fill-page"} />
    </svg>
  );
}

export default function BrandLogo({
  size = "md",
  wordmark = "DigiLEx",
  className = "",
}) {
  const iconClass =
    size === "lg" ? "h-8 w-8 shrink-0" : size === "sm" ? "h-5 w-5 shrink-0" : "h-6 w-6 shrink-0";
  const textClass =
    size === "lg"
      ? "font-serif text-2xl font-medium tracking-tight text-ink"
      : size === "sm"
        ? "font-serif text-lg font-medium tracking-tight text-ink"
        : "font-serif text-xl font-medium tracking-tight text-ink";

  return (
    <span className={`inline-flex items-center gap-2 ${className}`}>
      <BrandMark className={iconClass} />
      <span className={textClass}>{wordmark}</span>
    </span>
  );
}
