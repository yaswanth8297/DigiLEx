import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { getApiBaseUrl } from "../api/config.js";
import { checkBackendHealth } from "../api/health.js";
import LanguageToggle from "../components/LanguageToggle.jsx";
import StatusCard from "../components/StatusCard.jsx";

export default function HealthPage() {
  const { t } = useTranslation();
  const [status, setStatus] = useState("loading");
  const [baseUrl, setBaseUrl] = useState(() => getApiBaseUrl().url);
  const [healthData, setHealthData] = useState(null);
  const [errorKey, setErrorKey] = useState(null);
  const [errorCode, setErrorCode] = useState(null);
  const [attempt, setAttempt] = useState(0);

  const handleRetry = useCallback(() => {
    setAttempt((current) => current + 1);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    let active = true;

    setStatus("loading");
    setHealthData(null);
    setErrorKey(null);
    setErrorCode(null);

    checkBackendHealth({
      signal: controller.signal,
      onWaking: () => {
        if (active) {
          setStatus("waking");
        }
      },
    })
      .then((result) => {
        if (!active) {
          return;
        }
        setBaseUrl(result.baseUrl);
        setStatus(result.state);
        setHealthData(result.data ?? null);
        setErrorKey(result.errorKey ?? null);
        setErrorCode(result.errorCode ?? null);
      })
      .catch((error) => {
        if (!active) {
          return;
        }
        if (error instanceof DOMException && error.name === "AbortError") {
          return;
        }
        setStatus("error");
      });

    return () => {
      active = false;
      controller.abort();
    };
  }, [attempt]);

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-xl flex-col justify-between px-4 py-8 sm:px-6">
      <div className="flex flex-col gap-6">
        <header className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <p className="text-sm font-semibold uppercase tracking-wide text-brand-700">
              {t("health.title")}
            </p>
            <h1 className="mt-1 text-3xl font-bold tracking-tight text-slate-900">
              {t("appName")}
            </h1>
            <p className="mt-1 text-base text-slate-600">{t("tagline")}</p>
          </div>
          <LanguageToggle />
        </header>

        <StatusCard
          status={status}
          baseUrl={baseUrl}
          healthData={healthData}
          errorKey={errorKey}
          errorCode={errorCode}
          onRetry={handleRetry}
        />
      </div>

      <footer className="mt-8 border-t border-slate-200 pt-4 text-center text-sm text-slate-600">
        {t("health.disclaimer")}
      </footer>
    </main>
  );
}
