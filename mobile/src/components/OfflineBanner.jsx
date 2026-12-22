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
      className="flex items-center gap-3 border-b border-line-strong bg-ink-primary px-4 py-2.5 text-white lg:pl-[268px]"
    >
      <WifiOff className="h-4 w-4 shrink-0 text-white/80" strokeWidth={1.5} aria-hidden="true" />
      <p className="min-w-0 flex-1 text-sm">
        <span className="font-medium">{t("common.offlineTitle")}</span>
        <span className="mx-1.5 opacity-60">·</span>
        <span className="opacity-85">{t("common.offlineMessage")}</span>
      </p>
    </div>
  );
}
