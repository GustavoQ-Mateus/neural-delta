import { describe, expect, it } from "vitest";
import { buildTestFixtureLap } from "../fixtures/test-fixture-lap";
import { buildTestFixtureSession } from "../fixtures/test-fixture-session";
import { buildLapModel } from "./lap-model";
import type { Scheduler } from "./playback";

const trackLap = buildTestFixtureLap();
const session = buildTestFixtureSession(trackLap);
const scheduler: Scheduler = { now: () => 0, request: () => 1, cancel: () => {} };
const { length } = trackLap.track;

describe("lap model with a session", () => {
  const model = buildLapModel({ trackLap, session: { status: "ready", session } }, scheduler);
  const [first, second] = session.drivers;

  it("reads the first driver's samples and runs until the slowest car ends", () => {
    model.race!.playback.seek(999);

    expect(model.samples).toBe(first.lap.samples);
    expect(model.race!.playback.get()).toBe(session.drivers.at(-1)!.lap.lap_time);
    expect(model.cursor.get()).toBe(length);
  });

  it("moves every car when a point of the lap is chosen", () => {
    model.cursor.seek(2500);

    expect(model.cursor.get()).toBeCloseTo(2500, 6);
    expect(model.race!.distanceOf(0)).toBeCloseTo(2500, 6);
    expect(model.race!.distanceOf(1)).toBeLessThan(2499);
  });

  it("keeps a car at the finish line after its lap ends", () => {
    model.race!.playback.seek(first.lap.lap_time);

    expect(model.race!.distanceOf(0)).toBe(length);
    expect(model.race!.distanceOf(1)).toBeLessThan(length);
  });

  it("shows the official difference in milliseconds at the end of the lap", () => {
    const gap = model.race!.gapAt(1, length);

    expect(Math.round(gap * 1000)).toBe(Math.round((second.lap.lap_time - first.lap.lap_time) * 1000));
  });
});

describe("lap model without a session", () => {
  const model = buildLapModel({ trackLap, session: { status: "missing" } }, scheduler);

  it("keeps the reference lap, with a chosen point and no clock", () => {
    model.cursor.seek(500);

    expect(model.race).toBeNull();
    expect(model.samples).toBe(trackLap.lap.samples);
    expect(model.sectorTimes).toBe(trackLap.lap.sector_times);
    expect(model.sectors).toHaveLength(3);
    expect(model.cursor.get()).toBe(500);
  });
});
