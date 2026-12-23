import { describe, expect, it } from "vitest";
import { buildTestFixtureLap } from "../fixtures/test-fixture-lap";
import { sectorsOf } from "./sectors";
import { sampleAt } from "./test-square";

const TOLERANCE_METERS = 20;

describe("sector boundaries", () => {
  it("synthetic lap places each boundary within 20 m of the known one", () => {
    const { lap, track } = buildTestFixtureLap();
    const third = Math.floor(track.centerline.length / 3);
    const known = [track.centerline_distance[third], track.centerline_distance[2 * third]];

    const sectors = sectorsOf(lap, track.length);

    expect(Math.abs(sectors[0].to - known[0])).toBeLessThanOrEqual(TOLERANCE_METERS);
    expect(Math.abs(sectors[1].to - known[1])).toBeLessThanOrEqual(TOLERANCE_METERS);
  });

  it("sectors cover the lap from the finish line, without gaps", () => {
    const { lap, track } = buildTestFixtureLap();

    const sectors = sectorsOf(lap, track.length);

    expect(sectors.map((sector) => sector.number)).toEqual([1, 2, 3]);
    expect(sectors[0].from).toBe(0);
    expect(sectors[1].from).toBe(sectors[0].to);
    expect(sectors[2].from).toBe(sectors[1].to);
    expect(sectors[2].to).toBe(track.length);
  });

  it("slow stretch takes more of the lap time and less of the distance", () => {
    const lap = {
      ...buildTestFixtureLap().lap,
      lap_time: 15,
      sector_times: [5, 5, 5],
      samples: [sampleAt(0, 10), sampleAt(90, 10), sampleAt(100, 40), sampleAt(390, 40)],
    };

    const sectors = sectorsOf(lap, 400);

    expect(sectors[0].to).toBeLessThan(400 / 3);
    expect(sectors[2].to - sectors[2].from).toBeGreaterThan(400 / 3);
  });
});
