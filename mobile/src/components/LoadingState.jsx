import { Loader2 } from "lucide-react";
import { useTranslation } from "react-i18next";

export default function LoadingState({ message }) {
  const { t } = useTranslation();
  return (
    <div
      role="status"
      aria-live="polite"
      className="surface-card flex flex-col items-center justify-center gap-3 rounded-2xl border border-slate-200 bg-white p-8 text-center shadow-sm"
    >
      <Loader2 className="h-8 w-8 animate-spin text-brand-700" aria-hidden="true" />
      <p className="text-base font-medium text-slate-700">{message ?? t("common.loading")}</p>
    </div>
  );
}
