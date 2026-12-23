import type { Sample } from "../data/lap-types";
import { toKmh, PERCENT } from "./units";

export const PLOT_LEFT = 52;
export const PLOT_RIGHT = 14;

const SPEED_STEP = 50;
const SPEED_TICK = 100;
const GAP_STEPS_PER_SECOND = 5;
const SMALLEST_GAP_LIMIT = 0.1;

export type ChartRow = {
  distance: number;
  speed: number;
  rivalSpeed: number | null;
  throttle: number;
  rivalThrottle: number | null;
  gear: number;
  rivalGear: number | null;
  gap: number | null;
};
export type Run = [number, number];

export function chartRows(
  reference: Sample[],
  rival: Sample[] | null,
  gapAt: ((distance: number) => number) | null,
  length: number,
): ChartRow[] {
  const row = (index: number, distance: number): ChartRow => ({
    distance,
    speed: toKmh(reference[index].speed),
    rivalSpeed: rival && toKmh(rival[index].speed),
    throttle: reference[index].throttle * PERCENT,
    rivalThrottle: rival && rival[index].throttle * PERCENT,
    gear: reference[index].gear,
    rivalGear: rival && rival[index].gear,
    gap: gapAt && gapAt(distance),
  });

  return [...reference.map(({ distance }, index) => row(index, distance)), row(0, length)];
}

export function brakeRuns(samples: Sample[], length: number): Run[] {
  return runsOf(samples, (index) => samples[index].brake, length);
}

export function brakingAt(runs: Run[], distance: number, length: number): boolean {
  const onLap = distance % length;

  return runs.some(([from, to]) => onLap >= from && onLap < to);
}

export function interpolatedRuns(laps: Sample[][], length: number): Run[] {
  return runsOf(laps[0], (index) => laps.some((samples) => samples[index].interpolated), length);
}

export function speedScale(speeds: number[]): { domain: [number, number]; ticks: number[] } {
  const low = Math.floor(Math.min(...speeds) / SPEED_STEP) * SPEED_STEP;
  const high = Math.ceil(Math.max(...speeds) / SPEED_STEP) * SPEED_STEP;
  const first = Math.ceil((low + 1) / SPEED_TICK) * SPEED_TICK;
  const count = Math.max(0, Math.ceil((high - first) / SPEED_TICK));

  return { domain: [low, high], ticks: Array.from({ length: count }, (_, index) => first + index * SPEED_TICK) };
}

export function gapLimit(gaps: (number | null)[]): number {
  const largest = Math.max(SMALLEST_GAP_LIMIT, ...gaps.map((gap) => Math.abs(gap ?? 0)));

  return Math.ceil(largest * GAP_STEPS_PER_SECOND) / GAP_STEPS_PER_SECOND;
}

export function traceOf(length: number, width: number) {
  const span = Math.max(1, width - PLOT_LEFT - PLOT_RIGHT);

  return {
    xOf: (distance: number) => PLOT_LEFT + (distance / length) * span,
    distanceAt: (x: number) => Math.min(length, Math.max(0, ((x - PLOT_LEFT) / span) * length)),
  };
}

function runsOf(samples: Sample[], holds: (index: number) => boolean, length: number): Run[] {
  const runs: Run[] = [];
  samples.forEach((sample, index) => {
    if (!holds(index)) {
      return;
    }

    const end = index + 1 < samples.length ? samples[index + 1].distance : length;
    const last = runs[runs.length - 1];
    if (last && last[1] === sample.distance) {
      last[1] = end;
    } else {
      runs.push([sample.distance, end]);
    }
  });

  return runs;
}
