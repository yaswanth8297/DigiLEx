import { Network } from "@capacitor/network";
import { Suspense, lazy, useEffect } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { setUnauthorizedListener, setWakingListener } from "./api/client.js";
import BackButtonHandler from "./components/BackButtonHandler.jsx";
import LoadingState from "./components/LoadingState.jsx";
import OfflineBanner from "./components/OfflineBanner.jsx";
import ServerWakingBanner from "./components/ServerWakingBanner.jsx";
import CitizenLayout from "./layouts/CitizenLayout.jsx";
import PublicLayout from "./layouts/PublicLayout.jsx";
import RequireRole from "./layouts/RequireRole.jsx";
import AddDocumentPage from "./pages/AddDocumentPage.jsx";

const ENABLE_ADMIN = import.meta.env.VITE_ENABLE_ADMIN === "true";
const AdminRoutes = ENABLE_ADMIN ? lazy(() => import("./admin/AdminRoutes.jsx")) : null;

// Lazy-load the lawyer module so visitors & citizens don't download it on initial load (R13).
const LawyerLayout = lazy(() => import("./layouts/LawyerLayout.jsx"));
const LawyerDashboardPage = lazy(() => import("./pages/LawyerDashboardPage.jsx"));
const LawyerCasesPage = lazy(() => import("./pages/LawyerCasesPage.jsx"));
const LawyerCaseDetailPage = lazy(() => import("./pages/LawyerCaseDetailPage.jsx"));
const LawyerCalendarPage = lazy(() => import("./pages/LawyerCalendarPage.jsx"));
const LawyerLawSearchPage = lazy(() => import("./pages/LawyerLawSearchPage.jsx"));
import AskPage from "./pages/AskPage.jsx";
import ChatPage from "./pages/ChatPage.jsx";
import ClauseReviewPage from "./pages/ClauseReviewPage.jsx";
import ComparePage from "./pages/ComparePage.jsx";
import DeadlinesPage from "./pages/DeadlinesPage.jsx";
import DevStylePage from "./pages/DevStylePage.jsx";
import DocumentsPage from "./pages/DocumentsPage.jsx";
import DraftsPage from "./pages/DraftsPage.jsx";
import ForLawyersPage from "./pages/ForLawyersPage.jsx";
import ForgotPasswordPage from "./pages/ForgotPasswordPage.jsx";
import HomePage from "./pages/HomePage.jsx";
import LawyerRegisterPage from "./pages/LawyerRegisterPage.jsx";
import LearnPage from "./pages/LearnPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import NextStepsPage from "./pages/NextStepsPage.jsx";
import PrivacyPage from "./pages/PrivacyPage.jsx";
import ProcessingPage from "./pages/ProcessingPage.jsx";
import PublicGlossaryPage from "./pages/PublicGlossaryPage.jsx";
import PublicHomePage from "./pages/PublicHomePage.jsx";
import PublicLegalAidPage from "./pages/PublicLegalAidPage.jsx";
import RegisterPage from "./pages/RegisterPage.jsx";
import SettingsPage from "./pages/SettingsPage.jsx";
import SummaryPage from "./pages/SummaryPage.jsx";
import TermsPage from "./pages/TermsPage.jsx";
import TimelinePage from "./pages/TimelinePage.jsx";
import { useAppStore } from "./store/useAppStore.js";
import { getRoleHome } from "./utils/navigation.js";

export default function App() {
  const bootstrapped = useAppStore((state) => state.bootstrapped);
  const isAuthenticated = useAppStore((state) => state.isAuthenticated);
  const user = useAppStore((state) => state.user);
  const language = useAppStore((state) => state.language);
  const bootstrap = useAppStore((state) => state.bootstrap);
  const clearSession = useAppStore((state) => state.clearSession);
  const setOffline = useAppStore((state) => state.setOffline);
  const setServerWaking = useAppStore((state) => state.setServerWaking);

  useEffect(() => {
    if (typeof document !== "undefined") {
      document.documentElement.lang = language === "te" ? "te" : "en";
    }
  }, [language]);

  useEffect(() => {
    bootstrap();
    setWakingListener((waking) => setServerWaking(waking));
    setUnauthorizedListener(() => clearSession());

    let networkListener = null;
    Network.getStatus()
      .then((status) => setOffline(!status.connected))
      .catch(() => {
        setOffline(typeof navigator !== "undefined" ? navigator.onLine === false : false);
      });
    Network.addListener("networkStatusChange", (status) => {
      setOffline(!status.connected);
    })
      .then((handle) => {
        networkListener = handle;
      })
      .catch(() => {
        // Fallback to browser online/offline events below.
      });

    const handleOnline = () => setOffline(false);
    const handleOffline = () => setOffline(true);
    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);

    return () => {
      setWakingListener(null);
      setUnauthorizedListener(null);
      networkListener?.remove();
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("offline", handleOffline);
    };
  }, [bootstrap, clearSession, setOffline, setServerWaking]);

  if (!bootstrapped) {
    return (
      <main className="mx-auto flex min-h-screen w-full max-w-xl items-center justify-center px-4">
        <LoadingState />
      </main>
    );
  }

  const roleHome = isAuthenticated ? getRoleHome(user?.role) : "/";

  return (
    <BrowserRouter>
      <BackButtonHandler />
      <div className="min-h-screen bg-page text-ink">
        <OfflineBanner />
        <ServerWakingBanner />
        <Routes>
          {/* Public website routes (no consent blocker) */}
          <Route element={<PublicLayout />}>
            <Route path="/" element={<PublicHomePage />} />
            <Route path="/for-lawyers" element={<ForLawyersPage />} />
            <Route path="/legal-aid" element={<PublicLegalAidPage />} />
            <Route path="/glossary" element={<PublicGlossaryPage />} />
            <Route path="/privacy" element={<PrivacyPage />} />
            <Route path="/terms" element={<TermsPage />} />
          </Route>

          {/* Auth routes */}
          <Route
            path="/login"
            element={isAuthenticated ? <Navigate to={roleHome} replace /> : <LoginPage />}
          />
          <Route
            path="/forgot-password"
            element={isAuthenticated ? <Navigate to={roleHome} replace /> : <ForgotPasswordPage />}
          />
          <Route
            path="/register"
            element={isAuthenticated ? <Navigate to={roleHome} replace /> : <RegisterPage />}
          />
          <Route
            path="/lawyer/register"
            element={isAuthenticated ? <Navigate to={roleHome} replace /> : <LawyerRegisterPage />}
          />

          {/* Citizen & lawyer shared citizen routes */}
          <Route
            element={
              <RequireRole allowedRoles={["citizen", "lawyer"]}>
                <CitizenLayout />
              </RequireRole>
            }
          >
            <Route path="/dashboard" element={<HomePage />} />
            <Route path="/documents" element={<DocumentsPage />} />
            <Route path="/documents/add" element={<AddDocumentPage />} />
            <Route path="/documents/:documentId/processing" element={<ProcessingPage />} />
            <Route path="/documents/:documentId/summary" element={<SummaryPage />} />
            <Route path="/documents/:documentId/clauses" element={<ClauseReviewPage />} />
            <Route path="/documents/:documentId/chat" element={<ChatPage />} />
            <Route path="/deadlines" element={<DeadlinesPage />} />
            <Route path="/next-steps" element={<NextStepsPage />} />
            <Route path="/drafts" element={<DraftsPage />} />
            <Route path="/compare" element={<ComparePage />} />
            <Route path="/timeline" element={<TimelinePage />} />
            <Route path="/cases/:caseId/timeline" element={<TimelinePage />} />
            <Route path="/ask" element={<AskPage />} />
            <Route path="/learn" element={<LearnPage />} />
            <Route path="/settings" element={<SettingsPage />} />
          </Route>

          {/* Lawyer routes (lazy-loaded; verification enforced inside LawyerLayout) */}
          <Route
            path="/lawyer"
            element={
              <RequireRole allowedRoles={["lawyer"]}>
                <Suspense fallback={<LoadingState />}>
                  <LawyerLayout />
                </Suspense>
              </RequireRole>
            }
          >
            <Route
              index
              element={
                <Suspense fallback={<LoadingState />}>
                  <LawyerDashboardPage />
                </Suspense>
              }
            />
            <Route
              path="cases"
              element={
                <Suspense fallback={<LoadingState />}>
                  <LawyerCasesPage />
                </Suspense>
              }
            />
            <Route
              path="cases/:caseId"
              element={
                <Suspense fallback={<LoadingState />}>
                  <LawyerCaseDetailPage />
                </Suspense>
              }
            />
            <Route
              path="calendar"
              element={
                <Suspense fallback={<LoadingState />}>
                  <LawyerCalendarPage />
                </Suspense>
              }
            />
            <Route
              path="search"
              element={
                <Suspense fallback={<LoadingState />}>
                  <LawyerLawSearchPage />
                </Suspense>
              }
            />
          </Route>

          {/* Admin portal (web-only, lazy-loaded ONLY when VITE_ENABLE_ADMIN=true) */}
          {ENABLE_ADMIN && AdminRoutes ? (
            <Route
              path="/admin/*"
              element={
                <Suspense fallback={<LoadingState />}>
                  <AdminRoutes />
                </Suspense>
              }
            />
          ) : null}

          {/* Dev-only design system preview */}
          {import.meta.env.DEV ? <Route path="/dev/style" element={<DevStylePage />} /> : null}

          <Route path="*" element={<Navigate to={roleHome} replace />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}
