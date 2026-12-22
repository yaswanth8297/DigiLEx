import { useTranslation } from "react-i18next";

export default function DisclaimerBanner() {
  const { t } = useTranslation();
  return (
    <aside
      aria-label={t("disclaimer")}
      className="legal-margin py-0.5 text-sm leading-relaxed text-ink-secondary"
    >
      {t("disclaimer")}
    </aside>
  );
}
