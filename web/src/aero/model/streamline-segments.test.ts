import { describe, expect, it } from "vitest";
import { buildStreamlineSegments, DASH_PERIOD, lineOpacity, MINIMUM_TRAVEL_RATIO } from "./streamline-segments";

const LINE = { points: [0, 0, 0, 0, 0, -1, 0, 0, -3], speed_ratio: [1, 1, 0.5] };

describe("buildStreamlineSegments", () => {
  it("each pair of points becomes one segment", () => {
    const segments = buildStreamlineSegments([LINE]);

    expect(Array.from(segments.positions)).toEqual([0, 0, 0, 0, 0, -1, 0, 0, -1, 0, 0, -3]);
  });

  it("each segment carries the mean speed ratio of its ends", () => {
    const segments = buildStreamlineSegments([LINE]);

    expect(Array.from(segments.ratios)).toEqual([1, 0.75]);
  });

  it("distance is travel time, so slower air covers less ground per dash", () => {
    const segments = buildStreamlineSegments([LINE]);

    const [firstStart, firstEnd, secondStart, secondEnd] = segments.travel;

    expect(firstEnd - firstStart).toBeCloseTo(1);
    expect(secondStart).toBeCloseTo(firstEnd);
    expect(secondEnd - secondStart).toBeCloseTo(2 / 0.75);
  });

  it("still air does not produce infinite travel time", () => {
    const stalled = { points: [0, 0, 0, 0, 0, -1], speed_ratio: [0, 0] };

    const segments = buildStreamlineSegments([stalled]);

    expect(segments.travel[1] - segments.travel[0]).toBeCloseTo(1 / MINIMUM_TRAVEL_RATIO);
  });

  it("each line starts at its own phase inside one dash period", () => {
    const segments = buildStreamlineSegments([LINE, LINE]);

    expect(segments.travel[0]).not.toBeCloseTo(segments.travel[4]);
    expect(segments.travel[4]).toBeGreaterThanOrEqual(0);
    expect(segments.travel[4]).toBeLessThan(DASH_PERIOD);
  });
});

describe("lineOpacity", () => {
  it.each([
    [10, 0.9],
    [200, 0.5],
    [5000, 0.35],
  ])("%i lines are drawn at opacity %f, so a dense set does not hide the car", (count, opacity) => {
    expect(lineOpacity(count)).toBeCloseTo(opacity);
  });
});
