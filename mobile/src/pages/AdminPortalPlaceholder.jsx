import { useTranslation } from "react-i18next";
import { Card, PageHeader } from "../components/ui/index.js";

export default function AdminPortalPlaceholder() {
  const { t } = useTranslation();
  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        module="admin"
        title={t("admin.portalTitle")}
        subtitle={t("admin.portalSubtitle")}
      />
      <Card module="admin" className="p-6 text-base text-ink-2">
        {t("admin.portalReadyNote")}
      </Card>
    </div>
  );
}
