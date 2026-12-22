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
      className="flex items-center gap-3 border-b border-risk-amberBorder bg-risk-amberBg px-4 py-2.5 text-risk-amberText lg:pl-[268px]"
    >
      <Clock className="h-4 w-4 shrink-0" strokeWidth={1.5} aria-hidden="true" />
      <p className="min-w-0 flex-1 text-sm">
        <span className="font-medium">{t("common.wakingTitle")}</span>
        <span className="mx-1.5 opacity-60">·</span>
        <span>{t("common.wakingMessage")}</span>
      </p>
    </div>
  );
}
