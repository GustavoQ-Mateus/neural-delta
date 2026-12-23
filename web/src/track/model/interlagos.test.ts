import { describe, expect, it } from "vitest";
import en from "../../../messages/en.json";
import pt from "../../../messages/pt-BR.json";
import { ACTIVE_AERO_ZONES, CURVES, OVERTAKE, PLACES, placeKeyAt, SOURCES } from "./interlagos";

const LENGTH = 4304.6;

describe("Interlagos positions", () => {
  it("lists the fifteen curves in driving order", () => {
    expect(CURVES).toHaveLength(15);
    expect([...CURVES].sort((a, b) => a - b)).toEqual(CURVES);
  });

  it("keeps every position inside the lap", () => {
    const positions = [
      ...CURVES,
      ...ACTIVE_AERO_ZONES.flatMap(({ from, to }) => [from, to]),
      ...Object.values(OVERTAKE),
    ];

    expect(positions.every((position) => position >= 0 && position < LENGTH)).toBe(true);
  });

  it.each([
    [0, "mainStraight"],
    [299, "mainStraight"],
    [300, "sennaS"],
    [1500, "lake"],
    [3899, "pitHill"],
    [3900, "mainStraight"],
    [LENGTH, "mainStraight"],
  ])("names the place at %d m", (distance, key) => {
    expect(placeKeyAt(distance)).toBe(key);
  });

  it.each([en, pt])("has a name for every place", ({ Track }) => {
    PLACES.forEach(([, key]) => expect(Track.place[key]).toEqual(expect.any(String)));
  });

  it("states where the approximate positions came from", () => {
    expect(Object.values(SOURCES).every((source) => source.startsWith("https://"))).toBe(true);
  });
});
