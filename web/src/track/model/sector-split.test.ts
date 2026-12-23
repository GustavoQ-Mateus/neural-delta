import { describe, expect, it } from "vitest";
import { buildTestFixtureLap } from "../fixtures/test-fixture-lap";
import { buildTestFixtureSession } from "../fixtures/test-fixture-session";
import { measuredSectors, sectorProgress, sessionBestSectors } from "./sector-split";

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
    [80, [20, 30, 25]],
  ])("splits %d s into the time spent in each sector", (elapsed, spent) => {
    expect(sectorProgress(times, elapsed)).toEqual(spent);
  });
});

describe("sector progress at the finish line", () => {
  it("completes the last sector although the times do not add up in floating point", () => {
    const times = [19.861, 17.488, 18.635];

    expect(sectorProgress(times, 55.984)).toEqual(times);
  });
});
