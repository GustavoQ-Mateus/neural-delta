import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { hasLocale, NextIntlClientProvider } from "next-intl";
import { getMessages, getTranslations, setRequestLocale } from "next-intl/server";
import { AeroViewer } from "../../../aero/ui/aero-viewer";
import { routing } from "../../../i18n/routing";

type LocaleParams = {
  params: Promise<{ locale: string }>;
};

export async function generateMetadata({ params }: LocaleParams): Promise<Metadata> {
  const { locale } = await params;
  if (!hasLocale(routing.locales, locale)) {
    notFound();
  }

  const t = await getTranslations({ locale, namespace: "Aero" });
  const home = await getTranslations({ locale, namespace: "Home" });

  return { title: `${t("title")} · ${home("title")}`, description: t("description") };
}

export default async function AeroPage({ params }: LocaleParams) {
  const { locale } = await params;
  if (!hasLocale(routing.locales, locale)) {
    notFound();
  }

  setRequestLocale(locale);

  const t = await getTranslations("Aero");
  const home = await getTranslations("Home");
  const messages = await getMessages();
  const otherLocales = routing.locales.filter((candidate) => candidate !== locale);

  return (
    <main className="aero">
      <header className="aero-bar">
        <Link className="aero-link" href={`/${locale}/`}>
          {home("title")}
        </Link>
        <h1 className="aero-title">{t("title")}</h1>
        {otherLocales.map((otherLocale) => (
          <Link
            key={otherLocale}
            className="aero-link aero-language"
            href={`/${otherLocale}/aero/`}
            hrefLang={otherLocale}
            lang={otherLocale}
          >
            {home("otherLanguage")}
          </Link>
        ))}
      </header>
      <NextIntlClientProvider messages={{ Aero: messages.Aero }}>
        <AeroViewer />
      </NextIntlClientProvider>
    </main>
  );
}
