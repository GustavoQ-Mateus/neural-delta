import Link from "next/link";
import { notFound } from "next/navigation";
import { hasLocale } from "next-intl";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { Statement } from "../../components/statement";
import { routing } from "../../i18n/routing";

export default async function HomePage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  if (!hasLocale(routing.locales, locale)) {
    notFound();
  }

  setRequestLocale(locale);

  const t = await getTranslations("Home");
  const aero = await getTranslations("Aero");
  const track = await getTranslations("Track");
  const otherLocales = routing.locales.filter((candidate) => candidate !== locale);

  return (
    <Statement title={t("title")}>
      <p className="statement-text">{t("disclaimer")}</p>
      <Link className="statement-link" href={`/${locale}/aero/`}>
        {aero("link")}
      </Link>
      <Link className="statement-link" href={`/${locale}/track/`}>
        {track("link")}
      </Link>
      {otherLocales.map((otherLocale) => (
        <Link
          key={otherLocale}
          className="statement-link"
          href={`/${otherLocale}/`}
          hrefLang={otherLocale}
          lang={otherLocale}
        >
          {t("otherLanguage")}
        </Link>
      ))}
    </Statement>
  );
}
