import { AlertTriangle, CheckCircle2, ShieldAlert } from "lucide-react";
import { useTranslation } from "react-i18next";

const RISK_STYLES = {
  green: {
    container: "bg-risk-greenBg text-risk-green border border-risk-greenBorder",
    Icon: CheckCircle2,
    labelKey: "risk.green",
    fallbackLabel: "Low risk",
  },
  yellow: {
    container: "bg-risk-amberBg text-risk-amber border border-risk-amberBorder",
    Icon: AlertTriangle,
    labelKey: "risk.yellow",
    fallbackLabel: "Read carefully",
  },
  red: {
    container: "bg-risk-redBg text-risk-red border border-risk-redBorder",
    Icon: ShieldAlert,
    labelKey: "risk.red",
    fallbackLabel: "High risk",
  },
};

export default function RiskBadge({ level = "green", label, className = "" }) {
  const { t } = useTranslation();
  const config = RISK_STYLES[level] || RISK_STYLES.green;
  const Icon = config.Icon;
  const text = label || t(config.labelKey, { defaultValue: config.fallbackLabel });

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-pill px-3 py-1 text-xs font-semibold ${config.container} ${className}`}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" strokeWidth={2} aria-hidden="true" />
      <span>{text}</span>
    </span>
  );
}
