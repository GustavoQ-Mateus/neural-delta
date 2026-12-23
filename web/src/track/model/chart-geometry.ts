import type { Sample } from "../data/lap-types";
import { speedRange } from "./speed-extremes";
import { toKmh } from "./units";

const SPEED_AXIS_STEP_KMH = 50;

export type Scale = (value: number) => number;
export type Span = { from: number; to: number };
export type LineRun = Span & { interpolated: boolean };

export function linearScale([domainStart, domainEnd]: [number, number], [start, end]: [number, number]): Scale {
  return (value) => start + ((value - domainStart) / (domainEnd - domainStart || 1)) * (end - start);
}

export function speedAxisMaximumKmh(samples: Sample[]): number {
  return Math.ceil(toKmh(speedRange(samples).fastest) / SPEED_AXIS_STEP_KMH) * SPEED_AXIS_STEP_KMH;
}

export function lineRuns(samples: Sample[]): LineRun[] {
  const runs: LineRun[] = [];
  for (let index = 1; index < samples.length; index += 1) {
    const interpolated = samples[index - 1].interpolated || samples[index].interpolated;
    const current = runs.at(-1);
    if (current?.interpolated === interpolated) {
      current.to = index;
    } else {
      runs.push({ from: index - 1, to: index, interpolated });
    }
  }

  return runs;
}

export function spansWhere(samples: Sample[], holds: (sample: Sample) => boolean, length: number): Span[] {
  return samples.reduce<Span[]>((spans, sample, index) => {
    if (!holds(sample)) {
      return spans;
    }

    const end = samples[index + 1]?.distance ?? length;
    const current = spans.at(-1);
    if (current?.to === sample.distance) {
      current.to = end;
    } else {
      spans.push({ from: sample.distance, to: end });
    }

    return spans;
  }, []);
}
