import { describe, expect, it } from "vitest";
import { bandIndex, bandsInRange, pressureBandEdges, VELOCITY_BAND_EDGES } from "./color-bands";

describe("velocity bands", () => {
  it.each([
    [0, 0],
    [0.5, 1],
    [0.99, 2],
    [1, 3],
    [1.2, 4],
    [40, 4],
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
