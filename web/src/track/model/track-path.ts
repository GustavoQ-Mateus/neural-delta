import type { Point, Track } from "../data/lap-types";

export type Path = Pick<Track, "centerline" | "centerline_distance" | "length">;
export type Placement = { point: Point; heading: Point };

export function wrapDistance(distance: number, length: number): number {
  return ((distance % length) + length) % length;
}

export function segmentEnd({ centerline_distance: distances, length }: Path, index: number): number {
  return index === distances.length - 1 ? length : distances[index + 1];
}

export function placeAt(path: Path, distance: number): Placement {
  const { centerline, centerline_distance: distances } = path;
  const wrapped = wrapDistance(distance, path.length);
  const index = lastAtOrBefore(distances, wrapped);
  const [fromX, fromY] = centerline[index];
  const [toX, toY] = centerline[(index + 1) % centerline.length];
  const share = (wrapped - distances[index]) / (segmentEnd(path, index) - distances[index]);
  const chord = Math.hypot(toX - fromX, toY - fromY) || 1;

  return {
    point: [fromX + share * (toX - fromX), fromY + share * (toY - fromY)],
    heading: [(toX - fromX) / chord, (toY - fromY) / chord],
  };
}

export function nearestDistance(path: Path, [x, y]: Point): number {
  const { centerline, centerline_distance: distances } = path;
  let best = { squared: Infinity, distance: 0 };
  centerline.forEach(([fromX, fromY], index) => {
    const [toX, toY] = centerline[(index + 1) % centerline.length];
    const [alongX, alongY] = [toX - fromX, toY - fromY];
    const squaredChord = alongX ** 2 + alongY ** 2;
    const projection = squaredChord === 0 ? 0 : ((x - fromX) * alongX + (y - fromY) * alongY) / squaredChord;
    const share = Math.min(1, Math.max(0, projection));
    const squared = (x - fromX - share * alongX) ** 2 + (y - fromY - share * alongY) ** 2;
    if (squared < best.squared) {
      best = { squared, distance: distances[index] + share * (segmentEnd(path, index) - distances[index]) };
    }
  });

  return wrapDistance(best.distance, path.length);
}

export function lastAtOrBefore(sorted: number[], value: number): number {
  let low = 0;
  let high = sorted.length - 1;
  while (low < high) {
    const middle = Math.ceil((low + high) / 2);
    if (sorted[middle] <= value) {
      low = middle;
    } else {
      high = middle - 1;
    }
  }

  return low;
}
