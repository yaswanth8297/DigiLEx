import { AlertCircle } from "lucide-react";
import { useTranslation } from "react-i18next";

export default function ErrorState({ title, message, code = null, onRetry = null }) {
  const { t } = useTranslation();
  return (
    <div
      role="alert"
      className="legal-margin surface-card flex flex-col gap-3 rounded-card border border-risk-redBorder border-l-2 border-l-risk-redText bg-risk-redBg p-4 text-risk-redText"
    >
      <div className="flex items-start gap-2.5">
        <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" strokeWidth={1.6} aria-hidden="true" />
        <div className="min-w-0 flex-1">
          <h2 className="text-sm font-semibold">{title ?? t("common.errorTitle")}</h2>
          {message ? <p className="mt-0.5 text-sm leading-relaxed">{message}</p> : null}
          {code ? (
            <p className="mt-1 font-mono text-xs opacity-80">{code}</p>
          ) : null}
        </div>
      </div>
      {onRetry ? (
        <button
          type="button"
          onClick={onRetry}
          className="min-h-[48px] w-full rounded-control border border-risk-redBorder bg-surface px-4 py-2 text-sm font-medium text-risk-redText transition-colors hover:bg-risk-redBg"
        >
          {t("common.retry")}
        </button>
      ) : null}
    </div>
  );
}
