import { describe, expect, it } from "vitest";
import { buildTestFixtureLap } from "../fixtures/test-fixture-lap";
import { buildTestFixtureSession } from "../fixtures/test-fixture-session";
import { distanceAt, distanceOfStop, gapAt, stopAt, timeAt, timingOf } from "./lap-timing";

const trackLap = buildTestFixtureLap();
const { length } = trackLap.track;
const { drivers } = buildTestFixtureSession(trackLap);
const [first, second] = drivers;
const timing = timingOf(first.lap, length);
const { samples } = first.lap;

describe("lap timing", () => {
  it("starts at zero and ends at the finish line with the official lap time", () => {
    expect(timeAt(timing, 0)).toBe(0);
    expect(timeAt(timing, length)).toBe(first.lap.lap_time);
    expect(distanceAt(timing, first.lap.lap_time)).toBe(length);
  });

  it("reads the measured time at a sample and interpolates between samples", () => {
    expect(timeAt(timing, samples[3].distance)).toBe(samples[3].time);
    expect(timeAt(timing, samples[3].distance + 4)).toBeCloseTo((samples[3].time + samples[4].time) / 2, 6);
  });

  it("inverts time back to distance", () => {
    expect(distanceAt(timing, timeAt(timing, 1234.5))).toBeCloseTo(1234.5, 6);
  });

  it("stays inside the lap for times outside it", () => {
    expect(distanceAt(timing, -1)).toBe(0);
    expect(distanceAt(timing, 999)).toBe(length);
  });

  it("shows at the finish line a gap equal to the difference of the official times, in milliseconds", () => {
    const gap = gapAt(timing, timingOf(second.lap, length), length);

    expect(Math.round(gap * 1000)).toBe(Math.round((second.lap.lap_time - first.lap.lap_time) * 1000));
  });
});

describe("lap stops", () => {
  it("has one stop per sample and a last one at the finish line", () => {
    expect(stopAt(samples, 0, length)).toBe(0);
    expect(stopAt(samples, samples[5].distance, length)).toBe(5);
    expect(stopAt(samples, samples[5].distance - 1e-9, length)).toBe(5);
    expect(stopAt(samples, length - 0.01, length)).toBe(samples.length - 1);
    expect(stopAt(samples, length, length)).toBe(samples.length);
    expect(distanceOfStop(samples, samples.length, length)).toBe(length);
    expect(distanceOfStop(samples, 5, length)).toBe(samples[5].distance);
  });
});
