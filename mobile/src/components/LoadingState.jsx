import { Loader2 } from "lucide-react";
import { useTranslation } from "react-i18next";

export default function LoadingState({ message }) {
  const { t } = useTranslation();
  return (
    <div
      role="status"
      aria-live="polite"
      className="ui-card flex flex-col items-center justify-center gap-3 p-8 text-center"
    >
      <Loader2 className="h-5 w-5 animate-spin text-brand-700" strokeWidth={1.6} aria-hidden="true" />
      <p className="text-sm text-ink-secondary">{message ?? t("common.loading")}</p>
    </div>
  );
}
