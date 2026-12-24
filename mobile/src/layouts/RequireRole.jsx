import { ShieldAlert } from "lucide-react";
import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useLocation } from "react-router-dom";
import { Button, Card } from "../components/ui/index.js";
import { useAppStore } from "../store/useAppStore.js";
import { getRoleHome, validateNextPath } from "../utils/navigation.js";

export default function RequireRole({ allowedRoles = ["citizen", "lawyer"], children }) {
  const { t } = useTranslation();
  const location = useLocation();
  const isAuthenticated = useAppStore((state) => state.isAuthenticated);
  const user = useAppStore((state) => state.user);
  const setPendingNext = useAppStore((state) => state.setPendingNext);

  const role = user?.role || "citizen";
  const currentPath = validateNextPath(location.pathname);

  useEffect(() => {
    if (!isAuthenticated && currentPath) {
      setPendingNext(currentPath);
    }
  }, [isAuthenticated, currentPath, setPendingNext]);

  if (!isAuthenticated) {
    const nextParam = currentPath ? `?next=${encodeURIComponent(currentPath)}` : "";
    return <Navigate to={`/login${nextParam}`} replace />;
  }

  if (!allowedRoles.includes(role)) {
    const home = getRoleHome(role);
    return (
      <main className="mx-auto flex min-h-[70vh] w-full max-w-lg items-center justify-center px-4 py-12">
        <Card module={role === "lawyer" ? "lawyer" : role === "admin" ? "admin" : "citizen"} className="w-full p-6">
          <div className="flex items-center gap-3 text-risk-red">
            <ShieldAlert className="h-6 w-6 shrink-0" aria-hidden="true" />
            <h1 className="text-xl font-semibold text-ink">{t("auth.roleMismatchTitle")}</h1>
          </div>
          <p className="mt-3 text-base text-ink-2">{t("auth.roleMismatchBody")}</p>
          <div className="mt-5">
            <Link to={home}>
              <Button module={role === "lawyer" ? "lawyer" : role === "admin" ? "admin" : "citizen"}>
                {t("auth.goToRoleHome")}
              </Button>
            </Link>
          </div>
        </Card>
      </main>
    );
  }

  return children;
}
