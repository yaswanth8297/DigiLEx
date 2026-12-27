import { CheckCircle2, Eye, EyeOff } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { confirmPasswordReset, requestPasswordReset } from "../api/auth.js";
import { ApiError } from "../api/client.js";
import BrandLogo from "../components/BrandLogo.jsx";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import ErrorState from "../components/ErrorState.jsx";
import LanguageToggle from "../components/LanguageToggle.jsx";
import ThemeToggle from "../components/ThemeToggle.jsx";
import { Button, Card, FormField } from "../components/ui/index.js";

export default function ForgotPasswordPage() {
  const { t } = useTranslation();

  const [step, setStep] = useState("request"); // "request" | "verify" | "done"
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [notice, setNotice] = useState("");
  const [errorInfo, setErrorInfo] = useState(null);

  const handleRequestCode = async (event) => {
    event?.preventDefault();
    setErrorInfo(null);
    setNotice("");

    const trimmedEmail = email.trim();
    if (!trimmedEmail || !trimmedEmail.includes("@")) {
      setErrorInfo({ key: "auth.invalidEmail", code: null });
      return;
    }

    setSubmitting(true);
    try {
      await requestPasswordReset({ email: trimmedEmail });
      setNotice(t("auth.resetCodeSentNotice"));
      setStep("verify");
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

  const handleResetPassword = async (event) => {
    event.preventDefault();
    setErrorInfo(null);

    const trimmedEmail = email.trim();
    const trimmedCode = code.trim();
    if (!trimmedEmail || !trimmedEmail.includes("@")) {
      setErrorInfo({ key: "auth.invalidEmail", code: null });
      return;
    }
    if (!/^\d{6}$/.test(trimmedCode)) {
      setErrorInfo({ key: "auth.resetCodeInvalid", code: null });
      return;
    }
    if (newPassword.length < 8) {
      setErrorInfo({ key: "auth.passwordTooShort", code: null });
      return;
    }
    if (newPassword !== confirmPassword) {
      setErrorInfo({ key: "auth.passwordsDoNotMatch", code: null });
      return;
    }

    setSubmitting(true);
    try {
      await confirmPasswordReset({
        email: trimmedEmail,
        code: trimmedCode,
        new_password: newPassword,
      });
      setStep("done");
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
            {step === "done" ? t("auth.resetSuccessTitle") : t("auth.forgotTitle")}
          </h1>
          <p className="mt-1.5 text-sm text-ink-2">
            {step === "done" ? t("auth.resetSuccessBody") : t("auth.forgotSubtitle")}
          </p>
        </div>

        <Card module="citizen" className="p-6">
          {step === "request" ? (
            <form onSubmit={handleRequestCode} noValidate className="flex flex-col gap-4">
              {errorInfo ? <ErrorState message={t(errorInfo.key)} code={errorInfo.code} /> : null}

              <FormField id="forgot-email" label={t("auth.emailLabel")} required>
                <input
                  id="forgot-email"
                  type="email"
                  autoComplete="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder={t("auth.emailPlaceholder")}
                  className="ui-input"
                />
              </FormField>

              <Button
                type="submit"
                module="citizen"
                size="lg"
                disabled={submitting}
                className="mt-2 w-full"
              >
                {submitting ? t("auth.sendingResetCode") : t("auth.sendResetCodeButton")}
              </Button>

              <p className="pt-1 text-center text-sm text-ink-2">
                <Link
                  to="/login"
                  className="inline-flex min-h-[48px] items-center font-medium text-citizen-600 underline underline-offset-4"
                >
                  {t("auth.backToSignIn")}
                </Link>
              </p>
            </form>
          ) : null}

          {step === "verify" ? (
            <form onSubmit={handleResetPassword} noValidate className="flex flex-col gap-4">
              {notice ? (
                <div
                  role="status"
                  className="rounded-control border border-citizen-600/30 bg-citizen-50 p-3 text-sm text-ink"
                >
                  {notice}
                </div>
              ) : null}
              {errorInfo ? <ErrorState message={t(errorInfo.key)} code={errorInfo.code} /> : null}

              <FormField id="reset-email" label={t("auth.emailLabel")} required>
                <input
                  id="reset-email"
                  type="email"
                  autoComplete="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder={t("auth.emailPlaceholder")}
                  className="ui-input"
                />
              </FormField>

              <FormField id="reset-code" label={t("auth.resetCodeLabel")} required>
                <input
                  id="reset-code"
                  type="text"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  maxLength={6}
                  value={code}
                  onChange={(event) => setCode(event.target.value.replace(/\D/g, "").slice(0, 6))}
                  placeholder={t("auth.resetCodePlaceholder")}
                  className="ui-input tracking-widest"
                />
              </FormField>

              <FormField id="reset-new-password" label={t("auth.newPasswordLabel")} required>
                <div className="relative">
                  <input
                    id="reset-new-password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="new-password"
                    value={newPassword}
                    onChange={(event) => setNewPassword(event.target.value)}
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

              <FormField
                id="reset-confirm-password"
                label={t("auth.confirmPasswordLabel")}
                required
              >
                <div className="relative">
                  <input
                    id="reset-confirm-password"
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

              <Button
                type="submit"
                module="citizen"
                size="lg"
                disabled={submitting}
                className="mt-2 w-full"
              >
                {submitting ? t("auth.resettingPassword") : t("auth.resetPasswordButton")}
              </Button>

              <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-sm">
                <button
                  type="button"
                  disabled={submitting}
                  onClick={handleRequestCode}
                  className="inline-flex min-h-[48px] items-center font-medium text-ink-2 underline underline-offset-4 hover:text-ink"
                >
                  {t("auth.resendCodeButton")}
                </button>
                <Link
                  to="/login"
                  className="inline-flex min-h-[48px] items-center font-medium text-citizen-600 underline underline-offset-4"
                >
                  {t("auth.backToSignIn")}
                </Link>
              </div>
            </form>
          ) : null}

          {step === "done" ? (
            <div className="flex flex-col items-center gap-4 text-center">
              <CheckCircle2 className="h-10 w-10 text-risk-green" strokeWidth={1.75} aria-hidden="true" />
              <p className="text-sm text-ink-2">{t("auth.resetSuccessBody")}</p>
              <Link to="/login" className="w-full">
                <Button module="citizen" size="lg" className="w-full">
                  {t("auth.backToSignIn")}
                </Button>
              </Link>
            </div>
          ) : null}
        </Card>
      </div>

      <div className="mt-8">
        <DisclaimerBanner />
      </div>
    </main>
  );
}
