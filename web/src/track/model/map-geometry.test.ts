import { describe, expect, it } from "vitest";
import { outwardNormal, outwardSide, unit } from "./map-geometry";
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
});
