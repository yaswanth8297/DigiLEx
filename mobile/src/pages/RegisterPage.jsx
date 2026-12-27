import { Eye, EyeOff } from "lucide-react";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { registerUser } from "../api/auth.js";
import { ApiError } from "../api/client.js";
import BrandLogo from "../components/BrandLogo.jsx";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import ErrorState from "../components/ErrorState.jsx";
import LanguageToggle from "../components/LanguageToggle.jsx";
import ThemeToggle from "../components/ThemeToggle.jsx";
import { Button, Card, FormField } from "../components/ui/index.js";
import { useAppStore } from "../store/useAppStore.js";
import { getRoleHome, validateNextPath } from "../utils/navigation.js";

export default function RegisterPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const language = useAppStore((state) => state.language);
  const textSize = useAppStore((state) => state.textSize);
  const setSession = useAppStore((state) => state.setSession);
  const acceptConsent = useAppStore((state) => state.acceptConsent);
  const pendingNext = useAppStore((state) => state.pendingNext);
  const setPendingNext = useAppStore((state) => state.setPendingNext);
  const clearPendingNext = useAppStore((state) => state.clearPendingNext);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [consentChecked, setConsentChecked] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorInfo, setErrorInfo] = useState(null);

  const rawNext = searchParams.get("next");
  useEffect(() => {
    if (rawNext) {
      setPendingNext(rawNext);
    }
  }, [rawNext, setPendingNext]);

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
    if (password !== confirmPassword) {
      setErrorInfo({ key: "auth.passwordsDoNotMatch", code: null });
      return;
    }
    if (!consentChecked) {
      setErrorInfo({ key: "auth.consentRequired", code: null });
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
      await acceptConsent();
      await setSession(response.user);
      const target = validateNextPath(rawNext) || pendingNext;
      clearPendingNext();
      navigate(target || getRoleHome(response.user?.role), { replace: true });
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

  const loginHref = rawNext ? `/login?next=${encodeURIComponent(rawNext)}` : "/login";

  return (
    <main className="enter-rise mx-auto flex min-h-screen w-full max-w-[440px] flex-col justify-between px-5 py-10 sm:py-14">
      <div className="flex flex-col gap-8">
        <header className="flex items-center justify-between gap-3">
          <Link to="/" className="focus-citizen rounded-control">
            <BrandLogo size="md" wordmark={t("appName")} />
          </Link>
          <div className="flex items-center gap-2">
            <ThemeToggle module="citizen" />
            <LanguageToggle />
          </div>
        </header>

        <div>
          <h1 className="font-serif text-3xl font-medium text-ink">
            {t("auth.registerTitle")}
          </h1>
          <p className="mt-1.5 text-sm text-ink-2">{t("auth.registerSubtitle")}</p>
        </div>

        <Card module="citizen" className="p-6">
          <form onSubmit={handleSubmit} noValidate className="flex flex-col gap-4">
            {errorInfo ? <ErrorState message={t(errorInfo.key)} code={errorInfo.code} /> : null}

            <FormField id="register-email" label={t("auth.emailLabel")} required>
              <input
                id="register-email"
                type="email"
                autoComplete="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder={t("auth.emailPlaceholder")}
                className="ui-input"
              />
            </FormField>

            <FormField id="register-password" label={t("auth.passwordLabel")} required>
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
                  className="absolute inset-y-0 right-0 flex min-h-[48px] min-w-[48px] items-center justify-center rounded-r-control text-ink-3 hover:text-ink"
                >
                  {showPassword ? (
                    <EyeOff className="h-[18px] w-[18px]" strokeWidth={1.5} aria-hidden="true" />
                  ) : (
                    <Eye className="h-[18px] w-[18px]" strokeWidth={1.5} aria-hidden="true" />
                  )}
                </button>
              </div>
            </FormField>

            <FormField id="register-confirm-password" label={t("auth.confirmPasswordLabel")} required>
              <div className="relative">
                <input
                  id="register-confirm-password"
                  type={showConfirmPassword ? "text" : "password"}
                  autoComplete="new-password"
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  placeholder={t("auth.confirmPasswordPlaceholder")}
                  className="ui-input pr-12"
                />
                <button
                  type="button"
                  onClick={() => setShowConfirmPassword((prev) => !prev)}
                  aria-label={
                    showConfirmPassword
                      ? t("auth.hideConfirmPassword")
                      : t("auth.showConfirmPassword")
                  }
                  aria-pressed={showConfirmPassword}
                  className="absolute inset-y-0 right-0 flex min-h-[48px] min-w-[48px] items-center justify-center rounded-r-control text-ink-3 hover:text-ink"
                >
                  {showConfirmPassword ? (
                    <EyeOff className="h-[18px] w-[18px]" strokeWidth={1.5} aria-hidden="true" />
                  ) : (
                    <Eye className="h-[18px] w-[18px]" strokeWidth={1.5} aria-hidden="true" />
                  )}
                </button>
              </div>
            </FormField>

            <label className="flex min-h-[48px] cursor-pointer items-start gap-3 rounded-control border border-line bg-sunken/50 p-3 text-sm text-ink">
              <input
                type="checkbox"
                checked={consentChecked}
                onChange={(event) => setConsentChecked(event.target.checked)}
                className="mt-1 h-5 w-5 rounded border-line-strong accent-citizen-600"
              />
              <span>{t("consent.checkboxLabel")}</span>
            </label>

            <Button type="submit" module="citizen" size="lg" disabled={submitting} className="mt-2 w-full">
              {submitting ? t("auth.creatingAccount") : t("auth.registerButton")}
            </Button>

            <p className="text-center text-sm text-ink-2">
              {t("auth.haveAccount")}{" "}
              <Link
                to={loginHref}
                className="inline-flex min-h-[48px] items-center font-medium text-citizen-600 underline underline-offset-4"
              >
                {t("auth.signInLink")}
              </Link>
            </p>

            <div className="border-t border-line pt-3">
              <Link
                to="/lawyer/register"
                className="focus-lawyer inline-flex min-h-[52px] w-full items-center justify-center rounded-control border border-lawyer-700/40 bg-lawyer-50 px-6 text-base font-medium text-lawyer-900 transition-colors duration-150 hover:bg-lawyer-100"
              >
                {t("public.lawyers.registerButton")}
              </Link>
            </div>
          </form>
        </Card>
      </div>

      <div className="mt-8">
        <DisclaimerBanner />
      </div>
    </main>
  );
}
