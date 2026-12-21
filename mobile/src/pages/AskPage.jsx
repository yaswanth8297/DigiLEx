import { MessageSquare } from "lucide-react";
import { useTranslation } from "react-i18next";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import EmptyState from "../components/EmptyState.jsx";

export default function AskPage() {
  const { t } = useTranslation();
  return (
    <div className="flex flex-col gap-5">
      <header>
        <h1 className="text-2xl font-bold text-slate-900">{t("ask.title")}</h1>
      </header>
      <EmptyState
        icon={MessageSquare}
        title={t("ask.emptyTitle")}
        message={t("ask.emptyMessage")}
      />
      <DisclaimerBanner />
    </div>
  );
}
