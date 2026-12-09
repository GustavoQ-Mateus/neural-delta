import type { ForcePoint, Mode } from "../data/scene-types";

export const KMH_PER_METER_PER_SECOND = 3.6;
const ROUNDING_TOLERANCE = 1e-6;

export type Forces = Pick<ForcePoint, "downforce" | "drag">;
export type SpeedRange = { minimum: number; maximum: number };
type CurvesByMode = Record<Mode, { force_curve: ForcePoint[] }>;

export function interpolateForces(curve: ForcePoint[], speed: number): Forces {
  const next = curve.findIndex((point) => point.speed >= speed);
  if (next === 0) {
    return forcesAt(curve[0]);
  }
  if (next === -1) {
    return forcesAt(curve[curve.length - 1]);
  }

  const from = curve[next - 1];
  const to = curve[next];
  const share = (speed - from.speed) / (to.speed - from.speed);

  return {
    downforce: from.downforce + share * (to.downforce - from.downforce),
    drag: from.drag + share * (to.drag - from.drag),
  };
}

export function speedRangeKmh(modes: CurvesByMode): SpeedRange {
  const curves = Object.values(modes).map((mode) => mode.force_curve);
  const slowest = Math.max(...curves.map((curve) => curve[0].speed));
  const fastest = Math.min(...curves.map((curve) => curve[curve.length - 1].speed));
  const minimum = Math.max(0, Math.ceil(slowest * KMH_PER_METER_PER_SECOND - ROUNDING_TOLERANCE));
  const maximum = Math.floor(fastest * KMH_PER_METER_PER_SECOND + ROUNDING_TOLERANCE);

  return { minimum, maximum: Math.max(minimum, maximum) };
}

export function startingSpeedKmh(referenceSpeed: number, range: SpeedRange): number {
  const reference = Math.round(referenceSpeed * KMH_PER_METER_PER_SECOND);

  return Math.min(range.maximum, Math.max(range.minimum, reference));
}

export function largestForce(modes: CurvesByMode): number {
  const magnitudes = Object.values(modes).flatMap((mode) =>
    mode.force_curve.flatMap((point) => [Math.abs(point.downforce), Math.abs(point.drag)]),
  );

  return magnitudes.reduce((largest, magnitude) => Math.max(largest, magnitude), 0);
}

function forcesAt({ downforce, drag }: ForcePoint): Forces {
  return { downforce, drag };
}
