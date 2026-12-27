import { Eye, EyeOff } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import { registerLawyer } from "../api/auth.js";
import { ApiError } from "../api/client.js";
import BrandLogo from "../components/BrandLogo.jsx";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import ErrorState from "../components/ErrorState.jsx";
import LanguageToggle from "../components/LanguageToggle.jsx";
import ThemeToggle from "../components/ThemeToggle.jsx";
import { Badge, Button, Card, FormField } from "../components/ui/index.js";
import { useAppStore } from "../store/useAppStore.js";

function splitCsv(value) {
  return value
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}

function formatEnrolmentNo(rawValue, prevValue) {
  let cleaned = rawValue
    .toUpperCase()
    .replace(/\s+/g, "/")
    .replace(/[^A-Z0-9/-]/g, "")
    .replace(/\/{2,}/g, "/")
    .slice(0, 64);

  // Never auto-insert while deleting so Backspace can always remove "/".
  if (rawValue.length < prevValue.length) {
    return cleaned;
  }

  // Handle pasted values without slashes (e.g. "AP46538645" -> "AP/4653/8645").
  if (rawValue.length - prevValue.length > 1) {
    if (!cleaned.includes("/") && /^[A-Z]{2}\d/.test(cleaned)) {
      cleaned = `${cleaned.slice(0, 2)}/${cleaned.slice(2)}`;
    }
    const secondSlashPaste = cleaned.match(/^([A-Z]{1,3}\/\d{4})(\d+)$/);
    if (secondSlashPaste) {
      cleaned = `${secondSlashPaste[1]}/${secondSlashPaste[2]}`;
    }
    return cleaned;
  }

  // Auto-insert first "/" right after a 2-letter state code (e.g. "AP" -> "AP/").
  if (prevValue.length === 1 && /^[A-Z]{2}$/.test(cleaned)) {
    return `${cleaned}/`;
  }

  // Auto-insert second "/" right after the first 4 digits (e.g. "AP/4653" -> "AP/4653/").
  if (/^[A-Z]{1,3}\/\d{3}$/.test(prevValue) && /^[A-Z]{1,3}\/\d{4}$/.test(cleaned)) {
    return `${cleaned}/`;
  }

  return cleaned;
}

export default function LawyerRegisterPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const language = useAppStore((state) => state.language);
  const textSize = useAppStore((state) => state.textSize);
  const acceptConsent = useAppStore((state) => state.acceptConsent);
  const setSession = useAppStore((state) => state.setSession);

  const [fullName, setFullName] = useState("");
  const [enrolmentNo, setEnrolmentNo] = useState("");
  const [stateBarCouncil, setStateBarCouncil] = useState("");
  const [practiceAreas, setPracticeAreas] = useState("");
  const [courts, setCourts] = useState("");
  const [languages, setLanguages] = useState("en, te");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [consentChecked, setConsentChecked] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorInfo, setErrorInfo] = useState(null);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setErrorInfo(null);

    if (fullName.trim().length < 2 || !enrolmentNo.trim() || !stateBarCouncil.trim()) {
      setErrorInfo({ key: "lawyer.registerRequiredFields", code: null });
      return;
    }
    if (!email.trim().includes("@")) {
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
      const response = await registerLawyer({
        email: email.trim(),
        password,
        full_name: fullName.trim(),
        enrolment_no: enrolmentNo.trim(),
        state_bar_council: stateBarCouncil.trim(),
        practice_areas: splitCsv(practiceAreas),
        courts: splitCsv(courts),
        languages: splitCsv(languages),
        language,
        text_size: textSize,
      });
      await acceptConsent();
      await setSession(response.user);
      navigate("/lawyer", { replace: true });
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
    <main className="enter-rise mx-auto flex min-h-screen w-full max-w-lg flex-col justify-between px-5 py-10">
      <div className="flex flex-col gap-6">
        <header className="flex items-center justify-between gap-3">
          <Link to="/" className="focus-lawyer rounded-control">
            <BrandLogo size="md" wordmark={t("appName")} />
          </Link>
          <div className="flex items-center gap-2">
            <ThemeToggle module="lawyer" />
            <LanguageToggle />
          </div>
        </header>

        <div>
          <Badge module="lawyer">{t("roles.lawyer")}</Badge>
          <h1 className="mt-2 font-serif text-3xl font-medium text-lawyer-900">
            {t("lawyer.registerTitle")}
          </h1>
          <p className="mt-1.5 text-sm text-ink-2">{t("lawyer.registerSubtitle")}</p>
        </div>

        <Card module="lawyer" className="p-6">
          <form onSubmit={handleSubmit} noValidate className="flex flex-col gap-4">
            {errorInfo ? <ErrorState message={t(errorInfo.key)} code={errorInfo.code} /> : null}

            <FormField id="law-name" label={t("lawyer.fullNameLabel")} module="lawyer" required>
              <input
                id="law-name"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="ui-input"
              />
            </FormField>

            <div className="grid gap-4 sm:grid-cols-2">
              <FormField id="law-enrol" label={t("lawyer.enrolmentLabel")} module="lawyer" required>
                <input
                  id="law-enrol"
                  value={enrolmentNo}
                  onChange={(e) => setEnrolmentNo((prev) => formatEnrolmentNo(e.target.value, prev))}
                  placeholder="AP/23/2021"
                  autoCapitalize="characters"
                  spellCheck={false}
                  className="ui-input"
                />
              </FormField>
              <FormField id="law-bar" label={t("lawyer.barCouncilLabel")} module="lawyer" required>
                <input
                  id="law-bar"
                  value={stateBarCouncil}
                  onChange={(e) => setStateBarCouncil(e.target.value)}
                  className="ui-input"
                />
              </FormField>
            </div>

            <FormField id="law-areas" label={t("lawyer.practiceAreasLabel")} hint={t("lawyer.csvHint")} module="lawyer">
              <input
                id="law-areas"
                value={practiceAreas}
                onChange={(e) => setPracticeAreas(e.target.value)}
                className="ui-input"
              />
            </FormField>

            <div className="grid gap-4 sm:grid-cols-2">
              <FormField id="law-courts" label={t("lawyer.courtsLabel")} hint={t("lawyer.csvHint")} module="lawyer">
                <input
                  id="law-courts"
                  value={courts}
                  onChange={(e) => setCourts(e.target.value)}
                  className="ui-input"
                />
              </FormField>
              <FormField id="law-langs" label={t("lawyer.languagesLabel")} hint={t("lawyer.csvHint")} module="lawyer">
                <input
                  id="law-langs"
                  value={languages}
                  onChange={(e) => setLanguages(e.target.value)}
                  className="ui-input"
                />
              </FormField>
            </div>

            <FormField id="law-email" label={t("auth.emailLabel")} module="lawyer" required>
              <input
                id="law-email"
                type="email"
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="ui-input"
              />
            </FormField>

            <FormField id="law-password" label={t("auth.passwordLabel")} module="lawyer" required>
              <div className="relative">
                <input
                  id="law-password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="new-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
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

            <FormField id="law-confirm-password" label={t("auth.confirmPasswordLabel")} module="lawyer" required>
              <div className="relative">
                <input
                  id="law-confirm-password"
                  type={showConfirmPassword ? "text" : "password"}
                  autoComplete="new-password"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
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
                onChange={(e) => setConsentChecked(e.target.checked)}
                className="mt-1 h-5 w-5 rounded border-line-strong accent-lawyer-700"
              />
              <span>{t("consent.checkboxLabel")}</span>
            </label>

            <Button type="submit" module="lawyer" size="lg" disabled={submitting} className="mt-2 w-full">
              {submitting ? t("auth.creatingAccount") : t("lawyer.registerButton")}
            </Button>

            <p className="text-center text-sm text-ink-2">
              {t("auth.haveAccount")}{" "}
              <Link
                to="/login?next=%2Flawyer%2Fcases"
                className="inline-flex min-h-[48px] items-center font-medium text-lawyer-700 underline underline-offset-4"
              >
                {t("auth.signInLink")}
              </Link>
            </p>
          </form>
        </Card>
      </div>

      <div className="mt-8">
        <DisclaimerBanner />
      </div>
    </main>
  );
}
