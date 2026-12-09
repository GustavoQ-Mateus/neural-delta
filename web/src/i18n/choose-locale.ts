import { routing, type Locale } from "./routing";

export function chooseLocale(browserLanguages: readonly string[]): Locale {
  const matches = browserLanguages.map((browserLanguage) =>
    routing.locales.find((locale) => primarySubtag(locale) === primarySubtag(browserLanguage)),
  );

  return matches.find((match) => match !== undefined) ?? routing.defaultLocale;
}

function primarySubtag(language: string): string {
  return language.toLowerCase().split("-")[0];
}
