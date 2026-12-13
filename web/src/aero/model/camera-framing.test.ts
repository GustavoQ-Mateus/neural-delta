import { describe, expect, it } from "vitest";
import { boxCorners, describeView, frameScene, type Framing, type Point } from "./camera-framing";

const FIELD_OF_VIEW = 28;
const SCENE = boxCorners({ minimum: [-1.5, 0, -6], maximum: [1.5, 2, 2] });

function screenPositions(points: Point[], framing: Framing, aspect: number) {
  const [fx, fy, fz] = framing.towardCamera;
  const length = Math.hypot(fx, fz);
  const right = [fz / length, 0, -fx / length];
  const up = [fy * right[2], fz * right[0] - fx * right[2], -fy * right[0]];
  const halfHeight = Math.tan((FIELD_OF_VIEW * Math.PI) / 360);

  return points.map((point) => {
    const relative = point.map((value, axis) => value - framing.target[axis]);
    const along = (side: number[]) => relative.reduce((sum, value, axis) => sum + value * side[axis], 0);
    const depth = framing.distance - along([fx, fy, fz]);

    return { x: along(right) / (depth * halfHeight * aspect), y: along(up) / (depth * halfHeight) };
  });
}

describe("frameScene", () => {
  it.each([16 / 9, 390 / 390, 320 / 500])("keeps every point inside a view of aspect %f", (aspect) => {
    const framing = frameScene(SCENE, FIELD_OF_VIEW, aspect);

    const positions = screenPositions(SCENE, framing, aspect);

    expect(Math.max(...positions.flatMap(({ x, y }) => [Math.abs(x), Math.abs(y)]))).toBeLessThan(0.95);
  });

  it("centres the scene and fills the tighter side of the view", () => {
    const framing = frameScene(SCENE, FIELD_OF_VIEW, 16 / 9);

    const positions = screenPositions(SCENE, framing, 16 / 9);

    const horizontal = positions.map(({ x }) => x);
    const vertical = positions.map(({ y }) => y);
    const reach = [horizontal, vertical].map((values) => [Math.min(...values), Math.max(...values)]);
    expect(reach.some(([low, high]) => high > 0.9 && low < -0.9)).toBe(true);
  });

  it("narrow screen looks more from the front", () => {
    const landscape = frameScene(SCENE, FIELD_OF_VIEW, 16 / 9);
    const portrait = frameScene(SCENE, FIELD_OF_VIEW, 1);

    expect(portrait.towardCamera[2]).toBeGreaterThan(landscape.towardCamera[2]);
  });
});

describe("describeView", () => {
  it.each([
    [16 / 9, "wide azimuth=-1 elevation=13"],
    [1, "narrow azimuth=91 elevation=-4"],
  ])("reads back the angle used to frame a view of aspect %f", (aspect, expected) => {
    const { towardCamera } = frameScene(SCENE, FIELD_OF_VIEW, aspect);

    expect(describeView(towardCamera, aspect)).toBe(expected);
  });
});
