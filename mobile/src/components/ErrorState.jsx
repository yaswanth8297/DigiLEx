import { AlertCircle } from "lucide-react";
import { useTranslation } from "react-i18next";

export default function ErrorState({ title, message, code, onRetry }) {
  const { t } = useTranslation();
  return (
    <section
      role="alert"
      className="surface-card flex flex-col gap-3 rounded-2xl border border-red-300 bg-red-50 p-5 text-red-950"
    >
      <div className="flex items-start gap-3">
        <AlertCircle className="mt-0.5 h-6 w-6 shrink-0 text-red-700" aria-hidden="true" />
        <div className="min-w-0 flex-1">
          <h2 className="text-base font-semibold">{title ?? t("common.errorTitle")}</h2>
          {message ? <p className="mt-1 text-base leading-relaxed">{message}</p> : null}
          {code ? <p className="mt-1 font-mono text-xs opacity-80">{code}</p> : null}
        </div>
      </div>
      {onRetry ? (
        <button
          type="button"
          onClick={onRetry}
          className="btn-primary min-h-[48px] w-full rounded-xl bg-red-700 px-4 py-2 text-base font-semibold text-white transition-colors hover:bg-red-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-red-700"
        >
          {t("common.retry")}
        </button>
      ) : null}
    </section>
  );
}
