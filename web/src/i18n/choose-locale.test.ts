import { describe, expect, it } from "vitest";
import { chooseLocale } from "./choose-locale";

describe("chooseLocale", () => {
  it.each(["pt", "pt-BR", "pt-PT", "PT-br"])("browser language %s picks pt-BR", (browserLanguage) => {
    const locale = chooseLocale([browserLanguage]);

    expect(locale).toBe("pt-BR");
  });

  it.each(["en", "en-US", "en-GB"])("browser language %s picks en", (browserLanguage) => {
    const locale = chooseLocale([browserLanguage]);

    expect(locale).toBe("en");
  });

  it.each(["fr-FR", "es", "ptx", ""])("unsupported browser language '%s' falls back to en", (browserLanguage) => {
    const locale = chooseLocale([browserLanguage]);

    expect(locale).toBe("en");
  });

  it("unsupported first language gives way to the next supported one", () => {
    const locale = chooseLocale(["es", "pt-BR"]);

    expect(locale).toBe("pt-BR");
  });

  it("two supported languages pick the one listed first", () => {
    const locale = chooseLocale(["en-US", "pt-BR"]);

    expect(locale).toBe("en");
  });

  it("list without any supported language falls back to en", () => {
    const locale = chooseLocale(["es", "fr-FR"]);

    expect(locale).toBe("en");
  });

  it("empty list falls back to en", () => {
    const locale = chooseLocale([]);

    expect(locale).toBe("en");
  });
});
