import type { Sample } from "../data/lap-types";
import type { Path } from "./track-path";

export const SQUARE: Path = {
  centerline: [
    [0, 0],
    [100, 0],
    [100, 100],
    [0, 100],
  ],
  centerline_distance: [0, 100, 200, 300],
  length: 400,
};

export function sampleAt(distance: number, speed: number, interpolated = false): Sample {
  return { distance, speed, throttle: 1, brake: false, gear: 4, interpolated };
}
