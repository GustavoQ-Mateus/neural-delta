import { describe, expect, it } from "vitest";
import { linearScale, lineRuns, spansWhere, speedAxisMaximumKmh } from "./chart-geometry";
import { sampleAt } from "./test-square";

describe("chart geometry", () => {
  it("scale maps the domain to the range, inverted for the y axis", () => {
    const y = linearScale([0, 100], [200, 0]);

    expect([y(0), y(25), y(100)]).toEqual([200, 150, 0]);
  });

  it("speed axis ends at the next 50 km/h above the fastest sample", () => {
    expect(speedAxisMaximumKmh([sampleAt(0, 92.3)])).toBe(350);
  });

  it("line runs share their end samples and mark the interpolated stretch", () => {
    const samples = [0, 1, 2, 3, 4, 5].map((index) => sampleAt(index * 10, 50, index === 2 || index === 3));

    expect(lineRuns(samples)).toEqual([
      { from: 0, to: 1, interpolated: false },
      { from: 1, to: 4, interpolated: true },
      { from: 4, to: 5, interpolated: false },
    ]);
  });

  it("spans join neighbouring samples and reach the end of the lap", () => {
    const samples = [0, 1, 2, 3, 4].map((index) => sampleAt(index * 10, 50, index === 1 || index === 2 || index === 4));

    expect(spansWhere(samples, (sample) => sample.interpolated, 47)).toEqual([
      { from: 10, to: 30 },
      { from: 40, to: 47 },
    ]);
  });
});
