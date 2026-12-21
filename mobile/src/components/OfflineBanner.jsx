import { WifiOff } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useAppStore } from "../store/useAppStore.js";

export default function OfflineBanner() {
  const { t } = useTranslation();
  const isOffline = useAppStore((state) => state.isOffline);
  if (!isOffline) {
    return null;
  }

  return (
    <div
      role="status"
      aria-live="polite"
      className="flex items-start gap-3 border-b border-slate-300 bg-slate-800 px-4 py-3 text-white"
    >
      <WifiOff className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
      <div className="min-w-0 flex-1">
        <p className="text-sm font-semibold">{t("common.offlineTitle")}</p>
        <p className="text-sm opacity-90">{t("common.offlineMessage")}</p>
      </div>
    </div>
  );
}
