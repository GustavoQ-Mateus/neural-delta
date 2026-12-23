import { describe, expect, it } from "vitest";
import { speedExtremes, speedRange } from "./speed-extremes";
import { sampleAt } from "./test-square";

const lapOf = (speeds: number[]) => speeds.map((speed, index) => sampleAt(index * 10, speed));
const found = (speeds: number[]) => speedExtremes(lapOf(speeds), 10).map(({ index, kind }) => [index, kind]);

describe("speed extremes", () => {
  it("range is the slowest and the fastest sample", () => {
    expect(speedRange(lapOf([50, 20, 80, 60]))).toEqual({ slowest: 20, fastest: 80 });
  });

  it("minima and maxima alternate around the lap, starting at the slowest", () => {
    expect(found([50, 80, 60, 30, 70, 90, 20, 40])).toEqual([
      [6, "minimum"],
      [1, "maximum"],
      [3, "minimum"],
      [5, "maximum"],
    ]);
  });

  it("ripple smaller than the prominence is ignored", () => {
    expect(found([20, 50, 45, 80, 76, 79, 40])).toEqual([
      [0, "minimum"],
      [3, "maximum"],
    ]);
  });

  it("lap with almost constant speed has no extreme", () => {
    expect(found([50, 52, 48, 51])).toEqual([]);
  });
});
