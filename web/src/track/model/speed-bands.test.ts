import { describe, expect, it } from "vitest";
import { colorCenterline, SPEED_BAND_COUNT, speedBand } from "./speed-bands";
import { sampleAt, SQUARE } from "./test-square";
import { KMH_PER_METER_PER_SECOND } from "./units";

const kmh = (value: number) => value / KMH_PER_METER_PER_SECOND;

describe("speed bands", () => {
  it.each([
    [0, 0],
    [129, 0],
    [130.01, 1],
    [200, 2],
    [279, 3],
    [280.01, 4],
    [360, 4],
  ])("%d km/h falls in band %d", (speed, band) => {
    expect(speedBand(kmh(speed))).toBe(band);
    expect(band).toBeLessThan(SPEED_BAND_COUNT);
  });

  it("centerline is split into runs that join end to end around the lap", () => {
    const samples = [sampleAt(0, kmh(100)), sampleAt(100, kmh(100)), sampleAt(200, kmh(300)), sampleAt(300, kmh(300))];

    const runs = colorCenterline(SQUARE, samples);

    expect(runs.map((run) => run.band)).toEqual([0, 2, 4, 2]);
    expect(runs.reduce((segments, run) => segments + run.points.length - 1, 0)).toBe(SQUARE.centerline.length);
    runs.slice(1).forEach((run, index) => expect(run.points[0]).toEqual(runs[index].points.at(-1)));
    expect(runs.at(-1)!.points.at(-1)).toEqual(SQUARE.centerline[0]);
  });

  it("neighbouring segments of the same band make one run", () => {
    const samples = [sampleAt(0, kmh(100)), sampleAt(200, kmh(100))];

    expect(colorCenterline(SQUARE, samples)).toHaveLength(1);
  });
});
