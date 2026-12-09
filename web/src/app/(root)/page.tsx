import Link from "next/link";
import english from "../../../messages/en.json";
import portuguese from "../../../messages/pt-BR.json";
import { LocaleRedirect } from "../../components/locale-redirect";
import { Statement } from "../../components/statement";
import type { Locale } from "../../i18n/routing";

const LANGUAGE_CHOICES: { locale: Locale; label: string }[] = [
  { locale: "en", label: portuguese.Home.otherLanguage },
  { locale: "pt-BR", label: english.Home.otherLanguage },
];

export default function RootPage() {
  return (
    <Statement title={english.Home.title}>
      <LocaleRedirect />
      {LANGUAGE_CHOICES.map(({ locale, label }) => (
        <Link key={locale} className="statement-link" href={`/${locale}/`} hrefLang={locale} lang={locale}>
          {label}
        </Link>
      ))}
    </Statement>
  );
}
