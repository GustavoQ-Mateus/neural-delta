import type { Sample } from "../data/lap-types";
import { wrapDistance } from "./track-path";

export function nearestSampleIndex(samples: Sample[], distance: number, length: number): number {
  const apart = (sample: Sample) => {
    const gap = Math.abs(wrapDistance(sample.distance - distance, length));

    return Math.min(gap, length - gap);
  };

  return samples.reduce((best, sample, index) => (apart(sample) < apart(samples[best]) ? index : best), 0);
}

export function speedAt(samples: Sample[], distance: number, length: number): number {
  const wrapped = wrapDistance(distance, length);
  const after = samples.findIndex((sample) => sample.distance > wrapped);
  const nextIndex = after === -1 ? 0 : after;
  const previous = samples[(nextIndex - 1 + samples.length) % samples.length];
  const next = samples[nextIndex];
  const span = wrapDistance(next.distance - previous.distance, length) || length;
  const share = wrapDistance(wrapped - previous.distance, length) / span;

  return previous.speed + share * (next.speed - previous.speed);
}
