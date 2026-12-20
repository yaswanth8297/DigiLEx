import { useTranslation } from "react-i18next";

const STATUS_STYLES = {
  loading: {
    container: "border-brand-100 bg-brand-50 text-brand-900",
    icon: "…",
  },
  waking: {
    container: "border-amber-300 bg-amber-50 text-amber-950",
    icon: "⏳",
  },
  healthy: {
    container: "border-emerald-300 bg-emerald-50 text-emerald-950",
    icon: "✓",
  },
  offline: {
    container: "border-slate-300 bg-slate-100 text-slate-900",
    icon: "⊘",
  },
  error: {
    container: "border-red-300 bg-red-50 text-red-950",
    icon: "!",
  },
};

export default function StatusCard({
  status,
  baseUrl,
  healthData,
  errorKey,
  errorCode,
  onRetry,
}) {
  const { t } = useTranslation();
  const style = STATUS_STYLES[status] ?? STATUS_STYLES.error;
  const isBusy = status === "loading" || status === "waking";
  const detailMessage = errorKey
    ? t(errorKey)
    : t(`health.statusMessages.${status}`);

  return (
    <section
      className="w-full rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
      aria-live="polite"
    >
      <div className="flex flex-col gap-4">
        <div
          className={`flex items-start gap-3 rounded-xl border p-4 ${style.container}`}
        >
          <span
            aria-hidden="true"
            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-white/80 text-base font-bold shadow-sm"
          >
            {style.icon}
          </span>
          <div className="min-w-0 flex-1">
            <h2 className="text-lg font-semibold leading-snug">
              {t(`health.statusLabels.${status}`)}
            </h2>
            <p className="mt-1 text-base leading-relaxed">{detailMessage}</p>
            {errorCode ? (
              <p className="mt-1 text-sm font-medium opacity-80">
                {errorCode}
              </p>
            ) : null}
          </div>
        </div>

        <dl className="divide-y divide-slate-100 rounded-xl border border-slate-100 bg-slate-50 px-4">
          <div className="flex flex-col gap-1 py-3 sm:flex-row sm:items-center sm:justify-between">
            <dt className="text-sm font-medium text-slate-600">
              {t("health.apiBaseUrl")}
            </dt>
            <dd className="break-all font-mono text-sm text-slate-900">
              {baseUrl ?? "—"}
            </dd>
          </div>

          {healthData ? (
            <>
              <div className="flex flex-col gap-1 py-3 sm:flex-row sm:items-center sm:justify-between">
                <dt className="text-sm font-medium text-slate-600">
                  {t("health.fields.status")}
                </dt>
                <dd className="text-base font-semibold text-emerald-800">
                  {healthData.status}
                </dd>
              </div>
              <div className="flex flex-col gap-1 py-3 sm:flex-row sm:items-center sm:justify-between">
                <dt className="text-sm font-medium text-slate-600">
                  {t("health.fields.version")}
                </dt>
                <dd className="font-mono text-base text-slate-900">
                  {healthData.version}
                </dd>
              </div>
              <div className="flex flex-col gap-1 py-3 sm:flex-row sm:items-center sm:justify-between">
                <dt className="text-sm font-medium text-slate-600">
                  {t("health.fields.serverTime")}
                </dt>
                <dd className="font-mono text-sm text-slate-900">
                  {healthData.time}
                </dd>
              </div>
            </>
          ) : null}
        </dl>

        <button
          type="button"
          onClick={onRetry}
          disabled={isBusy}
          className="min-h-[48px] w-full rounded-xl bg-brand-700 px-5 py-3 text-base font-semibold text-white shadow-sm transition-colors hover:bg-brand-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {t("health.retry")}
        </button>
      </div>
    </section>
  );
}
