import type { DriverLap } from "../data/session-types";
import { lastAtOrBefore } from "./track-path";

const DISTANCE_TOLERANCE = 1e-6;

export type Timing = { distances: number[]; times: number[] };

type Placed = { distance: number };

export function timingOf({ samples, lap_time: lapTime }: DriverLap, length: number): Timing {
  const inside = samples.filter((sample) => sample.distance > 0);

  return {
    distances: [0, ...inside.map((sample) => sample.distance), length],
    times: [0, ...inside.map((sample) => sample.time), lapTime],
  };
}

export function timeAt({ distances, times }: Timing, distance: number): number {
  return interpolate(distances, times, distance);
}

export function distanceAt({ distances, times }: Timing, time: number): number {
  return interpolate(times, distances, time);
}

export function gapAt(reference: Timing, other: Timing, distance: number): number {
  return timeAt(other, distance) - timeAt(reference, distance);
}

export function stopAt(samples: Placed[], distance: number, length: number): number {
  if (distance >= length - DISTANCE_TOLERANCE) {
    return samples.length;
  }

  let low = 0;
  let high = samples.length - 1;
  while (low < high) {
    const middle = Math.ceil((low + high) / 2);
    if (samples[middle].distance <= distance + DISTANCE_TOLERANCE) {
      low = middle;
    } else {
      high = middle - 1;
    }
  }

  return low;
}

export function distanceOfStop(samples: Placed[], stop: number, length: number): number {
  return stop >= samples.length ? length : samples[stop].distance;
}

function interpolate(from: number[], to: number[], value: number): number {
  const last = from.length - 1;
  if (value <= from[0]) {
    return to[0];
  }
  if (value >= from[last]) {
    return to[last];
  }

  const index = lastAtOrBefore(from, value);
  const share = (value - from[index]) / (from[index + 1] - from[index]);

  return to[index] + share * (to[index + 1] - to[index]);
}
