import { App as CapacitorApp } from "@capacitor/app";
import { Capacitor } from "@capacitor/core";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { useLocation, useNavigate } from "react-router-dom";
import { useAppStore } from "../store/useAppStore.js";
import { getRoleHome } from "../utils/navigation.js";

const EXIT_WINDOW_MS = 2000;

/**
 * Native Android back-button handler:
 * - Navigates back within the app (falling back to the role home dashboard when history is empty).
 * - On the home dashboard (or public root when signed out), shows a "Press back again to exit"
 *   popup and exits only if Back is pressed a second time within 2 seconds.
 */
export default function BackButtonHandler() {
  const { t } = useTranslation();
  const location = useLocation();
  const navigate = useNavigate();
  const isAuthenticated = useAppStore((state) => state.isAuthenticated);
  const user = useAppStore((state) => state.user);

  const roleHome = isAuthenticated ? getRoleHome(user?.role) : "/";

  const [showExitPrompt, setShowExitPrompt] = useState(false);
  const exitArmedRef = useRef(false);
  const exitTimerRef = useRef(null);
  const stateRef = useRef({ pathname: location.pathname, roleHome, navigate });

  useEffect(() => {
    stateRef.current = { pathname: location.pathname, roleHome, navigate };
    if (location.pathname !== roleHome && exitArmedRef.current) {
      exitArmedRef.current = false;
      setShowExitPrompt(false);
      if (exitTimerRef.current) {
        window.clearTimeout(exitTimerRef.current);
        exitTimerRef.current = null;
      }
    }
  }, [location.pathname, roleHome, navigate]);

  useEffect(() => {
    if (!Capacitor.isNativePlatform()) {
      return undefined;
    }

    let listenerHandle = null;
    let cancelled = false;

    const handleBack = () => {
      const { pathname, roleHome: home, navigate: nav } = stateRef.current;

      // Not on the home dashboard yet: go back in history, or jump straight to home dashboard.
      if (pathname !== home) {
        const historyIdx =
          typeof window !== "undefined" && window.history?.state
            ? Number(window.history.state.idx ?? 0)
            : 0;
        if (historyIdx > 0) {
          nav(-1);
        } else {
          nav(home, { replace: true });
        }
        return;
      }

      // Already on home dashboard: require a second Back press within EXIT_WINDOW_MS to exit.
      if (exitArmedRef.current) {
        if (exitTimerRef.current) {
          window.clearTimeout(exitTimerRef.current);
          exitTimerRef.current = null;
        }
        exitArmedRef.current = false;
        setShowExitPrompt(false);
        CapacitorApp.exitApp();
        return;
      }

      exitArmedRef.current = true;
      setShowExitPrompt(true);
      exitTimerRef.current = window.setTimeout(() => {
        exitArmedRef.current = false;
        setShowExitPrompt(false);
        exitTimerRef.current = null;
      }, EXIT_WINDOW_MS);
    };

    CapacitorApp.addListener("backButton", handleBack)
      .then((handle) => {
        if (cancelled) {
          handle.remove();
        } else {
          listenerHandle = handle;
        }
      })
      .catch(() => {
        // Ignore if native App plugin is unavailable.
      });

    return () => {
      cancelled = true;
      listenerHandle?.remove();
      if (exitTimerRef.current) {
        window.clearTimeout(exitTimerRef.current);
        exitTimerRef.current = null;
      }
    };
  }, []);

  if (!showExitPrompt) {
    return null;
  }

  return (
    <div
      role="status"
      aria-live="polite"
      className="pointer-events-none fixed inset-x-0 bottom-24 z-50 flex justify-center px-4 lg:bottom-8"
    >
      <div className="enter-rise max-w-sm rounded-pill border border-line bg-ink px-5 py-3 text-center text-sm font-medium text-page shadow-float">
        {t("common.pressBackToExit")}
      </div>
    </div>
  );
}
