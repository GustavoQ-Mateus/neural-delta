import { describe, expect, it } from "vitest";
import { placeLabels } from "./label-layout";

const CANVAS = { width: 200, height: 100 };
const size = { width: 40, height: 20 };

describe("label placement", () => {
  it("label takes its first free candidate", () => {
    const requests = [
      { ...size, candidates: [[50, 50]] },
      {
        ...size,
        candidates: [
          [60, 55],
          [150, 50],
        ],
      },
    ];

    expect(placeLabels(requests, [[]], CANVAS)).toEqual([
      [50, 50],
      [150, 50],
    ]);
  });

  it("candidate over the track or outside the canvas is skipped", () => {
    const requests = [
      {
        ...size,
        candidates: [
          [50, 50],
          [195, 50],
          [100, 80],
        ],
      },
    ];

    expect(placeLabels(requests, [[[55, 52]]], CANVAS)).toEqual([[100, 80]]);
  });

  it("label without a free candidate is left out", () => {
    const requests = [
      { ...size, candidates: [[50, 50]] },
      { ...size, candidates: [[50, 50]] },
    ];

    expect(placeLabels(requests, [[]], CANVAS)).toEqual([[50, 50], null]);
  });

  it("label gives up the softer obstacles before it gives up its place", () => {
    const requests = [
      {
        ...size,
        candidates: [
          [50, 50],
          [150, 50],
        ],
      },
    ];
    const road = [[50, 50]];
    const lines = [...road, [150, 50]];

    expect(placeLabels(requests, [lines, road], CANVAS)).toEqual([[150, 50]]);
  });
});
