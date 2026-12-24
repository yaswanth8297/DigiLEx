import { useTranslation } from "react-i18next";
import { RiskBadge as UiRiskBadge } from "./ui/index.js";

export default function RiskBadge({ level = "green" }) {
  const { t } = useTranslation();
  const uiLevel = level === "amber" ? "yellow" : level;
  const labelKey = level === "yellow" ? "amber" : level;
  return <UiRiskBadge level={uiLevel} label={t(`risk.${labelKey}`)} />;
}
