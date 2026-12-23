import type { Sample } from "../data/lap-types";
import { KMH_PER_METER_PER_SECOND } from "./units";

export const EXTREME_PROMINENCE = 30 / KMH_PER_METER_PER_SECOND;

export type SpeedExtreme = { index: number; kind: "minimum" | "maximum" };
export type SpeedRange = { slowest: number; fastest: number };

export function speedRange(samples: Sample[]): SpeedRange {
  return samples.reduce(
    ({ slowest, fastest }, { speed }) => ({ slowest: Math.min(slowest, speed), fastest: Math.max(fastest, speed) }),
    { slowest: Infinity, fastest: -Infinity },
  );
}

export function speedExtremes(samples: Sample[], prominence = EXTREME_PROMINENCE): SpeedExtreme[] {
  const { slowest, fastest } = speedRange(samples);
  if (fastest - slowest < prominence) {
    return [];
  }

  const start = samples.findIndex(({ speed }) => speed === slowest);
  const extremes: SpeedExtreme[] = [{ index: start, kind: "minimum" }];
  let rising = true;
  let candidate = start;
  for (let turn = 1; turn <= samples.length; turn += 1) {
    const index = (start + turn) % samples.length;
    const change = samples[index].speed - samples[candidate].speed;
    if (rising ? change > 0 : change < 0) {
      candidate = index;
    } else if (Math.abs(change) >= prominence) {
      extremes.push({ index: candidate, kind: rising ? "maximum" : "minimum" });
      rising = !rising;
      candidate = index;
    }
  }

  return extremes;
}
