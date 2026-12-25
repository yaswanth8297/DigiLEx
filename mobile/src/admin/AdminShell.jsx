import {
  Activity,
  AlertTriangle,
  BarChart3,
  BookOpen,
  Bot,
  Cpu,
  FileWarning,
  Flag,
  LayoutDashboard,
  LogOut,
  Megaphone,
  MessageSquareWarning,
  Monitor,
  Shield,
  ShieldCheck,
  UserCheck,
  Users,
} from "lucide-react";
import { useEffect } from "react";
import { Navigate, NavLink, Outlet, useNavigate } from "react-router-dom";
import ThemeToggle from "../components/ThemeToggle.jsx";
import { Badge, Button, Card, Toast } from "../components/ui/index.js";
import { adminRequest } from "./adminApi.js";
import { ADMIN_PORTAL_MARKER, useAdminStore } from "./adminStore.js";

const NAV_ITEMS = [
  { to: "/admin", label: "Dashboard", Icon: LayoutDashboard, end: true },
  { to: "/admin/users", label: "Users", Icon: Users },
  { to: "/admin/lawyers", label: "Lawyer verification", Icon: UserCheck },
  { to: "/admin/audit-logs", label: "Audit log", Icon: ShieldCheck },
  { to: "/admin/logs/requests", label: "Request log", Icon: Activity },
  { to: "/admin/logs/errors", label: "Error log", Icon: FileWarning },
  { to: "/admin/logs/llm", label: "LLM log", Icon: Cpu },
  { to: "/admin/security-events", label: "Security events", Icon: Shield },
  { to: "/admin/content", label: "Content", Icon: BookOpen },
  { to: "/admin/ai", label: "AI controls", Icon: Bot },
  { to: "/admin/settings", label: "Flags & maintenance", Icon: Flag },
  { to: "/admin/announcements", label: "Announcements", Icon: Megaphone },
  { to: "/admin/feedback", label: "Feedback", Icon: MessageSquareWarning },
  { to: "/admin/admins", label: "Admin accounts", Icon: BarChart3 },
];

export default function AdminShell() {
  const navigate = useNavigate();
  const accessToken = useAdminStore((s) => s.accessToken);
  const email = useAdminStore((s) => s.email);
  const expiresAt = useAdminStore((s) => s.expiresAt);
  const sessionWarning = useAdminStore((s) => s.sessionWarning);
  const setSessionWarning = useAdminStore((s) => s.setSessionWarning);
  const clearAdminSession = useAdminStore((s) => s.clearAdminSession);

  useEffect(() => {
    if (!expiresAt) return undefined;
    const msLeft = expiresAt - Date.now();
    if (msLeft <= 0) {
      clearAdminSession();
      navigate("/admin/login", { replace: true });
      return undefined;
    }
    const warnTimer = msLeft > 60_000
      ? window.setTimeout(() => setSessionWarning(true), msLeft - 60_000)
      : null;
    if (msLeft <= 60_000) setSessionWarning(true);
    const logoutTimer = window.setTimeout(() => {
      clearAdminSession();
      navigate("/admin/login", { replace: true });
    }, msLeft);
    return () => {
      if (warnTimer) window.clearTimeout(warnTimer);
      window.clearTimeout(logoutTimer);
    };
  }, [expiresAt, setSessionWarning, clearAdminSession, navigate]);

  if (!accessToken) {
    return <Navigate to="/admin/login" replace />;
  }

  const handleLogout = async () => {
    try {
      await adminRequest("/admin/auth/logout", { method: "POST" });
    } catch {
      // Clear local in-memory token regardless of network result.
    }
    clearAdminSession();
    navigate("/admin/login", { replace: true });
  };

  return (
    <div data-portal-marker={ADMIN_PORTAL_MARKER} className="min-h-screen bg-page text-ink">
      {/* Desktop-only gate below 1024px */}
      <div className="flex min-h-screen items-center justify-center p-6 lg:hidden">
        <Card module="admin" className="max-w-md p-6 text-center">
          <Monitor className="mx-auto h-10 w-10 text-admin-800" aria-hidden="true" />
          <h1 className="mt-3 text-xl font-semibold text-admin-800">Desktop screen required</h1>
          <p className="mt-2 text-sm text-ink-2">
            The DigiLEx Admin Portal requires a screen width of at least 1024 px.
          </p>
        </Card>
      </div>

      <div className="hidden min-h-screen lg:flex">
        {/* Sidebar */}
        <aside className="sticky top-0 flex h-screen w-[252px] shrink-0 flex-col overflow-y-auto bg-admin-800 px-3 py-4 text-white">
          <div className="flex items-center justify-between gap-2 px-2 pb-4">
            <span className="font-serif text-lg font-medium">DigiLEx</span>
            <Badge module="admin" tone="warn">ADMIN</Badge>
          </div>
          <nav aria-label="Admin modules" className="flex flex-col gap-0.5">
            {NAV_ITEMS.map(({ to, label, Icon, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                className={({ isActive }) =>
                  `focus-admin flex min-h-[40px] items-center gap-2.5 rounded-control px-3 text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-white/15 text-white"
                      : "text-white/75 hover:bg-white/10 hover:text-white"
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span className="truncate">{label}</span>
              </NavLink>
            ))}
          </nav>
        </aside>

        {/* Main area */}
        <div className="flex min-w-0 flex-1 flex-col">
          <div className="bg-admin-warn px-5 py-1 text-xs font-semibold uppercase tracking-widest text-white">
            ADMIN — Metadata only. Document text, chat messages, and case briefs are never accessible.
          </div>
          <header className="sticky top-0 z-20 flex items-center justify-between gap-4 border-b border-line bg-surface px-6 py-2.5">
            <div className="flex items-center gap-2">
              <Badge module="admin" tone="warn">ADMIN</Badge>
              <span className="text-sm font-medium text-ink-2">{email}</span>
            </div>
            <div className="flex items-center gap-2">
              <ThemeToggle module="admin" />
              <Button module="admin" variant="secondary" onClick={handleLogout}>
                <LogOut className="h-4 w-4" aria-hidden="true" />
                Log out
              </Button>
            </div>
          </header>

          {sessionWarning ? (
            <div className="px-6 pt-4">
              <Toast
                module="admin"
                tone="warn"
                message={
                  <span className="inline-flex items-center gap-2">
                    <AlertTriangle className="h-4 w-4" aria-hidden="true" />
                    Your admin session expires in less than 1 minute.
                  </span>
                }
              />
            </div>
          ) : null}

          <main className="flex-1 p-6">
            <Outlet />
          </main>
        </div>
      </div>
    </div>
  );
}
