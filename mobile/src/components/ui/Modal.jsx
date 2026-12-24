import { X } from "lucide-react";
import { useEffect } from "react";
import { getModuleAccent } from "./theme.js";

export default function Modal({
  open,
  title,
  onClose,
  children,
  footer,
  module = "citizen",
  closeLabel = "Close",
}) {
  const accent = getModuleAccent(module);

  useEffect(() => {
    if (!open) {
      return undefined;
    }
    const handleKey = (event) => {
      if (event.key === "Escape") {
        onClose?.();
      }
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [open, onClose]);

  if (!open) {
    return null;
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-ink/40 p-4"
      role="dialog"
      aria-modal="true"
      aria-label={title}
    >
      <div className="enter-rise w-full max-w-lg rounded-card border border-line bg-surface shadow-float">
        <div className="flex items-center justify-between gap-3 border-b border-line px-5 py-3">
          <h2 className={`text-lg font-semibold ${accent.heading}`}>{title}</h2>
          <button
            type="button"
            onClick={onClose}
            aria-label={closeLabel}
            className={`inline-flex min-h-[48px] min-w-[48px] items-center justify-center rounded-control text-ink-2 hover:bg-sunken hover:text-ink ${accent.focus}`}
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>
        <div className="max-h-[70vh] overflow-y-auto px-5 py-4 text-base text-ink">{children}</div>
        {footer ? (
          <div className="flex flex-wrap items-center justify-end gap-2 border-t border-line px-5 py-3">
            {footer}
          </div>
        ) : null}
      </div>
    </div>
  );
}
