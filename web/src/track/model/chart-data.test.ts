import { describe, expect, it } from "vitest";
import { buildTestFixtureLap } from "../fixtures/test-fixture-lap";
import { buildTestFixtureSession } from "../fixtures/test-fixture-session";
import {
  brakeRuns,
  brakingAt,
  chartRows,
  gapLimit,
  interpolatedRuns,
  speedScale,
  traceOf,
  type Run,
} from "./chart-data";
import { gapAt, timingOf } from "./lap-timing";

const trackLap = buildTestFixtureLap();
const { length } = trackLap.track;
const [first, second] = buildTestFixtureSession(trackLap).drivers;
const timings = [timingOf(first.lap, length), timingOf(second.lap, length)];
const gap = (distance: number) => gapAt(timings[0], timings[1], distance);

const sample = (distance: number, over: Partial<{ speed: number; brake: boolean; interpolated: boolean }> = {}) => ({
  distance,
  speed: 10,
  throttle: 0.5,
  brake: false,
  gear: 3,
  interpolated: false,
  ...over,
});

describe("chart rows", () => {
  const rows = chartRows(first.lap.samples, second.lap.samples, gap, length);

  it("has one row for each sample of the reference and one at the finish line", () => {
    expect(rows).toHaveLength(first.lap.samples.length + 1);
    expect(rows[rows.length - 1].distance).toBe(length);
  });

  it("ends the difference on the difference of the official times", () => {
    expect(rows[rows.length - 1].gap).toBeCloseTo(second.lap.lap_time - first.lap.lap_time, 9);
  });

  it("keeps the difference of every point as measured, without smoothing", () => {
    expect(rows.slice(0, -1).map((row) => row.gap)).toEqual(first.lap.samples.map(({ distance }) => gap(distance)));
  });

  it("shows speed in km/h and throttle in percent for both drivers", () => {
    const [row] = chartRows([sample(0, { speed: 50 })], [sample(0, { speed: 40 })], () => 0, 100);

    expect([row.speed, row.rivalSpeed, row.throttle, row.rivalThrottle]).toEqual([180, 144, 50, 50]);
  });

  it("has only the reference lap without a second driver", () => {
    const [row] = chartRows(first.lap.samples, null, null, length);

    expect([row.rivalSpeed, row.rivalThrottle, row.rivalGear, row.gap]).toEqual([null, null, null, null]);
  });

  it("ends the lines of the lap where the lap started", () => {
    const end = chartRows([sample(0, { speed: 50 }), sample(50)], null, null, 100)[2];

    expect([end.distance, end.speed]).toEqual([100, 180]);
  });
});

describe("stretches", () => {
  const samples = [
    sample(0),
    sample(10, { brake: true }),
    sample(20, { brake: true }),
    sample(30, { interpolated: true }),
    sample(40, { brake: true }),
  ];

  it("joins the samples with the brake on, up to the next sample", () => {
    expect(brakeRuns(samples, 50)).toEqual([
      [10, 30],
      [40, 50],
    ]);
  });

  it("marks the interpolated stretches of either driver", () => {
    const other = [sample(0), sample(10, { interpolated: true }), sample(20), sample(30), sample(40)];

    expect(interpolatedRuns([samples, other], 50)).toEqual([
      [10, 20],
      [30, 40],
    ]);
  });
});

describe("chart scales", () => {
  it("rounds the speed scale around the data, with a tick each 100 km/h", () => {
    expect(speedScale([87, 214, 331])).toEqual({ domain: [50, 350], ticks: [100, 200, 300] });
  });

  it.each([
    [[0, 0.02], 0.2],
    [[-0.31, 0.1], 0.4],
    [[0.05, 1.1], 1.2],
    [[null, 0.6], 0.6],
  ])("keeps the difference scale symmetric and above the largest value of %j", (values, limit) => {
    expect(gapLimit(values)).toBeCloseTo(limit);
  });

  it("spreads the distance over the width between the axis and the right margin", () => {
    const trace = traceOf(1000, 66 + 500);

    expect(trace.xOf(0)).toBe(52);
    expect(trace.xOf(1000)).toBe(552);
    expect(trace.distanceAt(302)).toBe(500);
    expect([trace.distanceAt(0), trace.distanceAt(9999)]).toEqual([0, 1000]);
  });
});

describe("braking at a point of the lap", () => {
  it.each([
    [0, true],
    [50, false],
    [120, true],
    [200, true],
  ])("tells at %d m whether the brake is on", (distance, on) => {
    const runs: Run[] = [
      [0, 40],
      [100, 150],
    ];

    expect(brakingAt(runs, distance, 200)).toBe(on);
  });
});
