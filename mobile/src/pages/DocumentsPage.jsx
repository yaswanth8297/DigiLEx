import { FileText } from "lucide-react";
import { useTranslation } from "react-i18next";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import EmptyState from "../components/EmptyState.jsx";

export default function DocumentsPage() {
  const { t } = useTranslation();
  return (
    <div className="flex flex-col gap-5">
      <header>
        <h1 className="text-2xl font-bold text-slate-900">{t("documents.title")}</h1>
      </header>
      <EmptyState
        icon={FileText}
        title={t("documents.emptyTitle")}
        message={t("documents.emptyMessage")}
      />
      <DisclaimerBanner />
    </div>
  );
}
