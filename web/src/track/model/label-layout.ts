import type { Point } from "../data/lap-types";
import type { Size } from "./map-projection";

export type LabelRequest = Size & { candidates: Point[] };

type Box = Size & { center: Point };

export function placeLabels(requests: LabelRequest[], obstacles: Point[], canvas: Size): (Point | null)[] {
  const placed: Box[] = [];

  return requests.map(({ candidates, width, height }) => {
    const center = candidates.find((candidate) => {
      const box = { center: candidate, width, height };

      return (
        fits(box, canvas) &&
        !obstacles.some((point) => contains(box, point)) &&
        !placed.some((other) => overlap(box, other))
      );
    });
    if (center) {
      placed.push({ center, width, height });
    }

    return center ?? null;
  });
}

function fits({ center: [x, y], width, height }: Box, canvas: Size): boolean {
  return x - width / 2 >= 0 && x + width / 2 <= canvas.width && y - height / 2 >= 0 && y + height / 2 <= canvas.height;
}

function contains({ center: [x, y], width, height }: Box, [pointX, pointY]: Point): boolean {
  return Math.abs(pointX - x) < width / 2 && Math.abs(pointY - y) < height / 2;
}

function overlap(first: Box, second: Box): boolean {
  return (
    Math.abs(first.center[0] - second.center[0]) < (first.width + second.width) / 2 &&
    Math.abs(first.center[1] - second.center[1]) < (first.height + second.height) / 2
  );
}
