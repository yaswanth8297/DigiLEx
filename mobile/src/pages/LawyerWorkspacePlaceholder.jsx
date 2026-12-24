import { useTranslation } from "react-i18next";
import { Card, PageHeader } from "../components/ui/index.js";

export default function LawyerWorkspacePlaceholder() {
  const { t } = useTranslation();
  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        module="lawyer"
        serif
        title={t("lawyer.workspaceTitle")}
        subtitle={t("lawyer.workspaceSubtitle")}
      />
      <Card module="lawyer" className="p-6 text-base text-ink-2">
        {t("lawyer.workspaceReadyNote")}
      </Card>
    </div>
  );
}
