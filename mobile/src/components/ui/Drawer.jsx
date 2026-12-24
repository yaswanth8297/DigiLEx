import { X } from "lucide-react";
import { useEffect } from "react";
import { getModuleAccent } from "./theme.js";

export default function Drawer({
  open,
  title,
  onClose,
  children,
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
      className="fixed inset-0 z-50 flex justify-end bg-ink/40"
      role="dialog"
      aria-modal="true"
      aria-label={title}
    >
      <div className="enter-rise flex h-full w-full max-w-md flex-col border-l border-line bg-surface shadow-float">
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
        <div className="flex-1 overflow-y-auto px-5 py-4 text-base text-ink">{children}</div>
      </div>
    </div>
  );
}
