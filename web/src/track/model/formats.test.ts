import { describe, expect, it } from "vitest";
import {
  formatClock,
  formatRunningClock,
  formatDate,
  formatGap,
  formatGapTick,
  formatKilometers,
  formatLapTime,
  formatSeconds,
} from "./formats";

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

describe("formatClock", () => {
  it.each([
    [0, "0,0"],
    [36.24, "36,2"],
    [59.96, "1:00,0"],
    [70.7, "1:10,7"],
  ])("shows %d seconds with one decimal", (seconds, text) => {
    expect(formatClock(seconds, "pt-BR")).toBe(text);
  });
});

describe("formatRunningClock", () => {
  it.each([
    [36.24, "36,2"],
    [70.72, "1:10,7"],
    [70.755, "1:10,7"],
    [70.763, "1:10,763"],
    [72, "1:10,763"],
  ])("shows %d seconds of a lap of 70.763 s as %s", (elapsed, text) => {
    expect(formatRunningClock(elapsed, 70.763, "pt-BR")).toBe(text);
  });
});

describe("formatGap", () => {
  it.each([
    [0.2524, "+0,252"],
    [-0.0311, "-0,031"],
    [0, "0,000"],
    [-0.0001, "0,000"],
  ])("signs %d seconds", (seconds, text) => {
    expect(formatGap(seconds, "pt-BR")).toBe(text);
  });
});

describe("difference scale tick", () => {
  it.each([
    [0.4, "pt-BR", "+0,4"],
    [-1.2, "en", "-1.2"],
    [0, "en", "0.0"],
  ])("shows %d s in %s as %s", (seconds, locale, shown) => {
    expect(formatGapTick(seconds, locale)).toBe(shown);
  });
});
