import { Route, Routes } from "react-router-dom";
import AdminAccountsPage from "./AdminAccountsPage.jsx";
import AdminAiPage from "./AdminAiPage.jsx";
import AdminAnnouncementsPage from "./AdminAnnouncementsPage.jsx";
import AdminContentPage from "./AdminContentPage.jsx";
import AdminDashboardPage from "./AdminDashboardPage.jsx";
import AdminFeedbackPage from "./AdminFeedbackPage.jsx";
import AdminLawyersPage from "./AdminLawyersPage.jsx";
import AdminLoginPage from "./AdminLoginPage.jsx";
import AdminLogTablePage from "./AdminLogTablePage.jsx";
import AdminSettingsPage from "./AdminSettingsPage.jsx";
import AdminShell from "./AdminShell.jsx";
import AdminUsersPage from "./AdminUsersPage.jsx";

export default function AdminRoutes() {
  return (
    <Routes>
      <Route path="login" element={<AdminLoginPage />} />
      <Route element={<AdminShell />}>
        <Route index element={<AdminDashboardPage />} />
        <Route path="users" element={<AdminUsersPage />} />
        <Route path="lawyers" element={<AdminLawyersPage />} />
        <Route path="audit-logs" element={<AdminLogTablePage logKind="audit" />} />
        <Route path="logs/requests" element={<AdminLogTablePage logKind="requests" />} />
        <Route path="logs/errors" element={<AdminLogTablePage logKind="errors" />} />
        <Route path="logs/llm" element={<AdminLogTablePage logKind="llm" />} />
        <Route path="security-events" element={<AdminLogTablePage logKind="security" />} />
        <Route path="content" element={<AdminContentPage />} />
        <Route path="ai" element={<AdminAiPage />} />
        <Route path="settings" element={<AdminSettingsPage />} />
        <Route path="announcements" element={<AdminAnnouncementsPage />} />
        <Route path="feedback" element={<AdminFeedbackPage />} />
        <Route path="admins" element={<AdminAccountsPage />} />
      </Route>
    </Routes>
  );
}
