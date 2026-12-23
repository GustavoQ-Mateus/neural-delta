import type { Point } from "../data/lap-types";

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
