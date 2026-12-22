import { Scale, ShieldCheck } from "lucide-react";
import { useTranslation } from "react-i18next";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import LanguageToggle from "../components/LanguageToggle.jsx";
import { useAppStore } from "../store/useAppStore.js";

export default function SplashConsentPage() {
  const { t } = useTranslation();
  const acceptConsent = useAppStore((state) => state.acceptConsent);

  return (
    <main className="enter-rise mx-auto flex min-h-screen w-full max-w-lg flex-col justify-between bg-paper px-5 py-10 sm:py-14">
      <div className="flex flex-col gap-8">
        <header className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <Scale className="h-6 w-6 text-brand-700" strokeWidth={1.6} aria-hidden="true" />
            <span className="font-serif text-2xl font-medium tracking-tight text-ink-primary">
              {t("appName")}
            </span>
          </div>
          <LanguageToggle />
        </header>

        <div className="flex flex-col gap-3">
          <p className="text-sm font-medium text-ink-muted">{t("consent.eyebrow")}</p>
          <h1 className="font-serif text-4xl font-normal leading-[1.12] tracking-[-0.02em] text-ink-primary sm:text-[42px]">
            {t("consent.title")}
          </h1>
          <p className="max-w-md text-base leading-relaxed text-ink-secondary">
            {t("tagline")}
          </p>
        </div>

        <section className="ui-card p-6">
          <div className="flex items-center gap-2 text-ink-primary">
            <ShieldCheck className="h-[18px] w-[18px] shrink-0 text-brand-700" strokeWidth={1.5} aria-hidden="true" />
            <h2 className="text-sm font-semibold">{t("consent.privacyHeading")}</h2>
          </div>
          <ul className="mt-4 space-y-3 text-sm leading-relaxed text-ink-secondary">
            <li className="legal-margin">{t("consent.privacyPoint1")}</li>
            <li className="legal-margin">{t("consent.privacyPoint2")}</li>
            <li className="legal-margin">{t("consent.privacyPoint3")}</li>
          </ul>
        </section>

        <DisclaimerBanner />
      </div>

      <div className="mt-8">
        <button type="button" onClick={acceptConsent} className="ui-btn-primary min-h-[52px] w-full text-base">
          {t("consent.agreeButton")}
        </button>
      </div>
    </main>
  );
}
