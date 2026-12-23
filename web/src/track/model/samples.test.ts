import { describe, expect, it } from "vitest";
import { nearestSampleIndex, speedAt } from "./samples";
import { sampleAt } from "./test-square";

const SAMPLES = [sampleAt(0, 40), sampleAt(100, 60), sampleAt(200, 80), sampleAt(300, 50)];
const LENGTH = 400;

describe("samples by distance", () => {
  it.each([
    [0, 0],
    [149, 1],
    [151, 2],
    [360, 0],
    [340, 3],
  ])("distance %d picks sample %d, wrapping at the finish line", (distance, index) => {
    expect(nearestSampleIndex(SAMPLES, distance, LENGTH)).toBe(index);
  });

  it.each([
    [0, 40],
    [50, 50],
    [100, 60],
    [350, 45],
    [400, 40],
  ])("speed at %d is interpolated to %d", (distance, speed) => {
    expect(speedAt(SAMPLES, distance, LENGTH)).toBeCloseTo(speed);
  });

  it("speed before the first sample comes from the last one", () => {
    const samples = [sampleAt(100, 60), sampleAt(300, 50)];

    expect(speedAt(samples, 0, LENGTH)).toBeCloseTo(55);
  });
});
