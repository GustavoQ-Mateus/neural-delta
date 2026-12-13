export type Point = readonly [number, number, number];
export type Bounds = { minimum: Point; maximum: Point };
export type Framing = { target: Point; distance: number; towardCamera: Point };

type ViewAngle = { azimuth: number; elevation: number };

const LANDSCAPE_ANGLE: ViewAngle = { azimuth: -1, elevation: 13 };
const NARROW_ANGLE: ViewAngle = { azimuth: 91, elevation: -4 };
const FILLED_SHARE = 0.94;
const NARROW_ASPECT = 1.2;

export function frameScene(points: Point[], verticalFov: number, aspect: number): Framing {
  const forward = directionOf(aspect < NARROW_ASPECT ? NARROW_ANGLE : LANDSCAPE_ANGLE);
  const right = normalize([forward[2], 0, -forward[0]]);
  const up: Point = [
    forward[1] * right[2] - forward[2] * right[1],
    forward[2] * right[0] - forward[0] * right[2],
    forward[0] * right[1] - forward[1] * right[0],
  ];
  const halfHeight = Math.tan((verticalFov * Math.PI) / 360) * FILLED_SHARE;
  const horizontal = fitAxis(points, right, forward, halfHeight * aspect);
  const vertical = fitAxis(points, up, forward, halfHeight);
  const distance = Math.max(horizontal.distance, vertical.distance);
  const along = (axis: number) => right[axis] * horizontal.offset + up[axis] * vertical.offset;

  return { target: [along(0), along(1), along(2)], distance, towardCamera: forward };
}

export function describeView([x, y, z]: Point, aspect: number): string {
  const degrees = (radians: number) => Math.round((radians * 180) / Math.PI);
  const layout = aspect < NARROW_ASPECT ? "narrow" : "wide";

  return `${layout} azimuth=${degrees(Math.atan2(z, x))} elevation=${degrees(Math.atan2(y, Math.hypot(x, z)))}`;
}

export function boxCorners({ minimum, maximum }: Bounds): Point[] {
  return Array.from({ length: 8 }, (_, corner) => [
    corner & 1 ? maximum[0] : minimum[0],
    corner & 2 ? maximum[1] : minimum[1],
    corner & 4 ? maximum[2] : minimum[2],
  ]);
}

function fitAxis(points: Point[], side: Point, forward: Point, halfExtent: number) {
  const highest = Math.max(...points.map((point) => dot(point, side) + halfExtent * dot(point, forward)));
  const lowest = Math.min(...points.map((point) => dot(point, side) - halfExtent * dot(point, forward)));

  return { distance: (highest - lowest) / (2 * halfExtent), offset: (highest + lowest) / 2 };
}

function directionOf({ azimuth, elevation }: ViewAngle): Point {
  const turn = (azimuth * Math.PI) / 180;
  const rise = (elevation * Math.PI) / 180;

  return [Math.cos(rise) * Math.cos(turn), Math.sin(rise), Math.cos(rise) * Math.sin(turn)];
}

function normalize([x, y, z]: Point): Point {
  const length = Math.hypot(x, y, z);

  return [x / length, y / length, z / length];
}

function dot(first: Point, second: Point): number {
  return first[0] * second[0] + first[1] * second[1] + first[2] * second[2];
}
