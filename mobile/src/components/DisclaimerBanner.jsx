import { Info } from "lucide-react";
import { useTranslation } from "react-i18next";

export default function DisclaimerBanner() {
  const { t } = useTranslation();
  return (
    <aside
      aria-label={t("disclaimer")}
      className="surface-card flex items-start gap-2 rounded-xl border border-brand-200 bg-brand-50 px-4 py-3 text-brand-900"
    >
      <Info className="mt-0.5 h-4 w-4 shrink-0 text-brand-700" aria-hidden="true" />
      <p className="text-sm font-medium leading-snug">{t("disclaimer")}</p>
    </aside>
  );
}
