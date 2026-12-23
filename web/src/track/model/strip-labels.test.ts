import { describe, expect, it } from "vitest";
import { labelPositions } from "./strip-labels";

const GAP = 20;

describe("strip labels", () => {
  it("keeps each label on its car when there is room", () => {
    expect(labelPositions([300, 250, 100, 50], GAP)).toEqual([300, 250, 100, 50]);
  });

  it("alternates rows and spreads cars that share a place towards the back", () => {
    expect(labelPositions([300, 300, 300, 300, 300, 300], GAP)).toEqual([300, 300, 280, 280, 260, 260]);
  });
});
