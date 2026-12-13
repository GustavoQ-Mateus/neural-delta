import { describe, expect, it } from "vitest";
import { arrowLength, LONGEST_ARROW, separateLabels } from "./arrow-layout";

describe("arrowLength", () => {
  it("largest force of the scene gets the longest arrow", () => {
    expect(arrowLength(900, 900)).toBe(LONGEST_ARROW);
  });

  it("length is proportional to the force, whatever its sign", () => {
    expect(arrowLength(-450, 900)).toBeCloseTo(LONGEST_ARROW / 2);
  });

  it("scene without any force draws no arrow", () => {
    expect(arrowLength(0, 0)).toBe(0);
  });
});

describe("separateLabels", () => {
  const view = { width: 400, height: 300 };

  it("label sits up and to the right of its anchor", () => {
    const [box] = separateLabels([{ x: 100, y: 150, width: 80, height: 30 }], view);

    expect(box).toEqual({ left: 118, top: 102 });
  });

  it("label near an edge stays inside the view", () => {
    const [box] = separateLabels([{ x: 395, y: 2, width: 80, height: 30 }], view);

    expect(box).toEqual({ left: 312, top: 8 });
  });

  it("labels on the same spot do not cover each other", () => {
    const label = { x: 100, y: 150, width: 80, height: 30 };

    const [first, second] = separateLabels([label, label], view);

    expect(Math.abs(first.top - second.top)).toBeGreaterThanOrEqual(30);
  });

  it("labels stacked at the bottom edge move up instead of leaving the view", () => {
    const label = { x: 100, y: 299, width: 80, height: 30 };

    const boxes = separateLabels([label, label, label], { width: 400, height: 120 });

    const tops = boxes.map((box) => box.top).sort((first, second) => first - second);
    expect(tops[0]).toBeGreaterThanOrEqual(8);
    expect(tops[2] + 30).toBeLessThanOrEqual(112);
    expect(tops[1] - tops[0]).toBeGreaterThanOrEqual(30);
  });
});

describe("separateLabels side by side", () => {
  it("labels in different columns keep their own height", () => {
    const view = { width: 800, height: 600 };

    const [first, second] = separateLabels(
      [
        { x: 100, y: 300, width: 80, height: 40 },
        { x: 400, y: 305, width: 80, height: 40 },
      ],
      view,
    );

    expect([first.top, second.top]).toEqual([242, 247]);
  });
});
