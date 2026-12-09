export type Point = readonly [number, number, number];
export type Bounds = { minimum: Point; maximum: Point };

export function framingDistance(bounds: Bounds, towardCamera: Point, verticalFov: number, aspect: number): number {
  const forward = normalize(towardCamera);
  const right = normalize([forward[2], 0, -forward[0]]);
  const up: Point = [
    forward[1] * right[2] - forward[2] * right[1],
    forward[2] * right[0] - forward[0] * right[2],
    forward[0] * right[1] - forward[1] * right[0],
  ];
  const halfHeight = Math.tan((verticalFov * Math.PI) / 360);
  const halfWidth = halfHeight * aspect;

  return Math.max(
    ...corners(bounds).map(
      (corner) =>
        dot(corner, forward) +
        Math.max(Math.abs(dot(corner, right)) / halfWidth, Math.abs(dot(corner, up)) / halfHeight),
    ),
  );
}

export function centre({ minimum, maximum }: Bounds): Point {
  return [(minimum[0] + maximum[0]) / 2, (minimum[1] + maximum[1]) / 2, (minimum[2] + maximum[2]) / 2];
}

function corners(bounds: Bounds): Point[] {
  const middle = centre(bounds);

  return Array.from({ length: 8 }, (_, corner) => [
    (corner & 1 ? bounds.maximum[0] : bounds.minimum[0]) - middle[0],
    (corner & 2 ? bounds.maximum[1] : bounds.minimum[1]) - middle[1],
    (corner & 4 ? bounds.maximum[2] : bounds.minimum[2]) - middle[2],
  ]);
}

function normalize([x, y, z]: Point): Point {
  const length = Math.hypot(x, y, z);

  return [x / length, y / length, z / length];
}

function dot(first: Point, second: Point): number {
  return first[0] * second[0] + first[1] * second[1] + first[2] * second[2];
}
