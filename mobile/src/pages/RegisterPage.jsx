import { Eye, EyeOff, Scale } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import { registerUser } from "../api/auth.js";
import { ApiError } from "../api/client.js";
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
  const [showPassword, setShowPassword] = useState(false);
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
    <main className="enter-rise mx-auto flex min-h-screen w-full max-w-[440px] flex-col justify-between px-5 py-10 sm:py-14">
      <div className="flex flex-col gap-8">
        <header className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <Scale className="h-5 w-5 text-brand-700" strokeWidth={1.6} aria-hidden="true" />
            <span className="font-serif text-xl font-medium text-ink-primary">
              {t("appName")}
            </span>
          </div>
          <LanguageToggle />
        </header>

        <div>
          <h1 className="font-serif text-3xl font-normal tracking-[-0.02em] text-ink-primary">
            {t("auth.registerTitle")}
          </h1>
          <p className="text-muted mt-1.5 text-sm text-ink-secondary">
            {t("auth.registerSubtitle")}
          </p>
        </div>

        <form onSubmit={handleSubmit} noValidate className="ui-card flex flex-col gap-4 p-6">
          {errorInfo ? <ErrorState message={t(errorInfo.key)} code={errorInfo.code} /> : null}

          <div className="flex flex-col gap-1.5">
            <label htmlFor="register-email" className="text-sm font-medium text-ink-primary">
              {t("auth.emailLabel")}
            </label>
            <input
              id="register-email"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder={t("auth.emailPlaceholder")}
              className="ui-input"
            />
          </div>

          <div className="flex flex-col gap-1.5">
            <label htmlFor="register-password" className="text-sm font-medium text-ink-primary">
              {t("auth.passwordLabel")}
            </label>
            <div className="relative">
              <input
                id="register-password"
                type={showPassword ? "text" : "password"}
                autoComplete="new-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder={t("auth.passwordPlaceholder")}
                className="ui-input pr-12"
              />
              <button
                type="button"
                onClick={() => setShowPassword((prev) => !prev)}
                aria-label={showPassword ? t("auth.hidePassword") : t("auth.showPassword")}
                aria-pressed={showPassword}
                className="absolute inset-y-0 right-0 flex min-h-[48px] min-w-[48px] items-center justify-center rounded-r-control text-ink-muted transition-colors hover:text-ink-primary"
              >
                {showPassword ? (
                  <EyeOff className="h-[18px] w-[18px]" strokeWidth={1.5} aria-hidden="true" />
                ) : (
                  <Eye className="h-[18px] w-[18px]" strokeWidth={1.5} aria-hidden="true" />
                )}
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="ui-btn-primary mt-2 min-h-[52px] w-full text-base"
          >
            {submitting ? t("auth.creatingAccount") : t("auth.registerButton")}
          </button>

          <p className="pt-1 text-center text-sm text-ink-secondary">
            {t("auth.haveAccount")}{" "}
            <Link
              to="/login"
              className="inline-flex min-h-[48px] items-center font-medium text-brand-700 underline underline-offset-4"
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
