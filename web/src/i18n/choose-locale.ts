import { routing, type Locale } from "./routing";

export function chooseLocale(browserLanguage: string): Locale {
  const [primaryLanguage] = browserLanguage.toLowerCase().split("-");

  return primaryLanguage === "pt" ? "pt-BR" : routing.defaultLocale;
}
