import { describe, expect, it } from "vitest";
import { advanceBlend, blendTarget, easeBlend } from "./mode-transition";

describe("mode transition", () => {
  it("corner mode is blend zero and straight mode is blend one", () => {
    expect(blendTarget("CORNER_MODE")).toBe(0);
    expect(blendTarget("STRAIGHT_MODE")).toBe(1);
  });

  it("half the transition time moves half the way", () => {
    const blend = advanceBlend(0, 1, 0.2, 0.4);

    expect(blend).toBeCloseTo(0.5);
  });

  it("the whole transition time, in frames, arrives at the target", () => {
    const frames = Array.from({ length: 24 });

    const blend = frames.reduce<number>((current) => advanceBlend(current, 1, 0.4 / 24, 0.4), 0);

    expect(blend).toBeCloseTo(1);
  });

  it("a long frame does not pass the target", () => {
    expect(advanceBlend(0.9, 1, 5, 0.4)).toBe(1);
    expect(advanceBlend(0.1, 0, 5, 0.4)).toBe(0);
  });

  it("changing mode halfway goes back from where it was", () => {
    const blend = advanceBlend(0.5, 0, 0.1, 0.4);

    expect(blend).toBeCloseTo(0.25);
  });

  it("zero duration, used for reduced motion, jumps to the target", () => {
    const blend = advanceBlend(0, 1, 0.016, 0);

    expect(blend).toBe(1);
  });

  it("easing keeps both ends and the middle, and slows near them", () => {
    expect(easeBlend(0)).toBe(0);
    expect(easeBlend(0.5)).toBe(0.5);
    expect(easeBlend(1)).toBe(1);
    expect(easeBlend(0.1)).toBeLessThan(0.1);
  });
});
