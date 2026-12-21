import { Scale, ShieldCheck } from "lucide-react";
import { useTranslation } from "react-i18next";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";
import LanguageToggle from "../components/LanguageToggle.jsx";
import { useAppStore } from "../store/useAppStore.js";

export default function SplashConsentPage() {
  const { t } = useTranslation();
  const acceptConsent = useAppStore((state) => state.acceptConsent);

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-xl flex-col justify-between px-4 py-8">
      <div className="flex flex-col gap-6">
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-700 text-white shadow-sm">
              <Scale className="h-6 w-6" aria-hidden="true" />
            </span>
            <div>
              <p className="text-sm font-semibold uppercase tracking-wide text-brand-700">
                {t("consent.eyebrow")}
              </p>
              <h1 className="text-2xl font-bold text-slate-900">{t("appName")}</h1>
            </div>
          </div>
        </div>

        <div>
          <p className="text-lg font-semibold leading-snug text-slate-900">
            {t("consent.title")}
          </p>
          <p className="mt-2 text-sm font-medium text-slate-700">{t("consent.chooseLanguage")}</p>
          <div className="mt-2">
            <LanguageToggle />
          </div>
        </div>

        <section className="surface-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center gap-2 text-brand-800">
            <ShieldCheck className="h-5 w-5 shrink-0" aria-hidden="true" />
            <h2 className="text-base font-semibold">{t("consent.privacyHeading")}</h2>
          </div>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-base leading-relaxed text-slate-700">
            <li>{t("consent.privacyPoint1")}</li>
            <li>{t("consent.privacyPoint2")}</li>
            <li>{t("consent.privacyPoint3")}</li>
          </ul>
        </section>

        <DisclaimerBanner />
      </div>

      <div className="mt-8">
        <button
          type="button"
          onClick={acceptConsent}
          className="btn-primary min-h-[52px] w-full rounded-xl bg-brand-700 px-6 py-3 text-base font-semibold text-white shadow-sm transition-colors hover:bg-brand-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-700"
        >
          {t("consent.agreeButton")}
        </button>
      </div>
    </main>
  );
}
