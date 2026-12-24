import { useTranslation } from "react-i18next";
import { Card, PageHeader } from "../components/ui/index.js";

export default function TermsPage() {
  const { t } = useTranslation();

  return (
    <main className="mx-auto w-full max-w-reading px-4 py-12 sm:px-6">
      <PageHeader
        module="citizen"
        serif
        title={t("public.termsPage.title")}
        subtitle={t("public.termsPage.subtitle")}
      />
      <Card module="citizen" className="mt-6 flex flex-col gap-4 p-6 text-base text-ink-2">
        <p>{t("public.termsPage.p1")}</p>
        <p>{t("public.termsPage.p2")}</p>
        <p>{t("public.termsPage.p3")}</p>
      </Card>
    </main>
  );
}
