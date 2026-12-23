import { describe, expect, it } from "vitest";
import { buildTestFixtureLap } from "../fixtures/test-fixture-lap";
import { boundsOf, fitProjection } from "./map-projection";
import { buildMapScene, LABEL_SIZES, SECTOR_OFFSET, offsetRuns } from "./map-scene";
import { sectorsOf } from "./sectors";
import type { Point } from "../data/lap-types";

const { track, lap } = buildTestFixtureLap();
const sectors = sectorsOf(lap, track.length);
const layers = { sectors: true, aero: true, overtake: true, calculated: false };
const SIZES = [
  { width: 292, height: 440 },
  { width: 420, height: 520 },
  { width: 360, height: 440 },
];
const projectionFor = (size: { width: number; height: number }) =>
  fitProjection(boundsOf([track.centerline]), size, 48);

const apart = ([x, y]: Point, [otherX, otherY]: Point) => Math.hypot(x - otherX, y - otherY);

describe.each(SIZES)("map scene at $width px", (size) => {
  const projection = projectionFor(size);
  const scene = buildMapScene(track, sectors, projection, size, layers);

  it("draws three sectors, two aero zones and the two overtake points", () => {
    expect(scene.sectorLines.map(({ number }) => number)).toEqual([1, 2, 3]);
    expect(scene.aeroLines).toHaveLength(2);
    expect(scene.aeroLines.every((path) => path.startsWith("M"))).toBe(true);
    expect(scene.overtake.map(({ key }) => key)).toEqual(["detection", "activation"]);
    expect(scene.calculated).toBeNull();
  });

  it("numbers the fifteen curves without one number on top of another", () => {
    const { width, height } = LABEL_SIZES.curve;
    const spots = scene.curves.map(({ at }) => at);
    const touching = spots.filter(([x, y], index) =>
      spots.some(
        ([otherX, otherY], other) => other > index && Math.abs(x - otherX) < width && Math.abs(y - otherY) < height,
      ),
    );

    expect(spots).toHaveLength(15);
    expect(touching).toEqual([]);
  });

  it("keeps every label inside the map and off the other labels", () => {
    const boxes = [
      ...scene.overtake.map(({ label }) => ({ at: label, ...LABEL_SIZES.overtake })),
      ...scene.sectorTags.map(({ at }) => ({ at, ...LABEL_SIZES.sector })),
      ...scene.curves.map(({ at }) => ({ at, ...LABEL_SIZES.curve })),
    ];
    const outside = boxes.filter(
      ({ at: [x, y], width, height }) =>
        x - width / 2 < 0 || x + width / 2 > size.width || y - height / 2 < 0 || y + height / 2 > size.height,
    );
    const touching = boxes.filter((box, index) =>
      boxes.some(
        (other, later) =>
          later > index &&
          Math.abs(box.at[0] - other.at[0]) < (box.width + other.width) / 2 &&
          Math.abs(box.at[1] - other.at[1]) < (box.height + other.height) / 2,
      ),
    );

    expect([outside, touching]).toEqual([[], []]);
  });

  it("keeps the thin lines clear of the road", () => {
    const road = track.centerline.map(projection.toScreen);
    const runs = offsetRuns(track, projection, road, { from: 0, to: track.length }, SECTOR_OFFSET);
    const closest = Math.min(...runs.flat().map((point) => Math.min(...road.map((other) => apart(point, other)))));

    expect(closest).toBeGreaterThan(SECTOR_OFFSET - 2);
  });
});

describe("map layers", () => {
  it("leaves out what is switched off and draws the calculated line when asked", () => {
    const [size] = SIZES;
    const off = { sectors: false, aero: false, overtake: false, calculated: true };

    const scene = buildMapScene(track, sectors, projectionFor(size), size, off);

    expect([scene.sectorLines, scene.sectorTags, scene.aeroLines, scene.overtake]).toEqual([[], [], [], []]);
    expect(scene.calculated?.startsWith("M")).toBe(true);
  });
});
