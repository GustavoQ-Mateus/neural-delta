import { describe, expect, it } from "vitest";
import { bandIndex, bandsInRange, pressureBandEdges, VELOCITY_BAND_EDGES, openEndedBands } from "./color-bands";

describe("velocity bands", () => {
  it.each([
    [0, 0],
    [0.6, 1],
    [0.89, 1],
    [1, 2],
    [1.1, 3],
    [40, 3],
  ])("speed ratio %f falls in band %i", (ratio, band) => {
    expect(bandIndex(ratio, VELOCITY_BAND_EDGES)).toBe(band);
  });
});

describe("pressure bands", () => {
  it.each([
    [-2.4, 1, 1],
    [-1.2, 0.8, 0.5],
    [-0.5, 0.5, 0.2],
    [-12, 1, 5],
  ])("range %f to %f uses steps of %f centred on zero", (minimum, maximum, step) => {
    const edges = pressureBandEdges(minimum, maximum);

    expect(edges).toEqual([-2.5, -1.5, -0.5, 0.5, 1.5, 2.5].map((multiple) => multiple * step));
  });

  it("flat pressure map still yields increasing edges", () => {
    const edges = pressureBandEdges(0, 0);

    expect(edges.every((edge, index) => index === 0 || edge > edges[index - 1])).toBe(true);
  });

  it("legend lists only the bands the map reaches", () => {
    const bands = bandsInRange([-2.5, -1.5, -0.5, 0.5, 1.5, 2.5], -2.4, 1);

    expect(bands).toEqual([1, 2, 3, 4]);
  });
});

describe("openEndedBands", () => {
  const edges = [-2.5, -1.5, -0.5, 0.5, 1.5, 2.5];

  it("the first and last bands listed take every value beyond them, as the car paints it", () => {
    const limits = openEndedBands(edges, [1, 2, 3]);

    expect(limits).toEqual([
      { band: 1, from: undefined, to: -1.5 },
      { band: 2, from: -1.5, to: -0.5 },
      { band: 3, from: -0.5, to: undefined },
    ]);
  });

  it("a single band keeps both of its limits", () => {
    const limits = openEndedBands(edges, [3]);

    expect(limits).toEqual([{ band: 3, from: -0.5, to: 0.5 }]);
  });
});
