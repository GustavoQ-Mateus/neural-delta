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

  it("spreads the cars stuck at the back of the strip towards the front, never past its start", () => {
    expect(labelPositions([300, 300, 0, 0, 0, 0, 0, 0], GAP)).toEqual([300, 300, 40, 40, 20, 20, 0, 0]);
  });
});
