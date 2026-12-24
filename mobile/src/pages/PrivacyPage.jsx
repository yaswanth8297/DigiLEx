import { useTranslation } from "react-i18next";
import { Card, PageHeader } from "../components/ui/index.js";

export default function PrivacyPage() {
  const { t } = useTranslation();

  return (
    <main className="mx-auto w-full max-w-reading px-4 py-12 sm:px-6">
      <PageHeader
        module="citizen"
        serif
        title={t("public.privacyPage.title")}
        subtitle={t("public.privacyPage.subtitle")}
      />
      <Card module="citizen" className="mt-6 flex flex-col gap-4 p-6 text-base text-ink-2">
        <p>{t("public.privacyPage.p1")}</p>
        <p>{t("public.privacyPage.p2")}</p>
        <p>{t("public.privacyPage.p3")}</p>
      </Card>
    </main>
  );
}
