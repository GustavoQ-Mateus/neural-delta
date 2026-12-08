import { describe, expect, it } from "vitest";
import { chooseLocale } from "./choose-locale";

describe("chooseLocale", () => {
  it.each(["pt", "pt-BR", "pt-PT", "PT-br"])("browser language %s picks pt-BR", (browserLanguage) => {
    const locale = chooseLocale(browserLanguage);

    expect(locale).toBe("pt-BR");
  });

  it.each(["en", "en-US", "en-GB"])("browser language %s picks en", (browserLanguage) => {
    const locale = chooseLocale(browserLanguage);

    expect(locale).toBe("en");
  });

  it.each(["fr-FR", "es", "ptx", ""])("unsupported browser language '%s' falls back to en", (browserLanguage) => {
    const locale = chooseLocale(browserLanguage);

    expect(locale).toBe("en");
  });
});
