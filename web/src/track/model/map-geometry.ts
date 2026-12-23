import type { Point } from "../data/lap-types";
import { placeAt, type Path } from "./track-path";

export function unit([x, y]: Point): Point {
  const size = Math.hypot(x, y) || 1;

  return [x / size, y / size];
}

export function outwardSide(loop: Point[]): 1 | -1 {
  const doubledArea = loop.reduce((total, [x, y], index) => {
    const [nextX, nextY] = loop[(index + 1) % loop.length];

    return total + x * nextY - nextX * y;
  }, 0);

  return doubledArea >= 0 ? 1 : -1;
}

export function outwardNormal([headingX, headingY]: Point, side: 1 | -1): Point {
  return [side * headingY, -side * headingX];
}

export function offsetLine(points: Point[], offset: number, side: 1 | -1): Point[] {
  return points.map(([x, y], index) => {
    const before = points[Math.max(0, index - 1)];
    const after = points[Math.min(points.length - 1, index + 1)];
    const [normalX, normalY] = outwardNormal(unit([after[0] - before[0], after[1] - before[1]]), side);

    return [x + normalX * offset, y + normalY * offset];
  });
}

export function pointsBetween(path: Path, from: number, to: number, step: number): Point[] {
  const count = Math.max(1, Math.ceil((to - from) / step));

  return Array.from({ length: count + 1 }, (_, index) => placeAt(path, from + ((to - from) * index) / count).point);
}
