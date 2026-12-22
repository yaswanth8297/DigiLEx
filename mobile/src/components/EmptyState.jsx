import { FileText } from "lucide-react";
import { useTranslation } from "react-i18next";

export default function EmptyState({ icon, title, message, action = null }) {
  const { t } = useTranslation();
  const Icon = icon ?? FileText;
  return (
    <div className="ui-card flex flex-col items-center justify-center gap-3 border-dashed p-8 text-center">
      <Icon className="h-6 w-6 text-ink-muted" strokeWidth={1.5} aria-hidden="true" />
      <h2 className="text-base font-semibold text-ink-primary">
        {title ?? t("common.emptyTitle")}
      </h2>
      {message ? (
        <p className="text-muted max-w-sm text-sm leading-relaxed text-ink-secondary">
          {message}
        </p>
      ) : null}
      {action ? <div className="mt-2 w-full max-w-xs">{action}</div> : null}
    </div>
  );
}
