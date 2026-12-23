import { describe, expect, it } from "vitest";
import { buildTestFixtureLap } from "../fixtures/test-fixture-lap";
import { buildTestFixtureSession } from "../fixtures/test-fixture-session";
import { classificationOf, stintAxisOf, stintSpans } from "./classification";

const session = buildTestFixtureSession(buildTestFixtureLap());
const rows = classificationOf(session);

describe("classification", () => {
  it("lists the eight cars in the order of the export", () => {
    expect(rows.map(({ id }) => id).join("")).toBe("ABCDEFGH");
    expect(rows.map(({ position }) => position)).toEqual([1, 2, 3, 4, 5, 6, 7, 8]);
  });

  it("leaves the leader without a gap or an interval", () => {
    expect([rows[0].gap, rows[0].interval]).toEqual([null, null]);
  });

  it("measures the gap to the leader and the interval to the car ahead in milliseconds", () => {
    expect([rows[1].gap, rows[1].interval]).toEqual([0.21, 0.21]);
    expect([rows[2].gap, rows[2].interval]).toEqual([0.3, 0.09]);
  });

  it("carries the number of the best lap and the sectors that are the best of the session", () => {
    expect(rows[0].bestLap).toBe(session.drivers[0].lap.number);
    expect(rows[0].best).toEqual([false, true, false]);
  });
});

describe("stint axis", () => {
  const driver = (lastLap: number) => ({
    ...session.drivers[0],
    lap: { ...session.drivers[0].lap, number: 1 },
    stints: [{ compound: "SOFT" as const, first_lap: 1, last_lap: lastLap, tyre_age_at_end: lastLap }],
  });

  it.each([
    [1, 5, [0, 5]],
    [12, 15, [0, 5, 10, 15]],
    [20, 20, [0, 5, 10, 15, 20]],
    [33, 40, [0, 10, 20, 30, 40]],
    [40, 40, [0, 10, 20, 30, 40]],
  ])("ends at a round number of laps past lap %d", (lastLap, max, ticks) => {
    expect(stintAxisOf([driver(lastLap)])).toEqual({ max, ticks });
  });

  it("covers the best lap even when no stint reaches it", () => {
    const car = driver(1);

    expect(stintAxisOf([{ ...car, lap: { ...car.lap, number: 9 } }]).max).toBe(10);
  });

  it("covers the longest run of all the cars", () => {
    expect(stintAxisOf(session.drivers).max).toBe(40);
  });

  it("places each stint from the start of its first lap to the end of its last", () => {
    const stints = [
      { compound: "HARD" as const, first_lap: 1, last_lap: 10, tyre_age_at_end: 10 },
      { compound: "SOFT" as const, first_lap: 11, last_lap: 20, tyre_age_at_end: 12 },
    ];

    expect(stintSpans(stints, 40)).toEqual([
      { ...stints[0], start: 0, length: 0.25 },
      { ...stints[1], start: 0.25, length: 0.25 },
    ]);
  });
});
