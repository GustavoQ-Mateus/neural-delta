import { describe, expect, it } from "vitest";
import { formatDate, formatKilometers, formatLapTime, formatSeconds } from "./formats";

describe("formats", () => {
  it.each([
    [70.763, "en", "1:10.763"],
    [70.763, "pt-BR", "1:10,763"],
    [65.004, "en", "1:05.004"],
    [119.9996, "en", "2:00.000"],
    [42.5, "en", "0:42.500"],
  ])("lap of %d s in %s reads %s", (seconds, locale, text) => {
    expect(formatLapTime(seconds, locale)).toBe(text);
  });

  it("sector time keeps three decimals with the separator of the locale", () => {
    expect(formatSeconds(18.5, "pt-BR")).toBe("18,500");
  });

  it("distance is read in kilometers with two decimals", () => {
    expect(formatKilometers(4304.6, "pt-BR")).toBe("4,30");
  });

  it("session date does not move to the previous day west of Greenwich", () => {
    expect(formatDate("2026-11-06", "en")).toBe("November 6, 2026");
    expect(formatDate("2026-11-06", "pt-BR")).toBe("6 de novembro de 2026");
  });
});
