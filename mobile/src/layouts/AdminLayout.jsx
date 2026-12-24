import { Monitor } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Outlet } from "react-router-dom";
import BrandLogo from "../components/BrandLogo.jsx";
import { Badge, Button, Card, ModuleShell } from "../components/ui/index.js";
import { useAppStore } from "../store/useAppStore.js";

export default function AdminLayout() {
  const { t } = useTranslation();
  const user = useAppStore((state) => state.user);
  const clearSession = useAppStore((state) => state.clearSession);

  return (
    <ModuleShell className="flex min-h-screen flex-col">
      <div className="bg-admin-warn px-4 py-1.5 text-center text-xs font-semibold uppercase tracking-widest text-white">
        {t("admin.barLabel")}
      </div>
      <header className="sticky top-0 z-30 border-b border-line bg-surface">
        <div className="mx-auto flex w-full max-w-public items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <BrandLogo size="sm" wordmark={t("appName")} />
            <Badge module="admin" tone="warn">
              ADMIN
            </Badge>
          </div>
          <div className="flex items-center gap-3">
            <span className="hidden text-sm text-ink-2 sm:inline">{user?.email}</span>
            <Button module="admin" variant="secondary" onClick={clearSession}>
              {t("auth.signOut", { defaultValue: "Log out" })}
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-public flex-1 px-4 py-8 sm:px-6">
        <div className="lg:hidden">
          <Card module="admin" className="p-6 text-center">
            <Monitor className="mx-auto h-8 w-8 text-admin-800" aria-hidden="true" />
            <h1 className="mt-3 text-lg font-semibold text-admin-800">
              {t("admin.desktopOnlyTitle")}
            </h1>
            <p className="mt-1.5 text-sm text-ink-2">{t("admin.desktopOnlyBody")}</p>
          </Card>
        </div>
        <div className="hidden lg:block">
          <Outlet />
        </div>
      </main>
    </ModuleShell>
  );
}
