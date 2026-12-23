import { describe, expect, it } from "vitest";
import { buildTestFixtureLap } from "../fixtures/test-fixture-lap";
import { buildTestFixtureSession } from "../fixtures/test-fixture-session";
import { measuredSectors, runningSectorTime, sectorProgress, sessionBestSectors } from "./sector-split";

const trackLap = buildTestFixtureLap();
const { length, centerline_distance: loop } = trackLap.track;
const session = buildTestFixtureSession(trackLap);
const [first] = session.drivers;
const KNOWN = [loop[Math.floor(loop.length / 3)], loop[2 * Math.floor(loop.length / 3)]];
const TOLERANCE = 20;

describe("sectors from the measured time", () => {
  it("places each boundary within 20 m of the known one", () => {
    const sectors = measuredSectors(first.lap, length);

    expect(sectors.map(({ number }) => number)).toEqual([1, 2, 3]);
    expect([sectors[0].from, sectors[2].to]).toEqual([0, length]);
    KNOWN.forEach((boundary, index) => expect(Math.abs(sectors[index].to - boundary)).toBeLessThan(TOLERANCE));
  });

  it("marks only the sectors that match the best of the session", () => {
    const best = session.drivers.map(({ lap }) => sessionBestSectors(lap.sector_times, session.session));

    expect(best[0]).toEqual([false, true, false]);
    expect(best[5]).toEqual([true, false, false]);
  });
});

describe("sector progress", () => {
  const times = [20, 30, 25];

  it.each([
    [0, [0, 0, 0]],
    [10, [10, 0, 0]],
    [20, [20, 0, 0]],
    [35, [20, 15, 0]],
    [75, [20, 30, 25]],
  ])("splits %d s into the time spent in each sector", (elapsed, spent) => {
    expect(sectorProgress(times, 75, elapsed)).toEqual(spent);
  });
});

describe("sector progress at the finish line", () => {
  const LAP_TIME = 55.984;

  it.each([
    ["do not add up in floating point", [19.861, 17.488, 18.635]],
    ["add up to 1 ms more than the lap", [19.861, 17.488, 18.636]],
    ["add up to 1 ms less than the lap", [19.861, 17.488, 18.634]],
  ])("completes the last sector with the lap although the times %s", (_, times) => {
    expect(sectorProgress(times, LAP_TIME, LAP_TIME)).toEqual(times);
  });

  it.each([
    ["1 ms more than the lap", [19.861, 17.488, 18.636]],
    ["1 ms less than the lap", [19.861, 17.488, 18.634]],
  ])("keeps the last sector open before the lap time when the times add up to %s", (_, times) => {
    const [, , last] = sectorProgress(times, LAP_TIME, LAP_TIME - 0.001);

    expect(last).toBeLessThan(times[2]);
  });
});

describe("running sector time", () => {
  it.each([
    [10.34, 20.5, 10.3],
    [10.36, 20.5, 10.4],
    [19.84, 19.861, 19.8],
    [19.86, 19.861, 19.8],
    [19.861, 19.861, 19.861],
    [19.97, 20, 19.9],
    [16.07, 16.1, 16],
  ])("shows %d s of a %d s sector as %d s, so it closes only at the sector time", (spent, whole, shown) => {
    expect(runningSectorTime(spent, whole)).toBe(shown);
  });
});
