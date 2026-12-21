import { Scale } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import { ApiError } from "../api/client.js";
import { registerUser } from "../api/auth.js";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import ErrorState from "../components/ErrorState.jsx";
import LanguageToggle from "../components/LanguageToggle.jsx";
import { useAppStore } from "../store/useAppStore.js";

export default function RegisterPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const language = useAppStore((state) => state.language);
  const textSize = useAppStore((state) => state.textSize);
  const setSession = useAppStore((state) => state.setSession);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [errorInfo, setErrorInfo] = useState(null);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setErrorInfo(null);

    const trimmedEmail = email.trim();
    if (!trimmedEmail || !trimmedEmail.includes("@")) {
      setErrorInfo({ key: "auth.invalidEmail", code: null });
      return;
    }
    if (password.length < 8) {
      setErrorInfo({ key: "auth.passwordTooShort", code: null });
      return;
    }

    setSubmitting(true);
    try {
      const response = await registerUser({
        email: trimmedEmail,
        password,
        language,
        text_size: textSize,
      });
      await setSession(response.user);
      navigate("/", { replace: true });
    } catch (error) {
      if (error instanceof ApiError) {
        setErrorInfo({ key: error.i18nKey, code: error.code });
      } else {
        setErrorInfo({ key: "errors.UNKNOWN", code: null });
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-xl flex-col justify-between px-4 py-8">
      <div className="flex flex-col gap-6">
        <header className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="flex items-center gap-3">
            <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-700 text-white shadow-sm">
              <Scale className="h-6 w-6" aria-hidden="true" />
            </span>
            <div>
              <h1 className="text-2xl font-bold text-slate-900">{t("auth.registerTitle")}</h1>
              <p className="text-muted text-sm text-slate-600">{t("auth.registerSubtitle")}</p>
            </div>
          </div>
          <LanguageToggle />
        </header>

        <form
          onSubmit={handleSubmit}
          noValidate
          className="surface-card flex flex-col gap-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
        >
          {errorInfo ? (
            <ErrorState message={t(errorInfo.key)} code={errorInfo.code} />
          ) : null}

          <div className="flex flex-col gap-1.5">
            <label htmlFor="register-email" className="text-sm font-semibold text-slate-800">
              {t("auth.emailLabel")}
            </label>
            <input
              id="register-email"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder={t("auth.emailPlaceholder")}
              className="min-h-[48px] w-full rounded-xl border border-slate-300 bg-white px-4 text-base text-slate-900 focus:border-brand-700 focus:outline-none focus:ring-2 focus:ring-brand-200"
            />
          </div>

          <div className="flex flex-col gap-1.5">
            <label htmlFor="register-password" className="text-sm font-semibold text-slate-800">
              {t("auth.passwordLabel")}
            </label>
            <input
              id="register-password"
              type="password"
              autoComplete="new-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder={t("auth.passwordPlaceholder")}
              className="min-h-[48px] w-full rounded-xl border border-slate-300 bg-white px-4 text-base text-slate-900 focus:border-brand-700 focus:outline-none focus:ring-2 focus:ring-brand-200"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="btn-primary mt-2 min-h-[52px] w-full rounded-xl bg-brand-700 px-5 py-3 text-base font-semibold text-white shadow-sm transition-colors hover:bg-brand-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {submitting ? t("auth.creatingAccount") : t("auth.registerButton")}
          </button>

          <p className="text-center text-sm text-slate-700">
            {t("auth.haveAccount")}{" "}
            <Link
              to="/login"
              className="inline-flex min-h-[48px] items-center font-semibold text-brand-700 underline underline-offset-2"
            >
              {t("auth.signInLink")}
            </Link>
          </p>
        </form>
      </div>

      <div className="mt-8">
        <DisclaimerBanner />
      </div>
    </main>
  );
}
