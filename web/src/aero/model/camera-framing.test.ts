import { describe, expect, it } from "vitest";
import { framingDistance } from "./camera-framing";

const BOX = { minimum: [-1, 0, -3], maximum: [1, 2, 3] } as const;
const SIDE_VIEW = [1, 0, 0] as const;

describe("framingDistance", () => {
  it("fits the widest extent of the box in a landscape view", () => {
    const distance = framingDistance(BOX, SIDE_VIEW, 90, 1);

    expect(distance).toBeCloseTo(4);
  });

  it("narrow screen moves the camera away", () => {
    const landscape = framingDistance(BOX, SIDE_VIEW, 30, 16 / 9);
    const portrait = framingDistance(BOX, SIDE_VIEW, 30, 9 / 16);

    expect(portrait).toBeGreaterThan(landscape);
  });
});
