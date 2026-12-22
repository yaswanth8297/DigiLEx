import { AlertTriangle, CheckCircle2, ShieldAlert } from "lucide-react";
import { useTranslation } from "react-i18next";

const RISK_STYLES = {
  green: {
    container: "border-risk-greenBorder bg-risk-greenBg text-risk-greenText",
    Icon: CheckCircle2,
  },
  amber: {
    container: "border-risk-amberBorder bg-risk-amberBg text-risk-amberText",
    Icon: AlertTriangle,
  },
  yellow: {
    container: "border-risk-amberBorder bg-risk-amberBg text-risk-amberText",
    Icon: AlertTriangle,
  },
  red: {
    container: "border-risk-redBorder bg-risk-redBg text-risk-redText",
    Icon: ShieldAlert,
  },
};

export default function RiskBadge({ level = "green" }) {
  const { t } = useTranslation();
  const normalized = level === "yellow" ? "amber" : level;
  const config = RISK_STYLES[normalized] ?? RISK_STYLES.green;
  const Icon = config.Icon;

  return (
    <span
      className={`inline-flex min-h-[28px] items-center gap-1.5 rounded-[6px] border px-2.5 py-0.5 text-xs font-medium ${config.container}`}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" strokeWidth={1.6} aria-hidden="true" />
      <span>{t(`risk.${normalized}`)}</span>
    </span>
  );
}
