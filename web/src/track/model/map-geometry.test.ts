import { describe, expect, it } from "vitest";
import { offsetLine, outwardNormal, outwardSide, pointsBetween, unit } from "./map-geometry";
import { SQUARE } from "./test-square";

const LOOP = SQUARE.centerline;

describe("map geometry", () => {
  it.each([
    ["counter clockwise", LOOP],
    ["clockwise", [...LOOP].reverse()],
  ])("outward normal leaves a %s loop", (_, loop) => {
    const [[fromX, fromY], [toX, toY]] = loop;
    const middle = [(fromX + toX) / 2, (fromY + toY) / 2];

    const [normalX, normalY] = outwardNormal(unit([toX - fromX, toY - fromY]), outwardSide(loop));
    const [x, y] = [middle[0] + 10 * normalX, middle[1] + 10 * normalY];

    expect(x < 0 || x > 100 || y < 0 || y > 100).toBe(true);
  });

  it("line is moved sideways by the offset", () => {
    const moved = offsetLine(
      [
        [0, 0],
        [50, 0],
        [100, 0],
      ],
      8,
      1,
    );

    expect(moved).toEqual([
      [0, -8],
      [50, -8],
      [100, -8],
    ]);
  });

  it("stretch of the track keeps both ends and follows the corner", () => {
    expect(pointsBetween(SQUARE, 50, 150, 50)).toEqual([
      [50, 0],
      [100, 0],
      [100, 50],
    ]);
  });
});
