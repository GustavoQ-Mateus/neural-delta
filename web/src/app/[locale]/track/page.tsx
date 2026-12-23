import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { hasLocale, NextIntlClientProvider } from "next-intl";
import { getMessages, getTranslations, setRequestLocale } from "next-intl/server";
import { routing } from "../../../i18n/routing";
import { TrackViewer } from "../../../track/ui/track-viewer";

type LocaleParams = {
  params: Promise<{ locale: string }>;
};

export async function generateMetadata({ params }: LocaleParams): Promise<Metadata> {
  const { locale } = await params;
  if (!hasLocale(routing.locales, locale)) {
    notFound();
  }

  const t = await getTranslations({ locale, namespace: "Track" });
  const home = await getTranslations({ locale, namespace: "Home" });

  return { title: `${t("title")} · ${home("title")}`, description: t("description") };
}

export default async function TrackPage({ params }: LocaleParams) {
  const { locale } = await params;
  if (!hasLocale(routing.locales, locale)) {
    notFound();
  }

  setRequestLocale(locale);

  const t = await getTranslations("Track");
  const home = await getTranslations("Home");
  const messages = await getMessages();
  const otherLocales = routing.locales.filter((candidate) => candidate !== locale);

  return (
    <main className="track">
      <header className="track-bar">
        <Link className="track-link" href={`/${locale}/`}>
          {home("title")}
        </Link>
        <h1 className="track-title">{t("title")}</h1>
        {otherLocales.map((otherLocale) => (
          <Link
            key={otherLocale}
            className="track-link track-language"
            href={`/${otherLocale}/track/`}
            hrefLang={otherLocale}
            lang={otherLocale}
          >
            {home("otherLanguage")}
          </Link>
        ))}
      </header>
      <NextIntlClientProvider messages={{ Track: messages.Track }}>
        <TrackViewer />
      </NextIntlClientProvider>
    </main>
  );
}
