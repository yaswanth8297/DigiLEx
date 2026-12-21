import { Clock } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useAppStore } from "../store/useAppStore.js";

export default function ServerWakingBanner() {
  const { t } = useTranslation();
  const isServerWaking = useAppStore((state) => state.isServerWaking);
  if (!isServerWaking) {
    return null;
  }

  return (
    <div
      role="status"
      aria-live="polite"
      className="flex items-start gap-3 border-b border-amber-300 bg-amber-50 px-4 py-3 text-amber-950"
    >
      <Clock className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" aria-hidden="true" />
      <div className="min-w-0 flex-1">
        <p className="text-sm font-semibold">{t("common.wakingTitle")}</p>
        <p className="text-sm">{t("common.wakingMessage")}</p>
      </div>
    </div>
  );
}
