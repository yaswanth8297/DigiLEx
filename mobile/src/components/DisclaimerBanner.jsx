import { useTranslation } from "react-i18next";

export default function DisclaimerBanner() {
  const { t } = useTranslation();
  return (
    <aside
      aria-label={t("disclaimer")}
      className="border-l-2 border-citizen-600 pl-3.5 text-sm leading-relaxed text-ink-2"
    >
      {t("disclaimer")}
    </aside>
  );
}
