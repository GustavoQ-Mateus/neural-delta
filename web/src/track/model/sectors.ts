import type { Lap } from "../data/lap-types";
import { speedAt } from "./samples";

const MINIMUM_SPEED = 1;

export type Sector = { number: number; from: number; to: number };

export function sectorsOf({ samples, lap_time: lapTime, sector_times: times }: Lap, length: number): Sector[] {
  const inside = samples.map((sample) => sample.distance).filter((distance) => distance > 0);
  const distances = [0, ...inside, length];
  const speeds = distances.map((distance) => speedAt(samples, distance, length));
  const elapsed = distances.reduce<number[]>((total, distance, index) => {
    if (index === 0) {
      return [0];
    }

    const speed = Math.max(MINIMUM_SPEED, (speeds[index - 1] + speeds[index]) / 2);

    return [...total, total[index - 1] + (distance - distances[index - 1]) / speed];
  }, []);
  const stretch = lapTime / elapsed[elapsed.length - 1];
  const reachedAt = (time: number) => {
    const after = elapsed.findIndex((value) => value * stretch >= time);
    if (after <= 0) {
      return after === 0 ? 0 : length;
    }

    const share = (time / stretch - elapsed[after - 1]) / (elapsed[after] - elapsed[after - 1]);

    return distances[after - 1] + share * (distances[after] - distances[after - 1]);
  };
  const boundaries = [0, reachedAt(times[0]), reachedAt(times[0] + times[1]), length];

  return times.map((_, index) => ({ number: index + 1, from: boundaries[index], to: boundaries[index + 1] }));
}
