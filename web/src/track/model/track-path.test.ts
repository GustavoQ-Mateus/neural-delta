import { describe, expect, it } from "vitest";
import { SQUARE } from "./test-square";
import { nearestDistance, placeAt } from "./track-path";

describe("track path", () => {
  it.each([
    [0, [0, 0], [1, 0]],
    [150, [100, 50], [0, 1]],
    [350, [0, 50], [0, -1]],
    [450, [50, 0], [1, 0]],
    [-50, [0, 50], [0, -1]],
  ])("distance %d is placed at %j heading %j", (distance, point, heading) => {
    const placement = placeAt(SQUARE, distance);

    expect(placement.point).toEqual(point);
    expect(placement.heading[0]).toBeCloseTo(heading[0]);
    expect(placement.heading[1]).toBeCloseTo(heading[1]);
  });

  it.each([
    [[30, -12], 30],
    [[108, 70], 170],
    [[-9, 25], 375],
    [[0, 0], 0],
  ])("point %j is nearest to distance %d, including the closing segment", (point, distance) => {
    expect(nearestDistance(SQUARE, point)).toBeCloseTo(distance);
  });
});
