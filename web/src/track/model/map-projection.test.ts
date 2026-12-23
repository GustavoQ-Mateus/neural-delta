import { describe, expect, it } from "vitest";
import { boundsOf, fitProjection, scaleBarMeters, svgPath } from "./map-projection";

const TRIANGLE = [
  [0, 0],
  [200, 0],
  [0, 100],
];
const projection = fitProjection(boundsOf([TRIANGLE]), { width: 440, height: 440 }, 20);

describe("map projection", () => {
  it("bounds cover every line", () => {
    expect(boundsOf([TRIANGLE, [[-5, 130]]])).toEqual({ minX: -5, maxX: 200, minY: 0, maxY: 130 });
  });

  it("one scale fits the longest side and centers the other", () => {
    expect(projection.scale).toBe(2);
    expect(projection.toScreen([0, 0])).toEqual([20, 320]);
    expect(projection.toScreen([200, 0])).toEqual([420, 320]);
  });

  it("up in the track is up on the screen", () => {
    expect(projection.toScreen([0, 100])).toEqual([20, 120]);
  });

  it("screen point goes back to the same track point", () => {
    expect(projection.toWorld(projection.toScreen([37, 81]))).toEqual([37, 81]);
  });

  it("closed line ends with a close command", () => {
    expect(svgPath(TRIANGLE, projection, true)).toBe("M20.00 320.00L420.00 320.00L20.00 120.00Z");
    expect(svgPath(TRIANGLE, projection, false).endsWith("Z")).toBe(false);
  });

  it.each([
    [0.5, 120, 200],
    [0.3, 120, 200],
    [1, 120, 100],
    [2, 120, 50],
  ])("at %d px per meter the scale bar within %d px is %d m", (scale, pixels, meters) => {
    expect(scaleBarMeters(scale, pixels)).toBe(meters);
  });
});
