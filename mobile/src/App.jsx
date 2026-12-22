import { Network } from "@capacitor/network";
import { useEffect } from "react";
import { BrowserRouter, Navigate, Outlet, Route, Routes } from "react-router-dom";
import { setUnauthorizedListener, setWakingListener } from "./api/client.js";
import BottomNav from "./components/BottomNav.jsx";
import LoadingState from "./components/LoadingState.jsx";
import OfflineBanner from "./components/OfflineBanner.jsx";
import ServerWakingBanner from "./components/ServerWakingBanner.jsx";
import AddDocumentPage from "./pages/AddDocumentPage.jsx";
import AskPage from "./pages/AskPage.jsx";
import ChatPage from "./pages/ChatPage.jsx";
import ClauseReviewPage from "./pages/ClauseReviewPage.jsx";
import ComparePage from "./pages/ComparePage.jsx";
import DeadlinesPage from "./pages/DeadlinesPage.jsx";
import DocumentsPage from "./pages/DocumentsPage.jsx";
import DraftsPage from "./pages/DraftsPage.jsx";
import HomePage from "./pages/HomePage.jsx";
import LearnPage from "./pages/LearnPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import NextStepsPage from "./pages/NextStepsPage.jsx";
import ProcessingPage from "./pages/ProcessingPage.jsx";
import RegisterPage from "./pages/RegisterPage.jsx";
import SettingsPage from "./pages/SettingsPage.jsx";
import SplashConsentPage from "./pages/SplashConsentPage.jsx";
import SummaryPage from "./pages/SummaryPage.jsx";
import TimelinePage from "./pages/TimelinePage.jsx";
import { useAppStore } from "./store/useAppStore.js";

function ProtectedLayout() {
  const isAuthenticated = useAppStore((state) => state.isAuthenticated);
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return (
    <div className="min-h-screen bg-paper pb-24 lg:pb-10 lg:pl-[248px]">
      <main className="enter-rise mx-auto w-full max-w-5xl px-4 py-6 sm:px-6 lg:px-10 lg:py-8">
        <Outlet />
      </main>
      <BottomNav />
    </div>
  );
}

export default function App() {
  const bootstrapped = useAppStore((state) => state.bootstrapped);
  const consentAccepted = useAppStore((state) => state.consentAccepted);
  const isAuthenticated = useAppStore((state) => state.isAuthenticated);
  const bootstrap = useAppStore((state) => state.bootstrap);
  const clearSession = useAppStore((state) => state.clearSession);
  const setOffline = useAppStore((state) => state.setOffline);
  const setServerWaking = useAppStore((state) => state.setServerWaking);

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

  return (
    <BrowserRouter>
      <div className="min-h-screen">
        <OfflineBanner />
        <ServerWakingBanner />
        {!consentAccepted ? (
          <SplashConsentPage />
        ) : (
          <Routes>
            <Route
              path="/login"
              element={isAuthenticated ? <Navigate to="/" replace /> : <LoginPage />}
            />
            <Route
              path="/register"
              element={isAuthenticated ? <Navigate to="/" replace /> : <RegisterPage />}
            />
            <Route element={<ProtectedLayout />}>
              <Route path="/" element={<HomePage />} />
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
            <Route path="*" element={<Navigate to={isAuthenticated ? "/" : "/login"} replace />} />
          </Routes>
        )}
      </div>
    </BrowserRouter>
  );
}
