import { Inbox } from "lucide-react";
import { useTranslation } from "react-i18next";

export default function EmptyState({ icon, title, message, action }) {
  const { t } = useTranslation();
  const Icon = icon ?? Inbox;
  return (
    <section className="surface-card flex flex-col items-center justify-center gap-3 rounded-2xl border border-dashed border-slate-300 bg-white p-8 text-center">
      <span className="flex h-12 w-12 items-center justify-center rounded-full bg-brand-50 text-brand-700">
        <Icon className="h-6 w-6" aria-hidden="true" />
      </span>
      <h2 className="text-lg font-semibold text-slate-900">{title ?? t("common.emptyTitle")}</h2>
      {message ? <p className="text-muted max-w-sm text-base text-slate-600">{message}</p> : null}
      {action ? <div className="mt-2 w-full max-w-xs">{action}</div> : null}
    </section>
  );
}
