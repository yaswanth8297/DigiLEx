import { Briefcase, CalendarClock, FileText, ShieldCheck } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { Badge, Button, Card, PageHeader } from "../components/ui/index.js";

export default function ForLawyersPage() {
  const { t } = useTranslation();

  const highlights = [
    { key: "cases", icon: Briefcase },
    { key: "brief", icon: FileText },
    { key: "hearings", icon: CalendarClock },
    { key: "privacy", icon: ShieldCheck },
  ];

  return (
    <main className="mx-auto w-full max-w-public px-4 py-12 sm:px-6">
      <Badge module="lawyer">{t("roles.lawyer")}</Badge>
      <PageHeader
        className="mt-3"
        module="lawyer"
        serif
        title={t("public.lawyers.title")}
        subtitle={t("public.lawyers.pageSubtitle")}
        actions={
          <>
            <Link to="/login?next=%2Flawyer%2Fcases">
              <Button module="lawyer">{t("public.lawyers.loginButton")}</Button>
            </Link>
            <Link to="/lawyer/register">
              <Button module="lawyer" variant="secondary">
                {t("public.lawyers.registerButton")}
              </Button>
            </Link>
          </>
        }
      />

      <div className="mt-10 grid gap-5 sm:grid-cols-2">
        {highlights.map(({ key, icon: Icon }) => (
          <Card key={key} module="lawyer" className="p-6">
            <span className="inline-flex h-10 w-10 items-center justify-center rounded-control bg-lawyer-50 text-lawyer-700">
              <Icon className="h-5 w-5" aria-hidden="true" />
            </span>
            <h2 className="mt-4 text-lg font-semibold text-lawyer-900">
              {t(`public.lawyers.highlights.${key}.title`)}
            </h2>
            <p className="mt-2 text-sm text-ink-2">
              {t(`public.lawyers.highlights.${key}.body`)}
            </p>
          </Card>
        ))}
      </div>
    </main>
  );
}
